# BSC ZV-E10 II — source audit and research gates

**2026-12-18 • Baseline 0.1 • Static research only • No camera deployment**

Scope: Sony ILCE-ZVE10M2, upstream kit 0.2 at commit `5f9688170ec1ae5cfc412c5983e50143de686806` (the fork's original main). The project goal is genuine larger-area 3:2 capture, followed by genuine higher-detail 5K+ capture. Anamorphic, display desqueeze and cosmetic menu features are out of scope. The production camera remains stock until a dependable replacement exists. Nothing in this document authorizes a hardware write.

## 1. Decision

**Investigate reliable 4K open gate first; treat native 5K+ as a separate engineering problem, not an available resolution switch.**

The upstream source describes the 5.76K path explicitly as an enlargement of a 4336 × 2438 front-end image. Its 5760 × 3840 coded raster contains approximately 2.09 times the front-end pixel count, but this does not add optical detail. The sensor window, front-end image, encoder input, coded raster and actually resolved optical detail must be tracked separately. None is interchangeable with the others.

| Stage | Stock / research observations | Evidence level |
|---|---|---|
| Sensor crop | Stock movie window 5952 × 3348; candidate windows 5952 × 3968 (3:2) or 5952 × 3876 (approximately 1.536:1) | Source-defined; not independently measured on BSC camera |
| Raw working buffer | Stock 6016 × 3356; research design 6016 × 3980 | Source-defined |
| Front-end output | 4336 × 2438 | Source-defined |
| 4K open-gate coded raster | 3840 × 2560 | Source-defined; third-party short recordings reported |
| 5.76K coded raster | 5760 × 3840 | Source-defined; third-party short recordings reported |
| Native higher detail | No demonstrated increase in source sampling on this path | Unproven; separate engineering target |

References at the pinned revision: [sensor/window/buffer design](https://github.com/black-space-creative/zve10ii-open-gate-test/blob/5f9688170ec1ae5cfc412c5983e50143de686806/windows/tools/modding/zve10m2/build_og_zve10m2.py#L14-L20), [front-end constants](https://github.com/black-space-creative/zve10ii-open-gate-test/blob/5f9688170ec1ae5cfc412c5983e50143de686806/windows/tools/modding/zve10m2/build_og_zve10m2.py#L74-L76), [expected 4K path](https://github.com/black-space-creative/zve10ii-open-gate-test/blob/5f9688170ec1ae5cfc412c5983e50143de686806/windows/tools/modding/zve10m2/build_og_zve10m2.py#L395-L403), [explicit 5.76K enlargement](https://github.com/black-space-creative/zve10ii-open-gate-test/blob/5f9688170ec1ae5cfc412c5983e50143de686806/windows/tools/modding/zve10m2/build_og_zve10m2.py#L686-L687), [encoder/container builder](https://github.com/black-space-creative/zve10ii-open-gate-test/blob/5f9688170ec1ae5cfc412c5983e50143de686806/windows/tools/modding/zve10m2/build_og57.py).

A viable native 5K+ research hypothesis requires a genuine increase in the image sampling carried through the front end, not merely a coded size change. Investigate feasibility across sensor readout, front-end resampling, buffer capacity and row strides, secondary scaler, encoder throughput, file metadata, playback and stock thermal/storage protections. Do not assume the sensor's still-photo dimensions imply a feasible continuous video mode.

## 2. External hardware evidence and unresolved defects

All reports below are third-party observations, not BSC reproductions. They concern individual firmware 1.02 bodies and are not a compatibility promise.

| Reference | Observation | Consequence |
|---|---|---|
| [Upstream issue #14](https://github.com/ArcaneLantern/zve10ii-open-gate-test/issues/14) | NTSC tester reports larger-FOV 3840 × 2560 XAVC HS 24p footage, with locked-off frame correlation favoring extra FOV over vertical stretching for an alternative sensor window. Default window produced stretched footage. Short 5760 × 3840 recordings also reported. | Preliminary evidence of genuine increased sensor coverage at low frame rate; not native 5.7K or sustained reliability. Non-square geometry of alternate window warrants measurement. |
| [Upstream issue #9](https://github.com/ArcaneLantern/zve10ii-open-gate-test/issues/9) | Another hardware report documents bottom-row corruption and restart in movie/record state despite successful helper status. | A successful launcher result does not establish sensor acceptance. |
| [Upstream issue #6](https://github.com/ArcaneLantern/zve10ii-open-gate-test/issues/6) | Reports 5.7K-file recording, mode-switch crashes, warm restart changing recording dimensions, and cold boot restoring the stock raster on that body. | Recovery, transition behavior and file integrity must be verified independently. |
| [Unmerged upstream PR #15](https://github.com/ArcaneLantern/zve10ii-open-gate-test/pull/15) | Contributor identifies a 5.7K helper touching nonvolatile camera settings and proposes an alternate volatile path, evaluated only in offline emulation as of this audit. | Do not presume that every kit write is volatile or that battery removal guarantees restoration; no deployment of that PR or 5.7K path. |

The open-gate source was inspected at the exact fork commit, while issue reports and PR were read on 2026-12-18. Those items may change independently. No upstream claims were treated as independently measured results.

## 3. Integrity and recoverability

The checkout contains the host launchers, patch design generators, camera-side source, emulation-related code, precompiled helpers, and other bundled assets. This is a scoped static audit, not a complete review of all 239 tree entries.

- The host [launcher](https://github.com/black-space-creative/zve10ii-open-gate-test/blob/5f9688170ec1ae5cfc412c5983e50143de686806/windows/tools/camera_tests/CT6_memory_read_check/zve10m2_run.py) defines SHA-256 pins for its camera helpers; all 26 packaged ZV-E10 II helper files match those declared pins (Appendix A). This verifies consistency of bytes with this revision's launcher, **not** source reproducibility, publisher trust, authenticity, absence of defects, or safety.
- The [multi-step planner](https://github.com/black-space-creative/zve10ii-open-gate-test/blob/5f9688170ec1ae5cfc412c5983e50143de686806/windows/tools/camera_tests/CT6_memory_read_check/zve10m2_apply.py#L92-L98) uses distinct sets for 4K and 5.7K. Its default write workflow includes a same-session readiness check; the alternate separate-session workflow uses saved state. No launchers were run in this audit.
- [Session controller](https://github.com/black-space-creative/zve10ii-open-gate-test/blob/5f9688170ec1ae5cfc412c5983e50143de686806/windows/tools/camera_tests/CT6_memory_read_check/one_session.py#L156-L208) stops on a hard failure, with explicit allowance for certain soft refusals. It does not demonstrate atomic reversal of every earlier successful step. Per-step putback is not proof of whole-plan rollback.
- Repo [AGENTS.md](https://github.com/black-space-creative/zve10ii-open-gate-test/blob/5f9688170ec1ae5cfc412c5983e50143de686806/AGENTS.md) documents a previous persistent-loader boot-loop incident. No persistent startup loader, firmware flashing, camera settings database changes, or automatic deployment will be developed under this branch's initial scope.
- No bypass of temperature, media/card-speed checks, sensor fault handling, crash guards, or readiness checks is part of this project. Protect recordings, camera recovery, and existing manufacturer safeguards.
- Camera model/region/firmware, host OS and baseline camera condition have not been independently verified for the BSC body. No camera-bound software was executed. The APK and other executables were not inspected for security.

## 4. Evidence-gated milestones

| Gate | Required evidence | Status |
|---|---|---|
| R0 — repository provenance and design audit | Immutable source revision, static pipeline map, recorded helper hashes, explicit open risks | Initial pass complete |
| R1 — offline recovery and feasibility | Review source-to-binary reproducibility, confirm each planned modification's volatility, model stop/partial-failure conditions and restoration; independently review candidate state transitions | Not started |
| R2 — stock body baseline | After FX30 acquisition and approval: verify exact model, region, firmware, known-good stock modes, baseline recording/recovery, matched media and ambient conditions | Blocked; no hardware work yet |
| R3 — true 4K larger area | Same locked-off chart/scene, extra vertical optical content without stretch or damage, correct file metadata and repeated safe recordings | Unverified on BSC body |
| R4 — reliability | Recovery and stable repeated clips under agreed conditions, no unexpected stop/corruption, no disabled protection, stock mode restored; document all failures | Unverified |
| R5 — real 5K+ feasibility | Evidence of more real source sampling through the imaging pipeline; materially greater resolved detail rather than upscaling/aliasing; sustained recordings and playback | Research hypothesis only |

R1 must close the identified nonvolatility and partial-rollback concerns before any write experiment is approved. A separate independently reviewed experiment plan and explicit hardware authorization are required after R2. A completed static audit is not a readiness verdict.

## 5. Capture validation protocol (future, not executed)

**Geometry:** lock tripod, focal length, focus, aperture, exposure, picture profile, stabilization and processing across stock and candidate clips. Include a calibrated grid, circles, fine diagonal lines, slanted edges and unique high/low frame-edge markers. Compare decoded frames before display transforms. Map matching central features and independently quantify horizontal and vertical field coverage, aspect distortion, black bars, duplicate rows and cropping. An encoded 3:2 header alone does not prove open gate. Record the actual active field ratio; do not quietly stretch a non-3:2 window.

**Detail:** compare slanted-edge MTF and line-pair contrast in scene/sensor-normalized units, using the same optical setup, controlled sharpening/noise reduction and multiple frame samples. Compare to both stock 4K and the working 4K open-gate reference. Include an intentionally upscaled 4K negative control and examine aliasing/ringing. Define improvement thresholds against repeatability before judging results. A 5120+-pixel coded width alone does not prove higher native detail. Separate the 16:9 higher-resolution feasibility question from 3:2 capture; both depend on real throughput and geometry.

**File and endurance:** independently log codec/profile, pixel format, coded and display dimensions, frame timing, duration, audio sync, dropped/duplicate frames, decode errors, camera playback, media and temperature. Initial candidate target is 23.98/24p 10-bit 4:2:2, with stock protections intact. Proposed reliability target for later approval: three consecutive 30-minute takes, with a documented comparable ambient-temperature baseline and appropriate between-take conditions. Protection-triggered stops or corrupted clips fail that target; shorten or abandon the experiment rather than defeat protection. A mode-transition/recovery test needs its own reviewed safety plan; never treat an untested restart as guaranteed safe.

**Evidence ledger fields:** camera model/firmware/region (no public serial number), experiment ID, source revision, operator approval, lens/settings, duration/ambient/card, clip hashes, media-analysis output, optical measurements, result (pass/fail/unknown), observed fault, recovery result, and raw evidence location. Store proprietary firmware, unredacted diagnostic dumps and unpublished footage outside the public repo. Use anonymized metrics and synthetic fixtures here.

## 6. Next engineering task

Build a non-deploying offline model of the source imaging path and its allowable image dimensions. Make front-end sampling, output raster, memory capacity and geometric distortion explicit. Independently assess the alternative sensor window and the reported persistent-settings hazard. Only after the offline gates are closed should the project consider a reviewed experiment on the spare camera.

Do not merge this branch into main as a release or label any state production-ready based on this audit.

## Appendix A — helper SHA-256 audit

Each file was fetched at the immutable baseline as base64, decoded as bytes and hashed locally using Python standard-library SHA-256. No helper was loaded or executed. All are under `windows/tools/camera_tests/CT6_memory_read_check/helper_zve10m2/`. Expected values were read from the pinned host launcher's pin tables.

**26/26 matches.**

| Helper | Bytes | Observed SHA-256 | Pin |
|---|---:|---|---|
| `libJit_zve10m2_check.so` | 45576 | `c9b0632342bc964a9fa15c702cefab387ab20dac325cad894eceb849e937c3e1` | Match |
| `libJit_zve10m2_dump.so` | 49424 | `e1b2324ed2a800edb35f687f176b3cbfb380f79466ad7792b17569d43a900dba` | Match |
| `libJit_zve10m2_J19.so` | 33744 | `4391b06c22ea14814bc36f9cad9ad9ed3db8788b0c5cb3a9e23531736b777ba2` | Match |
| `libJit_zve10m2_K16.so` | 16840 | `b553099c172836121373bbeac9a749822f551c696a7ae0d7a4b2377e0e56674d` | Match |
| `libJit_zve10m2_K17.so` | 16840 | `afc40ab84bf8a2fc286d2c539ef49b22f66101d8e90b27425ee95b83893a9a01` | Match |
| `libJit_zve10m2_K19.so` | 35224 | `6c1ea5ffac04030b619b73063a327f3e955883b0821249a962ec8487288c085a` | Match |
| `libJit_zve10m2_K20.so` | 35224 | `0d365c13ca7ee4710d3525619d9727e957efbc0b976a5bd4ea16786060610649` | Match |
| `libJit_zve10m2_L13.so` | 19864 | `fe15ab1ef2aa4951179db80be7788799aa4c53740280b9fc2118f3cdf789fbdb` | Match |
| `libJit_zve10m2_L14.so` | 19864 | `ddc7e1f9cc3d9b5ff0fc216a4cdf74734adafe5d9978ce79f379df378d8ac0b9` | Match |
| `libJit_zve10m2_L16.so` | 16232 | `95422e7cae6d2a83d55f37427969394a69be183b0cc9c7d588c3f64b2cb4982a` | Match |
| `libJit_zve10m2_L17.so` | 16248 | `3b6623203295221fe0f3f53e3b6e13b49e5544592a085136a593b1b7441c8743` | Match |
| `libJit_zve10m2_L19.so` | 25984 | `4fc317ba3b768fb8bd2938bcc59c0c3d6142db9b3f9bf78489c52ab43d6912b8` | Match |
| `libJit_zve10m2_L20.so` | 25984 | `fe8a6b70754270113abc9de4f84206848211eb4715ea80ff88bca657ea5d7ebb` | Match |
| `libJit_zve10m2_L5.so` | 38840 | `655a13779e6d19c0129e0756639b2a1c74953a448f5b0d26394acb9f886b4192` | Match |
| `libJit_zve10m2_L6.so` | 38856 | `e73b6c4cba40ff3d8ee47f8d09fa4012fc89cef9ead18a55ed22303b2328055f` | Match |
| `libJit_zve10m2_N19.so` | 25560 | `a338b9cb743e910ecb8a969b6e497122bd2f70808c0b31139087aa76c38f20e9` | Match |
| `libJit_zve10m2_P16.so` | 16408 | `b9b13083d930fa6a3934623f65d2e56466b3c5a43fa3d62e64d1bff9fe9e8fd5` | Match |
| `libJit_zve10m2_P17.so` | 16408 | `d2b09e29564436cb4bf76fea7a13211bd857c556054e4ecafba5a19481a916b5` | Match |
| `libJit_zve10m2_R16.so` | 16408 | `b322be23e67bc98ab1b5a8785d3926843e09e2ff22f1403113dbe66ce27cb95c` | Match |
| `libJit_zve10m2_R17.so` | 16408 | `11061fc66ce5b67efd042afe256a3cd48b0db27182dd23acf99a72faa7a99842` | Match |
| `libJit_zve10m2_S16.so` | 16728 | `36c1791d0d8c79ab37f2eabf360401e0d4b5e06b2f42c1cafc8bb1491650a68c` | Match |
| `libJit_zve10m2_S17.so` | 16744 | `45c76d581193b82fb7feb3f74d163b5068b442bbab6f1c35d0aaf772f9cfdf38` | Match |
| `libJit_zve10m2_U37.so` | 34144 | `44467603fc7640b45fbd81dc745026f7ee6f2abbc3a3c91e21f1fcae21ccc004` | Match |
| `libJit_zve10m2_U38.so` | 33248 | `9d2f99248dc6ee68e55990be137ab8c71c216edd81d709b0bd529cc8ee2267d2` | Match |
| `libJit_zve10m2_W5.so` | 38728 | `cb410bd4140a36661715a8c8b43e98ce3d2a321ef1c9396350ec54acd0be6049` | Match |
| `libJit_zve10m2_W6.so` | 38728 | `7d02e3ac2075762a7d0303c9fdd43a751b198e0fc5418a5c2d03ae8a3f879a3d` | Match |
