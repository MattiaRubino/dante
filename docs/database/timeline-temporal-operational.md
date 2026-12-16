## 2026-12-16 — Candidate 199 recurring profile inventory

[Forward revision 199](../../apps/backend/migrations/versions/20261216_199_recurring_profile_inventory.py)
changes the generated-candidate loop in
[preview](dictionary/routines/get_self_occurrence_profile_edit_preview.json)
and [acceptance](dictionary/routines/accept_self_occurrence_profile_edit.json).
Both functions validate the selected anchor's zone before reading the
self-scoped inventory. Prefer its resolved instant, then its expected
instant, then the full resolver. Keep civil-time and missing-instant
checks, explicit extras, exceptions, ordering, original source locks,
revision checks and receipt replay. The authoritative inventory is
read again during acceptance. No sharing between requests. The change
retains function signatures, roles, search paths, ACLs and object counts.

The [populated upgrade test](../../apps/backend/tests/integration/temporal/test_recurring_profile_scoped_edit.py)
compares the complete preview and acceptance targets under the runtime
role on either side of the upgrade. Two calls to the coordinate resolver
remain for five resolved instances, down from ten. Invalid zones still
fail. 199 and its predecessors refuse downgrade. Use a forward correction.
See the [local comparison](../workstreams/timeline-temporal-operational-map.md#series-saves-and-session-controls).

## 2026-12-16 — Candidate 198 recurring profile reads

[Forward revision 198](../../apps/backend/migrations/versions/20261216_198_occurrence_profile_instant.py)
replaces the body of [get_self_occurrence_profile_patch](dictionary/routines/get_self_occurrence_profile_patch.json).
It takes the source and instant from the same self-scoped Occurrence.
For accepted edits on non-extra instances with an instant, prefer
`resolved_at` then `expected_at` as in 186. Keep the coordinate resolver
for explicit extras and missing instants. Keep each edit's accepted
zone for local days, ordering by revision, exclusions and scope rules.
No writer, role, grant, signature, search path, table or index changes.

The shortcut relies on accepted zone IDs remaining valid. Absolute
comparisons no longer enumerate the timezone catalog on every read.
Review stored zones when changing timezone data. No global setting
changes. Fresh catalogs and upgrades ran only on disposable PostgreSQL.
The [populated upgrade](../../apps/backend/tests/integration/temporal/test_recurring_profile_scoped_edit.py)
compares five Event occurrences across the Rome autumn clock change at
197 and 198, then checks isolation and replay. Both revisions refuse
downgrade. Use a forward correction if needed. See the [measurements](../workstreams/timeline-temporal-operational-map.md#second-performance-pass).

## 2026-12-16 — Candidate 197 Activity series deletion

Forward revision `20261216_197` replaces two function bodies after
checking the expected source fragments. Signatures, owner, ACL,
search paths, persistent objects and topology remain unchanged.
`delete_self_temporal_hard` keeps the advisory lock, Routine ownership
and impact check. Its private `delete_self_activity_lifecycle_graph`
series mode takes that Routine as argument two. It derives owned roots
from the binding and creation receipt paths, never from a caller list.

At serializable isolation, two or more independent Activities without
execution subjects share the existing FK and address closure. The writer
locks the active intentions and native addresses and seeds Activity,
Objective and Reality policy roots. Any decomposition edge, real Session,
smaller set or weaker isolation retains ordered subtree deletion for
the whole set. Routine removal remains last in the same transaction.
Single-instance exclusions, Event scopes and recording commands are unchanged.

See the [comparison and verification](../workstreams/timeline-temporal-operational-map.md#b1533-activity-series-deletion).
Correct by forward revision if needed. No production migration is implied.

## 2026-12-13 — Owner verifies candidate 196 recording deletion and catalogs

> **Historical runner notice — 2026-12-15:** references below to B14/October one-shot runners describe their original checkpoints, not current instructions. The obsolete scripts were retired after the owner reference audit; their exact original source remains at `8f8e8e7f7c8ab3c8c6bec0f2f2a17a40a4c3cc89`. See the [retirement inventory](../workstreams/timeline-temporal-operational-b15-audit-register.md) and [current testing standard](../development/testing-standard.md). Existing dated evidence is preserved.

On `c13c35e0e`, owner log `Markdown incollato(20261213-110459).md`
shows 35 successful PostgreSQL cases to 100% across the two recording/atomic
Edit modules and both current catalog modules. The guarded shell continues
and completes authenticated Chromium **7/7 PASS in 1.4 min** on disposable
PostgreSQL 18.6, proving exit zero. Revision `20261213_196` and candidate
topology `249|5|280|111|506|450|621` pass the targeted catalog assertions.
This supersedes the scratch NOT_RUN frontier below for these suites only.
It does not change protected-main or claim a full gate or separate production
data-bearing upgrade proof.

## 2026-12-13 — Candidate 196: deferred recording deletions in the owning Save

The popup is read-only. Both editor owners send selected real attempts and
explicit Non svolta removals only on Save, in the same SERIALIZABLE transaction
as their other edits. Preserve revision-195 child-first refusal; delete selected
secondary outcomes/attempts before selected mains. No real-child cascade is
introduced; reopening a main Non svolta retains its existing explicit cascade.

Forward revision `20261213_196` adds:
- `activity_session_deletion_operation`: owner/operation identity, Activity,
  whole-request fingerprint and original accepted response. The pending result
  is finalized in the same transaction; an accepted receipt is never overwritten.
- `get_self_activity_recording_impact_hash(uuid,uuid)`: old real-attempt token
  plus current explicit declarations and their timestamps, owner-scoped.
- `apply_self_session_recording_deletions(uuid,uuid,text,text,text,jsonb,jsonb,jsonb)`:
  owner/native/Session locks, complete-token CAS, scoped explicit deletions,
  original 195 guard, and whole-Save receipt finalization/replay.

The legacy immediate delete capability remains for compatibility; the two
editors compose through batch/atomic-edit instead. Operation reuse with another
Save intent fails; replay returns the accepted result and does not erase newer
recordings. A later timing/configuration/objective failure rolls back deletions,
receipt and other writes together. No Activity or named definition is inferred
as deleted from removal of a recording.

Expected candidate topology: `249|5|280|111|506|450|621` (one table, two routines,
one PK index, two FK and two CHECK added; views/triggers unchanged). Metadata,
Dictionary and catalog expectations advance together. Local pure/schema checks
are separate from PostgreSQL/catalog and data-bearing upgrade proof, which
remain NOT_RUN for 196 in scratch (Docker unavailable). Owner WSL is required.

## 2026-12-12 — Owner PostgreSQL review-admission regression on 5d1ae086d

Owner log `Markdown incollato(20261212-100407).md` executes the targeted
Session Panel and Home workspace integration files to 100% without failures
(11 successful progress markers). The `set -e` shell continues to Playwright,
proving exit zero; no pytest duration is present in the supplied log.
This exercises the new early-main-Stop review admission and existing
owner-scoped workspace persistence. It is not a new whole-catalog or full gate.
The browser's first six recording journeys pass; the seventh new review
journey fails during sign-in with 429 before feature assertions. Test-account
isolation is corrected separately; application persistence and migration head
195 remain unchanged.

## 2026-12-12 — Grouped review UI and real-main-Stop admission projection

The existing Python resolution-queue projection now admits unresolved named
Sessions after an already-ended real main even before the accepted plan expires.
An open/running/paused main still suppresses these notices. With no real Stop,
all current Activity intervals must have ended. Saved non-performance remains
excluded through the existing canonical mark read. Legacy reason/purpose codes
and response shape remain unchanged; displayed wording is non registrata.
Quick absence reuses the existing owner-scoped Session editor batch and reads
the canonical marks before announcing success. No SQL routine, schema, ACL,
migration or generated API shape changes: head stays 195 and topology remains
`248|5|278|111|505|448|619`. Scratch non-PostgreSQL projection/panel tests PASS
29/29; the updated early-Stop PostgreSQL regression is pending owner execution.
Earlier revision-195 catalog evidence remains attached to its original source.

## 2026-12-12 — Candidate 195 focused owner PostgreSQL/catalog acceptance

Owner log `Markdown incollato(20261212-090355).md`, source `4a1438063`:
`test_activity_inspector.py` and both current catalog test files complete at
100% without failures (18 successful progress markers); the `set -e` shell
continues into the browser command, proving backend exit zero. No pytest
duration is present in the supplied log. Both catalog expectations are
`20261211_195` with unchanged topology `248|5|278|111|505|448|619`.
The same run reports 6/6 authenticated Chromium recording-editor journeys PASS
in 1.3 min with one worker and disposable PostgreSQL 18.6. Production build
and entry/Faro bundle checks also PASS. This supersedes the pending focused
195 acceptance below, while preserving the original implementation checkpoint.
The full repository gate, manual visual review and migration of the owner's
persistent workstation database remain separate from this isolated run.

## 2026-12-11 — Main Session child-first deletion (candidate 195; PostgreSQL NOT_RUN)

Forward revision `20261211_195` replaces only the existing owner-scoped
`delete_self_activity_session_attempt(uuid,uuid,uuid,text)` capability.
After Activity/Session ownership locks and current impact CAS, deleting a real
main attempt refuses if any named real attempt (running, paused or ended) or
saved named Non svolta remains. Remove those registrations explicitly first;
the named configurations survive. The API maps the SQL constraint to HTTP 409
`temporal.activity_session.children_recorded`. Recording editor and Activity
Edit share the same refusal and hint. Explicit main Non svolta reopening keeps
its already-confirmed inherited cascade; Activity/series hard deletion is unchanged.
No tables, signatures, privileges or topology counts change:
`248|5|278|111|505|448|619`. Current catalog assertions advance to `_195`.
Ruff and SQL parsing are scratch checks, not PostgreSQL acceptance. New owner
integration/catalog/browser execution remains NOT_RUN; prior `_194` evidence
below remains attached to its own revision.

## 2026-12-10 — Correctable explicit Session outcomes (candidate 194)

Forward revision 194 adds one private immutable outcome-operation receipt table,
one owner-scoped mutation capability and a trigger guard for capture and named
Session retirement. The current declaration projection and real timing remain
separate. Reopening the main clears its cascade in the same transaction; an
operation retry cannot erase a newer declaration. Intended topology:
`248|5|278|111|505|448|619`. SQLAlchemy and Dictionary track this candidate.
Owner evidence on `96d650500` (2026-12-10): targeted PostgreSQL correction,
edit snapshot/replan, capture policy and exact catalog tests completed with
exit zero; all 6 authenticated Chromium recording-editor journeys passed in
1.0 min with one worker and disposable PostgreSQL 18.6. Source:
`Markdown incollato(20261210-105958).md`. Full repository gate and manual
visual review are separate from this focused acceptance.

## 2026-12-09 — Explicit Session non-performance (candidate 193; PostgreSQL NOT_RUN)

Forward revision `20261209_193` adds `activity_session_not_performed`, three
owner-controlled routines and two admission triggers. No real Session, timing,
Actual or Schedule placement is created for non-performance. The main declaration
cascades to configured named parts; existing real attempts refuse the declaration.
Owner-scoped reads hide resolved notices and live rows. The batch transaction writes
recordings and declarations atomically. Target topology: `247|5|276|109|504|446|617`.
Mappings, Dictionary and catalog expectations follow this candidate. This is source
alignment, not proof from an executed PostgreSQL catalog; owner acceptance is pending.

## 2026-11-11 — All-day named-zone Occurrence edit ordering (candidate revision `20261111_186`)

A date-only monthly all-day Event Occurrence has `clock_basis_code='named_zone'`, `generated_date` set, `generated_wall_time=NULL` and `resolved_at=NULL`. The original `dante.occurrence_edit_coordinate_instant` treated this valid all-day shape as an unresolved timed coordinate, blocking a guarded `this_and_following` preview with HTTP 422. Forward revision `20261111_186` retains the same owner-scoped SQL function signature and grants, accepts date-only named-zone coordinates for the established midnight/effective-IANA-zone conversion, and still rejects unresolved timed named-zone coordinates. No historical migration edits or new table/column are required. The new PostgreSQL regression is `test_monthly_all_day_event_following_edit_resolves_midnight_and_preserves_local_first` in `test_recurring_series_life_area.py`. Owner-local DB integration and browser acceptance are pending.

---

# Timeline / Temporal-Operational — Candidate Database Overlay

**Local `_165` structural series policy candidate (2026-10-22, unverified):**
two new append-only tables record a complete Activity/Event structure snapshot
for an accepted replacement Recurrence state and the supersession of clean
future Occurrence plans. Five owner-scoped SECURITY DEFINER capabilities write,
read or project those records. The intended catalog is
`240|5|248|104|492|428|600`. The older materialized Occurrence, Activity,
Schedule and factual graphs remain in canonical history; the Timeline
projection excludes a superseded clean plan. This does not yet implement the
atomic full-series acceptance or its UI. PostgreSQL catalog, migration and
rollback tests are pending.

**User-local `_142` proof (2026-10-11):** Complete gate passed 19/20 PostgreSQL cases; the only failing exact-catalog test had an outdated completed-stage literal. At `f497cb0b` the user reran that specific test: **1 passed in 24.59s**. Cumulative technical proof verifies the unchanged `238|5|228|103|486|421|596` catalog and past-review function; this does not establish running-app acceptance.

**Current candidate `_142` (2026-10-11):** forward `CREATE OR REPLACE` of `list_self_resolution_queue(uuid,text)` adds owner-scoped grouped past Activity review. A passed Activity interval without real Session qualifies for explicit Reality review only if `review_on_end` or `auto_confirm_outcome` was selected; a pending Objective qualifies independently. Neither time passage nor this read creates Session/Actual/ObjectiveResult. Existing function signature and catalog topology remain `238|5|228|103|486|421|596`; the user-local migration, functional tests and catalog gate passed cumulatively. Real-app acceptance remains open.

**Cross-layer architecture reconciliation (2026-10-11):** The current Domain authority `../domain/decisions/activity-session-live-timeline-v1.md` §8 is represented by the additive Logical overlay `../logical-model/slices/b14-session-objective-home-workspace-2026-10-11.md` and the Physical overlay `../physical-model/b14-session-objective-home-workspace-2026-10-11.md`. The accepted PM-12/Whole Logical baselines and protected-main PostgreSQL reference remain frozen; this file, `dictionary/scope.json`, migrations/ORM and user-local catalog tests own the **candidate-branch** current materialization. No new migration or schema change was made during this documentation reconciliation.

## CURRENT: B14 Home workspace + optional main / independent child Session — 2026-10-10

**Technically verified forward migration head (user-local cumulative green checks):** `20261010_141`. Exact intended Dictionary/SQLAlchemy/Alembic topology: **238 tables | 5 views | 228 routines | 103 triggers | 486 physical indexes | 421 FKs | 596 CHECK**. User-local PostgreSQL tests for `_139`–`_141` passed in the repair series, including 14 functional cases and final exact catalog verification (`1 passed`); the earlier `_138` gate remains separate historic evidence.

- `_139`: `temporal_objective_input_draft` with a FK to canonical Objective, owner-only staged JSON value (not Observation), CAS/replay and explicit confirm capability atomically calling the existing canonical `record_self_temporal_objective_result` before saving the confirmation receipt. No direct runtime table DML; confirmed receipt persists for retry replay.
- `_140`: read-only bounded `list_self_home_finished_work` (real Session ends + explicitly occurred Actuals) and `list_self_home_objective_work` (unobserved Objective identities with provisional input metadata). Neither creates completion from clock passage; each query accepts a hard 1–100 result cap.
- `_141`: trusted `start_self_session_for_planned` clone, **not executable by PUBLIC or dante_runtime**, called only inside `start_self_planned_activity_session` after owner/provenance verification. The generic `start_self_session` still enforces Activity `live` capture policy. The planned wrapper requires a running main only when that main mode is enabled; the desk admits independently timed/untimed planned rows even when generic Activity capture is disabled. Existing canonical B08 timing/identity/operation contracts preserved. No new Session table.

Product authority: `docs/domain/decisions/activity-session-live-timeline-v1.md`. Focused, consolidated user-local gate: `tooling/verify-b14-session-home-workspace-local.sh`. No CI or reset/clean. Database candidate is now technically verified by the user's cumulative local gate; all 14 generated OpenAPI/Orval files were committed and pushed in `a9a8353a`; actual app visual acceptance is still pending.

## Historical _138 Session technical proof checkpoint — 2026-10-10

**Historical Session head:** `20261010_138`; expected Dictionary/catalog topology **237 tables | 5 views | 222 routines | 103 triggers | 484 indexes | 420 FKs | 593 CHECK**. This earlier Session candidate was subsequently user-locally tested and is distinct from protected-main truth.

- `_135` remains the already-proven owner-scoped untimed planned Session start + open panel read.
- `_136` introduces `transition_self_activity_session_group`: owner-only atomic main Pausa/Stop cascade across open internal real Sessions, parent-only Resume, CAS/replay, and a running-main/exact-start admission guard for new planned Session starts.
- `_137` introduces `list_self_activity_session_visuals`: bounded owned historical timing and pause ranges for a single-card Timeline projection that survives Stop/refresh.
- `_138` corrects cascade MaterialState refs to UUIDv7 and allows an explicit Stop of an already paused Session, closing its open pause at the stop instant without an artificial Resume; immutable history/CAS/replay remain enforced.
- **No new tables, Session hierarchy rows, synthetic Schedule or Actual**, and no direct dante_runtime table privileges. Both new capabilities use SECURITY DEFINER and grant only EXECUTE.

**Current product authority:** `docs/domain/decisions/activity-session-live-timeline-v1.md`. **Current frontend contract:** `docs/frontend/home/timeline-session-panel.md`. The updated _141 candidate is unverified; real-app acceptance pending. Historic stage checkpoints below remain evidence of their recorded dates, **not a competing current frontier**.

- **Status:** HISTORICAL OVERLAY CHECKPOINT (2026-10-05); current _138 candidate is above
- **Reconciled:** 2026-10-05
- **Branch:** `feature/timeline-temporal-operational`
- **Protected-main baseline:** `20260906_18` / `89|5|18|77|173|91|272|0|0|0`
- **Historical migration cursor at this checkpoint:** `20261005_106` (subsequently superseded)
- **Historical focused local proof frontier:** `_102` atomic/catalog 9 PostgreSQL tests and B08 minimum 1 test user-reported passed; `_103`–`_106` database gate unreported.
- **Later candidate stages:** `_94`–`_105` include B14/U6 work; `_106` extends `activity_schedule_role` with `interval` without changing table or routine counts. `planned` keeps its future Session meaning. See `../domain/decisions/activity-intervals-and-sessions-v2.md`. Current materialization totals in the Dictionary are unverified for `_106` until the user runs the local database gate.
- **Historical catalog topology:** `_93` / `196|5|155|100|397|344|497|0|0|0`. Current Dictionary counts are in `dictionary/scope.json`; `_106` has not been locally proved.
- **Whole-DB SoR:** `README.md`
- **Machine-readable authority:** `dictionary/`
- **Persistence doctrine:** `../development/backend-cp6-02-postgresql-persistence-constitution.md`
- **Current workstream map:** `../workstreams/timeline-temporal-operational-map.md`

## 1. Authority boundary

This is candidate-branch database truth, not protected-main truth. The authority chain remains:

```text
Product / Domain / Logical / Physical
→ PostgreSQL Persistence Constitution
→ candidate overlay + Dictionary
→ Alembic
→ SQLAlchemy
→ live PostgreSQL
→ direct proof
```

PostgreSQL remains canonical. API/client/frontend/provider/AI are projections and do not create a second truth model.

Published migrations are immutable. Any persistence correction is forward-only.

## 2. Candidate evolution

```text
20260906_18 protected-main baseline
    ↓
20260908_19 B01 Activity
    ↓
20260909_20 → 20260915_26 B02 Schedule
    ↓
20260916_27 → 20260917_29 B03 Event
    ↓
20260918_30 → 20260920_42 B04 Temporal Constraint + Movement Policy
    ↓
20260920_43 → 20260921_48 B05 Product Organization
    ↓
20260921_49 → 20260923_57 B06 Routine / Recurrence / Occurrence
    ↓
20260924_58 → 20260924_65 B08 Session Runtime
    ↓
20260925_66 → 20260925_69 B09 Responsibility / Participation
    ↓
20260925_70 → 20260925_74 B10-A Actual
    ↓
20260925_75 → 20260925_78 B10-B Outcome
    ↓
20260925_79 B10-C Confirmation
    ↓
20260926_80 B10-D Reconciliation
    ↓
20260926_81 B11-A advanced elapsed Recurrence
    ↓
20260927_82 → 20260927_85 B11-B conditional temporal intent/evaluation and forward-only read/qualification repairs
    ↓
20260927_86 B11-C personal Schedule Reminder candidate
    ↓
20260928_87 B13-A Plan work structure candidate
    ↓
20260928_88 B13-A replay projection and catalog check-name repair
    ↓
20260928_89 B13-A replace-current binding qualification
    ↓
20260928_90 B13-B Plan-qualified Dependency (focused PostgreSQL/catalog proven)
    ↓
20260929_91 B13-C Plan Step execution intent
    ↓
20260929_92 B13-C execution-policy CHECK-name repair (focused PostgreSQL/catalog proven)
    ↓
20260929_93 B12-C guarded reviewed candidate admission (focused local proof reported)
```

## 3. Proven frontier and topology discipline

B11-C focused functional persistence frontier is:

```text
Alembic 20260927_86
```

The local PostgreSQL `_86` probe measured the whole-database topology directly:

```text
184|5|144|100|370|323|480|0|0|0
```

At B11-C, Dictionary entries and current-catalog tests targeted `_86`. The first exact gate passed 8 tests and failed 2 on five CHECK names. After those names were aligned to the immutable migrations, both tests advanced to a missing registration of the five existing Outcome Reconciliation SQLAlchemy mappings. Registration at `3fe447af` completed 184 unique mappings; the user-run rerun of both exact catalog tests passed on 2026-09-27. B13-A subsequently advanced the current Dictionary/catalog target to `_89`, verified by its final local suite.

## 4. Permanent persistence boundaries

```text
Schedule != Session != Actual
Session != Actual != Outcome
Actual != Outcome != Confirmation
Confirmation != Reconciliation
current accepted state != latest row
MaterialState != mutable runtime object
idempotency operation receipt != Domain identity
```

`dante.schedule` remains accepted-placement authority. Session timing does not establish Actual. Actual does not establish Outcome. Outcome does not establish Confirmation. Confirmation does not grant reconciliation authority.

## 5. B08 Session persistence remains distinct

B08 reuses the CP6 Session timing substrate:

```text
session
session_timing_state
session_timing_absolute
session_timing_elapsed
session_timing_pause
session_timing_current_history
```

```text
START does not fabricate Schedule
END does not create Actual
END does not create Outcome
pause does not create a new Session
planned Schedule duration != Session active duration
```

## 6. B09 Responsibility / Participation persistence

Typed current relations introduced by B09:

```text
event_expected_participation
activity_responsibility
event_responsibility
```

B09-B guarded mutation keeps raw relation tables out of the runtime mutation surface. B09-C admits self or owner-local registered Person referents without collapsing Person into Account.

```text
Person != Account
Responsibility != Participation
expected Participation != Actual attendance
```

## 7. B10-A Actual — CLOSED / PROVEN

Canonical family:

```text
actual
actual_realization_state
actual_realization_timing
actual_realization_session_basis
actual_realization_current_history
actual_current_realization
actual_realization_operation
facet: actual.realization
```

Exact subject contract:

```text
Activity   → Actual ✅
Event      → Actual ✅
Occurrence → Actual ✅
Routine    → direct Actual ❌
Schedule   → Actual identity ❌
Session    → Actual identity ❌
```

```text
absence of Actual = unknown
realization_occurred=false = known non-realization
Session evidence != Actual identity
current accepted realization != latest row
```

Proven frontier:

```text
20260925_74
159|5|115|93|305|258|435
```

## 8. B10-B Outcome — CLOSED / PROVEN

Canonical family:

```text
outcome
outcome_disposition_state
outcome_disposition_current_history
outcome_disposition_operation
facet: outcome.disposition
```

```text
one stable Outcome per Actual
disposition pinned to exact Actual realization MaterialState
Actual correction does not reinterpret older Outcome disposition
current accepted Outcome state != latest row
```

The initial `_75` vocabulary/result representation is superseded by `_76`–`_78` and must not be reintroduced.

Proven frontier:

```text
20260925_78
163|5|119|93|317|268|440
```

## 9. B10-C Confirmation — CLOSED / PROVEN

Canonical family:

```text
confirmation
confirmation_attestation_state
confirmation_attestation_current_history
confirmation_attestation_operation
facet: confirmation.attestation
```

Stable identity:

```text
(outcome_disposition_material_state_ref, confirmer_person_ref, purpose_code)
```

```text
0..N Confirmation per exact Outcome disposition MaterialState
stance_code is contextual, not confirmed=true
absence of Confirmation != false
Outcome correction does not transfer Confirmation
```

Proven frontier:

```text
20260925_79
167|5|123|93|329|279|446
```

## 10. B10-D Reconciliation — CLOSED / PROVEN

Forward-only revision:

```text
20260926_80
```

Canonical family:

```text
outcome_reconciliation
outcome_reconciliation_state
outcome_reconciliation_evidence
outcome_reconciliation_current_history
outcome_reconciliation_operation
facet: outcome.reconciliation
```

Stable identity:

```text
(outcome_disposition_material_state_ref, purpose_code)
```

Resolver authority:

```text
Outcome owner is the only resolver in B10-D
Confirmation participation does not grant resolution authority
resolved_by_person_ref is state data, not owner identity
```

Exact evidence pinning:

```text
confirmation_ref
confirmation_attestation_material_state_ref
role_code = considered | selected
```

Every evidence state must belong to the exact Outcome disposition MaterialState being reconciled.

```text
Confirmation correction does not reinterpret prior reconciliation
Outcome correction does not transfer reconciliation
reconciliation correction appends a new MaterialState
prior evidence/history remains immutable
expected_material_state_ref guards current-state correction
operation receipt != reconciliation identity
```

Approved action codes:

```text
unresolved
select
accept_multiple
defer
escalate
```

B10-D local persistence/runtime/API proof:

```text
4 passed in 14.94s
```

Final generated/client/web/OpenAPI closure proof:

```text
web typecheck PASS
web controls 6/6 PASS
generated check PASS — 345 files deterministic/current
api-client typecheck PASS
backend B10-D/B10-C/OpenAPI inventory 6/6 PASS in 3.07s
```

Closure evidence: `../workstreams/timeline-temporal-operational-b10-d-closure-2026-09-26.md`.

## 11. B11-A Advanced Recurrence — focused local proof

Revision `_81` extends existing Routine/Event elapsed Recurrence with completion-relative Actual anchors and anchor-stream-relative provenance. It adds typed anchor state/operation relations and guarded generation functions; it does not create a second Recurrence owner, a fake Activity, or an implicit Schedule/Actual. The user reported the focused PostgreSQL/OpenAPI/web/generated-client gates passing. The whole-catalog Dictionary proof was not recorded at `_81`.

## 12. B11-B Conditional Temporal Behavior — focused local proof

Revisions `_82`–`_85` add `conditional_temporal_intent`, `conditional_temporal_evaluation`, `conditional_temporal_operation`, and guarded create/get/find/evaluate functions. `_83`–`_85` are forward-only corrections to published routines, not new Condition identities. Evaluation reads accepted-current Actual and pins the exact Actual MaterialState when known; `allow` never executes an effect. The user-run focused PostgreSQL (4), OpenAPI (6), web (3), generated check (361 files) and client/web typechecks passed; see `../workstreams/timeline-temporal-operational-b11-b-proof-2026-09-27.md`.

## 13. B11-C Reminder — proven frontier

B11-C `_86` adds a stable `schedule_reminder` owner keyed by self Person and Schedule, append-only `schedule_reminder_configuration_state` with shared MaterialState address/current binding, `schedule_reminder_current_history`, and `schedule_reminder_operation` for CAS/idempotency. Guarded PostgreSQL functions resolve self ownership, the accepted exact-start interval (absolute or resolved named-zone), and derived due/disposition. Runtime has execute grants on bounded get/configure functions and no direct table DML. Focused backend (5) and web (16) tests, generation and both typechecks passed locally; the `_86` catalog probe and both exact Dictionary/catalog tests passed with the measured tuple above. This slice creates no delivery job or Actual mutation. Whole B11 is closed with user-reported real-app acceptance.

## 14. B13-A Plan work structure — focused proof closed

Forward-only `_87` reuses the Plan NativeRef identity shell and introduces self ownership, internal Plan-owned Steps, immutable normalized structure revisions, explicit accepted-current binding/history and replay-safe operations. Step order is a presentation sequence, not Dependency. An optional link to an existing self-owned Activity preserves the Activity's separate identity and lifecycle. The runtime has execute grants on four guarded read/write functions and no direct DML grants on the seven new tables.

The `_87` local test reached the expected topology `191|5|148|100|386|334|488|0|0|0` but exposed one replay projection error and eight check identifiers that did not match the Dictionary. `_88` repaired those names and the function; forward-only `_89` qualified an ambiguous `plan_ref` in the replace-current update. Neither changes topology. The final user-run focused PostgreSQL and exact Dictionary/catalog suite passed **9 tests in 24.09s** at `_89`. See `../workstreams/timeline-temporal-operational-b13-a-closure-2026-09-28.md`.

## 15. B13-B Plan-qualified Dependency — CLOSED / PROVEN

Forward-only `_90` introduces five Plan-scoped relation/current/history/operation tables and four guarded capabilities. The relation preserves direction, immutable Step-to-Activity endpoint bindings, explicit dependent admissibility purpose and typed Actual/Outcome qualifier. Current evaluation is derived from accepted Actual/Outcome truth; stale Outcome basis is unknown. An active endpoint guard is added to the existing Plan replacement function; the scoped owner dispatcher is extended to the bounded `plan_dependency` family.

The Dictionary/catalog topology is verified at `_90`: `196|5|152|100|397|344|496|0|0|0`. The user-run focused PostgreSQL capability and exact catalog suite passed **11 tests in 41.75s** on 2026-09-29. `_90` was the B13-B persistence frontier; B13-D remains the whole-B13 integration/acceptance gate.

## 16. B13-C Plan Step execution intent — CLOSED / focused proof

Forward-only `_91` adds four nullable execution-policy columns and one coherent-tuple CHECK to the existing immutable `plan_step_in_state`. It patches guarded `get_self_plan_work` and `replace_self_plan_work` with exact anchors, retaining B13-A ownership/current-history/replay and B13-B active Dependency endpoint protection. The first user-run gate passed 10 of 13 PostgreSQL tests but exposed a duplicate naming-convention prefix on the CHECK and a stale catalog-probe revision assertion. Forward-only `_92` renames the physical CHECK to the Dictionary/ORM identifier; the probe expects `_92`. No table, routine, view, trigger, index or FK is added by the repair. The user-run complete focused PostgreSQL B13-A/B/C and exact catalog suite passed **13 tests in 29.16s** at `_92`, asserting the live schema against the Dictionary, ORM and `196|5|152|100|397|344|497|0|0|0` topology target. B13-C is closed on focused proof. See `../workstreams/timeline-temporal-operational-b13-c-closure-2026-09-29.md`; whole-B13 acceptance remains B13-D.

## B12-C reviewed candidate admission checkpoint

Forward-only `_93` adds three owner-controlled, security-definer functions: an internal current-evidence guard, a self-scoped B04-D request delegate, and a self-scoped B04-D confirmation delegate. The guard serializes Plan/Dependency changes on the Plan row, locks current Policy and relevant Actual/Outcome/Constraint evidence, and checks exact Schedule, Plan Step and evidence state before calling B04-D in the same transaction. No new table, view, index, trigger or constraint is introduced; Dictionary/catalog target is `196|5|155|100|397|344|497|0|0|0`. The user reported a passing focused local PostgreSQL gate (19 tests in 39.83s); the pasted transcript does not echo the exact final file selection. See the qualified closure evidence in `../workstreams/timeline-temporal-operational-b12-c-closure-2026-09-29.md`. See `../workstreams/timeline-temporal-operational-b12-c-implementation-2026-09-29.md`.
# B14-U6 candidate read projection (2026-10-02)

Forward revision `20261002_96` adds only `dante.list_self_resolution_queue(uuid)`.
It exposes current unresolved B10 Reconciliations for self-owned Activity/Event
through a bounded SECURITY DEFINER read. It creates no queue table and does not
infer skipped or failed execution from elapsed Schedule time. This is a candidate
until the user reports the local PostgreSQL gate. The rest of U6 persistence is
not claimed by this revision.

## B14 M1-B recurring edit inventory read (2026-10-08)

Forward-only candidate `20261008_122` adds
`dante.list_self_recurrence_edit_occurrences(uuid,uuid)`: selected
Occurrence ownership through B06 `get_self_occurrence`, all
already-materialized same-source Occurrences (including current
Schedules, skip states and explicit extras), and a hard 10,000 row
cap that **raises** instead of truncating. This is a SECURITY DEFINER
STABLE read, grant-only EXECUTE to `dante_runtime`; no table grants,
no new stored history, no source rewrite. The API is read-only and
marks both its materialized-only coverage and lack of apply authority.
Dictionary/canonical catalog candidate: `231|5|197|103|471|405|572`.
Implementation is not PostgreSQL-proven until the user's local gate;
M1-C atomic CAS/apply remains open.

## B14 M1 _123 scoped occurrence metadata edit (2026-10-08)

New **candidate** forward revision `20261008_123` has one
append-only, owner-keyed `occurrence_profile_edit` ledger table
and five SECURITY DEFINER functions. Owner/Source row locks,
Recurrence-current state row lock, edit CAS revision, idempotent
operation replay, fixed accepted_at and typed Occurrence coordinates
govern the selected anchor and additional future only. Already-past
neighbors never enter effective policy. Accepted Actual and Objective
observations on future materialized instances are conflict guarded;
no historical recorded facts are deleted. Effective Activity metadata
and Event/Activity Timeline titles are derived from the log; new
Routine-derived Activity instances inherit applicable future metadata.
Runtime gets function EXECUTE, no ledger table DML.

Dictionary/canonical catalog target is
`232 tables / 5 views / 202 routines / 103 triggers / 473 indexes /
408 FK / 576 CHECK`, ORM adds one table mapping. Existing
`get_self_activity_profile` function is replaced with the same
return signature and PARALLEL RESTRICTED effective projection.
_123 and client generation/whole user local gate are pending.
Metadata edit semantics are not a license to overwrite other
domain owners' Session, Objective, Schedule, Event agenda or
Reality histories.

## B14 M1 _124 guarded Activity Inspector read (2026-10-08)

_123 local gate showed four B14 Activity profile read/edit
failures because a planner-inlineable LATERAL WHERE guard
did not prevent calling the strict self-Occurrence accessor
with a NULL Occurrence on one-off Activities. The function
correctly rejected missing ownership; the caller was
incorrect. Forward _124 replaces existing
`get_self_activity_profile(uuid,uuid)` with a branch-executed
PL/pgSQL owner read that only invokes the scoped patch
accessor on a real canonical materialized Routine Occurrence.
Returns no row for non-self, missing or retired Activity.
Activity Timeline uses a CASE guard on the analogous path.
No new database objects: physical topology remains
232 tables, 5 views, 202 routines, 103 triggers, 473 indexes,
408 foreign keys, 576 CHECK. Dictionary reflects the
existing profile function language change SQL -> PL/pgSQL.
User-run _124 gate pending. No previous materialized
Occurrence/Actual history changes.

## B14 M2 canonical Objective revision/correction and generated series scope (_125/_126)

_125 adds append-only `temporal_objective_definition_revision` and grants owner-validated SECURITY DEFINER functions for current same-`objective_ref` definition, optimistic-CAS/idempotent revision and corrected-result Observation/Evaluation. New definition re-evaluates existing factual numeric/boolean Observation with the accepted target, appends a new Evaluation only when changed, and preserves the historic observation and previous Evaluation states. Qualitative manual judgments are never invented. Replacing the existing Objective result function ensures subsequent results use the current corrected definition, not an obsolete target.

_126 adds append-only `temporal_objective_series_edit` keyed by immutable materializer template slot and recurrence source revision. Owner/source-lock CAS, acceptance instant and selected-anchor coordinate target the selected generated Objective plus later future; other already-past instances remain unchanged. Overrides, skipped Occurrences, Actual and future Observations are conflict guarded before apply. New instances inherit the accepted definition by effective read. Unlike template definition inheritance, recorded Observation is never propagated to an unobserved future Objective. One-off/individual Objective edit is selected-only, avoiding unsupported implicit lineage. Runtime gets only function EXECUTE, never direct ledger DML. Exact _126 catalog candidate: **234/5/207/103/477/414/586**. Both migrations are forward-only; user-run focused PostgreSQL, canonical Dictionary and Web/API gate PENDING.

## 2026-10-08 — _126 live local catalog gate remains failing

The user's third M2 combined local gate **successfully migrated PostgreSQL through `20261008_125` and `20261008_126`** and ran 20 focused PostgreSQL tests: **16 passed / 4 failed**. One failure is `tests/integration/database/test_database_current_catalog.py::test_current_database_cross_representation_is_exact`; the other three are new Objective correction and Routine/Event recurring series integration tests. Therefore `234 tables / 5 views / 207 routines / 103 triggers / 477 indexes / 414 FK / 586 CHECK` is still an **expected Dictionary topology, not locally confirmed exact parity**. The shared log omitted the failure tracebacks; read the existing full `/tmp/dante-m2-final.2m48YP/POSTGRES.log` before making a schema or Dictionary correction. Ruff I001 for the Objective ORM import block was corrected separately in GitHub `1ff3e500` and awaits local confirmation. API generation, deterministic generated-source check, both TypeScript typechecks and Vitest all passed, with generated source still local/unpublished. Do not add arbitrary forward migrations, relax owner/CAS invariants or declare `_126` catalog verified without the complete exact mismatch report.

## 2026-10-08 — M2 third PostgreSQL failure forensics and four-source fixes

The user supplied the **full `FAILURES` section** from `/tmp/dante-m2-final.2m48YP/POSTGRES.log`. Concrete root causes were confirmed, rather than guessed:
1. `test_objective_definition_and_result_corrections_are_canonical_without_deletion`: all actual HTTP recording/definition/replay/CAS checks reached their expected status; the last assertion incorrectly expected JSON numeric `6` instead of the contract's Decimal serialization string `"6"`. Test now uses `Decimal(str(...))`. The same test's subsequent internal-audit query was also preemptively repaired to use the **isolated test administrator**; `dante_runtime` must not gain raw Observation/Evaluation table SELECT.
2. `test_generated_routine_objective_scope_selected_past_and_later_future`: test setup generated a `floating_local` recurrence, but the real recurring-Activity template materializer requires an actual `named_zone` wall time and zone. Test now uses a named-zone daily recurrence (`Europe/Rome`, explicit DST policies); production materializer unchanged.
3. `test_generated_event_objectives_share_future_scope_without_copying_results`: the test attempted direct SELECT on `dante.temporal_objective` under `dante_runtime` and correctly received `InsufficientPrivilege`. Both Event and Routine tests now read **replayable B06 checkpoint identities**, linked Activity refs via `dante.list_self_routine_occurrence_activities`, and Objective refs through `dante.list_self_temporal_objectives`. Removed all raw protected-table SELECTs from the routine/event Objective-scope test; production owner ACL unchanged.
4. `test_current_database_cross_representation_is_exact`: the final ORM registry count assertion still expected 232 tables even though mapping, dictionary and live catalog all enumerate **234**. Changed only stale test literal to 234.

All fixes committed/pushed on `feature/timeline-temporal-operational` (not CI): `fae4dcbf`, `b72d7f2b`, `470fde9d`, `61dd6913`, `b5c55489`. Post-edit branch readback verified single Objective mapping classes, correct fingerprints, no test table-policy bypass, and all four corrections. **These edits have not yet been subjected to the next user-run local gate; M2 is NOT closed.** DB expected revision `20261008_126` and topology `234/5/207/103/477/414/586` remain unchanged; no speculative migrations and no role grants. Rerun the whole focused Ruff + PostgreSQL/catalog + generated API/check + API/Web TS typechecks + Vitest gate once. If green, stage and publish only deterministic generated client files, then record M2 closure. M3/M4/M5/B15 remain open.

## 2026-10-08 — M2 _126 Dictionary and PostgreSQL exact-catalog gate GREEN

Supersedes the earlier `_126 live local catalog gate remains failing` status (retained as historical investigation). User local consolidated M2 gate after pulling `b1599c19` reported `POSTGRES=0` and all syntax/Ruff/generated/API-client/web/Vitest checks `=0`. The focused suite includes `test_current_catalog.py` and `test_database_current_catalog.py`, which no longer fail after the corrected ORM count expectation and ownership-respecting test setups. Therefore the **focused exact-catalog verification passed** for revision `20261008_126`, expected physical topology `234 tables / 5 views / 207 routines / 103 triggers / 477 indexes / 414 FKs / 586 CHECK`. Objective correction/series append-only history and callable self-scope remain intact; no runtime raw-table grants or schema workaround was added. Canonical API client generated deterministically and successfully pushed in `09dc26f9`. Do not misstate this as independent full B15 database/security or real-app proof. M3 must inspect existing B08 Session / B05 Life Area / Schedule and Reminder owners before any forward migration; no new schema solely to mirror already-existing capabilities.

## 2026-10-08 — M3 post-create Activity residual edit candidate on _127

**CURRENT STATUS: IMPLEMENTED CANDIDATE; THE USER HAS NOT RUN THE _127 LOCAL GATE.** Do not call M3 proven or B14/B15 closed. Following M2 user-green gate and generated publication `09dc26f9`, forward-only `20261008_127` adds three post-create behaviors:
- Actor-local Activity **and Event primary Life Area explicit unassignment**: four existing `life_area_ref` columns (current row + immutable operation receipts) accept NULL. The existing guarded assign functions retain self ownership, expected-revision CAS, durable operation receipt, replay/reuse rejection and monotonic revision after unassignment/reassignment; `list_self_unassigned_life_area_items` now recognizes explicitly null assignments. API/request/response/ORM, Activity editor and remote source accept NULL. No fake Life Area is created and no row deletion resets revision.
- Existing **planned Activity Session display name** can be revised through the same `activity_schedule_role` Schedule identity, using a new self-scoped `revise_self_planned_session_name` function (expected-name compare, idempotent same-target replay, validation, actor-ownership and retired guard). This is **presentation metadata**, not actual Session timing or schedule-history mutation. API, remote client, Activity editor and tests added; no history of prior *label values* is modeled in this candidate, so do not misrepresent it as a full append-only label ledger or a recurring template-wide edit.
- **Activity retirement historical-truth veto**: the existing guarded `retire_self_activity` function now rejects deletion/retirement whenever a Session (even ended), accepted Actual or recorded Objective observation/evaluation exists. The existing open-Session veto and retirement operation replay remain. Inspector explains the restriction and shows a conflict for recorded truth. Corrections to historical data continue through their own domain-owned edit endpoints.

Candidate DB topology `234 tables / 5 views / 208 routines / 103 triggers / 477 indexes / 414 FKs / 586 CHECK` at `20261008_127`; ORM, Dictionary entries, scope and exact catalog test expectations updated. The additional routine is the planned label capability; nullable columns create no new tables/constraints. Backend PostgreSQL test `test_b14_m3_residual_editor.py` checks Life Area null CAS/replay/actor isolation, Event parity, planned Schedule identity and recorded Session retirement veto; focused Web remote-contract regression added.

**Outstanding verification and scope:** no automated _127 proof yet; migrations/DB exact catalog, legacy B05/B14 and M2 regression, API generation/determinism, Web/API-client typecheck and Vitest must pass on the user local worktree before publishing canonical generated files. Remaining broad M3 questions include recurrence-template propagation for domain-owned Session name/Life Area, non-supported temporal-form UX and acceptance of historical label edits; do not claim these solved by selected-only mutations. Preserve `Solo questa`/`Questa e le prossime` for supported recurring edits with clicked included. After honest M3 gating/reconciliation, M4 faithful Activity/Event Duplica and Event Inspector and M5/B15 full product acceptance remain. No GitHub Actions or CI.

## 2026-10-08 14:42 — M3 second local gate: 21 PASS / 5 FAIL (repairs pending user verification)

The user pulled `c7206a10` and executed the M3 combined recheck; `RUFF=1` (test import ordering), `POSTGRES=1` with **21 passed, 5 failed**, while `GENERATE`, `GENERATED_CHECK`, `API_TYPECHECK`, `WEB_TYPECHECK` and `VITEST` were previously green. The failed tests were M3 Activity null Life Area, M3 Event null Life Area, legacy B05 primary reassignment, M2 Event Objective definition (which uses a scheduled Event with an assigned Life Area), and exact database cross-representation catalog. The displayed log was only `tail -n 100`, so full individual test tracebacks were not included; log path on user's WSL: `/tmp/dante-m3-recheck.LM4nCX/POSTGRES.log`.

Code review established that `20261008_127`'s `assign_self_{activity,event}_life_area` functions used unqualified `WHERE life_area_ref=requested_life_area_ref` although `life_area_ref` is also a PL/pgSQL output variable under `#variable_conflict error`. The new SQL now explicitly uses `target.life_area_ref`, `target.self_person_ref`, `target.archived` (commit `39e11193`). The B05 legacy and M2 scheduled Event tests both call these replacement Life Area functions, explaining their shared likely failure path. Ruff import placement corrected in `test_b14_m3_residual_editor.py` (commit `7ad57b87`). Exact-catalog test stale values were updated to **208 routines**, **447 standalone entries**, and to expect `B14-M3-RESIDUAL-EDITOR` in completed stages (commit `56a6e4de`). The physical topology expected remains **234 tables / 5 views / 208 routines / 103 triggers / 477 indexes / 414 FKs / 586 CHECK**.

**Latest state: _127 M3 implementation candidate, NOT verified green.** Recheck focused Ruff and PostgreSQL, then the full local gate before generated-client publication. User's uncommitted OpenAPI/Orval outputs must be preserved (do not reset/overwrite manually); no Actions or CI. If additional failure remains, collect complete pytest failure traceback rather than another `tail -n 100` summary. M1/M2 remain closed and published; M4/M5/B15 still open.

## 2026-10-08 — _127 canonical catalogue green on M3 user-local focused gate

The prior `21 PASS / 5 FAIL` record is historical only. User reran the consolidated complete M3 WSL gate after pulling `d09af8a0`: `SYNTAX=0 RUFF=0 POSTGRES=0 GENERATE=0 GENERATED_CHECK=0 API_TYPECHECK=0 WEB_TYPECHECK=0 VITEST=0`, and published the generated client in `6fdda05f` (`PUBLISH_EXIT=0`). The PostgreSQL suite includes the exact `test_current_catalog.py` and `test_database_current_catalog.py` checks and legacy B05 / B14 / M2 regressions. Thus revision `20261008_127` **passes focused exact DB catalog** at expected 234 tables / 5 views / 208 routines / 103 triggers / 477 indexes / 414 FK / 586 CHECK (standalone 447). The new nullable Life Area has owner/CAS/idempotent receipt semantics; planned Session name change preserves Schedule identity; retiring an Activity refuses already recorded truth. **No claim of independent B15/full production DB review or broad recurring-template inherited field acceptance.**

## 2026-10-08 — M3-B owner-domain scope integrity candidate (no migration)

After M3-A user-green `_127` gate and published generated client `6fdda05f`, M3-B review of the actual Domain/Logical/Physical contracts, `routine_occurrence_materialization.py`, M1 `_123` and M2 `_126` established **no canonical following-series policy for Life Area or planned Session labels**. Routine materializer reads the owner's Life Area from `list_self_routines`; planned Session labels are copied from `routine_occurrence_policy.activity_template.planned_slices[].name`. Following edits cannot be safely implemented as a loop over already materialized Activity/Schedule rows: that misses future checkpoint instances and breaks owner/source CAS and historical exceptions. Routine/Event source semantics differ; do not imply parity without proof. The detailed negative-scope acceptance plan is in `docs/workstreams/timeline-temporal-operational-m3-b-owner-scope-2026-10-08.md`.

**Implemented on GitHub, newly UNTESTED:** the Activity editor now treats pending planned Session names as dirty and blocks general save and replan preview/apply until individually saved; after successful replanning it rebuilds the planned-name baseline. The recurring scope controls are visible even for Life Area/name-only drafts but disable `Questa e le prossime` when there is no supported metadata change, with explicit owner-domain-only guidance. Unsupported temporal Schedule forms are left untouched, with a non-conversion explanation. The remote Activity Inspector displays the recorded-truth retirement veto specifically instead of a generic stale conflict. Focused Vitest cases were added for draft loss, replan coexistence, recurring Life Area and Session name scopes, unsupported absolute temporal form, and retirement error/invalidation.

**State:** M3-A remains technically green; **M3-B candidate UI/guard implementation needs a fresh user-local Web typecheck and focused Vitest gate**. M3-B following-source implementation remains open: a new source policy must protect original selected Occurrence, future not-yet-generated occurrences, stable planned-template slot identity, independent per-instance edits, skip/Actual/recorded Session/Observation, owner and recurrence CAS; no such source policy is claimed or silently emulated. No new migrations or Dictionary topology changes: still `20261008_127` and `234/5/208/103/477/414/586`. M4/M5/B15 remain open. No GitHub Actions/CI; user runs local gate.

## 2026-10-08 — M3-B UI/negative-scope guard subvertical locally GREEN

**Latest acceptance supersedes earlier M3-B "pending Web recheck" entries.** The user pulled `b03d8aa4` into WSL `~/projects/dante` and ran the focused Web recheck: `WEB_TYPECHECK=0`, `VITEST=0`, 4 test files / **36 tests passed** (Activity Inspector UI 23, Remote Inspector 3, Remote Activity Settings 7, Remote Recurring Profile 3). Log directory `/tmp/dante-m3b-web-final.L8HfvO`. The preceding combined M3-B gate had already passed `SYNTAX=0`, `RUFF=0`, `POSTGRES=0` (including the new negative future-checkpoint Routine test and prior M3-A/M2 regression), `GENERATED_CHECK=0`, `API_TYPECHECK=0`; after these, **all bounded M3-B guard checks are proven green locally**. No schema/client change after the original backend green run; final Web fix was test-only `23daae86`. No new API generation or client publication required.

**CLOSED as bounded technical work:** M3-B editor safeguards, explicit individual-only mode, unsaved planned-name replan/save protection, truthful incompatible temporal-form UI, recorded-fact retirement reporting, and negative no-implicit-following provenance proof. **NOT CLOSED:** M3 following-source policy for optional Life Area or planned Session names of recurrence-derived Activity/Event Occurrences. `Questa e le prossime` remains explicitly disabled for these owner-domain fields. Future and already materialized later instances require an owner-authoritative policy, source CAS, immutable operation replay and template slot provenance. M1, M2 and M3-A remain green; broader M3 open. M4 (Event Inspector / faithful Activity/Event duplication), M5 product UI acceptance and B15 closure open. Next work: read actual Routine/Event Domain/Logical/Physical and M1/M2 source policy implementations and implement bounded canonical source policy, then one user-local gate. No CI/Actions.

## 2026-10-08 — M4 whole-block candidate assembled; ONE user-local gate outstanding

The M4 Event post-create edit/duplicate vertical is assembled on the GitHub branch. This entry **supersedes the earlier incomplete-M4 candidate cursor**; no local tests are claimed for the newly added code. New canonical `20261008_128_b14_m4_event_profile.py` (only one Alembic `_128` revision) owns immutable Event metadata revision history, actor/CAS/replay, with an explicit no-unscoped-recurring-source edit veto. The Event read exposes a canonical profile revision. `event_api.py` accepts guarded Event metadata edits. Event Inspector now supports metadata Title/Description/Location/Color, existing B03 Agenda, B05 Life Area and B09 Participation owners without forging replacements for them. One new integration test `test_b14_m4_event_profile.py` covers owner, CAS, replay, history and current read.

Event Duplica uses canonical persisted Schedule placement and per-Event details, Life Area and expected participants. The Event DST disambiguation now retains the resolved earlier/later fold; cross-fold, invalid clock precision and absolute forms without faithful Create representation are rejected, never silently normalized. A new owner-scoped `remote-event-recurrence-guard.ts` checks the authoritative Event Recurrence before Duplicate, and explicitly blocks unfaithful template-to-one-off conversion; unresolved participants likewise block. Activity Duplica checks authoritative persisted child count and occurrence provenance, not just displayed subitems, and refuses structures/series that cannot be fully reconstructed, preserving all existing Actual/Observation/Evaluation/Session history. These refusals are **known capability limits**, not claims of full copying of complex trees or series.

**Canonical DB target _128:** 235 tables, 5 views, 210 routines, 103 triggers, 479 indexes, 416 FKs, 587 CHECK. Dictionary scope/routine/table and exact current catalog expectations are updated. Backend+Web tests added/extended; OpenAPI/Orval generation for the new Event profile endpoint still needs publication from user-local checkout, not a manually authored generated client.

**Single consolidated verification:** user runs `bash tooling/verify-b14-m4-local.sh` in `~/projects/dante`, with PostgreSQL, Ruff, unit, API export/client determinism, TS and relevant Vitest. Logs and concise result codes remain visible; the script conditionally publishes **only** verified generated client files after all gates pass, with no CI/Actions. If red, fix all real failures before another whole-block gate; no micro-gates. M4 is **candidate / awaiting this one local gate**, not green. Then perform M5/B15 real-UI click-through; the separate M3 global `Questa e le prossime` owner-source policy for Life Area and planned Session labels remains an explicit B14 parity debt before B15. No misleading "fully complete" claim.


## 2026-10-09 — M5 Objective editor one-save candidate; local verification required

The user requested direct editing of existing Objectives by expanding their row, a single **Salva modifiche** after adding/changing/removing Objectives (no intermediate confirmation), and an **×** removal affordance per row. The branch candidate implements these in `apps/web/src/features/home/ui/timeline/activity-objective-row.tsx`, `activity-edit-panel.tsx` and their style/tests. The previously separate Objective definition actions were folded into Activity Edit submit. Draft additions have no server side effects until the final Save; removal is staged and undoable. Recorded-result correction remains a separate factual-history operation and was not silently rewritten as a definition edit.

The new **Objective-only** `PUT /api/v1/temporal/activities/{subject_ref}/objective-edits` API uses a *single SERIALIZABLE database transaction* to apply all newly authored, revised and retired Objective definitions. It uses existing owner-scoped Objective create/revision/source-policy functions; the new forward-only `20261009_133_b14_objective_retirement.py` adds a retirement tombstone and an owner-scoped function with definition CAS, replay and veto of any recorded Observation/Evaluation or template-generated recurring Objective. Retired Objectives remain in historical storage, but active read/definition capabilities no longer return them. The database Dictionary, SQLAlchemy mapping and exact-catalog expectations have been reconciled to `20261009_133`: **236 tables / 5 views / 215 routines / 103 triggers / 482 indexes / 420 FKs / 589 CHECK**, standalone **456**. New Objective batch command and precise veto response are in `reality_objective_api.py`.

The remote Web Objective batch call has a bounded 20s timeout, stable per-row operation IDs and retained CAS basis for retries. The general Activity Save visually drives the Objective batch without extra buttons. **Important domain boundary:** the batch is atomic *among Objective changes*; other domain-owned edits on the same Activity continue using their established guarded commands and are **not a single cross-domain database transaction**. Do not claim a global atomic Activity save. Unsupported source-wide deletion is refused, and a recorded Objective cannot be erased. Existing selected/following Objective definition scopes remain available only with verified template provenance; the unrelated Life Area/planned Session following-source parity debt remains open.

**Current status: CODE/TEST/DOCUMENTATION CANDIDATE ONLY; ZERO NEW USER-LOCAL PROOF.** The preceding `_132` M5 PostgreSQL selection passed **26/26** in the user's WSL, but this new `_133` candidate is not covered by those 26 tests. Run **one complete local gate** via `bash tooling/verify-b14-m5-objectives-local.sh` on `~/projects/dante` (Ruff, syntax, PostgreSQL new Objective batch/history and existing regression/catalog, deterministic generated API, API/Web typechecks and focused Vitest). The script does not commit/push and does not trigger CI/Actions. A new OpenAPI/Orval client artifact is expected from `pnpm api:generate` and must be published only after a green gate; never hand-edit generated files. Follow with real-app visual/keyboard acceptance including the earlier Objective white-page report. Neither M5 nor B15 is closed.


### 2026-10-09 — B14 Draft Vault («Bozze») whole-block implementation CANDIDATE

User-approved product shift: retire “Da collocare” as an *authoring choice*; introduce an actor-owned inert Draft Vault for possible future Activity and Event, with full Quick/Advanced Create field snapshots (including uncommitted Session/Objectives/recurrence settings). `Salva bozza` beside `Aggiungi` in both Create surfaces; discard dialog now offers Save draft. Explicit Add authors accepted subject through the existing path; the original draft is removed only after success. Resume and Duplicate reopen the same Create editor; Delete removes inert snapshot. Drafts do **not** establish Activity/Event/Schedule/Session/Actual/reminders or recurrence: see `docs/domain/concepts/draft-vault.md`.

New *forward-only* PostgreSQL `20261009_134` adds `dante.temporal_draft_vault` owner-only table and 3 SECURITY DEFINER CAS/replay/list/delete functions with dante_runtime EXECUTE but no direct table privileges. New `/api/v1/temporal/drafts` authenticated API, TypeScript remote source, Home vault panel, Create integration and tests. Updated Dictionary/SQLAlchemy/catalog to **candidate 237 tables, 5 views, 218 routines, 103 triggers, 484 indexes, 420 FKs, 593 CHECK constraints** (new table + 3 funcs + 1 PK index + 4 CHECK). **Counts are expectations, not user-proven until PostgreSQL gate.** OpenAPI/Orval generated API client files must be published separately after deterministic generation. Local full affected gate scripted in `tooling/verify-b14-draft-vault-local.sh`, no CI or automatic push.

**Historical protection and gaps, explicitly OPEN:** the old planning tray holds *real* canonical unplaced/postponed Activity/Event identities. These remain distinct legacy canonical records, not silently moved or deleted as drafts; the vault exposes an explicit **Gestisci elementi già creati** handoff to the unchanged B01 placement/replan controls under a separately titled **Elementi già creati** panel (its old trigger is hidden). Inspector “Sposta in Bozze” for Activity uses existing canonical retirement guard, preserving history; moving real Event is **not yet supported** because Event has no matching safe retirement capability, so the Event Inspector visibly says “Copia in Bozze” and keeps the original. Do not treat this as Move or mark the full legacy transition accepted. Full Event move needs explicit follow-up owner-retirement capability without corrupting accepted facts. User visual and end-to-end acceptance remains **NOT VERIFIED**, including real app, keyboard interactions, and previous M5 regression checks. No new Timer/Alarm operational functionality. Avoid claiming B14/B15 or Bozze closed.

**User workflow:** Assistant writes and updates `feature/timeline-temporal-operational`; user performs explicitly displayed `git pull --ff-only origin feature/timeline-temporal-operational` in WSL. User runs a SINGLE COMPLETE local gate; do not request CI. User is not asked to push source changes except genuinely local generated OpenAPI artifacts that cannot be read by the connector.
## 2026-11-04 candidate: one-off Event Objective retirement

`20261104_167` replaces the owner-scoped retirement function from `_166`
without changing its signature or catalog counts. It admits one-off Event
Objectives with the existing expected-definition revision, exact-operation
replay, historical-result veto and owner guard. Recurring Event sources are
explicitly refused; their selected Occurrence and following-scope edits need
their own atomic policy. Activity local exceptions retain the `_166` source
lock and binding check. The Event PostgreSQL regression lives beside the Event
profile integration test. Migration, runtime ACL, catalog and regression
verification passed **5/5** in the user's local PostgreSQL selection on
`5c43af2d`, including the fresh head and exact catalog. This is focused
evidence, not the full gate.

## 2026-11-05 candidate: selected Event Occurrence aggregate

`20261105_168` extends the existing owner-scoped `only_this` Occurrence
profile revision with an `event_local` JSONB field. It contains the selected
Event's complete Agenda, Life Area reference and expected participants. The
original series source and governing policy remain unchanged; effective
Occurrence reads overlay only the selected local structure. The same
serializable API transaction revises its canonical Schedule, Reminder,
Reality policy and Occurrence Objectives. The profile revision is the CAS and
exact-operation replay boundary; rejected downstream work rolls back the
revision. The existing protection function identifies the local profile
revision as a future-series exception. The retirement routine now supports
an unobserved owned Occurrence Objective under the same recorded-result veto.
No new table or routine signature is introduced. Owner PostgreSQL and full
catalog checks are **NOT_RUN**; the user runs the test gate.

`20261105_169` corrects the selected Event Schedule identity check. The
retired `list_self_event_timeline_schedules` call found by the user's
PostgreSQL run is replaced with a dedicated owner-scoped boolean capability
for one exact Occurrence and Schedule. It does not truncate a 1,000-row list
or grant direct Schedule table access to the runtime role. The additional
routine changes the candidate topology to **240 tables / 5 views / 249
routines / 104 triggers / 492 indexes / 428 FKs / 600 CHECK**. Migration and
runtime behavior of `_169` remain unverified until the owner's rerun.

`20261106_170` extends the existing explicit Schedule placement lock to
self-owned Event Schedules and Occurrence Schedules sourced from self-owned
Events. Read/write owner checks stay in SECURITY DEFINER functions, and the
existing Schedule revision trigger continues to block movement while locked.
The functions are replaced in a forward revision without changing their
signatures, grants or catalog counts. The owner's PostgreSQL and real-app
verification are pending.

`20261106_171` introduced the owner-scoped `event_recurring_seed` association;
`20261107_172` binds the unchanged physical Event to its canonical first
generated Occurrence. The first Event retains its Schedule and ordinary local
Edit capability, while the recurring source has no direct Schedule. Timeline
shows the original card once and later materializes following Occurrences.
`20261107_174`–`_175` guard and inventory the automatic repair of proven
legacy first-instance exclusions; `_176` extends hard deletion to the physical
first Event; `_177` renames the legacy-proof CHECK to its Dictionary/ORM name
without changing rows. The bind/read capabilities remain SECURITY DEFINER;
direct runtime table access remains denied. Activity conversion binds the
existing Activity to the first generated Routine Occurrence in one transaction,
preserving its identity and Schedule.
Current catalog candidate: **241 tables / 5 views / 251 routines / 104 triggers /
494 indexes / 431 FKs / 600 CHECK**. PostgreSQL proof remains pending.
