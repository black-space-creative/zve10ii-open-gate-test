# BSC ZV-E10 II — front-end dependency and cross-body investigation

2026-12-19 | v0.3 | Static, offline research only

## Decision

The ZV-E10 II's front-end sampling constraint has a credible shared-architecture research route, not a demonstrated new recording mode. Preserve the original R1/R2 recovery and hardware approval gates. Investigate true increased sensor coverage before a larger pixel raster, then assess the lowest-demanding higher-resolution candidate that materially improves the filmic image. Neither a camera connection nor an executable camera patch is in this milestone.

## 1. Dependency recovery

Searched the 21 repositories returned by the ArcaneLantern account repository search: recursive trees succeeded for 20 (all reported non-truncated); the remaining A7CR repository returned empty-repository status. The ZV repository's main remains at the initial version. Cross-body source recovery:

| Previously absent module | Result |
|---|---|
| build_fhnative.py | Found in A1, A1 II, A7R V and A9 III repositories |
| build_fhstage.py | Found in A1 II, A7R V and A9 III |
| lint_split_record.py | Found in A1, A1 II, A7R V and A9 III |
| emu_rc_fit.py | Found in FX30 repository; shared reference uses A7 IV firmware and assumptions |
| locate_file.py | Not found in examined trees or scoped code search |
| gen_block_words.py | Not found; transitive dependency |
| build_fhpost.py | Not found; transitive dependency |
| build_og4k_data.py | Not found; transitive dependency |
| og57_axis_geometry.py | Not found; transitive dependency |
| emu_packer_fit.py | Not found; transitive dependency |
| emu_vcd_chmem.py | Not found; needed for encoder allocation study |

The three front-end modules were fetched from pinned A1 II, A7R V and A9 III revisions (nine files). The exact Git blob identities were verified. Their parsed Python abstract syntax trees are structurally equal within each module family after removal of the leading module docstring and source locations; comments are naturally absent. That demonstrates equivalent code structure, **not** equivalent dependencies, runtime environment, firmware assumptions, or safe camera operation.

