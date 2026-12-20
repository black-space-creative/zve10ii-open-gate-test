"""Offline image-texture measurements for controlled static video patch stacks.

Inputs are decoded, aligned samples (T,H,W,3), in matching normalized Y/Cb/Cr
code-value domain [0,1]. Supply a homogeneous patch and a separate stationary
texture patch from each clip. This is not a camera driver, a patch, MTF
measurement, dynamic-range test, or proof of filmic quality.
"""
import argparse
import json
from pathlib import Path
import numpy as np

CHANNELS = ("Y", "Cb", "Cr")


def check_patch(value):
    x = np.asarray(value)
    if x.ndim != 4 or x.shape[-1] != 3:
        raise ValueError("expected T,H,W,3 Y/Cb/Cr patch stack")
    t,h,w,_ = x.shape
    if not 16 <= t <= 128 or not 8 <= h <= 256 or not 8 <= w <= 256:
        raise ValueError("use 16-128 frames of an 8-256 pixel patch in each dimension")
    if not np.issubdtype(x.dtype, np.number) or np.iscomplexobj(x):
        raise ValueError("expected real numeric samples")
    if not np.isfinite(x).all() or np.min(x) < 0 or np.max(x) > 1:
        raise ValueError("samples must be finite normalized code values in [0,1]")
    return x.astype(np.float64, copy=False)


def flat_metrics(x):
    x = check_patch(x)
    # Per-pixel temporal mean removes stationary patterns, not illumination drift.
    residual = x - np.mean(x, axis=0, keepdims=True)
    rms = np.sqrt(np.mean(residual**2, axis=(0,1,2)))
    delta = np.sqrt(np.mean(np.diff(x, axis=0)**2, axis=(0,1,2)))
    a,b = residual[:-1], residual[1:]
    num = np.sum(a*b, axis=(0,1,2))
    den = np.sqrt(np.sum(a*a, axis=(0,1,2))*np.sum(b*b, axis=(0,1,2)))
    # Constant signal has undefined correlation. Do not infer perfect behavior.
    corr = [float(np.clip(i/j,-1,1)) if j>0 else None for i,j in zip(num,den)]
    frame_means = np.mean(x, axis=(1,2))
    drift = np.ptp(frame_means, axis=0)
    return {ch: {"temporal_rms": float(rms[i]), "adjacent_frame_difference_rms": float(delta[i]),
                 "lag1_residual_correlation": corr[i], "frame_mean_peak_to_peak": float(drift[i])}
            for i,ch in enumerate(CHANNELS)}


def texture_metrics(x):
    x = check_patch(x)
    # Temporal averaging suppresses independent noise; correlated noise can remain.
    image = x.mean(axis=0)[:,:,0]
    # A high-frequency contrast proxy in the averaged static luma patch.
    gx = np.diff(image, axis=1)
    gy = np.diff(image, axis=0)
    return {"luma_neighbor_difference_rms": float(np.sqrt((np.mean(gx*gx)+np.mean(gy*gy))/2)),
            "luma_p05_p95_span": float(np.percentile(image,95)-np.percentile(image,5))}


def compare(stock_flat, stock_texture, candidate_flat, candidate_texture):
    arrays = [check_patch(a) for a in (stock_flat,stock_texture,candidate_flat,candidate_texture)]
    if arrays[0].shape != arrays[2].shape or arrays[1].shape != arrays[3].shape:
        raise ValueError("matched stock and candidate patches must have identical shapes")
    return {
        "scope": "Static matched patch observations only; noise and edge contrast are not pure detail or quality scores.",
        "stock": {"flat": flat_metrics(arrays[0]), "texture": texture_metrics(arrays[1])},
        "candidate": {"flat": flat_metrics(arrays[2]), "texture": texture_metrics(arrays[3])},
        "limitations": [
            "Code-value metrics are comparable only under matched decoding, range, exposure, WB, transfer function, framing and encoder settings.",
            "Temporal residual estimates omit stationary patterns and can include lighting drift or motion; reject unstable/moving patches.",
            "Neighbor differences can reflect sharpened edges, aliasing, noise, and compression as well as texture. Use a resolution chart and blind visual review.",
            "No motion-ghosting, color accuracy, thermal, playback, or hardware reliability verdict is produced.",
        ],
    }


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("stock-flat","stock-texture","candidate-flat","candidate-texture"):
        p.add_argument("--"+key,type=Path,required=True,help="local .npy stack with matching normalized Y/Cb/Cr code values")
    a=p.parse_args()
    arrays=[np.load(getattr(a,k),allow_pickle=False) for k in ("stock_flat","stock_texture","candidate_flat","candidate_texture")]
    print(json.dumps(compare(*arrays),indent=2,allow_nan=False))


if __name__=="__main__":
    main()
