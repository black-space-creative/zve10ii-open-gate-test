"""Offline grid coverage and known-pattern modulation diagnostics.

No camera connection, firmware, deployable record or readiness verdict.
Use matched static images and a physical, calibrated target. Requires NumPy;
optional EXR extraction uses color/color_match.py and ffmpeg/ffprobe.
"""
import argparse
import json
from pathlib import Path
import numpy as np

# Blackmagic DWG technical note v1.1, linear RGB -> CIE XYZ, Y row.
DWG_Y = np.array([.27411851,.87363190,-.14775041])


def geometry(markers, width, height):
    """Fit a 2D affine chart-to-pixel transform, estimating visible field.

    Markers are [chart_x,chart_y,pixel_x,pixel_y]; chart coordinates in the
    same real-world unit along both axes; image x/y in native pixel centers.
    """
    if not isinstance(width,int) or not isinstance(height,int) or min(width,height)<32:
        raise ValueError("invalid native raster dimensions")
    a=np.asarray(markers,dtype=float)
    if a.ndim!=2 or a.shape[1]!=4 or len(a)<6 or not np.isfinite(a).all():
        raise ValueError("require at least six finite measured markers")
    u,p=a[:,:2],a[:,2:]
    if len(np.unique(u,axis=0))!=len(u) or len(np.unique(p,axis=0))!=len(p):
        raise ValueError("duplicate marker coordinates")
    if np.any(p<0) or np.any(p[:,0]>=width) or np.any(p[:,1]>=height):
        raise ValueError("marker outside declared native raster")
    coverage=np.ptp(p,axis=0)/np.array([width,height])
    if np.min(coverage)<.60:
        raise ValueError("markers must span at least 60% of both raster dimensions")
    center=u.mean(axis=0)
    scale=float(np.max(np.ptp(u,axis=0)))
    if scale<=0:
        raise ValueError("degenerate chart")
    design=np.column_stack([(u-center)/scale,np.ones(len(u))])
    coef,_,rank,sing=np.linalg.lstsq(design,p,rcond=None)
    if rank<3 or sing[0]/sing[-1]>30:
        raise ValueError("degenerate or ill-conditioned chart layout")
    A=coef[:2,:].T/scale
    offset=coef[2,:]-A@center
    if abs(np.linalg.det(A))<1e-12 or np.linalg.cond(A)>5:
        raise ValueError("degenerate chart-to-pixel transform")
    # Reflections/axis swaps are not legitimate matched chart poses.
    if A[0,0]<=0 or A[1,1]<=0 or np.linalg.det(A)<=0:
        raise ValueError("chart and raster axes must be similarly oriented")
    fit=u@A.T+offset
    errors=np.linalg.norm(fit-p,axis=1)
    inv=np.linalg.inv(A)
    axes=np.linalg.norm(A,axis=0)
    field_w=float(np.linalg.norm(inv@np.array([width,0.])))
    field_h=float(np.linalg.norm(inv@np.array([0.,height])))
    shear=float(np.dot(A[:,0],A[:,1])/(axes[0]*axes[1]))
    cross=float(max(abs(A[1,0])/axes[0],abs(A[0,1])/axes[1]))
    return {
        "raster":[width,height],"markers":len(a),
        "marker_span_fraction":coverage.tolist(),
        "field_width_chart_units":field_w,"field_height_chart_units":field_h,
        "chart_center_at_raster_center":(inv@(np.array([(width-1)/2,(height-1)/2])-offset)).tolist(),
        "pixel_scale_y_over_x":float(axes[1]/axes[0]),
        "shear_cosine":shear,"axis_cross_component":cross,
        "fit_rms_px":float(np.sqrt(np.mean(errors**2))),"fit_max_px":float(np.max(errors)),
        "provisional_simple_affine_quality":bool(np.max(errors)<=.005*min(width,height) and abs(shear)<=.02 and cross<=.03),
    }


def compare_geometry(stock,candidate):
    s=geometry(stock["markers"],stock["width"],stock["height"])
    c=geometry(candidate["markers"],candidate["width"],candidate["height"])
    return {
        "stock":s,"candidate":c,
        "estimated_relative_horizontal_field":c["field_width_chart_units"]/s["field_width_chart_units"],
        "estimated_relative_vertical_field":c["field_height_chart_units"]/s["field_height_chart_units"],
        "relative_vertical_stretch":c["pixel_scale_y_over_x"]/s["pixel_scale_y_over_x"],
        "affine_quality_both":s["provisional_simple_affine_quality"] and c["provisional_simple_affine_quality"],
        "limitations":[
            "Chart must remain fixed, planar, perpendicular; same lens, focal length, distance, focus and camera position.",
            "Affine estimate assumes near-rectilinear projection. Inspect real outer content, grid alignment, black/purple/repeated rows separately.",
            "Markers spanning 60% cannot prove unmeasured border contents; optical distortion and perspective may confound estimate.",
            "No sensor-window, optical-resolution or safety claim.",
        ],
    }


