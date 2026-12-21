# ZV-E10 II restoration assurance — v0.8

2026-12-20 | Black Space Creative | Offline research only

## Decision

**Hold hardware work. Pursue the new volatile 4K open-gate design as the first candidate, but do not equate its inverse helpers, a successful restart, or a READY verdict with restoration to stock.** Our goal remains dependable native 3:2 coverage at 23.98p, 10-bit 4:2:2, eventually about 5K if genuinely resolved and stable. Filmic color and intact production safeguards are more important than maximum raster or frame rate. Nothing here authorizes device access, loadable modifications, suppression of protections, or bypasses. FX30 acquisition and separately reviewed hardware authorization remain prerequisites.

## 1. What changed since v0.7

Contributor [snapshot 8781f36](https://github.com/Maximapple/zve10ii-open-gate-test/tree/8781f36e6c05a815b0d965a577cb5f122458d259) advances [acb7b90](https://github.com/Maximapple/zve10ii-open-gate-test/tree/acb7b90bcfdd645b74713caa0b27da8d09ae5321) by three commits. [49073d8](https://github.com/Maximapple/zve10ii-open-gate-test/commit/49073d8) adds optional features including NR changes; [73e526e](https://github.com/Maximapple/zve10ii-open-gate-test/commit/73e526e) adds optional remaining-time/HFR changes; [8781f36](https://github.com/Maximapple/zve10ii-open-gate-test/commit/8781f36e6c05a815b0d965a577cb5f122458d259) adjusts host transport timeout and map buffering. A 25-second default read timeout in the one-session host changes the communication wait, not the atomicity of a series of camera changes. None demonstrates physical recovery, stable open gate, or native 5K. Keep unrelated options outside the BSC candidate.

As of this review the upstream default branch remains unchanged, and [#3](https://github.com/ArcaneLantern/zve10ii-open-gate-test/issues/3), [#6](https://github.com/ArcaneLantern/zve10ii-open-gate-test/issues/6), [#9](https://github.com/ArcaneLantern/zve10ii-open-gate-test/issues/9) and [#16](https://github.com/ArcaneLantern/zve10ii-open-gate-test/issues/16) supply no newly confirmed physical success for this revision. Earlier physical failures and missing build dependencies remain unresolved. This review is not a rerun of the contributor's emulation.

## 2. Coverage audit: new changes are not explicitly verified by old preflight

Comparing declared byte ranges in [row-fix design](https://github.com/Maximapple/zve10ii-open-gate-test/blob/8781f36e6c05a815b0d965a577cb5f122458d259/windows/tools/modding/designs/opengate_zpd_fix_zve10m2_v1.json), [volatile Movie-only selector design](https://github.com/Maximapple/zve10ii-open-gate-test/blob/8781f36e6c05a815b0d965a577cb5f122458d259/contrib/zve10m2_volatile_og57cp/volatile_hstype_zve10m2_102.json), and [read-only manifest](https://github.com/Maximapple/zve10ii-open-gate-test/blob/8781f36e6c05a815b0d965a577cb5f122458d259/windows/tools/camera_tests/CT6_memory_read_check/helper_zve10m2/zve10m2_expected.json):

| Component | Declared new sites | Direct explicit CP site overlap | Live identity page overlap | Fully covered by declared dump ranges |
|---|---:|---:|---:|---:|
| Row fix | 7 | 0 | 0 | 0 |
| Mode selector | 4 | 0 | 0 | 0 |
| Total | 11 | 0 | 0 | 0 |

The old report has three stored-library identities, four live code-page identities, 76 explicit CP sites (58 strict and 18 runtime-dependent observations) and 19 declared diagnostic ranges. None of the 11 new sites overlaps a direct site or identity page, nor is any fully covered by the declared dump ranges. This is a scope limitation of the manifest—not proof that the full firmware contents are inaccessible or that any particular device is left modified. Exact observed matching to an independently documented same-body baseline is needed; runtime-dependent readings must be compared in equivalent operating context.

### READY is not equivalent to stock

- The read helper deliberately recognizes both original bytes and certain known modified states. Its readiness indicator means a recognized state, not exclusively stock. See [helper_zve10m2/zve10m2read.c:304-425](https://github.com/Maximapple/zve10ii-open-gate-test/blob/8781f36e6c05a815b0d965a577cb5f122458d259/windows/tools/camera_tests/CT6_memory_read_check/helper_zve10m2/zve10m2read.c#L304-L425) and [helper_zve10m2/zve10m2read.c:504-509](https://github.com/Maximapple/zve10ii-open-gate-test/blob/8781f36e6c05a815b0d965a577cb5f122458d259/windows/tools/camera_tests/CT6_memory_read_check/helper_zve10m2/zve10m2read.c#L504-L509).
- The host readiness gate checks an expected header, readiness, mismatched identities and panel evidence for screen-related work, but does not require the entire expected identity/site inventory, a complete result flag, or absence of all reported problems. See [zve10m2_apply.py:311-325](https://github.com/Maximapple/zve10ii-open-gate-test/blob/8781f36e6c05a815b0d965a577cb5f122458d259/windows/tools/camera_tests/CT6_memory_read_check/zve10m2_apply.py#L311-L325).
- Source inspection also identifies a possible incomplete-report path: a failed identity-page read may stop subsequent CP site verification without contributing to the counter that drives READY. This is a static finding, not a reproduced camera outcome. A correct independent reviewer should fail closed on any error, missing identity, site, or report completion evidence. Do not treat the existing indicator as a stock certificate.
- The post-run parser captures report completeness and problems, but result handling can still use helper terminal markers for success; see [zve10m2_run.py:213-228](https://github.com/Maximapple/zve10ii-open-gate-test/blob/8781f36e6c05a815b0d965a577cb5f122458d259/windows/tools/camera_tests/CT6_memory_read_check/zve10m2_run.py#L213-L228) and [ct6_level1_run.py:1492-1494](https://github.com/Maximapple/zve10ii-open-gate-test/blob/8781f36e6c05a815b0d965a577cb5f122458d259/windows/tools/camera_tests/CT6_memory_read_check/ct6_level1_run.py#L1492-L1494). A terminal marker does not replace corroboration.

## 3. Interruption and inverse semantics

| Observed property | Implication |
|---|---|
| A helper validates expected starting state, checks its own writes, and attempts local undo if its own operation fails. | Valuable local protection; not a transaction across all helpers. Recovery from power/communication loss during undo is not demonstrated. An inverse helper's successful local undo preserves its pre-inverse state, which might be modified. |
| The one-session coordinator stops after failure or missing result rather than proving a whole-plan inverse. | Previously acknowledged components may remain changed. A lost acknowledgement does not show whether the current component actually changed. |
| Cleanup releases the session and tries to remove staged artifacts; failure/uncertainty is reported. | Session closure does not prove device-memory restoration, and removal cannot be presumed on an interrupted connection. |
| Successful host steps and larger coded raster do not establish healthy image output. | The new 3840×2560 mode has explicitly unsupported in-camera playback. This is a practical production limitation even if external recording is otherwise valid. |
| Source checks compare intended contents. | Compiler provenance, timing, caches, shared controller state, mode switches, and complete recovery across a particular body remain unverified. |

Relevant source: [helper/readcheck.c:1693-1748](https://github.com/Maximapple/zve10ii-open-gate-test/blob/8781f36e6c05a815b0d965a577cb5f122458d259/windows/tools/camera_tests/CT6_memory_read_check/helper/readcheck.c#L1693-L1748); [volatile selector local recovery](https://github.com/Maximapple/zve10ii-open-gate-test/blob/8781f36e6c05a815b0d965a577cb5f122458d259/contrib/zve10m2_volatile_og57cp/src/zve10m2_vol_hstype.c#L275-L407); [one_session.py:91-104](https://github.com/Maximapple/zve10ii-open-gate-test/blob/8781f36e6c05a815b0d965a577cb5f122458d259/windows/tools/camera_tests/CT6_memory_read_check/one_session.py#L91-L104), [one_session.py:156-208](https://github.com/Maximapple/zve10ii-open-gate-test/blob/8781f36e6c05a815b0d965a577cb5f122458d259/windows/tools/camera_tests/CT6_memory_read_check/one_session.py#L156-L208), [one_session.py:392-423](https://github.com/Maximapple/zve10ii-open-gate-test/blob/8781f36e6c05a815b0d965a577cb5f122458d259/windows/tools/camera_tests/CT6_memory_read_check/one_session.py#L392-L423); [zve10m2_apply.py:368-420](https://github.com/Maximapple/zve10ii-open-gate-test/blob/8781f36e6c05a815b0d965a577cb5f122458d259/windows/tools/camera_tests/CT6_memory_read_check/zve10m2_apply.py#L368-L420), [zve10m2_apply.py:613-646](https://github.com/Maximapple/zve10ii-open-gate-test/blob/8781f36e6c05a815b0d965a577cb5f122458d259/windows/tools/camera_tests/CT6_memory_read_check/zve10m2_apply.py#L613-L646); [ct6_level1_run.py:710-729](https://github.com/Maximapple/zve10ii-open-gate-test/blob/8781f36e6c05a815b0d965a577cb5f122458d259/windows/tools/camera_tests/CT6_memory_read_check/ct6_level1_run.py#L710-L729), [ct6_level1_run.py:817-853](https://github.com/Maximapple/zve10ii-open-gate-test/blob/8781f36e6c05a815b0d965a577cb5f122458d259/windows/tools/camera_tests/CT6_memory_read_check/ct6_level1_run.py#L817-L853), [ct6_level1_run.py:1420-1474](https://github.com/Maximapple/zve10ii-open-gate-test/blob/8781f36e6c05a815b0d965a577cb5f122458d259/windows/tools/camera_tests/CT6_memory_read_check/ct6_level1_run.py#L1420-L1474).

A fresh host-side timeout adjustment and the contributor's host selftests are not multi-component atomicity or full-camera fault recovery tests. Treat uncertain writes, incomplete undo, an interrupted session, abnormal stock behavior, or unavailable comparison evidence as unresolved. No thermal, sensor, recording or media fault protections should be disabled.

## 4. Offline deliverables

- [Pinned evidence inventory](recovery_static_evidence_v0.8.json): source Git blob IDs, aggregate coverage counts, scope limits.
- [Recovery model](recovery_model.py): pure standard-library Python, no device I/O, no operational patch details. Models seven **illustrative abstract components**, four interruption outcomes in two directions, yielding 56 scenarios (28 with an explicitly unknown component; only two with every abstract component baseline; none can prove actual camera restoration). This is a logical counterexample to blanket recovery assumptions, not a measured failure probability or hardware emulator.
- [Blank evidence template](recovery_evidence_template.json): exact same-body/firmware/configuration references, separate observation/artifact IDs, all 11 symbolic new-site entries, 12 mandatory evidence categories; Positive READY remains advisory; a negative READY is an unresolved discrepancy. Unknown/omitted site evidence holds the review; mismatch holds it; only a fully documented comparison returns DOCUMENTED_BASELINE_MATCH_FOR_REVIEW. The validator cannot authenticate the supplied evidence, infer actual addresses or grant hardware approval. Source counts are coverage requirements rather than automatic attestations.
- [Unit tests](test_recovery_model.py): 13 new tests, 55 total across the BSC offline research suite. Synthetic cases only; no physical data collected.

## 5. Review questions before hardware work

Proposed questions (not submitted):

1. Could the independent read-only verification account for all 11 new row/selector sites and distinguish exact baseline match from recognized modified states, requiring a complete, error-free report?
2. What evidence establishes recovery of earlier completed components and any ambiguous current component after a transport interruption, and how is staged-artifact cleanup independently confirmed?
3. Is there a same-body before/after evidence record for 4K: successful stock behavior including mode transitions/restart and valid stock footage, together with repeatable clean open-gate footage? What are the known limitations, including playback, and can the build be reproduced from available inputs?

No public comment, merge, third-party executable, camera connection or live test is part of this research. Until these gaps are resolved, reliability remains unproven. Stay at the 4K geometry milestone, not a simultaneous color/NR/5K experiment.
