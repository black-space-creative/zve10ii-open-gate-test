"""BSC offline, scene-linear DWG camera-to-reference color correction.

No camera communication. Uses paired measured EXR patch samples or CSV values.
Results are research candidates, never an approved LUT or camera profile.
Requires NumPy; EXR sampling also requires ffmpeg and ffprobe.
"""
import argparse
import csv
import json
from pathlib import Path
import subprocess

import numpy as np

DOMAIN = "DWG_LINEAR"
TARGETS = ("S1H", "BMCC25", "BMMCC_OLPF")
RGB_FIELDS = tuple(f"{side}_{ch}" for side in ("sony", "reference") for ch in "rgb")
IDS = ("split", "pair_id", "patch_id", "kind")
SAMPLE_FIELDS = IDS + RGB_FIELDS
ROI_FIELDS = IDS + ("sony_file", "reference_file") + tuple(
    f"{side}_{part}" for side in ("sony", "reference") for part in ("x", "y", "w", "h"))
MAD_FIELDS = tuple(f"{side}_mad_{ch}" for side in ("sony", "reference") for ch in "rgb")
# Orthogonal basis of the plane perpendicular to [1,1,1].
BASIS = np.array([[1/np.sqrt(2), 1/np.sqrt(6)],
                  [-1/np.sqrt(2), 1/np.sqrt(6)],
                  [0, -2/np.sqrt(6)]])
RIGID = .02
GRAY = .18


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path, fields, rows):
    with open(path, "x", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def read_exr(path):
    """Read local single-frame float RGB EXR without display/transfer conversion."""
    path = Path(path).resolve(strict=True)
    if not path.is_file() or path.suffix.lower() != ".exr":
        raise ValueError("expected a local EXR frame")
    info = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=codec_name,width,height,pix_fmt", "-of", "json", str(path)
    ])
    streams = json.loads(info)["streams"]
    if len(streams) != 1:
        raise ValueError("expected a single EXR video stream")
    s = streams[0]
    fmt, w, h = s["pix_fmt"], int(s["width"]), int(s["height"])
    if s["codec_name"] != "exr" or fmt not in ("gbrpf32le", "gbrapf32le"):
        raise ValueError("require RGB EXR decoded as planar float32")
    if not (1 <= w <= 8192 and 1 <= h <= 8192 and w*h <= 40_000_000):
        raise ValueError("unsupported or oversized EXR raster")
    planes = 3 if fmt == "gbrpf32le" else 4
    raw = subprocess.check_output([
        "ffmpeg", "-nostdin", "-v", "error", "-apply_trc", "linear", "-i", str(path),
        "-map", "0:v:0", "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", fmt, "pipe:1"
    ])
    arr = np.frombuffer(raw, dtype="<f4")
    if arr.size != planes*w*h:
        raise ValueError("EXR frame byte length disagrees with probe")
    return arr.reshape(planes, h, w).transpose(1, 2, 0)[:, :, [2, 0, 1]]


def patch_rgb(image, roi):
    x, y, w, h = roi
    if image.ndim != 3 or image.shape[-1] != 3:
        raise ValueError("expected H,W,3 RGB")
    if min(x,y) < 0 or min(w,h) < 8 or x+w > image.shape[1] or y+h > image.shape[0]:
        raise ValueError("ROI must be at least 8x8 and inside the frame")
    p = np.asarray(image[y:y+h, x:x+w], dtype=float)
    if not np.isfinite(p).all():
        raise ValueError("nonfinite samples")
    med = np.median(p, axis=(0,1))
    mad = np.median(np.abs(p-med), axis=(0,1))
    return med, mad


