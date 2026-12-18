# DANTE — Project Status

- **Status:** CURRENT PROTECTED-MAIN TRUTH + ACTIVE CANDIDATE POINTER
- **Last reconciled:** 2026-10-13 (candidate pointer; protected-main still `981f6cf9`)
- **Current protected-main HEAD:** `981f6cf9ad985d0b811bc4172c12a7529fbc9b15` via PR #67 post-merge documentation reconciliation
- **Pre-vertical implementation integration merge:** `1ecd58145860aebfaaa3dc1bd356b90f7a8eb19b` via PR #66
- **AI protected-main merge:** `431fb34029baeacc9ef9f721e9626b39ca10dd39` via PR #63
- **Home/World Focus protected-main merge:** `5258452d7bd4e7a2797922b00035a9068ba41167` via PR #65
- **Protected-main Alembic:** `20260906_18`
- **Protected-main topology:** `89|5|18|77|173|91|272|0|0|0`
- **Active candidate workstream:** `feature/timeline-temporal-operational`
- **Candidate Alembic:** `20261013_145` (relative elapsed Recurrence anchor and occurrence-policy index correction; new-head verification pending)
- **Candidate topology:** `238|5|228|103|486|421|596|0|0|0`
- **Candidate frontier:** Last complete 27-group gate on `3ed9c682` had 19 PASS / 8 FAIL; PostgreSQL 370 PASS / 1 FAIL (Alembic metadata drift); new `_144` migration and ORM reconciliation not yet WSL-verified. B15 and real-app acceptance OPEN.

Protected `main` remains integration authority. Candidate truth below is explicitly branch-local and must not be relabeled as protected-main truth before integration.

## 1. Protected-main state

```text
Product / North Star                         CURRENT
Domain / Logical / Physical                  CLOSED / CURRENT
Engineering + Frontend + Backend CP1–CP6    CLOSED / ACCEPTED
PostgreSQL                                   18.6

Access/Auth M1–M5                            CLOSED / INTEGRATED
Shared Email Platform                        CLOSED / INTEGRATED
PostgreSQL Recovery                          CLOSED / INTEGRATED
Platform Observability                       CLOSED / INTEGRATED
AI deterministic low-level foundation        CLOSED / INTEGRATED VIA PR #63
Home / World Focus reconciliation            CLOSED / INTEGRATED VIA PR #65
Pre-vertical foundation                      CLOSED / INTEGRATED VIA PR #66
Post-merge documentation reconciliation      CLOSED / INTEGRATED VIA PR #67

Protected-main HEAD                          981f6cf9ad985d0b811bc4172c12a7529fbc9b15
Protected-main Alembic                       20260906_18
Protected-main topology                      89|5|18|77|173|91|272|0|0|0

AI production/private-data qualification     NOT CLAIMED
Apple registered-domain real UAT             BOUNDED DEFERRED / NON-BLOCKING
remote backup provider                       NOT ACTIVATED
production/cloud recovery                    NOT CLAIMED
```

## 2. Active branch candidate

