# BSC camera image benchmark — v0.5

2026-12-20 | Stock capture and offline review only | No modification approved or performed

## Decision and reference roles

Build the target around footage David actually likes, not a manufacturer specification or third-party film LUT. The Sony should cut convincingly with the S1H and original Blackmagic cameras while retaining its operational advantages. It need not imitate their sensor noise, resolution, highlight headroom or color pipeline literally.

| Body | Role | Stock capture preference |
|---|---|---|
| Panasonic S1H | Modern production reference: highlight gradients, natural skin, color latitude and clean delivery | 59.94 Hz system frequency; full-frame UHD 23.98p MOV 10-bit 4:2:2 ALL-I (400 Mb/s) if supported by installed media; V-Log/V-Gamut. |
| Original BMCC 2.5K EF | Organic reference: skin, tonal response, surface rendering and motion | Internal 2.5K CinemaDNG RAW, 23.98p; Film dynamic range. Verify healthy SSD and full sequences. |
| Sony ZV-E10 II | Unmodified control and eventual candidate body | UHD XAVC S-I 4K 23.98p 240 Mb/s, 10-bit 4:2:2; S-Log3/S-Gamut3.Cine, no baked creative LUT. Verify supported card. A supported 10-bit 4:2:2 alternative is acceptable if documented and held fixed for all Sony comparisons. |
| BMMCC with Kolari OLPF (optional fourth body) | Independent small-sensor texture/aliasing reference, not a stock original-sensor-stack comparison | Internal CinemaDNG at 1080/23.98p if supported by installed firmware/media; otherwise internal Film ProRes 422 HQ. Record OLPF and adapter details, and do not use an unreliable external recording setup. |

23.98 refers to nominal 24000/1001, not true 24.000. Confirm exact file metadata and CinemaDNG project interpretation. Manufacturer settings sources [1–5] below. No firmware changes, forced modes, or protective overrides. Stock shooting is normal camera operation, not approval for experimental hardware work.

## 1. Practical capture day

### Prep and control

- Use the existing Aputure 300x/Amaran 200x S or comparable stable fixtures, softbox, stand, household practical/challenge colors, neutral gray reference and test subject. A color chart and a slanted-edge/resolution chart are useful if already available; without calibrated targets, do not claim laboratory color accuracy, DR or MTF.
- Use one repeatable environment, fixed camera optical-axis position/height, subject distance, keyed exposure and lighting. Mark tripod and subject positions, light distances/output/CCT; capture a setup photo. Let light stabilize and check flicker/ambient variation before repeating. Human motion will never be identical; include a swinging object or marked repeatable hand turn and use medians/ranges rather than assuming pixel-perfect motion.
- Keep framing and perspective matched. Use lenses in similar rendering families when practical; the user's existing EF zooms/adapted Contax Zeiss or similar lenses are useful only with already compatible adapters. Never force an incompatible adapter, stack or speed booster. Match field of view from the same camera position using appropriate focal lengths, then approximate matched depth of field for aesthetic tests if practical. Record actual lens, aperture, filter/OLPF, adapter, focal distance, crop and focus. Equal f-numbers across sensor sizes do not mean equal depth of field. Do not imply a pure sensor comparison.
- Manual exposure, fixed WB (gray card under neutral key for each light setup, no AWB), manual focus, stable tripod, no electronic stabilization or autofocus during controlled image comparisons. Nominal 180° shutter or closest supported exposure duration (~1/48 s; if only 1/50 is available record that), no frame interpolation; check flicker. Log/RAW rather than baked look. Monitor clipping and gray references using each camera's actual profile, not one universal log IRE. Do not use the same ISO number as a proxy for sensitivity; choose sensible native/normal stock exposure for each body, log ISO and any adjustments. Hold lighting and subject fixed. Capture a neutral gray patch plus white/chromatic objects in each setup. For dark and highlight stress use fixed, measured light-level changes rather than blindly changing ISO between bodies. Record exposure/reference changes.
- For each scene, capture three independent starts per camera, roughly 12–15 seconds usable per clip, including static lead-in where appropriate. Rotate body order between repeats; review for mistakes and repeat the whole matched block if setup changes materially, logging exclusions before viewing. The core run is 54 clips (6 × 3 cameras × 3 repeats; about 11–14 minutes of usable footage, not setup time). Optional Micro makes 72. Pilot one repeat (18 clips) to check framing, transforms and data handling; never use pilot scores to claim a formal result.
- Verify every original clip or DNG sequence opens, has expected raster and cadence, no missing frames/corruption; back up to separate storage, retaining folder structure and original names. Log any dropped frames, stops and warning behavior as failures, never silently remove those from reliability records. No client shoot footage or public upload necessary.