def patch_signal(image,axis,cycles):
    """Fit the fundamental of a known sinusoidal/line-pair chart patch.

    Prior chart frequency is number of cycles across full selected ROI.
    This is a relative modulation diagnostic, not certified MTF.
    """
    img=np.asarray(image,dtype=float)
    if img.ndim!=2 or min(img.shape)<8 or not np.isfinite(img).all():
        raise ValueError("require finite 2-D linear-luminance chart patch")
    if axis not in ("x","y") or not np.isfinite(cycles) or cycles<3:
        raise ValueError("axis x/y and at least three known cycles")
    line=img.mean(axis=0 if axis=="x" else 1)
    n=len(line)
    freq=float(cycles/n)
    mean=float(line.mean())
    if mean<=.02:
        raise ValueError("chart patch too dark or invalid in this linear domain")
    result={"samples_along_pattern":n,"physical_cycles_in_roi":float(cycles),
            "cycles_per_pixel":freq,"mean_linear_y":mean}
    if n<32 or freq>.45:
        return {**result,"status":"outside_conservative_sampling_band",
                "fundamental_over_dc":None,"residual_rms_over_dc":None}
    x=(np.arange(n)+.5)/n
    basis=np.column_stack([np.ones(n),x-.5,np.cos(2*np.pi*cycles*x),np.sin(2*np.pi*cycles*x)])
    beta,_,rank,_=np.linalg.lstsq(basis,line,rcond=None)
    if rank!=4 or beta[0]<=.02:
        raise ValueError("invalid pattern fit")
    fitted=basis@beta
    return {**result,"status":"measured",
            "fundamental_over_dc":float(np.linalg.norm(beta[2:])/beta[0]),
            "residual_rms_over_dc":float(np.sqrt(np.mean((line-fitted)**2))/beta[0]),
            "phase_rad":float(np.arctan2(beta[3],beta[2])),
            "linear_trend_over_dc":float(beta[1]/beta[0])}


def compare_pattern(stock,upscale,candidate,axis,cycles):
    if np.shape(upscale)!=np.shape(candidate):
        raise ValueError("candidate and upscaled negative-control ROIs must share output raster")
    if np.ndim(stock)!=2 or np.ndim(candidate)!=2:
        raise ValueError("expected 2-D stock/control/candidate ROIs")
    s=patch_signal(stock,axis,cycles)
    u=patch_signal(upscale,axis,cycles)
    c=patch_signal(candidate,axis,cycles)
    if u["status"]!="measured" or c["status"]!="measured":
        raise ValueError("physical pattern outside candidate/control measurement band")
    return {
        "stock":s,"upscaled_stock_negative_control":u,"candidate":c,
        "candidate_minus_upscale_fundamental_over_dc":c["fundamental_over_dc"]-u["fundamental_over_dc"],
        "candidate_minus_upscale_residual_over_dc":c["residual_rms_over_dc"]-u["residual_rms_over_dc"],
        "pattern_outside_conservative_stock_band":s["status"]!="measured",
        "limitations":[
            "Same physical target, same ROI bounds and cycles, matched lighting, exposure, focus and input transforms.",
            "Upscaled negative control must actually derive from matched stock source; array shape alone cannot establish lineage.",
            "Aliasing, ringing, sharpening, compression, alignment and harmonics can raise or lower the fitted fundamental.",
            "Use several nearby frequencies and axes, repeated takes and visual inspection; this is not MTF, true 5K or readiness proof.",
            "No automatic pass/fail based on modulation alone.",
        ],
    }


def extract_linear_y(path,roi):
    """Read a verified linear-DWG EXR; coordinates top-left x,y,w,h."""
    from color.color_match import read_exr
    image=read_exr(path)
    x,y,w,h=roi
    if min(x,y)<0 or min(w,h)<8 or x+w>image.shape[1] or y+h>image.shape[0]:
        raise ValueError("invalid ROI")
    rgb=np.asarray(image[y:y+h,x:x+w],dtype=float)
    if not np.isfinite(rgb).all():
        raise ValueError("nonfinite samples")
    return rgb@DWG_Y


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    g=sub.add_parser("geometry")
    g.add_argument("markers_json",type=Path);g.add_argument("output",type=Path)
    e=sub.add_parser("extract")
    e.add_argument("frame",type=Path);e.add_argument("output",type=Path)
    e.add_argument("--roi",type=int,nargs=4,required=True)
    m=sub.add_parser("pattern")
    for name in ("stock","upscale","candidate","output"):
        m.add_argument(name,type=Path)
    m.add_argument("--axis",choices=("x","y"),required=True)
    m.add_argument("--cycles",type=float,required=True)
    args=p.parse_args()
    if args.command=="extract":
        if args.output.suffix!=".npy":raise ValueError("use .npy output")
        value=extract_linear_y(args.frame,args.roi)
        with args.output.open("xb") as f:np.save(f,value,allow_pickle=False)
        return
    if args.command=="geometry":
        data=json.loads(args.markers_json.read_text(encoding="utf-8"))
        result=compare_geometry(data["stock"],data["candidate"])
    else:
        arrays=[np.load(getattr(args,k),allow_pickle=False) for k in ("stock","upscale","candidate")]
        result=compare_pattern(*arrays,args.axis,args.cycles)
    with args.output.open("x",encoding="utf-8") as f:
        json.dump(result,f,indent=2,allow_nan=False);f.write("\n")


if __name__=="__main__":main()
