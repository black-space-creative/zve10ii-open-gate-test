# BSC ZV-E10 II — filmic production pipeline research
**2026-12-18 | Revision 0.2 | Offline only | No hardware deployment**

## 1. Product definition

The camera is a compact, reliable cinema B-camera, not a resolution benchmark. The reference images are the Panasonic S1H and the original Blackmagic Cinema Camera 2.5K / Micro Cinema Camera. Priority is skin and daylight/tungsten color reproduction, controlled highlights, shadow texture, natural detail (minimal artificial edge enhancement), consistent motion cadence and usable framing. The camera should cut into documentary interviews, creative B-roll, and paid run-and-gun work. The S1H/Blackmagic remain visual references rather than targets for a literal firmware transplant.

Ranked priorities:
1. Reliable 23.98p capture, repeatable exposure/AF/color, clean files, restoration and stock safety protections.
2. Genuine increased sensor coverage at 3:2 or a measured, geometrically corrected near-open-gate ratio; retain 10-bit 4:2:2 if feasible.
3. Higher *resolved* detail without forced upscaling, excessive noise reduction, sharpening halos, chroma artifacts or line defects. 4K delivery matters more than a 5K header.
4. Compression quality and editing robustness, accurate timestamps/metadata, usable framing/monitoring.
5. Minor operational improvements only after the capture path is dependable.

Not objectives: anamorphic desqueeze, high frame rates, 12 fps modes, 8K claims, cosmetic menu changes, or sacrificing temperature, media-speed, recovery, or fault safeguards. Remove avoidable product-tier limits only where evidence shows an alternative is technically supported. No camera writes until an FX30 is acquired, the user approves a future reviewed hardware experiment, and recovery concerns are closed.

## 2. Pipeline: source evidence and the bottleneck

Pinned source revision: `5f9688170ec1ae5cfc412c5983e50143de686806`.

| Boundary | Evidence in this revision | What it means |
|---|---|---|
| Sensor readout/window | `build_og_zve10m2.py` lines 14–33, 72–76; design JSON summaries | Stock movie crop 5952 × 3348; candidate 5952 × 3968 or 5952 × 3876. A still photo raster is not a continuous video readout guarantee. |
| Raw frame staging | `dmmwb_zve10m2_v1.json` summary | Enlarged source allocation: 6016-byte pitch × 3980 rows; 3976 maximum stage rows. Only four allocated rows of dimensional margin for default window. Raw allocation fit is not a general memory safety proof. |
| Front-end L/R sizing and resampling | `build_og_zve10m2.py` lines 263–267, 317–350; `ogsq*; summary.lrc` | Both split image records are assembled against the same stock 4336 × 2438 target. The generator explicitly insists on stock output geometry. This is the upstream design's first concrete sampling bottleneck. |
| Second resize / aspect mapping | `emu_rc_fit_zve10m2.py` lines 1–19; `outsz2560_zve10m2_v1.json` | Model describes using full front-end rows in open-gate modes. Emulation assumptions include another body's input block; no captured ZV-E10 II block was available. Even 3840 × 2560 requires nominal vertical enlargement from 2438 rows, though the scene covers more vertical area. |
| Higher coded raster | `og57cp_zve10m2_v1.json` summary and what_the_file_holds; `build_og57.py` lines 1–55 | Existing 5760 × 3840 route enlarges that same front end. The more demanding encoder configuration and memory layout are independent of sensor sampling. |
| Encoded file and metadata | `build_ogfile.py` lines 1–28; ZV design versions | Codec, descriptor, container, frame reordering, edit lists, playback, chroma, timing and metadata require separate validation; source comments for other bodies are not ZV-E10 II measurements. |