The unmerged [Timeline candidate](workstreams/timeline-temporal-operational-map.md#b156-documentation-and-cleanup)
uses the [current database record](database/README.md). Local evidence and
browser coverage have separate boundaries. Protected-main status is unchanged.

**Historical candidate, October 2026.** `20261013_145` / `238|5|228|103|486|421|596|0|0|0` (structural object counts expected unchanged after replacing two indexes; **new-head proof pending**). The user-run full parallel gate on `cdad6bb2` reported 27/27 groups, 19 PASS / 8 FAIL, with non-PostgreSQL and generated drift PASS, PostgreSQL migration drift/relative-anchor failures plus Docker cluster failures, and browser/quality failures. `_145` is unverified on real PostgreSQL. Related candidate records are in `workstreams/timeline-temporal-operational-map.md` and `workstreams/timeline-temporal-operational-validation.md`; Domain/Logical/Physical current overlays are in `domain/decisions/activity-session-live-timeline-v1.md`, `logical-model/slices/b14-session-objective-home-workspace-2026-10-11.md` and `physical-model/b14-session-objective-home-workspace-2026-10-11.md`.

**Historical candidate snapshot (2026-09-23; do not treat its NEXT or catalog as current):**

```text
Branch                                       feature/timeline-temporal-operational
PostgreSQL                                   18.6
Alembic                                      20260923_57
Topology                                     145|5|88|92|285|223|408|0|0|0

B00 Real Data Spine                          ✅ CLOSED / PROVEN
B01 Activity Core                            ✅ CLOSED / PROVEN
B02 Schedule Core                            ✅ CLOSED / PROVEN
B03 Event Core                               ✅ CLOSED / PROVEN
B04 Constraints + Movement Policy            ✅ CLOSED / PROVEN
B05 Product Organization                     ✅ CLOSED / PROVEN
B06 Routine / Recurrence / Occurrence        ✅ CLOSED / PROVEN

B08 Session Runtime                          ← NEXT
B09 Responsibility / Participation           ⬜
B10 Actual / Outcome / Confirmation          ⬜
B11 Advanced Recurrence / Reminder           ⬜
B12 Replanning / Conflict / Solver           ⬜
B07 UI/UX Consolidation                      ⏸ DEFERRED
B15 Whole Vertical Closure                   ⬜
```

Former B13 provider/offline/multi-device and B14 broad analytics are outside the active `+`/Timeline vertical and remain future backlog work.

## 3. Active vertical boundary

Current candidate work is deliberately bounded to:

```text
Home `+`
→ canonical create/configuration
→ Timeline representation/actions
→ required Session/Actual lifecycle
→ Responsibility/Participation roles
→ advanced recurrence/reminders
→ replanning/conflict/solver proposals
→ final deferred UI/UX consolidation
```

Not current vertical scope:

```text
external provider integration
native/mobile/offline/multi-device
account-to-account collaboration/chat/shared editing
broad analytics/statistics/signals
```

Current authority:

- `ROADMAP.md`
- `workstreams/timeline-temporal-operational-post-b06-scope-decision-2026-09-23.md`
- `workstreams/timeline-temporal-operational-roadmap.md`
- `workstreams/timeline-temporal-operational-map.md`
- `workstreams/timeline-temporal-operational-validation.md`
- `database/timeline-temporal-operational.md`

## 4. Permanent distinctions

```text
Person != Account != Principal != Actor
AuthSession != DANTE Session
Activity != Event != Routine
Routine != Recurrence != Occurrence
Occurrence != Schedule
Schedule != Temporal Constraint != Movement Policy
Schedule != Session != Actual
Session != Actual != Outcome
Actual != Outcome != Confirmation
Responsibility != Participation
planned/intended != happened
proposal != accepted effect
projection != canonical truth
```

UUID ordering is never semantic chronology/currentness authority.

## 5. Protected-main pre-vertical acceptance evidence

The integrated pre-vertical foundation supplied authenticated Account → admitted Principal → DANTE context → self Person, reusable UUIDv7/Clock/timezone primitives, persistent LOCAL/DEV dogfood and deterministic scale/convergence proof.

Its historical final acceptance evidence remains in `workstreams/pre-vertical-foundation-closure-2026-09-06.md`; those exact PASS counts are evidence for that checkpoint and are not reinterpreted as current candidate test results.

## 6. Recovery disposition

Current protected-main Recovery authority remains `operations/postgres-recovery-runbook.md`.

```text
LOCAL exact-head recovery capability         integrated/proven for its recorded scope
remote backup provider                       NOT ACTIVATED
production/cloud recovery                    NOT CLAIMED
```

Candidate Timeline migrations are forward-only descendants of the protected-main baseline; no accepted migration history is rewritten.

## 7. Documentation lifecycle

Durable current references include:

- `README.md`
- `ROADMAP.md`
- `database/README.md`
- active Timeline workstream authority listed above
- executable source, migrations, tests and tooling

Dated closure/evidence and archived records preserve phase-time truth. They must not override current authority when their `NEXT` or status prose is older.

## 8. Next development boundary

The active candidate's next gate is **B14 real-app acceptance** for independent internal Sessions, cascading control, the three Home views and staged/confirmed Objectives. B08 and B10 technical implementation were completed along the Timeline branch; the older instruction to start B08 from `_57` was a 2026-09-23 historical checkpoint.

No migration, generic runtime framework, Actual semantics, collaboration system, provider sync or broad analytics is pre-authorized by that label.

## 9. Permanent safety rules

```text
protected main is integration authority
unmerged candidate truth != protected-main truth
applied migration history is immutable
no PASS without executed evidence
no schema claim without Dictionary/mapping/migration/PG/test parity
AI/model output != canonical DANTE truth
telemetry != canonical DANTE state
LOCAL recovery PASS != production/cloud recovery PASS
```

## 10. Authority order

1. executable code / migrations / tests / real PostgreSQL
2. Product / Domain / Logical / Physical / constitutions / ADRs
3. current subsystem references
4. this status + current roadmap/workstream authority
5. durable closure/evidence + Git/PR chronology
6. conversation memory
