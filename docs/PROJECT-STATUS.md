# DANTE — Project Status

- **Status:** CURRENT PROTECTED-MAIN INTEGRATION RECORD
- **Last reconciled:** 2026-12-22 (source refs and Dictionary)
- **Integrated source checked:** [PR #94 · Access and settings](https://github.com/MattiaRubino/dante/commit/950384e7c899c0054c5eb50641e62151610f2fac) · [Dictionary at this revision](https://github.com/MattiaRubino/dante/blob/950384e7c899c0054c5eb50641e62151610f2fac/docs/database/dictionary/scope.json)
- **Timeline integration anchor:** [PR #92](https://github.com/MattiaRubino/dante/pull/92) · `ff1376fc27daa9db6fde4a87f34be678da5d978c`
- **PostgreSQL source:** 18.6 · Alembic `20261218_202` · `250|5|280|111|507|451|629`
- **Verification policy:** [Local checks and protected PRs](development/branching-and-environments.md#local-verification-policy)

Read the live default branch to identify its latest commit. The Timeline anchor records the earlier vertical integration. The current source includes revisions 200–202. Database deployment is a separate fact.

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

Timeline and Temporal lifecycle              INTEGRATED VIA PR #92
Protected-main Alembic                       20261218_202
Protected-main topology                      250|5|280|111|507|451|629

AI production/private-data qualification     NOT CLAIMED
Apple registered-domain real UAT             BOUNDED DEFERRED / NON-BLOCKING
remote backup provider                       NOT ACTIVATED
production/cloud recovery                    NOT CLAIMED
```

## 2. Timeline integration

The [merge record](workstreams/timeline-temporal-operational-map.md#b156-integration)
records the two parents, exact tree match, local verification and limits.
Consult [component behavior](frontend/home/timeline.md), the [Temporal API catalog](architecture/temporal-api.md)
and [database reference](database/README.md) directly. Previous candidate
cursors are preserved in [the pre-merge status](https://github.com/MattiaRubino/dante/blob/ca9d369def5962fa3d4044027f6e622388b3d944/docs/PROJECT-STATUS.md).
Source integration does not deploy services or advance an existing database.

## 3. Integrated vertical boundary

The Timeline scope covers:

```text
Home `+`
→ canonical create/configuration
→ Timeline representation/actions
→ required Session/Actual lifecycle
→ Responsibility/Participation roles
→ advanced recurrence/reminders
→ replanning/conflict/solver proposals
→ Timeline and Day interaction surfaces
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

Integrated Timeline migrations are forward-only descendants of the protected-main baseline; no accepted migration history is rewritten.

## 7. Documentation lifecycle

Durable current references include:

- `README.md`
- `ROADMAP.md`
- `database/README.md`
- Timeline contracts and evidence listed above
- executable source, migrations, tests and tooling

Dated closure/evidence and archived records preserve phase-time truth. They must not override current authority when their `NEXT` or status prose is older.

## 8. Next development boundary

The Timeline branch is integrated. Start new work from verified protected
main with a fresh bounded scope. The [deferred work](ROADMAP.md#deferred-work)
remains separate from the prior merge. Full single-revision qualification
and owner real-app acceptance remain unverified.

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
