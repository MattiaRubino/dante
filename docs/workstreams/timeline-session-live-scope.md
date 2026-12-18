# B14 live Session execution — bounded implementation scope and acceptance

> **Historical runner notice — 2026-12-15:** references below to B14/October one-shot runners describe their original checkpoints, not current instructions. The obsolete scripts were retired after the owner reference audit; their exact original source remains at `8f8e8e7f7c8ab3c8c6bec0f2f2a17a40a4c3cc89`. See the [retirement inventory](timeline-temporal-operational-b15-audit-register.md) and [current testing standard](../development/testing-standard.md). Existing dated evidence is preserved.

**Branch:** `feature/timeline-temporal-operational`  
**Approved product authority:** `docs/domain/decisions/activity-session-live-timeline-v1.md` (user-approved 2026-10-10).  
**PRE-SCOPE HEAD:** `0138a8844be7661a3e075ac2c2d671bcb4a5fcb2` (the last baseline before these candidate writes).  
**Historical scope snapshot HEAD:** `ae617045431130b41dbd4c0f13cd539df6429071`; **user-local green technical gate head:** `8097918df51fd6b890d86d0cd2eeaf3d6870c43d`.  

## Purpose

One complete candidate implementing and testing the right-hand Session desk with five-minute preview, main/internal hierarchy, atomic main Pause/Stop and noncascade Resume, actual-aware single Timeline card with planned-vs-real history preserved, batched authenticated real timing feed, immutable Schedule and no fake execution. The old _135 publication scope remains historic evidence.

## Exact implementation diff through observed candidate HEAD

### CREATE

- `apps/backend/migrations/versions/20261010_136_b14_session_hierarchy.py`
- `apps/backend/migrations/versions/20261010_137_b14_session_visuals.py`
- `apps/backend/tests/integration/temporal/test_b14_session_hierarchy.py`
- `apps/web/src/features/home/ui/timeline/timeline-session-reality.test.ts`
- `apps/web/src/features/home/ui/timeline/timeline-session-reality.ts`
- `docs/database/dictionary/routines/list_self_activity_session_visuals.json`
- `docs/database/dictionary/routines/transition_self_activity_session_group.json`
- `docs/domain/decisions/activity-session-live-timeline-v1.md`
- `tooling/verify-b14-session-live-local.sh`

### UPDATE

- `apps/backend/src/dante/modules/temporal/session_panel_api.py`
- `apps/backend/src/dante/modules/temporal/session_runtime.py`
- `apps/backend/tests/integration/database/test_current_catalog.py`
- `apps/backend/tests/integration/database/test_database_current_catalog.py`
- `apps/backend/tests/integration/temporal/test_b14_session_panel.py`
- `apps/backend/tests/test_session_panel.py`
- `apps/web/src/features/home/ui/timeline/model/timeline-types.ts`
- `apps/web/src/features/home/ui/timeline/timeline-day-stream.tsx`
- `apps/web/src/features/home/ui/timeline/timeline-session-panel.test.tsx`
- `apps/web/src/features/home/ui/timeline/timeline-session-panel.tsx`
- `apps/web/src/features/home/ui/timeline/timeline-surface.tsx`
- `apps/web/src/features/home/ui/timeline/timeline.css`
- `apps/web/src/features/temporal/use-session-panel.ts`
- `apps/web/tests-browser/session-panel/session-panel.spec.ts`
- `docs/database/README.md`
- `docs/database/dictionary/routines/start_self_planned_activity_session.json`
- `docs/database/dictionary/scope.json`
- `docs/database/timeline-temporal-operational.md`
- `docs/domain/decisions/activity-intervals-and-sessions-v2.md`
- `docs/domain/decisions/activity-planned-session-reschedule-product-v1.md`
- `docs/frontend/home/timeline-session-panel.md`
- `docs/workstreams/timeline-session-panel-scope.md`
- `docs/workstreams/timeline-temporal-operational-validation.md`
- `docs/workstreams/timeline-temporal-operational-map.md`
- `docs/workstreams/timeline-temporal-operational-roadmap.md`

### DELETE

- None. Old current-product wording is superseded in place, without deleting historical evidence.

## Explicitly out of scope

No CI/GitHub Actions, no protected-main merge, no Event-to-Bozze Move, no generic Home redesign, no automatic Actual/Outcome/Confirmation, no new nested Session table, no user configuration of five-minute offset, no overwriting accepted Schedule, no rewriting applied Alembic revisions, no editing generated OpenAPI/Orval manually.

## Verification and known outstanding points

**User-local B14 Session technical gate GREEN at `8097918d` (2026-10-10).** Initial full gate identified 3 PostgreSQL failures, optional visuals TS incompatibility, one invalid mock UUID Vitest failure, and 390px browser overflow. Its PY_SYNTAX/RUFF/PY_UNIT/GENERATE/GENERATED_CHECK/API_TYPECHECK/WEB_LINT were green. The forward `20261010_138` migration and targeted repairs are now **user-locally verified** by one `bash tooling/verify-b14-session-live-repair-local.sh` invocation: PY_SYNTAX=0, RUFF=0, POSTGRES=0, WEB_TYPECHECK=0, WEB_LINT=0, VITEST=0, BROWSER=0. See `docs/workstreams/timeline-session-live-local-gate-2026-10-10.md` for exact evidence.

The seven generated local Session Panel OpenAPI/Orval artifacts must be preserved and published from the user's WSL; no rerun, reset or clean. **Real-app user acceptance remains open**, including precise/named/floating-zone internal-start admission, near-midnight starts, multiple main attempts, multi-interval actual clipping, main Stop/Pause races, overlapping activity groups and the dynamically remodulated single Activity card. On real-app discrepancy, keep implementation open and repair only affected areas. This does not close B14/B15 or substitute for separate Bozze/M5 visual acceptance.