Source locations:
- [A1 II modules](https://github.com/ArcaneLantern/a1ii-open-gate-test/tree/a74c4e9c02ecbd1accab09d954503aa16327e7a7/windows/tools/modding/a1m2)
- [A7R V modules](https://github.com/ArcaneLantern/a7rv-open-gate-test/tree/a14c222b356cc7771a254005e9411479a65db75b/windows/tools/modding/a7r5)
- [A9 III modules](https://github.com/ArcaneLantern/a9iii-open-gate-test/tree/28f0a105ee282f1ae1954e0ab0c469f440072ba2/windows/tools/modding/a9m3)
- [Shared resize emulator in FX30](https://github.com/ArcaneLantern/fx30-open-gate-test/blob/661849e78bba7a947743e43e021578def5ed5e92/windows/tools/modding/fx30/emu_rc_fit.py)

These are read-only public source leads, not an imported/vendored build toolchain. The discovery scope was the available default branches and scoped search, not every historical commit or private working directory. No assertion that unpublished files do not exist.

## 2. The strongest independent research lead

[A6700 contributor's real57 experiment](https://github.com/ArcaneLantern/a6700-open-gate-test/tree/8ba91001ef3a333b0f13de5e3f4e716e48251ee1/contrib/real57-og57n32) contains an independent firmware-planner emulation approach and generated picture-record designs. Its author reports one PAL 2.00 body's exact 3:2 3840×2560 result and a 5760×3840 25p 10-bit 4:2:2 Intra video result. They describe a changed first-stage raster and full-size second scaler, but explicitly do **not** establish visibly improved resolved detail: a scene comparison was inconclusive under stronger compression at the larger raster. The body became very hot, an intermittent monitoring artifact was seen, Sony XML metadata remained stock, camera playback was not tried, and prolonged recording was untested. The scripts were syntax-checked after local path redaction, not rerun in the published form.

The contributor's standalone planner is a valuable *research reference* for reconstructing an independently validated ZV-specific emulator if the shared toolchain remains incomplete. Its code and physical addresses are A6700-specific; it requires local original firmware and references/dumps unavailable here. Do not run it against the ZV or equate its result with optical resolution.

## 3. New reproducible static evidence

Four immutable generated designs were fetched, Git blob identities verified, then their existing published left/right picture-record data were compared **only to produce aggregate counts**. No bytes, offsets, replacement records, firmware, or deployment instructions are produced by our comparison program. In these artifacts each 3000-byte record contains 1500 16-bit words. Do not conflate this with the separate stored drive-record size.

| Metric (word count) | Left | Right |
|---|---:|---:|
| ZV vs A6700 stock record differences | 6 | 6 |
| ZV vs A6700 exact-3:2 default design record differences | 6 | 6 |
| A6700 exact-3:2 default to higher-resolution design differences | 120 | 140 |
| Intersection of those differences with stock ZV/A6700 differences | 0 | 0 |
| A6700 vs FX30 higher-resolution record differences | 6 | 6 |
| A6700 higher-resolution changes relative to its stock record | 284 | 304 |
| FX30 higher-resolution changes relative to its stock record | 284 | 304 |
| Matching changed values at shared changed positions (A6700/FX30) | 284 | 304 |

In both halves the native reference change-position sets are identical across the A6700 and FX30 artifacts. The A6700 contributor's higher-resolution record starts from the same stock record as the A6700 default design. The ZV/A6700 difference positions remain identical from stock to the ordinary 3:2 design. The six cross-body differences and the common native change pattern support the upstream description of related image-record architecture. They do not establish that the new windows are accepted by a ZV body, that the surrounding tables or hardware state correspond, or that the cross-body changes are safe. Both higher-resolution designs have common prior research lineage, so the comparisons are not independent camera demonstrations.

Sources are pinned in [reference_manifest_v0.3.json](reference_manifest_v0.3.json). [reference_comparison_v0.3.json](reference_comparison_v0.3.json) is generated by our own [compare_reference_records.py](compare_reference_records.py) from the exact original source files, not manipulated designs. The comparator tests use synthetic inputs and validate malformed records, mismatched artifact identities and structural comparisons. All 13 tests passed locally (seven existing geometry tests + six new tests); the real artifact aggregate comparison also ran to completion. None of these results is firmware emulation, measured resolved detail or sustained camera recording.

To reproduce, retrieve the manifest's immutable public source files with their exact bytes into an external local directory. The design entries use the key + '.json' filename, and the source-module entries use their listed key paths. Do not commit the fetched inputs or firmware here. Run our read-only tool:

```sh
python research/compare_reference_records.py --inputs /path/to/local-reference-inputs
python -m unittest discover -s research -p 'test_*.py' -v
```

## 4. Image character: another directly relevant upstream lead

[ZV-E10 II PR #13](https://github.com/ArcaneLantern/zve10ii-open-gate-test/pull/13) proposes video noise-reduction controls and bright-monitoring focus magnification for firmware 1.02; the author reports offline emulation only, not physical-camera testing. This is a separate high-value lead for organic texture, not a recording reliability guarantee. It should be independently audited, tested against stock control settings, and evaluated using exposure-matched footage. Disabling image noise reduction may increase visible noise, especially in shadows; it is not intrinsically more filmic. Do not conflate imaging pipeline noise reduction with fault, thermal or media safety. Do not merge the bundled PR as part of the front-end experiment.

The [unified patch kit](https://github.com/ArcaneLantern/arcane-lantern-patch-kit/tree/2eb127b997c21852246d8d99a1b9067efd8397fa/catalogue/features/log-gamut-rows) also describes emulator-only additional standardized log/gamut transforms for ZV-E10 II. These are not evidence of Panasonic or Blackmagic sensor response appearing in Sony firmware. Stock S-Log3 and measured scene-referred matching remain our baseline. Persistent loaders remain outside BSC scope.

## 5. Remaining original inputs and recovery gate

Official firmware download pages located (not downloaded or installed):
- [ZV-E10M2 1.02, BODYDATA.DAT, 1,091,548,640 bytes](https://www.sony.com/electronics/support/software/00353892)
- [ILCE-6700 2.00](https://www.sony.com/electronics/support/e-mount-body-ilce-6000-series/ilce-6700/software/00298441)
- [ILME-FX30 6.01](https://www.sony.com/electronics/support/camcorders-and-video-cameras-interchangeable-lens-camcorders/ilme-fx30/software/00292568)

The shared tools may also require the exact A7 IV reference build and related extracted files. Acquire only through legitimate sources and applicable terms, document full provenance/hashes, isolate local copies from the public project, and do not execute unknown software or install firmware. The existing camera firmware and region remain unverified.

Critical unresolved ZV issues: exact-window rejection on some bodies; potential geometric stretch and color/row artifacts in alternative windows; possible persistent settings side effects in the existing larger-file route; invalid mode transitions and playback; buffer/encoder/thermal constraints. The research comparison does not close any recovery gate.

## 6. Next engineering sequence

1. Request or retrieve the absent shared sources and precise reproducibility instructions from the maintainer (draft below, not posted). Alternatively, if unavailable, design a separate non-deploying validation harness based on the published A6700 planner approach once legitimate reference binaries are available.
2. Validate stock ZV records and mode geometry against the same-body computation first, without editing or synthesizing a camera loadable record. Include positive and negative controls, provenance, stock aspect and split-image padding checks; independently account for firmware version and regional timing.
3. Study the safer dimensional candidates from v0.2: 4K larger coverage, approximately 4.6K and approximately 5.2K. The exact 3:2 window is conditional, and a near-3:2 alternate window may need measured aspect correction. Evaluate whether the lower resolution candidate preserves sufficient natural detail at 23.98p. No fixed 5.76K requirement.
4. Close volatility/rollback and encoder/memory gates before considering separate approved physical testing. The FX30 must be acquired before BSC risks its current production B-camera.

### Draft maintainer inquiry (not posted)

Hi — thank you for sharing the source and the cross-body research. I'm working on a read-only BSC ZV-E10 II 1.02 feasibility study, prioritizing reliable 23.98p, genuine enlarged coverage and clean image detail rather than maximum coded resolution. We located the common front-end generator/linter modules in the A1 II, A7R V and A9 III repos and the A6700 contributor's planner study. Is there a publicly available source release of the original shared build helpers (gen_block_words, build_fhpost, build_og4k_data, og57_axis_geometry, emu_packer_fit, locate_file, emu_vcd_chmem), with the exact source revision and original firmware requirements, so we can reproduce the stock ZV record calculations and audit geometry offline? We're not requesting firmware dumps or deployable patches. Any pointers to documented reproducibility tests or public evidence are appreciated.

## Status

Partial dependency recovery; cross-body static evidence strengthened. Independent same-body planner reconstruction and hardware reliability remain blocked. No proprietary firmware or other upstream source files have been added to this branch, no external message was sent, no camera was connected or changed, no guards were weakened.
