# BSC camera-to-reference color matching — v0.6

2026-12-20 | Offline research only | No camera writes or actual measured profiles

## Decision

Build two distinct Sony correction paths: one to match the Panasonic S1H for professional intercutting, one to match the original BMCC 2.5K for David's preferred organic rendering. The Micro Cinema Camera with its Kolari OLPF is an optional third reference, not a substitute for the original BMCC.

Start with correct source transforms, then measure **only residual color differences**. A neutralized Sony image may already be very close to the reference. In that case keep the identity correction. A manufactured "filmic LUT" before seeing the actual data would obscure whether a camera modification is necessary.

There are three layers:
1. **Technical normalization:** camera-specific log/gamut or legacy RAW decode → common working space, exposure and neutral balance.
2. **Measured camera match:** a modest, neutral-preserving 3×3 scene-linear RGB matrix, one reference and one light spectrum per fit. This adjusts residual channel relationships, not a full camera input transform.
3. **Creative finish:** shared look, contrast, highlight shoulder, saturation shaping and optional texture treatment, applied separately. A practical look for Sony footage does not imply we have replicated a sensor's spectral response.

S1H and BMCC are aesthetic and intercutting references, not calibrated ground truths. A matrix after proper normalization cannot reproduce the Blackmagic sensor, optical stack, CinemaDNG RAW behavior, Panasonic analog capture, lost highlights or detail erased before encoding. It cannot recover additional sensor area or turn an upscaled file into resolved 5K.

## 1. Resolve pipeline

Use the actual installed Resolve version and preserve source originals. DaVinci Wide Gamut (DWG) describes primaries; DaVinci Intermediate (DI) is its log encoding, **not linear RGB** [1]. The fitting and RGB matrix operate only in scene-linear DWG RGB, never DI log, gamma-encoded Rec.709, normalized YCbCr or SDR display pixels.

| Camera source | Technical input | Notes |
|---|---|---|
| ZV-E10 II | S-Gamut3.Cine + S-Log3 if that pair was actually recorded | Stock Log Shooting Flexible ISO; no baked LUT or creative profile. Verify gamut and exact decoded range [2]. |
| S1H | V-Gamut + V-Log if recorded | Use same documented stock 10-bit 4:2:2 recording mode as v0.5. Verify camera settings and clip metadata [3]. |
| BMCC 2.5K | Actual camera-specific legacy CinemaDNG Clip RAW decode | Verify installed Resolve's available legacy color space/gamma and corresponding input transform. Do not blindly assign modern Gen 5 or treat RAW as a particular log pair without checking. Record exposure/WB/ISO/debayer/highlight recovery settings. |
| Optional BMMCC | Actual camera-specific legacy CinemaDNG decode (or supported Film ProRes) | Keep separate correction and record OLPF, lens adapter and recording format. |

**Measurement branch:** use explicit unmanaged DaVinci YRGB CST workflow (not simultaneous RCM plus input/output CSTs). Normalize the camera input to DWG primaries and Linear gamma with no tone/gamut mapping, creative adjustments, NR, sharpness, or display output conversion in that export branch. Disable extra highlight reconstruction if supported for the neutral baseline; document any unavoidable decode behavior. No display LUT/monitor transform in exported samples. Source native WB/RAW settings are fixed and documented; leave post WB/exposure balancing off for fitting exports so the gray-anchor calculation is not duplicated.

Resolve normal review/edit branch:
- Input CST to DWG/DI, or equivalent correctly configured RAW output; confirm it is not double-transformed.
- Scene-linear section: convert DI to Linear with the same DWG primaries; apply fixed scene neutral gains (diagonal channel gains from that specific gray anchor, if used) and the measured residual matrix as separate nodes.
- Return Linear to DI (same DWG primaries). Apply a common creative look, or a small explicitly separate per-shot match trim.
- Common output transform to Rec.709 Gamma 2.4 SDR (per v0.5). Keep identical tone/gamut mapping for comparison; verify scopes and monitoring.
- Bypass the residual matrix when the measured correction has no reliable benefit. Keep source transforms and look independent.

For neutral camera comparison, no creative look. For editorial match, apply the same output/look to source and reference; judge the time required for normal finishing. If a shared look alone supplies the rendition you prefer, no firmware change for that purpose.

