"""Offline BSC stock-camera benchmark: plan, blind review, summarize.

No camera communication or modification. CSVs describe clips; the tool does not
decode, copy, calibrate or inspect footage. Run with Python 3.10+ (stdlib only).
Keep the key and source manifest private until ratings are locked.
"""
import argparse
import csv
import json
from pathlib import Path
import random
from statistics import median

# Each scene gets one primary visual score. Weights are provisional BSC priorities.
SCENES = {
    "skin_daylight": (15, "Natural skin hue, saturation, subtle gradation"),
    "skin_mixed": (15, "Natural skin under mixed light, clean hue transitions"),
    "texture": (25, "Believable fine texture without halos, smearing or aliasing"),
    "highlights": (20, "Smooth highlight gradients and intact color near clipping"),
    "shadows": (15, "Usable shadow detail without distracting chroma noise/banding"),
    "motion": (10, "Natural motion, transient detail, no visible trails or breakup"),
}
CORE = ("S1H_stock", "BMCC25_stock", "ZVE10II_stock")
MICRO = "BMMCC_stock"
CAP_FIELDS = (
    "group", "scene", "repeat", "clip_id", "source_clip", "review_master",
    "firmware", "capture_format", "frame_rate_exact", "shutter",
    "iso", "white_balance_tint", "lens_adapter_filter", "focal_length_aperture",
    "camera_position_focus", "lighting_exposure_reference", "input_transform",
    "decode_range", "review_transform", "notes",
)
REQUIRED = CAP_FIELDS[4:-1]
KEY_FIELDS = ("review_id", "group", "scene", "repeat", "clip_id", "review_master")
REVIEW_FIELDS = ("review_id", "scene", "review_file", "criterion", "rating_1_to_5", "notes")