def sample_rows(rows, root, reader=read_exr):
    """ROI coordinates are top-left x/y, width/height; no scaling or clamping."""
    if not rows:
        raise ValueError("no ROI records")
    # Group by image pair without retaining an entire shoot in memory.
    groups = {}
    take_files, file_takes = {}, {}
    for r in rows:
        key = tuple((Path(root)/r[f"{side}_file"]).resolve() for side in ("sony","reference"))
        take = r["pair_id"]
        if take in take_files and take_files[take] != key:
            raise ValueError("one EXR pair per declared matched take")
        take_files[take] = key
        for path in key:
            if path in file_takes and file_takes[path] != take:
                raise ValueError("EXR frame path reused in another matched take")
            file_takes[path] = take
        groups.setdefault(key, []).append(r)
    results = []
    for (sp,rp), pairs in groups.items():
        if sp == rp:
            raise ValueError("Sony and reference must be different files")
        images = (reader(sp), reader(rp))
        for r in pairs:
            out = {f:r[f] for f in IDS}
            for side,img in zip(("sony","reference"), images):
                roi = tuple(int(r[f"{side}_{v}"]) for v in ("x","y","w","h"))
                med,mad = patch_rgb(img,roi)
                out.update({f"{side}_{ch}":float(v) for ch,v in zip("rgb",med)})
                out.update({f"{side}_mad_{ch}":float(v) for ch,v in zip("rgb",mad)})
            results.append(out)
    return results


def check_metadata(m):
    if not isinstance(m,dict):
        raise ValueError("metadata must be an object")
    if m.get("domain") != DOMAIN or m.get("source") != "ZVE10II":
        raise ValueError("requires normalized scene-linear DWG and Sony ZV-E10 II")
    if m.get("reference") not in TARGETS:
        raise ValueError("choose one supported reference camera")
    if m.get("neutralized_export") is not False:
        raise ValueError("sample unbalanced normalized linear exports; gray anchor is applied by fitter")
    required = ("illumination_id","sony_input_transform","reference_input_transform",
                "resolve_export_settings","capture_log","physical_patch_source")
    if any(not isinstance(m.get(k),str) or not m[k].strip() for k in required):
        raise ValueError("missing required provenance or transform description")


def paired_data(rows):
    """Validate design and balance every take using one designated physical gray patch."""
    by_pair = {}
    unique = set()
    for row in rows:
        split,pair,patch,kind = (str(row.get(f,"")).strip() for f in IDS)
        if split not in ("train","holdout") or not pair or not patch or kind not in ("anchor","neutral","color","skin"):
            raise ValueError("invalid split, pair, patch or kind")
        if (pair,patch) in unique:
            raise ValueError(f"duplicate pair/patch: {pair}/{patch}")
        unique.add((pair,patch))
        values = np.array([float(row[f]) for f in RGB_FIELDS]).reshape(2,3)
        if not np.isfinite(values).all() or np.max(np.abs(values)) > 128:
            raise ValueError("invalid or extreme normalized linear RGB sample")
        by_pair.setdefault(pair, []).append((split,patch,kind,values))
    if not by_pair:
        raise ValueError("empty sample dataset")
    seen_design = {}
    pairs_by_split = {"train":[], "holdout":[]}
    balanced, gains = [], {}
    for pair, records in sorted(by_pair.items()):
        splits = {r[0] for r in records}
        if len(splits)!=1:
            raise ValueError(f"{pair}: take must not cross splits")
        split = next(iter(splits))
        pairs_by_split[split].append(pair)
        design = {(r[1],r[2]) for r in records}
        if split in seen_design and design != seen_design[split]:
            raise ValueError("all repeat takes in each split need identical patch design")
        seen_design[split] = design
        anchors = [r[3] for r in records if r[2]=="anchor"]
        if len(anchors)!=1 or np.min(anchors[0])<=0:
            raise ValueError(f"{pair}: requires one positive gray anchor")
        gain = GRAY/anchors[0]
        if np.min(gain)<.5 or np.max(gain)>2 or np.any(gain.max(axis=1)/gain.min(axis=1)>1.25):
            raise ValueError(f"{pair}: gray anchor suggests excessive exposure/WB mismatch; review capture")
        gains[pair] = {"sony":gain[0].tolist(),"reference":gain[1].tolist()}
        for sp,patch,kind,values in records:
            if kind != "anchor":
                v = values*gain
                balanced.append((sp,pair,patch,kind,v[0],v[1]))
    if any(len(pairs_by_split[s])<2 for s in pairs_by_split):
        raise ValueError("requires at least two independent matched takes per split")
    train = {p for p,k in seen_design["train"] if k in ("color","skin")}
    hold = {p for p,k in seen_design["holdout"] if k in ("color","skin")}
    if len(train)<8 or len(hold)<4 or train & hold:
        raise ValueError("requires 8 training and 4 distinct, unseen holdout chromatic patches")
    # Reject disguised overlap with a different role.
    if any(p in train for p,k in seen_design["holdout"]) or any(p in hold for p,k in seen_design["train"]):
        raise ValueError("chromatic patch IDs must not recur in the other split")
    if any(not any(k=="neutral" for _,k in seen_design[s]) for s in seen_design):
        raise ValueError("each split needs a separate neutral validation patch")
    return balanced, gains


