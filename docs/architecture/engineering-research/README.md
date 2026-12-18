# DANTE — Engineering Research & Performance Knowledge Base

**Classification:** durable research / validation evidence, non-authoritative. Snapshot v0.7, 2026-12-15. Imported on `feature/timeline-temporal-operational` after B15.0; this is not an approval of the 102 candidate techniques and not a change to the B15 plan.

## Navigation

- [Timeline follow-up, 2026-12-16](timeline-supplement-2026-12-16.md) (Italian). Four later traces, two local PostgreSQL lock observations and proposed experiments for recurring edits, Session reads and calendars. Separate evidence added after the frozen v0.7 snapshot.

- [Full cumulative dossier v0.7](DANTE-Engineering-Research.md): original research, six technical studies and cross-cutting audit.
- [Candidate register](candidate-register-v0.7.csv): 102 IDs, including overlapping candidates; not a list of independent approved tasks.
- [Source crosswalk](source-crosswalk-v0.7.md): bibliography status; unresolved citation identifiers remain explicitly open.
- [Original Deep Research export](deep-research-report-original.md): frozen source, also embedded in the dossier for context. The export does not contain all original source URLs.
- [Integrity audit](audit-integrity-v0.7.json), the seven isolated Python/JavaScript experiments, their JSON outputs, [audit reruns](audit-rerun/), and [read-only PostgreSQL diagnostic](postgres-diagnostic-readonly.sql). These scripts are research artifacts, not registered DANTE tests. The SQL diagnostic has not been run against the real candidate DB.

The standalone chapter exports 03–07 are not duplicated here: the cumulative dossier contains their substance (chapter 03 corrects one section cross-reference). The original ZIP v0.7 is retained in the user's Library. The remaining files are imported without changing their bytes, so wording about the originally external study is historical, not a claim about its present location.

## Authority and scope

- Static research originally pinned to `0f2a156be88bf693781c655983fa530995ac6a52`; audit supplement consulted `ed69b12118f4742822682d07c1cda4bee274b95e`.
- [Operational plan](../../workstreams/timeline-temporal-operational-roadmap.md), [live ledger](../../workstreams/timeline-temporal-operational-map.md) and [validation evidence](../../workstreams/timeline-temporal-operational-validation.md) determine current candidate work. B15.0 closed with sampling limits; B15.1 was in progress at the import checkpoint. The raw baseline reports were not independently inspected by the research audit.
- Research hypotheses, isolated experiments and third-party measurements are distinct from direct DANTE measurements and release qualification. No performance change, product change, architecture adoption or test PASS is implied by importing this folder.
- Check the current branch before using a candidate. Preserve accepted Domain, PostgreSQL, authorization, idempotency, recurrence, session and recording contracts. Evaluate performance candidates in B15.3 and security/operations candidates in B15.4; strategic offline/mobile/provider/AI extensions remain outside the current vertical unless explicitly scoped.
- The second Deep Research has not been used. Further targeted research and verification of missing original citations remain open. Subsequent research should update this evidence with dated, source-pinned findings rather than silently treating old observations as current.