def write_csv(path, fields, rows):
    with open(path, "x", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def plan(groups=CORE, repeats=3):
    if repeats not in (1, 3) or len(set(groups)) != len(groups):
        raise ValueError("use one pilot or three formal repeats; groups must be distinct")
    rows = []
    # Rotate capture order to reduce camera-order effects; three repeats are
    # balanced for the core three bodies, only approximately for four bodies.
    for scene in SCENES:
        for rep in range(1, repeats + 1):
            rotated = groups[(rep - 1) % len(groups):] + groups[:(rep - 1) % len(groups)]
            for group in rotated:
                row = {f: "" for f in CAP_FIELDS}
                row.update(group=group, scene=scene, repeat=str(rep),
                           clip_id=f"{group}_{scene}_r{rep:02}")
                rows.append(row)
    return rows


def check_design(rows, *, completed):
    if not rows:
        raise ValueError("no rows")
    groups = set()
    cells = set()
    ids = set()
    masters = set()
    sources = set()
    for row in rows:
        group, scene, rep, clip = (row.get(f, "") for f in ("group", "scene", "repeat", "clip_id"))
        if not group or scene not in SCENES or rep not in ("1", "2", "3") or not clip:
            raise ValueError("invalid group, scene, repeat or clip ID")
        cell = (group, scene, rep)
        if cell in cells or clip in ids:
            raise ValueError(f"duplicate experimental cell or clip ID: {clip}")
        cells.add(cell)
        ids.add(clip)
        groups.add(group)
        if completed:
            missing = [f for f in REQUIRED if not (row.get(f) or "").strip()]
            if missing:
                raise ValueError(f"{clip}: missing {', '.join(missing)}")
            # A repeated source/master path is not an independent clip.
            for field, seen in (("source_clip", sources), ("review_master", masters)):
                value = row[field].strip().casefold().replace("\\", "/")
                if value in seen:
                    raise ValueError(f"{clip}: duplicate {field}")
                seen.add(value)
            if row["frame_rate_exact"].strip() not in ("24000/1001", "23.976", "23.98"):
                raise ValueError(f"{clip}: benchmark requires 23.976p, not 24.000p")
    reps = {cell[2] for cell in cells}
    if reps not in ({"1"}, {"1", "2", "3"}):
        raise ValueError("incomplete repeat design")
    if groups not in (set(CORE), set(CORE) | {MICRO}):
        raise ValueError("stock reference groups must include S1H, BMCC25 and ZVE10II (optional BMMCC)")
    expected = {(g,s,r) for g in groups for s in SCENES for r in reps}
    if cells != expected:
        raise ValueError("incomplete scene/group/repeat matrix")
    return reps


def blind(rows, seed):
    check_design(rows, completed=True)
    indices = list(range(len(rows)))
    random.Random(seed).shuffle(indices)
    key, review = [], []
    for i, idx in enumerate(indices, 1):
        row = rows[idx]
        code = f"R{i:03}"
        key.append(dict(review_id=code, **{field:row[field] for field in KEY_FIELDS[1:]}))
        review.append(dict(review_id=code, scene=row["scene"],
                           review_file=f"{code}.mov", criterion=SCENES[row["scene"]][1],
                           rating_1_to_5="", notes=""))
    return key, review


def summarize(key, ratings):
    reps = check_design(key, completed=False)
    ids = [r["review_id"] for r in key]
    if any(not i for i in ids) or len(set(ids)) != len(ids):
        raise ValueError("invalid or duplicate key IDs")
    scores = {}
    for row in ratings:
        i = row.get("review_id")
        if i not in ids or i in scores:
            raise ValueError("unknown or duplicate review ID")
        keyrow = next(r for r in key if r["review_id"] == i)
        if row.get("scene") != keyrow["scene"]:
            raise ValueError("rating scene differs from key")
        value = (row.get("rating_1_to_5") or "").strip()
        if value not in ("1","2","3","4","5"):
            raise ValueError(f"{i}: rating must be 1–5")
        scores[i] = int(value)
    if set(scores) != set(ids):
        raise ValueError("ratings incomplete; lock all ratings before unblinding")
    nested = {}
    for row in key:
        nested.setdefault(row["group"], {}).setdefault(row["scene"], {})[row["repeat"]] = scores[row["review_id"]]
    ref = nested["ZVE10II_stock"]
    result = {}
    for group, scenes in sorted(nested.items()):
        summaries = {}
        for scene, (weight, _) in SCENES.items():
            vals = list(scenes[scene].values())
            deltas = [v - ref[scene][r] for r,v in sorted(scenes[scene].items())]
            summaries[scene] = dict(median=median(vals), min=min(vals), max=max(vals),
                                    scores_by_repeat=dict(sorted(scenes[scene].items())),
                                    paired_delta_vs_sony=deltas, median_paired_delta_vs_sony=median(deltas))
        result[group] = {"scenes": summaries}
        if len(reps) == 3:
            result[group]["weighted_preference_1_to_5"] = round(sum(
                SCENES[s][0] * v["median"] for s,v in summaries.items()) / 100, 3)
    return {
        "design": "formal_three_repeat" if len(reps)==3 else "pilot_one_repeat",
        "weights": {s: v[0] for s,v in SCENES.items()},
        "groups": result,
        "limitations": [
            "Subjective preference ratings, not color accuracy, laboratory metrics or a readiness verdict.",
            "Three repeats describe within-session variability; not statistical significance.",
            "Cross-body lenses, sensor formats, RAW decode and recording codecs differ.",
            "One reviewer per report; keep neutral and matched-look passes separate.",
            "No production qualification from this report; gates require independent evidence.",
        ],
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("plan")
    a.add_argument("output", type=Path)
    a.add_argument("--include-micro", action="store_true")
    a.add_argument("--pilot", action="store_true")
    b = sub.add_parser("blind")
    b.add_argument("manifest", type=Path)
    b.add_argument("output_directory", type=Path)
    b.add_argument("--seed", type=int, required=True)
    c = sub.add_parser("report")
    c.add_argument("key", type=Path)
    c.add_argument("ratings", type=Path)
    c.add_argument("output", type=Path)
    args = p.parse_args()
    if args.cmd == "plan":
        groups = CORE + (MICRO,) if args.include_micro else CORE
        write_csv(args.output, CAP_FIELDS, plan(groups, 1 if args.pilot else 3))
    elif args.cmd == "blind":
        key, review = blind(read_csv(args.manifest), args.seed)
        args.output_directory.mkdir(exist_ok=False)
        write_csv(args.output_directory/"PRIVATE_key.csv", KEY_FIELDS, key)
        write_csv(args.output_directory/"review.csv", REVIEW_FIELDS, review)
    else:
        data = summarize(read_csv(args.key), read_csv(args.ratings))
        with open(args.output, "x", encoding="utf-8") as f:
            json.dump(data, f, indent=2, allow_nan=False)
            f.write("\n")


if __name__ == "__main__":
    main()