def apply_matrix(rgb, matrix):
    x = np.asarray(rgb, dtype=float)
    m = np.asarray(matrix, dtype=float)
    if x.ndim < 1 or x.shape[-1] != 3 or m.shape != (3,3):
        raise ValueError("expected RGB triples and a 3x3 matrix")
    if not np.isfinite(x).all() or not np.isfinite(m).all():
        raise ValueError("nonfinite RGB or coefficients")
    # Rows correspond to outputs, columns to inputs. No clipping; negative and HDR preserve.
    return x @ m.T


def relative_error(x,y):
    # Relative RGB-vector discrepancy, not perceptual Delta E.
    return np.linalg.norm(x-y,axis=-1)/np.maximum(np.linalg.norm(y,axis=-1),.05)


def metrics(records,matrix):
    if not records:
        return None
    x,y = (np.array([r[i] for r in records]) for i in (4,5))
    before = relative_error(x,y)
    after = relative_error(apply_matrix(x,matrix),y)
    rms = lambda a: float(np.sqrt(np.mean(a*a)))
    a,b = rms(before),rms(after)
    return {"count":len(records), "baseline_relative_rgb_rmse":a, "corrected_relative_rgb_rmse":b,
            "relative_improvement": (a-b)/a if a>1e-12 else None,
            "max_baseline_error":float(np.max(before)), "max_corrected_error":float(np.max(after))}


