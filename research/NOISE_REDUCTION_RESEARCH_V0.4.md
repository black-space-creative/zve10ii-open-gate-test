# BSC ZV-E10 II — noise reduction and filmic texture investigation

2026-12-20 | Revision 0.4 | Read-only research; no camera deployment

## 1. Decision

Prioritize **spatial NR as a standalone image-quality experiment**, with temporal NR as a separate controlled comparison and the high-ISO limiter deferred. Do not merge the bundled PR or combine NR changes with experimental higher-resolution capture initially. Preserving natural texture, accurate skin and reliable 23.98p capture matters more than disabling every image-processing stage.

This is a hypothesis, not a statement that stock video is overprocessed or that an NR bypass produces better color. Unprocessed noise is not equivalent to film grain, and a noisier compressed image need not contain more detail. A selective post-production NR approach may be preferable, depending on exposure, encoder behavior and motion.

## 2. Source review

[Upstream PR #13](https://github.com/ArcaneLantern/zve10ii-open-gate-test/pull/13), author Maximapple, remains open and unmerged. Examined its head `55698ac9f6c2edd77f41b8202410d1504b9afb0e` on the author's fork, targeting firmware 1.02. Its body reports tests from an earlier commit; it claims offline emulation only. It bundles other focus-monitoring and host USB changes that are outside the present research.

| Feature | Intended operation, as described by source | Potential value | Tradeoff and priority |
|---|---|---|---|
| Spatial NR | Changes a branch in the YC parameter calculation so the spatial component output is zeroed in a modeled path | Preserve fine surfaces, skin texture, foliage, grain-like luma texture | More visible luma/chroma noise, high-frequency artifacts, codec burden. First isolated evaluation. |
| Temporal 3DNR | Changes a parameter-selection path to produce a different temporal NR mode | Potentially less motion smearing or trail-like artifacts; preserve transient detail | More visible temporal noise, especially with limited light, and harder compression. Second isolated evaluation. |
| High ISO LIM28 | Changes a conditional imaging clamp parameter | May affect high-ISO treatment, further texture/noise behavior | Function's full ISP meaning and consequences are not established by this localized test. Defer; no default change. |
| Spatial + LIM28 | Combines the two spatial-related declared sites | Later interaction research only | Cannot attribute a visual change to one control if both are altered. Defer. |

The Sony [High ISO NR documentation](https://helpguide.sony.net/ilc/2430/v1/en/contents/0414C_high_iso_nr.html) marks its stock setting as a still-image feature. The PR's proposed controls are in the movie-processing path; this does not imply Sony is deliberately price-locking these controls. [DaVinci Resolve's colorist guide](https://documents.blackmagicdesign.com/UserManuals/DaVinci-Resolve-20-Colorist-Guide.pdf) describes spatial and temporal NR's distinct filtering domains. An offline grade can apply user-selected filtering, but it cannot reconstruct genuine scene detail irreversibly removed at recording.

Pinned source links:
- [NR builder and localized emulation tests](https://github.com/Maximapple/zve10ii-open-gate-test/blob/55698ac9f6c2edd77f41b8202410d1504b9afb0e/windows/tools/modding/zve10m2/build_nroff_zve10m2.py)
- [NR test suite](https://github.com/Maximapple/zve10ii-open-gate-test/blob/55698ac9f6c2edd77f41b8202410d1504b9afb0e/tests/test_nroff_zve10ii.py)
- [NR planning logic](https://github.com/Maximapple/zve10ii-open-gate-test/blob/55698ac9f6c2edd77f41b8202410d1504b9afb0e/windows/tools/camera_tests/CT6_memory_read_check/zve10m2_apply.py#L109-L122)

## 3. What we independently verified

[Static audit results](nr_static_audit_v0.4.json) preserve the pinned source and binary provenance, using aggregate checks rather than patch instructions.

- All eight binary SHA-256 values match the declared launcher pins. Bytes were fetched and hashed without executing them. A matching pin attests only to package consistency, not source-to-binary reproducibility or safety.
- Each single design declares one aligned four-byte site and two guards, within the builder's declared executable-text bounds, with no guard overlapping its own site. Combined spatial/limiter design declares two sites and four guards; its declared sites and guards are exactly the union of the components. Temporal site is distinct from both other declared sites.
- The design JSON files all specify the same expected original firmware artifact SHA-256. This value is a source claim; the original firmware has not been acquired or independently verified.
- The existing standalone default plan combines temporal and spatial changes. That is a poor starting point for attributing texture differences; the research recommendation is to isolate one variable in a future reviewed experiment. No modified launcher, firmware, helper source, or helper binary is included in the BSC branch.

### Coverage caveats

The source's own short modeled executions test a specific temporal mode selection, specific spatial output fields and the limiter's programmed zero/nonzero output. These are not whole-camera ISP simulations, real image measurements, autofocus tests, or thermal tests. Spatial output checks do not establish that every form of in-camera noise reduction is disabled. The labels describe intended behavior, not proof of all actual imaging semantics.

The contributor's helper emulator tests include altered-guard refusal, apply, and restoration of the declared sites for each variant. Their integration tests check plan order, launchers, UI presence and dry runs. The firmware execution test (lines 240–245) is conditional: if the environment variable or firmware file is missing, that test returns without exercising firmware and without an explicit skip. A nominal test pass does not independently establish full execution. The PR states its own test invocation supplied the firmware. We cannot reproduce that without the verified exact artifact.

The generated design's declared text region and guards are not a proof of complete write isolation, semantic correctness, rollback after partial failure, mode transition, power interruption, or restoration of every observed state. Source-to-binary reproducibility remains unverified. The broader PR contains unrelated USB takeover code. No user-facing installation or persistent loader is approved. Keep temperature, fault handling, storage safeguards, and all readiness checks intact.

## 4. Filmic texture measurement tool

Added [texture_metrics.py](texture_metrics.py), an original offline NumPy analyzer for predecoded, matched static patches. It reports:
- Flat patch luma and chroma temporal RMS and adjacent-frame difference.
- Lag-one residual correlation, which may reveal inter-frame noise correlation but is not a direct test of motion ghosting.
- Frame mean drift.
- Static texture patch averaged-luma neighbor-difference RMS and robust contrast span.

Inputs must be aligned, same-domain normalized Y/Cb/Cr frame stacks with matching shape. The tool does not decode clips, change footage, simulate a camera, infer optical resolution, score aesthetic quality, or report hardware readiness. Independent synthetic tests check known noise amplitude, temporal averaging, a spatially softened checkerboard, shape/range rejection and reporting. Seven new tests passed, alongside thirteen previous BSC model/comparison tests (20 total). No real camera footage was used. The external PR's emulation tests were not run.

## 5. Future capture protocol — not executed

After the FX30 acquisition and separately reviewed hardware authorization, first record stock baselines, then compare a single isolated imaging variable per session. Use stock UHD 23.98p initially (not a modified larger sensor window), with matched fixed exposure/WB, same focal length/aperture, position, focus, log profile and stock-supported recording format. Prefer manually controlled lighting and verify exposure and any clipping against a neutral reference. Use the actual selected log/gamut and maintain matching code-value decode/range before measurement.

Recommended matched takes (at least three repeated pairs in each lighting class, with no risk to production footage):
- Daylight / controlled key light: real skin, hair, fine cloth, fine patterned chart and static gray patch. Evaluate texture and aliasing separately from noise.
- Dim practical/interior: realistic underexposure stress, shadow gray patches, saturated colors and controlled slow human motion. Compare chroma noise, fixed patterns, moving shadow detail and temporal trails.
- Fine organic material: leaves, foliage or hair in motion; normal subject/camera motion, controlled focus, repeatable setup. Look for smeared or dancing texture, rolling-shutter differences, banding and codec breakup.

Use a blinded A/B review at matched 4K delivery and 100% inspection. Grade both with the same base transform in DaVinci Wide Gamut / Intermediate, then let each variant receive only the minimum appropriate non-destructive post NR. The better production image is the one retaining convincing detail, color, and motion *at matched noise acceptability*, not one showing the largest high-frequency metric. Do not judge resolution gain from the neighbor-difference proxy: include chart MTF/line contrast and repeated measurements against a resolution-matched negative control. Assess low-light performance separately.

Metadata, decoded frame cadence, dropped/duplicated frames, audio sync, normal playback and stock-protection endurance are required gates from v0.2. The camera must return to its verified stock baseline. A thermal warning/stop is a failed endurance test, not something to defeat.

## 6. Current dependency issue

[Issue #16](https://github.com/ArcaneLantern/zve10ii-open-gate-test/issues/16) received a contributor reply confirming the seven missing helper scripts were not found publicly. The maintainer has not yet responded as of this audit. This texture work remains independent of that blocker.

## Conclusion

A standalone spatial NR candidate is worth a future comparison. Temporal filtering may be valuable in low light even when its behavior in moving texture is less desirable. The high-ISO limiter and a combined bypass are lower-priority research, not assumed upgrades. Preserve all stock production safeguards and keep the source work separate from any physical deployment.