### Six scenes, in priority-weighted order

| Setup (scene ID) | What to film | Primary blinded criterion | Weight |
|---|---|---|---:|
| DAY (skin_daylight) | Real face (including a deeply pigmented skin tone where a willing subject is available), neutral patch, saturated fabric; soft neutral key; cheek/forehead highlights | Natural skin hue, saturation, subtle gradation | 15% |
| MIX (skin_mixed) | Same face, stable neutral key plus warm practical, cooler edge/background; a gray reference in neutral key | Skin remains natural, pleasing mixed-light transitions | 15% |
| TEX (texture) | Hair or beard, skin, dark/bright woven cloth, paper, foliage, fine print, edge/pattern target; keep focus and light fixed | Fine texture without plastic smoothing, false edges, moiré | 25% |
| HIL (highlights) | Graded white cloth, specular object, warm lamp/window simulation, colored highlight patches and face | Smooth highlight gradient, no abrupt/clipped colored highlights | 20% |
| LOW (shadows) | Controlled dim interior, gray patches in shadows, dark textured cloth, warm practical and a gentle turn | Shadow detail without objectionable chroma noise, banding or waxiness | 15% |
| MOT (motion) | Repeatable hand pass, hair/fabric movement, measured lateral object motion, static gray area and fine patterned background | Natural cadence, transient texture, lack of trails/codec breakup | 10% |

Weights above are an initial BSC preference hypothesis, **not a camera-performance standard**. Confirm before formal review; do not reweight after viewing results to favor a body. Score only the specified primary criterion per scene. Capture secondary issues in notes. Skin color across different people must not be judged by a single vectorscope skin line; preserve subject-specific nuance. Optional exposure brackets or moving pans may help diagnose dynamic response but are not substitutes for the six matched setups.

## 2. Resolve normalization (keep originals; never bake a look into them)

Use the actual installed Resolve version, recorded project settings, and fixed viewing environment/display. Rec.709 Gamma 2.4 SDR is a suggested common review display transform. Do not call the result color calibrated unless your monitoring path is validated.

1. Set a 23.976 timeline, 1920 × 1080 common-view output, aspect-preserving framing and same resize filter for all clips. Confirm 16:9 composition on each source; minor crop to a common composition if necessary, never stretch. Do not use Super Scale, NR, sharpening, film grain, texture overlays, LUTs, automatic tone matching or creative looks in the neutral comparison. No proxies that materially change texture. Keep original raster and clip metadata for deeper diagnosis.
2. Use a single explicit color-management approach (e.g., unmanaged DaVinci YRGB with correctly configured input CST to DaVinci Wide Gamut / Intermediate, then common output CST; or equivalent manual RCM, not both). Sony input = S-Gamut3.Cine/S-Log3 **only if actually recorded**; S1H = V-Gamut/V-Log. For CinemaDNG select Clip RAW decode and verify available sensor-specific color space, gamma, white level handling, WB, ISO/exposure and highlight recovery. Prefer the correctly supported native Blackmagic Film decode and matching input transform (or decode directly to DWG/Intermediate if correctly supported and confirmed). Older sensor/Resolve versions differ; do not blindly assign a modern Blackmagic Gen 5 LUT to an older DNG, or double-transform decoded RAW. Record exact menus/settings and test neutral patches and gradients; if uncertain, hold that camera's report rather than invent a transform. Disable extra highlight recovery in the initial neutral pass if the decoder allows; document unavoidable defaults.
3. Verify video/full data levels using recorded metadata and neutral/ramp checks. Use identical output tone/gamut mapping and export levels. For neutral pass, establish comparable neutral exposure/WB from the gray patch for each matched setup, using only documented global WB/exposure changes; match midtone reference without forcing highlight rolloff or shadow noise to match. Keep secondary keys and hue curves off. Under mixed light balance only the designated key, not the colored practical. Save node tree/screenshots and versions. Separate source-domain measurements from display-domain observations.
4. Export lossless or high-quality identical mastering codec (e.g. ProRes 422 HQ or DNxHR HQX depending on platform) at common 1080p, same fixed-length segment, no optical-flow, no source labels, no visible overlays, mute audio for image-only review. Inspect both playbacks and source frames. Ensure no export clipping or format-dependent rescaling beyond defined output. Match compression settings. Check actual export frame rate and data levels. On the MacBook or SULACO use the same trusted calibrated/consistent SDR display for all clips, no auto brightness or adaptive contrast.
5. Optional separate practical look pass: common look in DWG/Intermediate, then a limited equal grading allowance per body (e.g. five minutes per scene, global exposure/WB/contrast and bounded hue/sat adjustments). Note adjustments and time needed, no selective NR/texture enhancement in this pass. Review as a separate dataset with a new seed and separate scorecard. A controlled individual grade measures matching effort, not immutable manufacturer color science. If separately testing post NR, keep another explicitly labeled pass and compare at similar acceptable noise, not just sharpness.
6. Second **delivery/engineering** pass: S1H and Sony stock UHD; later independently validated Sony candidate at stock UHD or proposed high-resolution mode. Evaluate native samples, 4K downsample output, charts and correct geometry at native scale, including stock-UHD upscaled negative control versus higher-resolution readout. BMCC/BMMCC may be brought into a 4K viewing timeline as aesthetic references, but never use their upscaled images for a claim of resolved 4K detail.