Direct references:
- [ZV-E10 II sensor generator](https://github.com/black-space-creative/zve10ii-open-gate-test/blob/5f9688170ec1ae5cfc412c5983e50143de686806/windows/tools/modding/zve10m2/build_og_zve10m2.py#L317-L350)
- [ZV-E10 II resize emulation description](https://github.com/black-space-creative/zve10ii-open-gate-test/blob/5f9688170ec1ae5cfc412c5983e50143de686806/windows/tools/modding/zve10m2/emu_rc_fit_zve10m2.py#L1-L19)
- [5.76K coprocessor design](https://github.com/black-space-creative/zve10ii-open-gate-test/blob/5f9688170ec1ae5cfc412c5983e50143de686806/windows/tools/modding/designs/og57cp_zve10m2_v1.json)

### Cross-body precedent: the FX30

The checked-in [FX30 source](https://github.com/black-space-creative/zve10ii-open-gate-test/blob/5f9688170ec1ae5cfc412c5983e50143de686806/windows/tools/modding/zve10m2/build_og_fx30.py#L6-L10) describes a higher-resolution first-stage design: 5952 × 3968 window → 5760 × 3840 first-stage image. It models a uniform 0.968 scale and contains split-record geometry assertions. By contrast the ZV-E10 II generator is built around the smaller first-stage size and asserts that downstream record sections are unchanged. This is actionable architectural evidence for an offline investigation: identify the split-image record fields and validation invariants associated with output geometry and then independently evaluate ZV constraints, rather than merely increasing the MP4 dimensions.

This does **not** establish a working FX30 hardware capture or a port that transfers to the ZV-E10 II. The two bodies' mode identities, calibration, firmware layout, memory handling, permitted readout and heat dissipation may differ. No foreign-body binary or patch is a valid substitute for a ZV-specific verified design.

### Reproducibility blocker

The pinned 239-entry source distribution includes the generators and generated designs but not the complete builder dependencies or the relevant firmware images. Examples missing from the tree include `locate_file.py`, `build_fhstage.py`, `build_fhnative.py`, `lint_split_record.py` and the required cross-body `cpapp-b.bin` files; the resize emulator also references a missing shared base emulator. Source reads cross-body firmware as input. Consequently, the checked-in source cannot independently reproduce the complete first-stage generation/emulation in this checkout.

Do not invent missing implementations or treat a mathematically plausible raster as firmware evidence. Next obtain the upstream author's complete read-only build dependencies and provenance under their applicable licenses; any needed original Sony firmware should be acquired through legitimate sources and kept out of the public repo. Verify revisions/artifacts before using them. The present work does not execute those generators or host launchers.

## 3. Offline dimensional model

`pipeline_model.py` reads the checked-in design summaries as JSON, checks key dimensional consistency, calculates geometric scaling and pixel rate. It does not import or execute upstream code, access a camera, create a patch, emulate registers, or predict throughput or light-to-pixel resolution.

At 24000/1001 fps:

| Mode | Front-end sampling raster | Coded raster | Coded MP/s | Status |
|---|---:|---:|---:|---|
| Stock 4K | 4336 × 2438 | 3840 × 2160 | 198.87 | Stock reference |
| Existing 4K OG | 4336 × 2438 | 3840 × 2560 | 235.69 | Reported FOV on one body; not BSC validated |
| Existing enlarged 5.76K | 4336 × 2438 | 5760 × 3840 | 530.31 | Output enlargement, not native detail |
| 4.6K 3:2 | 4608 × 3072 | 4608 × 3072 | 339.40 | Hypothesis |
| 5.184K 3:2 | 5184 × 3456 | 5184 × 3456 | 429.55 | Hypothesis; 5K-width candidate |
| 5.76K 3:2 | 5760 × 3840 | 5760 × 3840 | 530.31 | Cross-body source precedent; ZV hypothesis |

For comparison the output raster of stock 4K 59.94p is approximately 497.17 MP/s. That is only arithmetic: lower coded pixel rate does not imply a feasible higher-resolution mode, since input bandwidth, split records, buffer geometry, codec limits, frame scheduling, data paths and heat differ. The hypothetical modes assume the exact 3:2 window, which has failed on at least one ZV body. Feasibility of an alternate window and corrected framing should be evaluated first.

The alternative 5952 × 3876 crop is about 1.536:1. Packing its entire field into 3:2 with square pixels would produce about 2.374% vertical stretch under the simple model; inspect a grid before applying any post correction. Retaining the measured native ratio in post or cropping appropriately is preferable to knowingly distorting the image. Modelled per-axis sampling ceilings are NOT MTF results; they cannot determine how much genuine scene detail a clip contains.

The raw buffer has 24,064 bytes of row-margin arithmetic for the exact window and 577,536 bytes for the alternate—not available spare system memory. The existing 5.76K design has its own output-buffer allocation, which proves neither native scaler fit nor proper clip decoding.

**Recommendation:** investigate 4K coverage first. If a wider genuine sampling path is achievable, evaluate 4608 × 3072 as a lower-resource image-quality candidate and 5184 × 3456 as a 5K candidate. Only pursue 5760 × 3840 if there is measurable image gain and equivalent reliability. No mode is approved for the camera.

Reproduce the offline model in a checkout:
```sh
python -m unittest discover -s research -p test_pipeline_model.py -v
python research/pipeline_model.py
```
Seven model tests passed locally using the five original source-design JSON summaries. These tests deliberately exclude firmware emulation, encoder validation, hardware and real clips.

## 4. Color and the filmic image

The stock ZV-E10 II already has S-Log3, selectable S-Gamut3.Cine / S-Gamut3, user LUT management, embedded timecode/user bits, and 10-bit 4:2:2 in standard video modes. Sony's NTSC 23.98p menu includes 100 Mb/s XAVC HS and 240 Mb/s XAVC S-I. Test stock options first rather than treating all useful features as hidden. All-Intra may aid editing; it is not automatically better color, dynamic range or detail than a good long-GOP recording. Camera support for it in stock UHD is not evidence of support at nonstandard sizes.

A filmic pipeline needs reusable color calibration and capture discipline independent of modifications:

1. Use Sony S-Log3 / S-Gamut3.Cine as the initial color-negative baseline. Use manual matched exposure, manual WB from a neutral reference, controlled light and matching shutter; log the exact camera profile and monitoring transform. Test stock picture-profile detail controls where available in the selected mode rather than modifying sharpening firmware blindly.
2. In Resolve, normalize every camera from its actual log/gamut or verified RAW decode to DaVinci Wide Gamut / Intermediate. Use Panasonic V-Log/V-Gamut for correctly captured S1H material. Determine the original Blackmagic cameras' actual CinemaDNG/ProRes capture and decode version before assigning input; do not assume modern BRAW/Gen 5 from the name alone. Both reference cameras can have different spectral response, highlight behavior, signal-to-noise, optics and OLPF characteristics; a LUT cannot make the Sony sensor identical.
3. Make paired stock-camera chart and real-scene captures under daylight, tungsten and the production LEDs. Include a neutral ladder, a color chart, a range of skin tones, saturated reds/blues, dark texture and specular highlights. Use a common lens family when feasible, framing matched for sensor sizes. Separate optical effects from sensor response. Preserve uncooked originals, documented transforms and exposure values; reserve separate unseen scenes for validation.
4. Develop measured Sony-to-shared-working-space matching corrections, validate them on holdout frames, then apply a *shared* creative look: restrained saturation and highlight rendition, natural midtone contrast and minimal unnecessary edge enhancement. Evaluate skin hue, luminance, channel clipping, shadow chroma noise, roll-off and temporal noise texture. An input transform is not an artistic LUT, and a display LUT should not be baked into acquisition merely for convenience.
5. Repeat on a future candidate capture path. Sensor crop changes may affect shading, PDAF artifacts, color uniformity, clipping and denoise behavior even when the log label is unchanged. Require the candidate to be at least comparable to the stock Sony baseline before calling it a production improvement.

The stock-color match can be prototyped now on already-recorded or normal stock footage without a hardware hack. No match transform has been built or claimed without paired measurements.

Official references, accessed 2026-12-18:
- [Sony ZV-E10M2 movie recording settings](https://helpguide.sony.net/ilc/2430/v1/en/contents/0412B_movie_setting.html)
- [Sony Log shooting settings](https://helpguide.sony.net/ilc/2430/v1/en/contents/211h_log_shoot_setting.html)
- [Sony Picture Profile](https://helpguide.sony.net/ilc/2430/v1/en/contents/0412D_picture_profile.html)
- [Sony Manage User LUTs](https://helpguide.sony.net/ilc/2430/v1/en/contents/211h_manage_lut.html)
- [Sony TC/UB](https://helpguide.sony.net/ilc/2430/v1/en/contents/0601D_TC_UB.html)
- [Panasonic S1H reference handbook](https://www.panasonic.com/content/dam/Panasonic/Global/Learn-More/s1h/S1H-X-ATOMOS/S1H_handbook.pdf)
- [Blackmagic Design DaVinci Wide Gamut / Intermediate information note](https://documents.blackmagicdesign.com/InformationNotes/DaVinci_Resolve_17_Wide_Gamut_Intermediate.pdf)

## 5. Professional feature triage

| Area | Classification / work |
|---|---|
| 3:2 coverage, front-end geometry, recording formats | Investigate actual software constraints and resource feasibility. |
| Filmic color/tonality | Prioritize stock log and measured scene-referred grading. No evidence in this audit of an alternate camera's color science being present in firmware. |
| Sharpening / NR / texture | Evaluate stock controls and controlled footage first. No firmware discovery yet; absence of a menu does not prove an intentional restriction. |
| Reliable 23.98 recording and timestamp integrity | Required. True 24.00 if needed is a later separate timing and metadata investigation. No high-FPS target. |
| Workflow controls | Check already-available TC, LUTs, exposure and monitoring first. Evaluate useful remaining controls only after image and recovery gates. |
| Compression / higher bitrate | Compare visually measured quality with stock rates; distinguish encoder constraints, media throughput and format labels. Never bypass media safety or fault checks. |
| External or internal RAW | Not a near-term deliverable. No evidence here of a supported dormant RAW video route; avoid building the project around speculation. |
| Cooling and thermal limits | Physical constraint. Do not disable protections; improve safe operating conditions and use a more suitable body when the target cannot sustain recording. |

## 6. Test gates and continuation

The preceding source audit's recovery and deployment gates remain in force. Before hardware approval, close the incomplete-build blocker, reproduce stock split-record geometry/emulation from provenance-verified sources, review buffer layout and state transitions, and establish that proposed changes are nonpersistent. Review the [reported nonvolatile state problem](https://github.com/ArcaneLantern/zve10ii-open-gate-test/pull/15) independently.

When testing is eventually approved, acceptance requires:
- True increased field coverage with grid and calibrated markers, no geometric error, purple rows, repeating rows, or black bands; no visual differences attributed to resized file headers alone.
- Close matched skin and gray response, no materially worse clipped-channel or shadow-noise behavior, no excessive aliasing or processing artifacts against stock. Measured higher-resolution improvement must exceed repeatability: slanted edges, line pairs, optical controls and upscaled negative controls.
- Correct cadence, file validity, playback and editing ingestion, intact sound and metadata; investigate continuous duplicate-frame sequences under motion rather than treating static repeated frames as a defect.
- Reliable production endurance with the stock protections enabled (initial proposed target remains three 30-minute takes at documented ambient conditions, to be approved before use; a thermal stop is a failed target, not something to defeat).
- Independent verified recovery to stock and safe failure behavior; no persistent loader or settings modification.

Success is the **lowest-demanding validated recording path that delivers the preferred image**. No resolution is mandatory if it compromises image or reliability. Document each hypothesized capability as untested until the evidence changes.