def fit(rows,metadata):
    check_metadata(metadata)
    data,gains = paired_data(rows)
    chromatic = lambda r: r[3] in ("color","skin")
    train = [r for r in data if r[0]=="train" and chromatic(r)]
    x,y = (np.array([r[i] for r in train]) for i in (4,5))
    scale = np.maximum(np.linalg.norm(y,axis=1),.05)
    D = (x @ BASIS) / scale[:,None]
    target = (y-x)/scale[:,None]
    singular = np.linalg.svd(D,compute_uv=False)
    if singular[0]<1e-6 or singular[-1]<1e-6 or singular[0]/singular[-1]>20:
        raise ValueError("poor chromatic coverage; choose more diverse patches")
    gram = D.T @ D
    ridge = RIGID*np.trace(gram)/2
    coeff = np.linalg.solve(gram+ridge*np.eye(2),D.T@target)
    M = np.eye(3) + coeff.T @ BASIS.T
    splits = {}
    for sp in ("train","holdout"):
        subset = [r for r in data if r[0]==sp]
        splits[sp] = {
            "chromatic":metrics([r for r in subset if chromatic(r)],M),
            "skin_like_patch":metrics([r for r in subset if r[3]=="skin"],M),
            "neutral":metrics([r for r in subset if r[3]=="neutral"],M),
            "per_pair":{p:metrics([r for r in subset if r[1]==p and chromatic(r)],M)
                        for p in sorted({r[1] for r in subset})},
        }
    hold = splits["holdout"]["chromatic"]
    neutral = splits["holdout"]["neutral"]
    skin = splits["holdout"]["skin_like_patch"]
    condition = float(np.linalg.cond(M)) if abs(np.linalg.det(M))>1e-12 else None
    checks = {
        "heldout_baseline_error_at_least_0.005":hold["baseline_relative_rgb_rmse"]>=.005,
        "heldout_relative_rmse_improvement_at_least_10_percent":(hold["relative_improvement"] or 0)>=.10,
        "heldout_each_take_improves":all((m["relative_improvement"] or 0)>0 for m in splits["holdout"]["per_pair"].values()),
        "heldout_neutral_rmse_increase_no_more_than_0.005":neutral["corrected_relative_rgb_rmse"]<=neutral["baseline_relative_rgb_rmse"]+.005,
        "heldout_skin_like_patches_present_and_not_worse":skin is not None and skin["corrected_relative_rgb_rmse"]<=skin["baseline_relative_rgb_rmse"]+.005,
        "near_identity_matrix":float(np.max(np.abs(M-np.eye(3))))<=.25,
        "matrix_positive_determinant_and_condition_at_most_2":float(np.linalg.det(M))>0 and condition is not None and condition<=2,
    }
    return {
        "status":"candidate_for_visual_review" if all(checks.values()) else "hold_keep_identity",
        "scope":"Offline research only; not an approved LUT, IDT, color-accuracy or production verdict.",
        "metadata":metadata, "matrix_rows_output_columns_input":M.tolist(),
        "gray_anchor":GRAY, "per_pair_linear_rgb_gains":gains, "ridge_relative":RIGID,
        "training_design_condition":float(singular[0]/singular[-1]),
        "matrix_condition":condition, "matrix_determinant":float(np.linalg.det(M)),
        "neutral_axis_max_error":float(np.max(np.abs(M.sum(axis=1)-1))),
        "checks_provisional_not_calibration_standard":checks, "metrics":splits,
        "patch_observations":[{"split":r[0],"pair_id":r[1],"patch_id":r[2],"kind":r[3],
                               "baseline_relative_rgb_error":float(relative_error(r[4],r[5])),
                               "corrected_relative_rgb_error":float(relative_error(apply_matrix(r[4],M),r[5]))}
                              for r in data],
        "limitations":[
            "Matching reference rendering, not physical color accuracy or measured spectral sensitivities.",
            "Separate illuminants and reference models; no universal interpolation or extrapolation.",
            "Relative RGB errors are not perceptual Delta E or aesthetic scores.",
            "Input domain and physical swatch/capture identities are declared, not independently verified.",
            "No clipping, highlight reconstruction, spatial/temporal NR, tone curves, gamut mapping or look baked into this matrix.",
            "Gray anchor gains are take-specific; matrix assumes independently balanced scene-linear RGB.",
            "Use new real scenes, actual skin and high/low exposures to verify; not just heldout chart patches.",
        ],
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("sample")
    a.add_argument("roi_csv", type=Path)
    a.add_argument("out_csv", type=Path)
    b = sub.add_parser("fit")
    b.add_argument("samples_csv",type=Path)
    b.add_argument("metadata_json",type=Path)
    b.add_argument("out_json",type=Path)
    args=p.parse_args()
    if args.cmd=="sample":
        rows=sample_rows(read_csv(args.roi_csv),args.roi_csv.parent)
        write_csv(args.out_csv,SAMPLE_FIELDS+MAD_FIELDS,rows)
    else:
        metadata=json.loads(args.metadata_json.read_text(encoding="utf-8"))
        report=fit(read_csv(args.samples_csv),metadata)
        with open(args.out_json,"x",encoding="utf-8") as f:
            json.dump(report,f,indent=2,allow_nan=False)
            f.write("\n")


if __name__=="__main__":
    main()