## 3. Blind review and reporting

[Capture sheet](capture_template.csv) and [benchmark_review.py](benchmark_review.py) are local/offline tools, no footage included. One reviewer per run; ideally another person handles anonymity. In a self-run, do not inspect the private mapping after exports; recognizing a camera's image or shot order is still possible; describe results as masked review, not double-blind. No metadata or filenames revealing cameras in review clips.

From this directory with Python 3.10+:

    python benchmark_review.py plan capture.csv
    # Or: plan capture.csv --pilot / --include-micro
    # Fill all required fields per actual take and record neutral review master paths.
    python benchmark_review.py blind capture.csv neutral_review --seed 72813

This creates PRIVATE_key.csv (owner only) and review.csv (the reviewer sees randomized R###.mov, scene, criterion and empty ratings). An independent person uses the private key's review_master column to make local **copies** of the exported masters named R###.mov. Strip identifying metadata or inspect playback in an interface without source metadata; click each in review.csv order. The script does not copy or inspect footage or strip metadata. Keep files in a private project folder; do not commit real footage or private capture manifests.

Rating rubric: **1** unacceptable for intended BSC image; **2** noticeable distracting flaw; **3** usable with compromises; **4** strong professional image with minor tradeoffs; **5** closest to preferred BSC reference rendition in that scene. Use the whole 12–15 s motion segment before scoring, inspect at matched viewing size and at 100% common render as needed. Keep viewing distance and environment fixed, break between review blocks. Leave notes on specific artifacts. Do not reveal group identity until all ratings are locked. Use a second reviewer or repeat in a fresh session if practical; do not pool ratings across passes or reviewers without documenting.

    python benchmark_review.py report neutral_review/PRIVATE_key.csv neutral_review/review.csv neutral_report.json

Report shows per-scene median/min/max, repeat-by-repeat ratings and paired rating differences versus stock Sony. For a three-repeat complete matrix only, it also calculates an optional weighted preference score on the 1–5 scale. The tool checks completeness and metadata fields but cannot verify their truth, profile correctness, frame integrity, reviewer blinding or sample independence; it rejects reused declared paths but not duplicate file contents. It refuses missing/duplicate design cells, incomplete ratings and wrong scene identities, and never overwrites its generated output. A few subjective ratings are not statistical significance. A pilot does not get a composite score. Preserve the scene-level results as primary, not the composite.

## 4. Objective evidence alongside preference

| Question | Measurement / record | Interpretation |
|---|---|---|
| Does skin/color match? | Record gray neutrality, RGB parade, vectorscope patch positions under neutral and mixed light; calibrated chart + known illuminant if claiming measured color difference | Subjective reference preference is distinct from absolute scene color accuracy. Compare common display/scene domain, not mismatched native log values. |
| Does it retain usable highlight color? | Document controlled incident exposure steps relative to gray; inspect each channel's clipping and desaturation before/after common transform | A display highlight shoulder can conceal sensor/channel clip; separate the two. No absolute DR claim from an uncalibrated lamp test. |
| Is it preserving real texture? | Aligned chart edges/line-pair contrast, repeatability across takes, aliasing and halos; inspect fixed fine pattern | Higher high-frequency amplitude can be noise or sharpening; do not call it native 5K without geometry and resolved detail evidence. |
| Is noise controlled? | v0.4 [texture_metrics.py](../texture_metrics.py) on aligned same-domain normalized Y/Cb/Cr samples from identical static patches across Sony conditions; log frame count/ROI and decoder/range | Flat patch temporal RMS, correlation and texture proxy; not fixed pattern noise measurement, MTF or color science. Cross-body comparisons require equivalent normalized output and geometry, and remain system-level. |
| Does motion remain natural? | Compare repeatable moving edge and textured object against static lead-in; inspect trails/ghosting, step through frames, examine timestamps | Static temporal correlation alone cannot prove motion ghosting. Aesthetic cadence is distinct from corrupted/drop/duplicate frames. |
| Does it cut with A-camera? | Separate practical look pass, skin and highlight comparisons, time/adjustments to match | The camera can be easier to match without being closer on every neutral metric. |

Store original filenames/checksums, actual recording metadata, transform settings, source-domain or normalized-domain labels, predeclared measurement ROI, notes and report locally; preserve matched source data and snapshots. Nothing in the review tool reads cameras or creates firmware.

## 5. Decision gates for future work

The current phase only establishes reference profiles; there is no candidate result. The older Blackmagic's sensor stack and DNG pipeline set an aesthetic target, not acceptance limits that the Sony must match exactly. After a stock reference session, lock the scene weights, exposed differences and tolerances based on stock variability **before** looking at candidate footage.

For a future authorized single-variable Sony test, preserve stock clip format, lens, framing, exposure, transform and lighting; capture old-stock/new-variable paired repeats and stock-retest where feasible. Begin with spatial NR alone; use temporal NR separately. A proposed starting preference criterion: in the target texture/motion scene, candidate is at least one rubric point better in at least two of three matched repeats with no material new distracting artifact, and no consistent loss in priority skin, shadow or highlight scenes (e.g., no one-point decline in two of three). This is a decision rule, not statistical or engineering proof; calibrate against stock repeat variability and obtain approval prior to candidate testing. Re-evaluate in practical grade (at matched acceptable noise); if preference benefit is inconsistent, keep stock. Weighted score must never override a visible unacceptable flaw or any technical failure.

Separate hard gates for production:
- Geometry, true additional field coverage, absence of stretched/repeated/black/purple rows, measured resolved detail versus stock/upscale negative control. 5K header alone is not success.
- Full valid original files, normal playback/import, frame timestamps, expected cadence and audio sync. Use moving footage when investigating duplicate frames; static equal pixels alone don't prove duplication.
- Normal controls and approved stock-like operating conditions; specifically test AF in a separate controlled production exercise, not in the manual-focus image test.
- Endurance target previously proposed: three 30-minute takes at specified ambient and codec conditions (only after FX30 acquisition and separate approval for experiments). A thermal warning/stop or media fault is a failed target; protections remain intact. Aesthetic scores cannot compensate for those failures.
- Independently verified recoverability/return to known stock baseline before any production qualification. No candidate tested until unresolved safety and firmware/dependency issues are addressed. No current v0.5 evidence authorizes hardware modification.

## 6. Sources / status

Manufacturer references verified 2026-12-20:
1. [Sony ZV-E10 II Movie Settings](https://helpguide.sony.net/ilc/2430/v1/en/contents/0412B_movie_setting.html): 23.98p XAVC S-I 4K, bit rate and color sampling.
2. [Sony Log Shooting Setting](https://helpguide.sony.net/ilc/2430/v1/en/contents/211h_log_shoot_setting.html) and [Picture Profile](https://helpguide.sony.net/ilc/2430/v1/en/contents/0412D_picture_profile.html): log/gamut settings.
3. [Panasonic S1H official cinema specifications](https://pro-av.panasonic.net/en/cinema_camera_varicam_eva/products/s1h/spec/index.html): recording options, system frequencies and formats; [S1H support](https://help.na.panasonic.com/answers/features-and-specifications-lumix-s-series-dc-s1h/): V-Log reference.
4. [Original BMCC manual, archived manufacturer document](https://www.bhphotovideo.com/lit_files/61871.pdf): recording format; [archived original BMCC technical data](https://www.marcotec-sklep.pl/pub/media/download/Blackmagic%20Design_%20Blackmagic%20Cinema%20Camera%20Tech%20Specs.pdf): 2.5K raster and nominal frame rates.
5. [Blackmagic compact camera manual](https://documents.blackmagicdesign.com/UserManuals/BlackmagicCinemaCamerasManual.pdf): Micro Cinema recording format and frame rates.
6. [Resolve 20 Colorist Guide](https://documents.blackmagicdesign.com/UserManuals/DaVinci-Resolve-20-Colorist-Guide.pdf): working-space and output transforms; actual legacy RAW decode options must be verified in installed Resolve.

This revision is a stock-capture plan and offline review scaffold. No actual BSC footage, measured camera color/texture results, hardware connection, firmware tests, modifications or installed-menu verification. Six new synthetic tests plus twenty prior offline tests pass; this is software behavior only. Instructions and weights are initial recommendations for review, not evidence that one camera is superior.