### Implementation once a matrix is justified

The report uses rows = **output** R/G/B; columns = input R/G/B, i.e. y = M x with RGB as a column vector. An RGB Mixer is a potential manual implementation in a **linear** node [4]: reset, disable Preserve Luminance and Monochrome; enter M row 1 as red output's three source coefficients, row 2 for green, row 3 for blue, unity diagonal and zeros off-diagonal for identity. Apply the per-take gray gains in a preceding independent linear diagonal node (not reapplied if equivalent existing balancing already done). If UI rounding, controls, automatic color management, or out-of-range behavior prevents exact implementation, stop and use a later separately verified custom floating-point transform. Don't simply paste the matrix into a DI-log mixer.

Verification is mandatory in the installed application: render a known identity case and an analytically predicted signed/above-white float ramp or patch set; compare re-exported linear EXR values against Python. Check input/output CST pair roundtrip, data levels and neutral-axis behavior. Compare using actual precision tolerances (half-float quantization vs float32); document differences and do not approve a node tree without agreement. Then test real images visually and on scopes. No DCTL/LUT or PowerGrade is delivered now: there are no real fitted coefficients or Resolve-runtime validation.

## 2. Matched chart capture

Use the v0.5 benchmark's manual exposure, fixed focus, chart framing, fixed scene and fixed lighting controls. For color-model work add a separate static chart closeup or reuse a correctly photographed chart from the benchmark. A physical chart with multiple chromatic swatches and at least two neutral steps is preferred, not an on-screen image or a downloaded rendering. If a chart is unavailable, start with the neutral workflow and actual matched portraits; cautiously use varied physical swatches only if consistent and well documented. No claim of absolute calibrated scene color from these data.

- Start with one broad neutral/daylight-like lighting setup, e.g. your Aputure 300x or Amaran 200x S at a fixed setting. Measure/record light position/intensity, fixture model, CCT, modifiers, repeatability, gray exposure and chart condition. Use favorable glare-free lighting/geometry, verify evenness and no flicker. ACES capture guidance [5] is useful for consistent chart setup; this is not an ACES IDT characterization.
- Repeat under a separate warm key (e.g. fixed ~3200 K practical-quality fixture); keep source spectrum and label distinct. A nominal CCT alone does not establish a spectrum. Do **not** train a single matrix across mixed illumination, or assume interpolation between two CCTs solves spectral differences. Mixed light is an independent visual challenge.
- Per light, shoot four independent matched chart starts per body, with unchanged optical axis, manual exposure and WB and compatible adapters. Gray anchor should be near neutral 18% scene-linear after the documented technical transforms, without clipped channels. Use gray card exposure and camera-specific log/RAW indication; fixed setup and no individual hue tweaks. Do not match ISO numbers across bodies or auto-white-balance each frame.
- One stable frame per independent take; 4 × 3 bodies × 2 illuminants is 24 chart starts, not 24 complete benchmark scenes. The same Sony frames may serve both reference fits, but within each fit each take is independent. Distinct physical patch IDs, at least 8 training chromatic swatches and 4 different holdout chromatic swatches, including at least one deliberately held-out skin-like swatch. Two training takes and two holdout takes per illuminant/reference. Keep the central gray anchor and separate neutral step in every take. Training and holdout use the same respective swatch designs across repeated takes, but **do not share chromatic patch identities or image frames**. Define assignments before fitting. A skin-like chart swatch is not human skin; final check needs real portraits of diverse skin, including darker skin tones, with no forced vectorscope-line target.
- From each stable chart take render a single float/half-float RGB OpenEXR frame in the measurement branch. Resolve codec support varies by version/platform [6]. Verify export is truly scene-linear DWG, with no additional output transform or automatic EXR rescaling. Test a known diagnostic ramp spanning negative, 0.18, 1.0 and above 1.0 first. Review native originals and avoid clipped, glare-contaminated or materially noisy patches. Signed and HDR float values are intentional; do not clip to [0,1].
- Copy [roi_template.csv](roi_template.csv) and [metadata_template.json](metadata_template.json) to a private local directory. The blank coordinates are deliberate. Replace placeholder paths and patch IDs with actual physical swatch IDs; keep split membership locked. For each paired EXR take, choose center-only, at least 8×8 pixel patch rectangles (larger where possible); coordinate system x right, y down from top left of the decoded raster. Each camera's ROIs are independent; no image resizing, repeated borders or edge mixing. Source/reference paths relative to CSV or local absolute path. The script requires one frame pair per declared take, rejects reused paths across takes, and outputs per-channel median absolute deviations (MAD) to flag nonuniformity. Review MAD, clipping, alignment and noise manually; code does not infer optical or spectral validity or verify byte-identical files under different names.

Run from research/color with Python 3.10+, NumPy, and a compatible local ffmpeg/ffprobe for EXR reading. Run tests on your machine before measurements (FFmpeg float roundtrip is included; skipped if absent).

    python color_match.py sample /private/path/roi.csv /private/path/measured.csv
    python color_match.py fit /private/path/measured.csv /private/path/metadata.json /private/path/report.json

Or create the measured CSV yourself in the exact expected columns:
`split,pair_id,patch_id,kind,sony_r,sony_g,sony_b,reference_r,reference_g,reference_b`.
Each value is actual unbalanced (post technical input, pre post-balance) **linear DWG RGB**, no code-value normalization or [0,1] clipping. Optional MAD columns from sampler, reviewed separately. The program cannot infer input color space from CSV or container metadata; operator verification required. Each metadata file is one reference and illuminant, with actual transform/export, capture log and chart source fields completed. Template is intentionally invalid until filled; it generates no default correction.

## 3. Fit and checks

For each matched take and camera independently, the designated neutral gray anchor yields diagonal gains g = 0.18 / RGBgray. Apply g to every sampled patch of that camera/take. Do not normalize each patch separately (that would erase luminance relationships). Preserve original values and report the gains; these are **take-specific**, not part of the universal residual matrix. Gains outside [0.5, 2] or a within-camera gain ratio larger than 1.25 trigger a review of capture/transform; thresholds are provisional sanity checks, not required characteristics of color science.

The constrained model fits residual y − x using the component of x orthogonal to the neutral vector [1,1,1]. Regularization shrinks the matrix toward identity and prevents needlessly aggressive matching. Chromatic train samples only; neutral checks and independent chromatic holdout do not influence fit. Neutral-axis preservation follows from M[1,1,1] = [1,1,1]. No offset, tone curves, clipping or nonlinear look; a neutral step remains neutral and unchanged for all equal-channel values including above-white. This does not guarantee all near-neutral colors or output gamut boundaries remain unchanged.

Relative RGB-vector residuals are divided by the reference RGB norm (floored at 0.05), giving darker chromatic patches a role rather than letting bright swatches dominate. This is a numerical matching error, **not CIE Delta E or a perceptual preference score**. Ridge strength 0.02 times average Gram diagonal, design condition <=20, and the sample floor are initial engineering choices, fixed before actual measurements. Repeat takes must have consistent patch ID/type design and distinct capture IDs. The report includes per-take/split errors, skin-like chart patch errors, neutral patch errors, individual patch residuals, matrix and exact neutral constraint deviation. No claim that 2×2 takes is statistical proof.

Provisional filter for candidate visual review (not production qualification):
- Heldout baseline relative RGB RMSE at least 0.005 and at least 10% lower aggregate heldout error after correction.
- Both heldout matched takes show improvement; heldout neutral and skin-like-patch error increase no more than 0.005 relative RGB RMSE, and at least one independent skin-like swatch is present.
- Maximum coefficient difference from identity at most 0.25, positive determinant and matrix condition number <=2; protect against over-aggressive mixing. Training color coverage must be nondegenerate.
- Otherwise return `hold_keep_identity`. Even passing returns only `candidate_for_visual_review`. It is not a ready-made LUT.
- Real portraits (not just chart), shadow and highlight steps, saturated wardrobe, natural foliage, practicals and moving scenes must be held out of all matrix fitting. Blind-review both original normalized and matched Sony, alongside reference in v0.5; ensure no objectionable hue shifts, clipping, excessive saturation, mixed-light instability, skin texture regression, or added grading effort. Validate a separate higher/lower exposure and real-world lighting session. Compare fixed common display transform and inspect scene-linear values/scopes. A better chart residual is insufficient.

Do not repeatedly tune coefficients based on heldout data and still claim an independent check. If changing model/thresholds, log the change and use a new lockbox of samples. Treat each target and light separately; never average arbitrary Sony→S1H and Sony→BMCC matrices into a "filmic" profile without a deliberate separate creative grade.

## 4. What post can solve vs firmware

| Goal | Post-production path | Firmware relevance |
|---|---|---|
| Skin hue, saturation, intercut matching | Correct decode; scene WB; conservative measured matrix; bounded hue/sat trim | Not a reason by itself to alter firmware. Unrecoverable clipped/quantized channels or processing before encoding may limit results. |
| Highlight rolloff, contrast, richer shadows | Common scene-referred look/output shoulder and exposure correction; grade preserved data | Display rolloff does not recover clipped sensor channels or establish higher dynamic range. |
| Fine skin/hair/fabric or organic low-light texture | Compare stock and post NR/sharpening without degrading detail; optional finish grain after grade | Spatial and temporal NR may change data before encoding; if lost, downstream grading cannot reliably restore that detail. Investigate separately per v0.4. |
| Readout, reframing, true detail | Downsample well, use available stock crops; no fake detail claims | Genuine open gate, correct geometry and resolved higher raster require verified capture path. Keep production safeguards intact. |

## 5. Status and sources

This revision supplies executable offline EXR sampling, neutral-constrained matrix fitting, holdout checks, ROI and provenance templates, synthetic tests, and a Resolve node workflow. It contains **zero real measured camera profiles**. No camera connected, no source firmware modified, no LUT/DCTL baked, no claim that Sony will match either reference. The included synthetic tests exercise known coefficients, mismatching holdout, neutral/signed/HDR handling, design rejection, EXR float extraction and other model behavior. Actual installed Resolve and the user's ffmpeg version must be verified. Real data, project files, images and reference footage remain private; only empty templates and research software belong on the research branch.

Sources verified 2026-12-20:
1. [Blackmagic Design DaVinci Wide Gamut Intermediate technical note](https://documents.blackmagicdesign.com/InformationNotes/DaVinci_Resolve_17_Wide_Gamut_Intermediate.pdf), pp. 2–4; [Resolve 20 Colorist Guide](https://documents.blackmagicdesign.com/UserManuals/DaVinci-Resolve-20-Colorist-Guide.pdf), Lesson 7.
2. [Sony ZV-E10 II Log Shooting Setting](https://helpguide.sony.net/ilc/2430/v1/en/contents/211h_log_shoot_setting.html), [Picture Profile](https://helpguide.sony.net/ilc/2430/v1/en/contents/0412D_picture_profile.html).
3. [Panasonic S1H specifications](https://pro-av.panasonic.net/en/cinema_camera_varicam_eva/products/s1h/spec/index.html), [Panasonic S1H support](https://help.na.panasonic.com/answers/features-and-specifications-lumix-s-series-dc-s1h/). Legacy Blackmagic decode and hardware source references in [v0.5 benchmark](../benchmark/BSC_CAMERA_BENCHMARK_V0.5.md).
4. [Blackmagic RGB Mixer documentation](https://documents.blackmagicdesign.com/UserManuals/DaVinci_Resolve_10_Reference_Manual.pdf), pp. 430–431, describes channel mixing and Preserve Luminance. Verify current implementation against the numerical test; not assumed identical to the older manual.
5. [ACES Capture Guide](https://docs.acescentral.com/system-components/input-transforms/capture-guide/), chart lighting/geometry; [ACES Input Transforms](https://docs.acescentral.com/system-components/input-transforms/). We are not building an ACES IDT.
6. [Resolve 20 supported formats and codecs](https://documents.blackmagicdesign.com/SupportNotes/DaVinci_Resolve_20_Supported_Codec_List.pdf), OpenEXR support. Test actual float format and decode path.

Next milestone: matched stock chart and portrait footage, then two separate daylight fits and independent visual checks. Keep open-gate/native-5K investigation and NR experimentation independent of grading. No physical experimental tests until FX30 acquired, reviewed separately, and recovery/known firmware dependency gates satisfied.
