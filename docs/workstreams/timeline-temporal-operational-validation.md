# Timeline · validation evidence

**Historical evidence only.** Use the [functional reference](../frontend/home/timeline.md)
for current behavior, the [API catalog](../architecture/temporal-api.md) for dispatch
boundaries and the [ledger](timeline-temporal-operational-map.md) for later validation.
This is the consolidated record of the early delivery milestones. It does not report
a merge or a single current acceptance run. Original filenames, branch instructions,
NEXT labels, counts and paths in the dated extracts refer to their source snapshots.
Never run a historical command without checking current tooling.

## Reading the evidence

| Question | Evidence |
| --- | --- |
| What was scheduled and what did users see? | B02–B03 cover Schedule and Event. B04 adds constraints and movement. B05 covers areas and tags. B06 covers sources, rules and occurrences. |
| Who was responsible, and what actually happened? | B09 separates responsibility and participation. B10 records Actual, Outcome, Confirmation and Reconciliation separately. |
| How did planning evolve? | B11 covers advanced recurrence, conditions and reminders. B12 and B13 cover replanning, conflicts, structure and dependencies. |
| Which UI decisions survived? | B14 U2 is below. For U3 onward use the decision routes below and the later [browser evidence](timeline-temporal-operational-map.md#b155-timeline-browser-progress). |

## Decision and diagnostic sources

- [U3 source](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-b14-u3-handoff-2026-10-01.md) recorded the focused `779fa723` result after fixing the
  Quick versus Advanced timezone control. Keep the shared draft, color selection,
  date-span controls and separate reminder and outcome review. Planning tray checks
  distinguished unplaced Activities, never-placed Events and postponed Events.
  Its manual checklist was a request for review, not evidence that it passed.
- [U5 source](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-b14-u5-handoff-2026-10-02.md) superseded the inference that a time constraint alone
  enables Sessions. Its earlier focused `5e79f556` run predates the final policy.
  Keep explicit capability, independent child truth and separate concepts for Plan
  Step, Activity, Session and Actual. See the [bounded database contract](../database/activity-subactivity-session-contract.md).
- [Early evidence and decisions](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-handoff.md#L4133-L4399) cover B10, B11 and plan structure.
  [October and November records](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-handoff.md#L4400-L5629) preserve UI findings,
  rollout order, failures and the exact recovery commits. [Other dated probes](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-handoff.md#L205-L4132)
  include superseded implementation and acceptance checkpoints. [Closing instructions](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-handoff.md#L1-L204)
  have been superseded by the current ledger and operating manuals. These links pin the
  original text for forensic use. No previous cursor, authorization or pending command
  carries over.
- Keep Person, Account and Actor distinct. A responsibility does not imply participation.
  An expected outcome is not evidence of an observed result. Confirmation conveys no
  blanket authority. Reconciliation preserves earlier evidence. Step order does not
  imply dependency, and decomposition does not impose execution precedence.
  The accepted state comes from the current-state contract rather than row order.
  An operation key is distinct from domain identity. Undo is a new accepted effect.

## Dated records

- [B02](#b02) · Timeline / Temporal-Operational — B02 Schedule Core Closure

- [B03-A](#b03-a) · Timeline / Temporal-Operational — B03-A Closure

- [B03-B](#b03-b) · Timeline / Temporal-Operational — B03-B Closure

- [B03-C](#b03-c) · Timeline / Temporal-Operational — B03-C Closure Record

- [B03-D](#b03-d) · Timeline / Temporal-Operational — B03-D Event Agenda Closure

- [B03-E](#b03-e) · Timeline / Temporal-Operational — B03-E Whole-B03 Closure

- [B04-A](#b04-a) · Timeline / Temporal-Operational — B04-A Temporal Constraint Core Closure

- [B04-B](#b04-b) · Timeline / Temporal-Operational — B04-B Boundary / Deadline Closure

- [B04-C](#b04-c) · Timeline / Temporal-Operational — B04-C Closure Evidence

- [B04-D](#b04-d) · Timeline / Temporal-Operational — B04-D Movement Policy Closure

- [B04-E](#b04-e) · Timeline / Temporal-Operational — B04-E Closure

- [B04-F](#b04-f) · Timeline / Temporal-Operational — B04-F / Whole-B04 Closure

- [B05-A](#b05-a) · B05-A — Life Area catalog closure record

- [B05-B](#b05-b) · B05-B — actor-local primary Life Area assignment closure

- [B05-C](#b05-c) · B05-C — secondary actor-local Tags closure

- [B05-D](#b05-d) · Timeline / Temporal-Operational — B05-D Product Integration Closure

- [B05-E](#b05-e) · Timeline / Temporal-Operational — B05-E Whole-Block Closure

- [B06-A](#b06-a) · Timeline / Temporal-Operational — B06-A Closure

- [B06-B](#b06-b) · Timeline / Temporal-Operational — B06-B Closure

- [B06-C](#b06-c) · Timeline / Temporal-Operational — B06-C Closure

- [B06-D](#b06-d) · Timeline / Temporal-Operational — B06-D Closure

- [B06-E](#b06-e) · Timeline / Temporal-Operational — B06-E Whole-B06 Closure

- [B09-D](#b09-d) · B09-D — Responsibility / Participation whole-block closure record

- [B10-A](#b10-a) · Timeline / Temporal-Operational — B10-A Closure Evidence

- [B10-B](#b10-b) · Timeline / Temporal-Operational — B10-B Outcome closure evidence

- [B10-C](#b10-c) · Timeline / Temporal-Operational — B10-C Confirmation closure evidence

- [B10-D](#b10-d) · Timeline / Temporal-Operational — B10-D closure evidence

- [B10-E](#b10-e) · Timeline / Temporal-Operational — B10-E closure

- [B11-C](#b11-c) · B11-C — Schedule-relative personal Reminder — Technical closure

- [B11](#b11) · B11 — Whole-block closure

- [B11-D](#b11-d) · B11-D — Whole-block automated integration closure

- [B12-A](#b12-a) · B12-A — Current-truth conflict diagnosis — closure

- [B12-B](#b12-b) · B12-B — bounded Plan Step candidate search — closure

- [B12-C](#b12-c) · B12-C — reviewed Plan candidate admission — focused closure

- [B12](#b12) · B12-D and B12 — qualified whole-block closure

- [B13-A](#b13-a) · B13-A — Work Structure Core closure

- [B13-B](#b13-b) · B13-B — Qualified Dependencies closure

- [B13-C](#b13-c) · B13-C — Execution Structure Constraints closure

- [B13-D](#b13-d) · B13-D — Whole-block Integration / Acceptance closure

- [B14-U2](#b14-u2) · B14 + B07 — U2 Quick Authoring Closure

## B02

[Original evidence](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-b02-closure-2026-09-16.md)

### Timeline / Temporal-Operational — B02 Schedule Core Closure

- **Status:** ✅ CLOSED / PROVEN
- **Date:** 2026-09-16
- **Branch:** `feature/timeline-temporal-operational`
- **Scope:** B02 Schedule Core only
- **B03 Event Core:** NOT AUTHORIZED by this closure
- **CI:** not claimed as closure evidence; local/real-stack evidence is the accepted gate for this closure

#### 1. Closure decision

B02 Schedule Core is closed and proven.

This closure does **not** claim that the separate B02-E manual protocol was executed. The user explicitly declined a redundant second manual pass on 2026-09-16 after the already-approved B02 manual acceptance from 2026-09-15. The evidence model is therefore reconciled as follows:

- the approved B02 manual `userTest` A–F from 2026-09-15 remains the manual acceptance evidence for the shared real-product interactions: create/place, governed revision, unschedule, guarded Undo, stale conflict truthfulness, reload persistence and database-failure truthfulness;
- B02-E-specific form completeness and temporal semantics are accepted from the executed automated PostgreSQL/backend/frontend/full-stack evidence below;
- Chromium and Firefox full-stack runs exercise the B02-E implementation against a disposable PostgreSQL 18.6 stack and real FastAPI/web production build;
- no second manual replay is required merely to duplicate already-proven interactions.

This is an explicit closure decision, not a fabricated `B02-E manual PASS`.

#### 2. Semantic boundary preserved

B02 closes with these distinctions intact:

```text
Activity != Schedule
Schedule != Actual
planned != happened
current placement != latest row
unscheduled != deleted
Undo != DB rewind
estimated effort != scheduled duration
floating local != named-zone local != absolute instant
date span != coarse local period
coarse precision != fabricated exact clock time
source wall-clock intent != resolved instant
operation/idempotency identity != Activity/Schedule/MaterialState identity
```

B02 activates Schedule for Activity. It does not authorize Event Core, Routine/Recurrence, Session, Actual or Outcome implementation.

#### 3. Activated Schedule forms

The accepted Schedule placement union is:

```text
date_span
floating_local
named_zone_local
absolute
coarse_local_period
```

Named-zone acceptance retains source wall-clock intent separately from resolved instants and uses explicit `reject / earlier / later` disambiguation. Coarse local periods remain coarse and do not manufacture exact clock boundaries.

#### 4. Database / Dictionary / migration evidence

B02-E closure reconciled Database Dictionary / SQLAlchemy / Alembic through head `20260915_26`.

Final live topology:

```text
tables          96
views            5
routines        28
triggers        78
indexes        191
foreign keys   111
checks         285
types/domains/enums 0
sequences/materialized/partitioned 0
policies         0
```

Executed evidence:

```text
current-catalog + migration PostgreSQL gate    20 / 20 PASS
repository HEAD → base → HEAD round-trip        1 / 1 PASS
Dictionary / SQLAlchemy / Alembic parity        PASS
```

The B02 migration chain remains at `_26`; no migration 27 is part of the final branch state.

#### 5. Backend / PostgreSQL / web evidence

Frozen proven evidence includes:

```text
B02 PostgreSQL proof group             11 PASS / 2 deselected
Backend temporal/API targeted          41 / 41 PASS
Backend full non-PostgreSQL           495 PASS / 188 deselected
Backend Ruff                           PASS
Backend Mypy                           PASS
Web B02-E3 targeted                   104 / 104 PASS
Web helper                              5 / 5 PASS
Web full regression                   717 / 717 PASS
TypeScript typecheck                   PASS
ESLint                                 PASS
generated:check                        PASS
```

Cross-command Activity idempotency reuse is fail-closed and classified as `ActivityOperationIdReuseError`; operation identity does not become Activity or Schedule identity.

#### 6. Real full-stack E2E evidence

The final B02-E full-stack spec is:

```text
apps/web/e2e/auth/temporal-b02-schedule-forms.spec.ts
```

It runs against the real auth stack, production web build, FastAPI and disposable PostgreSQL 18.6.

Final executed results on 2026-09-16:

```text
Chromium    2 / 2 PASS
Firefox     2 / 2 PASS
```

The governed-loop scenario proves:

```text
create unplaced Activity
→ real Planning Tray membership
→ establish accepted Schedule
→ exact move/revision
→ cross-form revision to coarse_local_period
→ unschedule
→ guarded Undo
→ canonical reload
→ same Schedule identity + monotonic current MaterialState
```

The form-completeness scenario proves product-exposed:

```text
date_span
coarse_local_period
named_zone_local
```

through create and canonical reload. Absolute form remains API/runtime/read-model evidence rather than a manufactured primary Create UI mode.

#### 7. Manual acceptance evidence reuse

The approved manual protocol remains:

```text
docs/workstreams/timeline-temporal-operational-b02-usertest.md
```

Completed 2026-09-15:

```text
Proof A — create/place same Activity identity + reload          PASS
Proof B — governed revision + reload                           PASS
Proof C — unschedule → Planning Tray + reload                  PASS
Proof D — guarded Undo creates restored current state           PASS
Proof E — stale mutation is rejected without overwrite         PASS
Proof F — real database failure never fakes success             PASS

B02 userTest — APPROVED
```

The later `timeline-temporal-operational-b02-e-usertest.md` remains a protocol artifact, not an executed evidence claim. Its duplicated interaction checks are not rerun for closure; E-specific semantics are covered by the automated and real full-stack evidence recorded here.

#### 8. Product/UI qualification

B02 closure is a semantic, persistence, application and interaction closure. It is **not** an assertion that the current Create/Timeline visual design is final or polished.

UI/visual refinement may be performed later provided it preserves the frozen B02 semantics and interaction contracts. Visual dissatisfaction with the current form layout does not reopen Schedule Core ontology or persistence behavior.

#### 9. Final status

```text
B00 Real Data Spine                    ✅ PROVEN
B01 Activity Core                      ✅ PROVEN
B02-A first scheduled Activity loop    ✅ PROVEN
B02-B Planning Tray → Timeline         ✅ PROVEN
B02-C governed revision                ✅ PROVEN
B02-D unschedule + guarded Undo        ✅ PROVEN
B02-E1 placement union / coarse DDL    ✅ PROVEN
B02-E2 Timeline forms / DST projection ✅ PROVEN
B02-E3 web authoring / rendering       ✅ PROVEN
B02-E4 closure evidence                ✅ PROVEN
B02 Schedule Core                      ✅ CLOSED / PROVEN
B03 Event Core                         ⬜ NOT AUTHORIZED
```

B02 is complete. Any subsequent B03 work requires a separate authorization/pre-scope decision.

## B03-A

[Original evidence](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-b03-a-closure-2026-09-16.md)

### Timeline / Temporal-Operational — B03-A Closure

- **Status:** ✅ CLOSED / PROVEN
- **Date:** 2026-09-16
- **Branch:** `feature/timeline-temporal-operational`
- **Block:** B03 Event Core
- **Slice:** B03-A Event canonical core
- **Alembic head:** `20260916_27`
- **Current topology:** `98|5|29|78|195|115|288|0|0|0`
- **Next slice:** B03-B Shared Schedule + Event Timeline
- **CI:** not launched; not claimed

#### 1. Proven scope

B03-A establishes Event as a real self-owned canonical originating owner without activating Schedule/Event UI behavior early.

Implemented and proven:

```text
dante.event                               existing CP6 Event NativeRef owner
+ event_expectation                       typed Event expectation descriptor
+ event_create_operation                  immutable idempotency receipt
+ create_self_event(...)                  bounded SECURITY DEFINER capability
+ EventExpectationRow                     SQLAlchemy mapping
+ EventCreateOperationRow                 SQLAlchemy mapping
+ TemporalEventApplication                backend application boundary
+ POST /api/v1/temporal/events            governed CreateEvent
+ GET  /api/v1/temporal/events/{event_ref} self-scoped detail
```

Permanent boundaries preserved:

```text
Event != Activity
Event != Schedule
operation_id != Event identity
Person != Account != Principal != Actor
Event title/expectation != generic Event metadata JSON
Event create != Event scheduling
```

No `event_schedule`, generic temporal mega-entity, generic status, recurrence, participants, Session, Actual, Outcome, reminders, provider fields or Agenda persistence were introduced in B03-A.

#### 2. Persistence authority

Forward migration:

```text
20260916_27_b03_event_core.py
Revises: 20260915_26
```

New current objects:

```text
event_expectation
event_create_operation
create_self_event(uuid,text,text,uuid,text)
```

Runtime authority remains bounded:

```text
dante_runtime: SELECT event_expectation
                EXECUTE create_self_event(...)
                no generic INSERT/UPDATE/DELETE on Event persistence
```

The Event create capability atomically establishes:

```text
Event NativeRef
+ native_address(owner_family='event')
+ event_expectation
+ event_create_operation receipt
```

Same self Person + same operation id + same normalized intent replays safely. Same operation id with a changed intent fingerprint rejects instead of overwriting accepted truth.

The introducing migration refuses destructive downgrade once canonical `event_expectation` rows exist.

#### 3. Dictionary / SQLAlchemy / catalog reconciliation

The checked-out candidate state is reconciled at:

```text
Alembic       20260916_27
Tables        98
Views          5
Routines      29
Triggers      78
Indexes       195
Foreign keys  115
CHECKs        288
Types/etc       0
```

Current Dictionary entries include:

```text
tables/event_expectation.json
tables/event_create_operation.json
routines/create_self_event.json
```

`scope.json`, current-catalog tests, SQLAlchemy mappings and Alembic head were advanced in the same B03-A slice.

#### 4. Executed evidence

##### Event core/API proof

Command:

```text
pytest apps/backend/tests/integration/temporal/test_b03_event_core.py -m postgres -q
```

Result:

```text
2 passed
```

Proves:

- canonical UUIDv7 Event identity;
- title persistence/reload;
- idempotent same-intent replay;
- changed-intent operation-id conflict;
- CSRF requirement;
- self-Person isolation/detail visibility;
- no Activity/Event identity collapse.

##### Database reconciliation / migration gate

Combined targeted gate executed:

```text
test_current_catalog.py
test_database_current_catalog.py
test_b03_event_migration.py
test_migrations.py::test_fresh_database_reaches_the_single_repository_head
test_migrations.py::test_repository_head_round_trips_head_base_head
```

Initial result:

```text
10 passed, 1 failed
```

The single failure was a **test-harness privilege defect**, not a product/migration failure: the B03 migration test attempted to read `dante.alembic_version` without entering the same trusted migrator/owner role discipline already used by the canonical migration suite.

The harness was corrected in commit `8dc423adc8f2cf5cf115061192c603d806e923b3` and the failed test was rerun:

```text
1 passed in 7.04s
```

Therefore all targeted B03-A catalog, ACL, migration-head, head→base→head and fail-closed downgrade assertions are green.

#### 5. B03-A exit criteria

```text
EventRef exists canonically                         ✅
self ownership is explicit                         ✅
title survives reload                              ✅
replay same intent is safe                         ✅
changed-intent operation reuse rejects             ✅
CreateEvent is bounded by runtime capability       ✅
Dictionary / SQLAlchemy / Alembic / PG reconcile   ✅
canonical Event blocks destructive downgrade       ✅
Schedule/Activity identity collapse absent         ✅
```

B03-A is therefore **CLOSED / PROVEN**.

#### 6. Explicit non-claims

B03-A does **not** claim:

- Event has a current Schedule;
- Event appears on Timeline;
- Event Create UI is product-active;
- timed/all-day/multi-day Event is implemented;
- postponed/TBD lifecycle is implemented;
- Event Agenda is implemented;
- Event recurrence is implemented;
- provider/participant/Session/Actual/Outcome semantics are implemented;
- CI has passed.

Those remain owned by later B03 slices / later roadmap blocks.

#### 7. Next gate

The next implementation slice is:

```text
B03-B — Shared Schedule + Event Timeline
```

Its job is to prove that the B02 Schedule engine survives a second semantic owner by generalizing typed self-scope from Activity-only to Activity-or-Event, then activating timed/all-day/multi-day Event projection through the shared Schedule owner/current/history machinery.

No B03-C/D/E implementation is authorized by this closure.

## B03-B

[Original evidence](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-b03-b-closure-2026-09-17.md)

### Timeline / Temporal-Operational — B03-B Closure

- **Status:** ✅ CLOSED / PROVEN
- **Date:** 2026-09-17
- **Branch:** `feature/timeline-temporal-operational`
- **Scope:** Shared Schedule + Event Timeline
- **Alembic authority:** `20260917_28`
- **Topology:** `98|5|29|78|195|115|288|0|0|0` (unchanged structurally from `_27`; `_28` replaces governed Schedule routines)
- **Previous slice:** B03-A Event canonical core ✅ CLOSED / PROVEN
- **Next slice:** B03-C Event placement lifecycle ⬜ NEXT / NOT YET AUTHORIZED
- **CI:** not run; CI remains separately authorized

#### 1. Closure invariant

B03-B proves that Event is a second explicit semantic owner of the already-established Schedule capability without creating a parallel temporal engine:

```text
Activity ─┐
          ├── shared ScheduleRef / placement MaterialState / current binding / history
Event ────┘
```

No `event_schedule` table, Event-specific Schedule current/history model, generic temporal mega-owner, or Activity-as-Event shortcut was introduced.

#### 2. Implemented scope

B03-B activates:

```text
typed Schedule self-scope: Activity OR Event
atomic Event + initial Schedule creation
floating-local Event
a named-zone-local Event path with explicit DST disambiguation
all-day/date-span Event
multi-day date-span Event
Activity + Event Timeline discriminated projection
strict API / TypeScript Activity|Event union
frontend Event Timeline hydration
minimal truthful scheduled-Event Create runtime
```

The shared Schedule routines remain the canonical capability family:

```text
establish_self_schedule_placement(...)
revise_self_schedule_placement(...)
unschedule_self_schedule(...)
undo_self_schedule_unschedule_any(...)
```

`_28` generalizes their self-ownership checks through an explicit typed branch:

```text
Activity -> activity_intention.self_person_ref
Event    -> event_expectation.self_person_ref
```

#### 3. Preserved stop lines

B03-B deliberately does not activate:

```text
Event reschedule/postponed/TBD/Undo product lifecycle  -> B03-C
Agenda/internal-part persistence                       -> B03-D
Event recurrence                                       -> B06
Temporal Constraints / movement policy                 -> B04
Life Area / Calendar / Tags                            -> B05
Session/execution                                      -> B08
participants / invitation responses                    -> B09
Actual / Outcome / Confirmation                        -> B10
reminders / conditional policy                         -> B11
provider conferencing / sync                           -> B13
```

Event Timeline projections are readable in B03-B, but Event revision/unschedule UI actions remain intentionally unavailable until B03-C. Activity lifecycle actions remain intact.

#### 4. PostgreSQL / API proof

The targeted PostgreSQL/API gate initially executed 22 selected tests. Result:

```text
18 PASS
4 FAIL
```

All four failures reduced to one `_28` regression: the redefined `unschedule_self_schedule(...)` had lost B02 PL/pgSQL strict disambiguation, producing ambiguous `schedule_ref` references and breaking the historical downgrade round-trip contract.

The migration was corrected in:

```text
af16b700  fix(temporal): preserve B02 PL/pgSQL disambiguation in B03 shared schedule
```

The exact four previously failing proofs were rerun after the fix:

```text
4 passed in 12.10s
```

Those four cover:

- B02 all-form establish/revise/unschedule/Undo regression;
- B02 unschedule/Undo regression;
- Alembic head -> base -> head round-trip;
- preservation of the B02 PL/pgSQL hardening through `_28`.

The already-green portion of the original targeted gate covered B03 Event core, B03-B Event+Schedule/Timeline behavior, catalog/current-catalog authority, `_27`/`_28` migration guards and fresh-head migration proof.

B03-B PostgreSQL/API semantics include:

- floating-local Event;
- named-zone Event with source wall clock + resolved instants;
- single-day date-span Event;
- multi-day date-span Event;
- Event idempotent replay;
- mixed Activity/Event Timeline;
- explicit `scheduled_activity` vs `scheduled_event` identity;
- no `event_schedule` relation;
- fail-closed invalid/coarse Event create at B03-B scope;
- atomic failure behavior.

#### 5. Frontend proof

Targeted Event transport/Timeline proof:

```text
3 test files passed
10 tests passed
```

Covered:

- remote Event datasource;
- Event Timeline read/parser and malformed/hybrid fail-closed behavior;
- authoritative Event Timeline hydration.

A missing dedicated B03 Create-runtime test was then added in:

```text
42eed660  test(web): prove B03 scheduled Event create runtime
```

The first run correctly exposed two closure issues:

1. the new negative test used `timeSemantics='unscheduled'`, but Event field normalization intentionally converts that prototype input to timed placement, so the test assertion itself was invalid;
2. Timeline UI mutation call sites accepted the new Activity|Event projection union while their mutation functions remained Activity-only, which would have leaked B03-C lifecycle semantics into B03-B.

Corrections:

```text
ddf60ee0  correct B03-B runtime negative proof
99ace71c  keep all-day Event lifecycle actions read-only in B03-B
3cd38fa6  narrow timed Event lifecycle actions to Activity-only in B03-B
```

Final web proof:

```text
temporal-create-b03-runtime.test.ts   2 passed
@dante/web typecheck                  PASS
```

The final runtime test proves scheduled Event creation through the canonical Event datasource, explicit Event identity in the projection, and fail-closed behavior for Event intent outside the minimal B03-B contract.

#### 6. Semantic result

B03-B closes with these boundaries intact:

```text
Activity != Event
Event != Schedule
Schedule != Session != Actual
source wall-clock intent != resolved instant
date span != fabricated timed interval
projection != canonical truth
operation identity != Event identity != Schedule identity
current accepted state != latest row
Undo != history rewind
```

The detailed archived semantic freeze remains binding:

`docs/workstreams/archive/timeline-temporal-operational-map-ledger-snapshot-2026-09-15.md`

#### 7. Closure decision

```text
B03-A  ✅ CLOSED / PROVEN
B03-B  ✅ CLOSED / PROVEN
B03-C  ⬜ NEXT / NOT YET AUTHORIZED
B03-D  ⬜
B03-E  ⬜
```

No B03-C/D/E implementation and no CI run are implied by this closure.

## B03-C

[Original evidence](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-b03-c-closure-2026-09-17.md)

### Timeline / Temporal-Operational — B03-C Closure Record

- **Status:** ✅ CLOSED / PROVEN
- **Date:** 2026-09-17
- **Branch:** `feature/timeline-temporal-operational`
- **Scope:** Event placement lifecycle
- **DB authority:** PostgreSQL 18.6 / Alembic `20260917_28`
- **Topology:** `98|5|29|78|195|115|288|0|0|0`
- **Parent closures:** B03-A, B03-B
- **CI:** not run; CI remains separately authorized

#### 1. Closure decision

B03-C is closed for its bounded scope.

The accepted implementation proves that Event placement lifecycle is expressed through the existing shared Schedule machinery rather than an Event-specific temporal engine.

```text
Event identity
    != Schedule identity

same EventRef
same ScheduleRef
    + append-only placement MaterialState evolution
    + explicit current binding
    + monotonic current-history episodes
```

No `event_schedule`, Event-specific current/history structure, generic owner shortcut or Event-as-Activity collapse was introduced.

#### 2. Accepted behavior

B03-C proves the following behavior:

1. a scheduled Event can be rescheduled through the shared Schedule revision operation;
2. `EventRef` and `ScheduleRef` remain stable while placement MaterialState advances;
3. Timeline stops projecting the old placement and projects the new accepted placement;
4. postponed/TBD is represented truthfully by retaining Event and Schedule/history while removing the current accepted placement;
5. postponed/TBD does not fabricate a placeholder date/time and does not convert Event into Planning Tray Activity;
6. Event remains readable when no current placement exists;
7. stale expected-state mutations fail closed with conflict rather than overwrite accepted truth;
8. guarded Undo of postponement creates a new placement MaterialState and re-establishes current state without reopening old history rows;
9. Undo replay is idempotent;
10. frontend Timeline lifecycle controls use the same Schedule mutation boundary for Activity and Event while retaining explicit `scheduled-event` identity;
11. a newly created Event can revise/postpone/undo immediately without requiring a reload;
12. Activity Schedule behavior remains covered by the B02 regression selection.

#### 3. Persistence / lifecycle result

B03-C required no new Alembic revision. `_28` already exposes the canonical shared Schedule lifecycle capability for Activity and Event, so adding a new persistence layer would have duplicated established semantics.

The PostgreSQL proof verifies the accepted state sequence:

```text
initial placement MaterialState
→ revised placement MaterialState
→ no current placement (postponed/TBD)
→ restored placement as a new MaterialState
```

Historical placement rows remain monotonic; Undo is not a history rewind.

#### 4. Backend/API proof

Dedicated B03-C integration coverage verifies:

```text
POST  /api/v1/temporal/events/scheduled
PATCH /api/v1/temporal/schedules/{schedule_ref}/placement
POST  /api/v1/temporal/schedules/{schedule_ref}/unschedule
POST  /api/v1/temporal/schedules/{schedule_ref}/unschedule/undo
GET   /api/v1/temporal/events/{event_ref}
GET   /api/v1/temporal/timeline/window
```

The lifecycle proof explicitly checks stable Event/Schedule identity, new MaterialState generation, Timeline relocation, Event readability after postponement, absence of a current placement, preserved history, stale CAS conflicts, guarded Undo, monotonic restored history and idempotent Undo replay.

#### 5. Frontend proof

The B03 Create runtime now uses the canonical `TemporalScheduleDataSource` for Event lifecycle after creation. It does not implement a local fake lifecycle.

Timeline lifecycle support proves:

```text
scheduled_event
→ shared Schedule revise
→ authoritative Timeline reload

scheduled_event
→ postpone/TBD via shared unschedule
→ authoritative absence from Timeline
→ guarded Undo
→ authoritative restored Event projection
```

UI language remains owner-aware: Activity can be returned to Planning Tray, while Event postponement is represented as Event postponement/TBD rather than Activity semantics.

#### 6. Executed closure evidence

##### PostgreSQL/backend targeted gate

Executed locally against real PostgreSQL on 2026-09-17:

```text
apps/backend/tests/integration/temporal/test_b03_event_lifecycle.py
apps/backend/tests/integration/temporal/test_b03_shared_schedule_event.py
apps/backend/tests/integration/temporal/test_b02_schedule_forms_precision_dst.py
apps/backend/tests/integration/temporal/test_b02_schedule_unschedule_undo.py

9 passed, 2 deselected in 23.13s
```

##### Web targeted gate

Executed locally on 2026-09-17:

```text
src/features/temporal-create/application/temporal-create-b03-runtime.test.ts
src/features/home/ui/timeline/timeline-event-lifecycle-b03.test.tsx
src/features/home/ui/timeline/model/timeline-canonical-revision.test.ts
src/features/home/ui/timeline/timeline-authoritative-event-hydration.test.ts
src/features/temporal/remote-timeline-event-read.test.ts

Test Files  5 passed (5)
Tests       16 passed (16)
```

##### Static gate

```text
pnpm --filter @dante/web typecheck
→ tsc --noEmit -p tsconfig.json
→ PASS
```

No CI evidence is claimed.

#### 7. Semantic boundaries preserved

```text
Activity != Event
Event != Schedule
postponed/TBD Event != Planning Tray Activity
original Event expectation != current Schedule
current Schedule != future Actual
Schedule != Session != Actual
Undo != DB/history rewind
projection != canonical truth
```

B03-C does not claim Actual/Outcome/Confirmation behavior. The `Event expectation != current Schedule` portion is now proven; Actual remains B10-owned.

#### 8. Explicitly deferred

B03-C did not activate:

```text
Agenda/internal parts                    → B03-D
whole-B03 full-stack/manual closure       → B03-E
Temporal Constraints / movement policy   → B04
Product Organization                     → B05
Event recurrence                         → B06
Session runtime                          → B08
participants/invitations                 → B09
Actual/Outcome/Confirmation              → B10
reminders/conditional policy             → B11
provider/conferencing/sync               → B13
```

#### 9. Closure state

```text
B03-A  ✅ CLOSED / PROVEN
B03-B  ✅ CLOSED / PROVEN
B03-C  ✅ CLOSED / PROVEN
B03-D  ⬜ NEXT / NOT YET AUTHORIZED
B03-E  ⬜
```

B03 overall remains open until B03-D and B03-E are completed.

## B03-D

[Original evidence](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-b03-d-closure-2026-09-17.md)

### Timeline / Temporal-Operational — B03-D Event Agenda Closure

- **Status:** ✅ CLOSED / PROVEN
- **Date:** 2026-09-17
- **Branch:** `feature/timeline-temporal-operational`
- **Alembic head:** `20260917_29`
- **Candidate topology:** `101|5|31|78|198|119|297|0|0|0`
- **Parent slice:** B03-C Event placement lifecycle
- **Next slice:** B03-E whole-B03 closure
- **CI:** not used; all accepted evidence below was executed locally

#### 1. Closed scope

B03-D activates **Event Agenda/internal parts** as bounded ordered Event-owned values without promoting Agenda parts into independent temporal owners.

Accepted semantic shape:

```text
Event
└── ordered Agenda/internal parts
```

Permanent non-collapse retained:

```text
Agenda part != Activity
Agenda part != Event
Agenda part != Occurrence
Agenda part != Schedule
Agenda part != Session
Agenda part != Actual
Agenda part != Outcome
```

Individual Agenda parts therefore receive no NativeRef, ScheduleRef, MaterialStateRef, Session identity or Actual identity merely because they are editable/reorderable.

#### 2. Canonical persistence

B03-D introduces Alembic `_29` with three narrow structures:

```text
event_agenda_part
  (event_ref, position, content)

event_agenda_current
  (event_ref, revision, updated_at)

event_agenda_mutation_operation
  (self_person_ref, operation_id, intent_fingerprint,
   event_ref, expected_revision, resulting_revision,
   accepted_agenda_parts, created_at)
```

and two bounded capabilities:

```text
create_self_event_with_agenda(...)
replace_self_event_agenda(...)
```

The existing `create_self_event(...)` remains the canonical Event-create primitive and remains compatible with Agenda-empty creation. B03-D does not duplicate Event identity creation.

Agenda rows are normalized relational values, not a generic JSON mega-field. `position` is explicit one-based order; content is trimmed, non-empty and bounded; maximum Agenda cardinality is 100.

#### 3. Concurrency and idempotency

Agenda mutation is governed at **Event-Agenda aggregate level**, not by inventing identity/version objects for every Agenda part.

Accepted mutation contract:

```text
EventRef
+ operation_id
+ expected_revision
+ complete ordered Agenda value list
```

Rules proven:

- initial Agenda aggregate revision is truthfully `0`;
- each accepted replacement advances the aggregate revision exactly once;
- stale `expected_revision` fails closed;
- same operation id + same normalized intent replays the accepted result;
- same operation id + changed intent conflicts;
- mutation receipt is technical idempotency/concurrency evidence, not Event domain identity;
- replacement is atomic for add/edit/reorder/remove;
- reload rereads canonical backend truth.

#### 4. Backend/API

Event read now exposes ordered Agenda truth and aggregate revision.

Agenda mutation uses:

```text
PUT /api/v1/temporal/events/{event_ref}/agenda
```

with CSRF, authenticated self scope, `expected_revision` CAS and operation-id replay semantics.

The PostgreSQL capability validates that the authenticated self Person owns the Event expectation. Cross-self mutation is rejected.

#### 5. Frontend/product behavior

The Event detail surface now contains a real Agenda editor backed by the canonical Event read/mutation API.

Accepted behavior:

```text
read ordered Agenda
add item
edit item
move up/down / reorder
remove item
reload authoritative state
stale-CAS conflict → reload backend truth
```

The frontend does not claim local optimistic state as canonical truth. After a conflict/error it reloads the current Event Agenda from the backend.

The B03 Create runtime accepts Agenda as the only B03-D rich Event field newly activated; unrelated rich Event prototype fields remain fail-closed/deferred.

#### 6. Database/Dictionary authority

Current candidate authority after `_29`:

```text
Alembic head      20260917_29
Tables            101
Views               5
Routines            31
Triggers            78
Indexes             198
Foreign keys        119
CHECK constraints   297
Exclusion             0
Materialized views    0
Sequences             0
```

Dictionary, SQLAlchemy mappings, current-catalog expectations and Alembic head tests were advanced to the same materialization.

The `_29` migration has dedicated proof for empty head→parent→head behavior and fail-closed downgrade when canonical Agenda state exists.

#### 7. Executed proof

##### 7.1 Focused PostgreSQL/API Agenda gate

```text
apps/backend/tests/integration/temporal/test_b03_event_agenda.py
2 PASS
```

This covers create, add, edit, reorder, remove, replay, stale CAS, reload, CSRF and self isolation.

##### 7.2 DB / Alembic / Dictionary gate

Executed selection:

```text
test_b03_event_agenda_migration.py
test_current_catalog.py
test_database_current_catalog.py
test_fresh_database_reaches_the_single_repository_head
test_repository_head_round_trips_head_base_head
```

Result:

```text
12 PASS in 19.59s
```

##### 7.3 B03-D web proof

Executed Agenda transport/editor/Create and affected Event tests:

```text
6 test files / 19 PASS
@dante/i18n typecheck PASS
@dante/web typecheck PASS
```

A single test-only Vitest typing issue was found (`toMatchObject` generic argument), fixed, and web typecheck was rerun green. No product/runtime defect was hidden by that fix.

##### 7.4 Final regression gate

Backend/PostgreSQL B02 + B03-A/B/C/D selection:

```text
13 PASS / 2 deselected in 25.34s
```

Web Activity/Schedule + Event lifecycle/Agenda selection:

```text
5 test files / 26 PASS
```

Therefore B03-D did not regress the already-closed Activity shared-Schedule lifecycle or Event placement lifecycle.

#### 8. Stop lines preserved

B03-D does **not** activate:

```text
Event recurrence                       → B06
Temporal Constraints/movement policy   → B04
Life Area / Calendar / Tags            → B05
Session/execution                      → B08
participants/invitations               → B09
Actual / Outcome / Confirmation        → B10
reminders / conditional policy         → B11
provider conferencing / sync           → B13
Agenda-part independent Schedule       → not authorized
```

Purpose, expected outcome, generic notes/resources and other prototype-only Event metadata remain outside the B03-D canonical contract unless a later owning slice explicitly activates them.

#### 9. Closure decision

B03-D is **CLOSED / PROVEN** because the accepted Agenda semantics, canonical persistence, application/API boundary, real frontend behavior, concurrency/idempotency semantics, migration/Dictionary authority and impacted regressions are all green.

No additional B03-D implementation is required.

The only remaining B03 slice is:

```text
B03-E  whole-B03 closure
        real-stack E2E + manual Event acceptance
        + relevant full regression/reconciliation gates
```

B03-E must not reopen B03-D semantics unless an executed closure gate reveals a concrete defect.

## B03-E

[Original evidence](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-b03-e-closure-2026-09-18.md)

### Timeline / Temporal-Operational — B03-E Whole-B03 Closure

- **Status:** ✅ CLOSED / PROVEN
- **Date:** 2026-09-18
- **Branch:** `feature/timeline-temporal-operational`
- **Accepted product/code anchor before final documentation reconciliation:** `90fb3f1f4debd81b48abba765d3b012a96360fdf`
- **Alembic head:** `20260917_29`
- **Candidate topology:** `101|5|31|78|198|119|297|0|0|0`
- **Parent slices:** B03-A/B/C/D ✅ CLOSED / PROVEN
- **Next block:** B04 Temporal Constraints + Movement Policy
- **CI:** not used; closure evidence was executed locally

#### 1. Closure scope

B03-E is a proof/reconciliation slice. It adds no new Event semantics. Its purpose is to prove the complete B03 Event Core across persistence, backend/API, frontend, real browser stack, manual product acceptance and documentation authority.

B03 closes with these permanent boundaries intact:

```text
Activity != Event
Event != Schedule
Event != Recurrence
Event != Occurrence
Event != Session
Event != Actual
Event != Outcome
Event != Participation
Event != Availability / Capacity Claim
Agenda part != Activity/Event/Occurrence/Schedule/Session/Actual by default
postponed/TBD Event != Planning Tray Activity
projection != canonical truth
Undo != history rewind
```

#### 2. Whole-B03 accepted capability

B03 now proves one canonical Event owner using the same Schedule capability already used by Activity:

```text
Activity ─┐
          ├── shared ScheduleRef / current / history / CAS / idempotency
Event ────┘
```

Accepted Event behavior includes:

```text
canonical Event identity + expectation
self-scoped idempotent create/read
atomic Event + initial shared Schedule
floating-local timed Event
named-zone-local timed Event with source/DST intent
all-day/date-span Event
multi-day Event
Timeline scheduled_activity | scheduled_event projection
reschedule with stable EventRef/ScheduleRef
postponed/TBD = Event alive + history retained + no current placement
guarded Undo through a new accepted MaterialState
ordered bounded Event Agenda/internal values
Agenda add/edit/reorder/remove/reload with aggregate CAS/idempotency
strict API/frontend parsing and authoritative reload behavior
```

No `event_schedule` duplicate temporal engine and no NativeRef per Agenda part were introduced.

#### 3. B03-E executed evidence

##### 3.1 Real-stack browser proof

The authenticated disposable real stack exercised frontend + backend + PostgreSQL through the product UI.

```text
Chromium   PASS
Firefox    PASS
Result     2 PASS
```

The scenario covered Event create, Timeline reschedule, all-day/date-span, multi-day and canonical reload preservation.

During this proof B03-E exposed and fixed real integration defects rather than hiding them:

- latent inactive Create fields were incorrectly treated as active unsupported Event intent;
- the Home Timeline bridge was injecting the Activity-only create runtime instead of the B03 runtime;
- strict Event response parsing had not yet admitted canonical `agenda_revision` returned after B03-D;
- the Playwright harness had a Chromium response-body/navigation race.

The browser proof passed after those owning defects were corrected.

##### 3.2 Broad frontend regression

```text
@dante/web broad Vitest
158 test files / 741 tests PASS
```

##### 3.3 Broad Temporal PostgreSQL regression

```text
Temporal PostgreSQL broad gate
24 PASS / 2 deselected
```

##### 3.4 Broad backend / OpenAPI governance

The broad non-PostgreSQL backend run reached:

```text
494 PASS
1 generated OpenAPI snapshot mismatch
```

The sole failure was the governed OpenAPI/client snapshot after the intentional B03 public contract changes. The generated artifacts were then regenerated through the canonical repository generator and committed. The focused OpenAPI governance gate was rerun:

```text
tests/test_openapi_export.py
8 PASS in 4.26s
```

The full 494-test selection was not redundantly rerun after this generated-artifact-only reconciliation; the previously observed functional tests were already green and the sole failed guard was rerun directly.

#### 4. Manual product acceptance

The B03 manual userTest was executed against the authenticated local real stack and explicitly accepted after the Agenda rename correction.

```text
A Timed Event create + reload        PASS
B Reschedule + reload                PASS
C Postpone/TBD + Undo                PASS
D All-day + multi-day                PASS
E Agenda/internal parts              PASS
F Boundary sanity                    PASS

Overall B03 manual userTest          PASS
```

Manual acceptance exposed one real Agenda UX defect: rename previously depended on Enter and was not explicit enough. The accepted fix added explicit **Salva** / **Annulla**, retained Enter/Escape keyboard behavior, and proved that cancel does not issue a backend mutation.

Accepted fix anchors before final documentation reconciliation:

```text
c3550209  fix(web): make Agenda rename explicit
90fb3f1f  test(web): cover explicit Agenda rename actions
```

#### 5. Product transfer discovered by manual acceptance

Postponing an Event correctly removes its current placement without deleting or converting the Event. It must not enter the Activity Planning Tray.

The manual flow also exposed a legitimate future product-organization need: after the immediate guarded Undo affordance is gone, a postponed/TBD Event needs a discoverable surface from which it can be found and deliberately rescheduled.

This is transferred to **B05 Product Organization** as a bounded requirement:

```text
surface postponed/TBD Events for rediscovery and explicit replanning
without converting them into Activity Planning Tray items
without fabricating a date/time
```

This transfer is non-blocking for B03 because B03-C's canonical no-current-Schedule semantics are correct and proven.

#### 6. Agenda boundary clarified

B03-D Agenda is not a hidden sub-event model.

```text
Event: Convegno
Agenda:
- Apertura
- Discussione
- Chiusura
```

Those values are ordered internal content. They do not independently own time, ScheduleRef, EventRef or Timeline presence.

If a future vertical requirement needs internal timed segments such as `09:00–10:00 Apertura` and `10:15–11:00 Talk A`, that requires an explicit future semantic model. B03 must not falsify Agenda by silently granting it independent scheduling.

#### 7. Persistence authority at closure

No database change was introduced by B03-E. The accepted candidate authority remains:

```text
PostgreSQL 18.6
Alembic     20260917_29
Topology    101|5|31|78|198|119|297|0|0|0
```

The `_29` Dictionary/SQLAlchemy/Alembic/current-catalog authority had already passed the B03-D closure gates and remained untouched during B03-E.

#### 8. Deferred semantics remain deferred

B03 does not activate:

```text
Temporal Constraints / movement policy     → B04
Calendar / Life Area / Tags                 → B05
Event recurrence / Routine / Occurrence     → B06
Session/execution                           → B08
participants / invitations                  → B09
Actual / Outcome / Confirmation             → B10
advanced recurrence / reminders             → B11
provider conferencing / sync                → B13
Agenda-part independent Schedule            → not authorized by B03
```

#### 9. Closure decision

B03-E is **CLOSED / PROVEN** and therefore **B03 Event Core is CLOSED / PROVEN**.

All B03 implementation/proof slices are complete:

```text
B03-A  ✅ CLOSED / PROVEN
B03-B  ✅ CLOSED / PROVEN
B03-C  ✅ CLOSED / PROVEN
B03-D  ✅ CLOSED / PROVEN
B03-E  ✅ CLOSED / PROVEN

B03 Event Core  ✅ CLOSED / PROVEN
```

The next implementation block is:

```text
B04 Temporal Constraints + Movement Policy
```

No CI run is implied by this closure.

## B04-A

[Original evidence](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-b04-a-closure-2026-09-18.md)

### Timeline / Temporal-Operational — B04-A Temporal Constraint Core Closure

- **Status:** ✅ CLOSED / PROVEN
- **Date:** 2026-09-18
- **Branch:** `feature/timeline-temporal-operational`
- **Accepted code/data anchor before closure reconciliation:** `7490b48927415728167afb701b620d246c2c01d5`
- **Alembic head:** `20260918_33`
- **Candidate topology:** `107|5|33|85|212|129|309|0|0|0`
- **Parent block:** B04 Temporal Constraints + Movement Policy 🟡 IN PROGRESS
- **Next slice:** B04-B Boundary / Deadline constraints
- **CI:** not used; closure evidence was executed locally

#### 1. Closure scope

B04-A activates the canonical Temporal Constraint identity and one complete typed rule path without collapsing constraint truth into Schedule placement, Movement Policy, recurrence, execution or solver output.

Accepted first complete rule:

```text
subject             self-owned Activity | Event
identity            ScopedRecordRef, not NativeRef
facet               temporal_constraint.rule
family              boundary
boundary kind       earliest_start
constrained facet   schedule.start
strength            hard | soft
temporal form       absolute
boundary             finite timestamptz
```

Permanent non-collapse remains binding:

```text
Schedule != Temporal Constraint
Temporal Constraint != Movement Policy
Temporal Constraint != Recurrence
Temporal Constraint != Session / Actual
Temporal Constraint != Availability / Capacity
constraint revision != Schedule revision
proposal != accepted effect
current accepted state != latest row
idempotency receipt != constraint identity != MaterialState identity
hard planning violation != impossible reality
planned/intended != happened
```

No generic `Rule(type,payload)` or JSON semantic escape hatch was introduced.

#### 2. Persistence authority at closure

B04-A evolved the Timeline candidate only through forward revisions:

```text
20260917_29 B03 closure
    ↓
20260918_30 b04_temporal_constraint_core
    ↓
20260918_31 b04_temporal_constraint_totality_hardening
    ↓
20260918_32 b04_current_history_dispatch_hardening
    ↓
20260918_33 b04_temporal_constraint_api_activation
```

`_33` does not change structural topology. It closes the API-activation persistence gap by making mutation replay compatible with server-generated UUIDs and granting the runtime the narrow read-only surface required by Get/List while retaining governed writes and keeping receipt/history internals non-public.

Accepted structural authority remains:

```text
PostgreSQL 18.6
107 tables
5 views
33 routines
85 triggers
212 indexes
129 FK
309 CHECK
0 enums/domains
0 sequences/materialized/partitioned
0 RLS
```

Canonical B04-A persistence surface:

```text
temporal_constraint
temporal_constraint_state
temporal_constraint_boundary_state
temporal_constraint_boundary_absolute_state
temporal_constraint_current_history
temporal_constraint_mutation_operation

enforce_temporal_constraint_rule_totality()
mutate_self_absolute_earliest_start_constraint(...)
```

#### 3. A1–A3 persistence and behavioral proof

##### A1 — DDL / SQLAlchemy ✅

Fresh migration reaches the B04-A head; the six Temporal Constraint tables have matching registered SQLAlchemy mappings. Shared CP6 controls are extended instead of duplicated.

##### A2 — PostgreSQL / integrity / catalog / ACL ✅

Observed evidence includes:

```text
focused B04-A core                         4 PASS
shared current-history legacy-family proof 4 PASS
Temporal + CP6 final regression           32 PASS / 2 deselected
B04-A structural catalog / owner / ACL     3 PASS
```

The shared current-history dispatcher is proven for Temporal Constraint plus Schedule, Actual, Session, Routine recurrence and Event recurrence.

##### A3 — CAS / idempotency ✅

Proven behavior:

```text
create                              PASS
exact replay                        PASS
same key + changed material intent  conflict
revise expected-state CAS           PASS
stale CAS                           conflict
append-only rule state              PASS
retire expected-state CAS           PASS
retained stable identity/history    PASS
Activity/Event self ownership       PASS
cross-self rejection                PASS
runtime direct-write bypass         denied
```

#### 4. A4 DB / Dictionary / documentation reconciliation ✅

A4 reconciled Alembic, SQLAlchemy, Dictionary object entries/scope, live PostgreSQL catalog, owners/ACL, whole-DB SoR, Timeline candidate overlay and workstream references.

The whole-DB reconciliation gate passed locally:

```text
current catalog + database catalog + B04 catalog
11 PASS
```

After `_33` API activation, current-catalog and ACL expectations were reconciled again. Final DB/current-catalog/API-activation gate:

```text
13 PASS
```

Topology remains unchanged at `_33` because the activation revision alters routine behavior and privileges, not object counts.

#### 5. A5 application / API contract ✅

B04-A exposes the minimum canonical public surface:

```text
Get Temporal Constraint by TemporalConstraintRef
List Temporal Constraints by self-owned subject
Create absolute earliest-start constraint
Revise current absolute earliest-start rule
Retire Temporal Constraint
```

Application semantics preserve:

```text
accepted-current read model != mutation replay result
server-generated IDs remain replay-safe
expected-current CAS remains authoritative
operation-id idempotency remains authoritative
retired != deleted
Activity | Event remain the only B04-A subject families
```

Every new public operation uses an explicit stable semantic `temporal_*` operationId. The 13 pre-B04 Temporal operationIds remain unchanged compatibility baseline.

Observed A5 proof:

```text
focused API + Temporal OpenAPI inventory       10 PASS
B04-A PostgreSQL/application activation         12 PASS
OpenAPI export/inventory/API parity             18 PASS
@dante/api-client TypeScript typecheck          PASS
@dante/api-client Vitest                         11 PASS
final DB/current-catalog/API-activation gate    13 PASS
```

The governed OpenAPI snapshot and Orval-generated `@dante/api-client` artifacts are committed on the branch.

Final determinism gate executed on the accepted branch head:

```text
pnpm generated:check
PASS: generated sources are deterministic and current (159 files)
```

No frontend product surface was required by the accepted A5 scope; therefore no manual frontend userTest is claimed for B04-A.

#### 6. Closure decision

All B04-A stages are complete:

```text
A1 exact DDL + SQLAlchemy                         ✅ CLOSED / PROVEN
A2 PostgreSQL structural/integrity/catalog/ACL    ✅ CLOSED / PROVEN
A3 create/revise/retire CAS + idempotency         ✅ CLOSED / PROVEN
A4 Dictionary/current-catalog/DB docs             ✅ CLOSED / PROVEN
A5 application/API/OpenAPI/generated client       ✅ CLOSED / PROVEN

B04-A Temporal Constraint canonical core          ✅ CLOSED / PROVEN
```

B04 itself remains open. The next implementation slice is:

```text
B04-B Boundary / Deadline constraints
```

B04-C Windows / Preferences / Evaluation, B04-D Movement Policy, B04-E advanced-family applicability and B04-F whole-B04 closure remain later work. B05 begins only after B04-F closes.

No CI run is implied by this closure.

## B04-B

[Original evidence](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-b04-b-closure-2026-09-19.md)

### Timeline / Temporal-Operational — B04-B Boundary / Deadline Closure

- **Status:** ✅ CLOSED / PROVEN
- **Branch:** `feature/timeline-temporal-operational`
- **Closure date:** 2026-09-19
- **Implementation freeze:** `docs/workstreams/timeline-temporal-operational-b04-b-implementation-freeze.md`
- **Parent authority:** `docs/workstreams/timeline-temporal-operational-b04-execution-plan.md`
- **Previous closure:** `docs/workstreams/timeline-temporal-operational-b04-a-closure-2026-09-18.md`
- **Candidate Alembic head:** `20260919_34`
- **Candidate topology:** `107|5|34|85|212|129|309|0|0|0`
- **Generated contract commit:** `3ca46c634411371d720b9ea1ed6600bce16b23da`

#### 1. Closed semantic slice

B04-B extends the B04-A boundary family without collapsing Temporal Constraint into Schedule placement or generic `due_at` truth.

Accepted absolute rule matrix:

```text
earliest_start     + schedule.start       ✅
latest_start       + schedule.start       ✅
latest_completion  + schedule.completion  ✅
```

Shared bounds:

```text
subject        self-owned Activity | Event
family         boundary
strength       hard | soft
temporal form  absolute
value          finite timestamptz
```

Unsupported pairings fail closed. B04-B does not infer Actual, Outcome, failure or completion from a passed deadline.

Permanent non-collapse remains:

```text
deadline != Schedule end
passed deadline != Actual
passed deadline != Outcome / failure
constraint != placement
Temporal Constraint != Movement Policy
current accepted state != latest row
```

#### 2. Persistence closure

Forward migration `20260919_34_b04_absolute_boundary_deadline.py`:

- widens `temporal_constraint_state.constrained_facet_code` from only `schedule.start` to the accepted B04-B facet set;
- widens `temporal_constraint_boundary_state.boundary_kind_code` to `earliest_start | latest_start | latest_completion`;
- keeps `temporal_form_code='absolute'` for this slice;
- strengthens deferred totality so the kind/facet matrix itself is canonical DB truth;
- adds governed `mutate_self_absolute_boundary_constraint(...)` while retaining the B04-A earliest-start routine for compatibility;
- introduces no new table, trigger, index, FK or CHECK object count.

Candidate topology at closure:

```text
107 tables
5 views
34 routines
85 triggers
212 indexes
129 foreign keys
309 CHECK constraints
0 enums/domains
0 sequence/materialized/partitioned objects
0 RLS policies
```

#### 3. Application / API closure

The existing five public Temporal Constraint operations remain stable; B04-B changes the typed rule contract rather than inventing duplicate endpoints.

The public rule is now an explicit discriminated union of:

```text
AbsoluteEarliestStartRule
AbsoluteLatestStartRule
AbsoluteLatestCompletionRule
```

Each variant carries its exact `boundary_kind` and `constrained_facet`; no generic untyped rule payload was introduced. Existing explicit `temporal_*` operationIds remain unchanged.

Create/revise/retire retain:

```text
operation-id idempotency
expected-current CAS
append-only MaterialState history
retired != deleted
Activity/Event self scope
```

#### 4. Proof evidence

Observed local gates:

```text
API / typed-union / Temporal inventory             13 PASS
PostgreSQL + application + API activation + DB     22 PASS / 1 deselected
OpenAPI export / inventory / API contract          21 PASS
@dante/api-client typecheck                         PASS
@dante/api-client Vitest                            11 PASS
pnpm generated:check                                PASS / 163 files deterministic
```

The generated OpenAPI / Orval client update was committed and pushed as:

```text
3ca46c634411371d720b9ea1ed6600bce16b23da
feat(temporal): generate B04-B boundary API client
```

No frontend product surface was part of the accepted B04-B slice, so no frontend manual userTest is claimed.

#### 5. Representation reconciliation

B04-B closure reconciles:

```text
Domain / Logical freeze
→ Alembic _34
→ SQLAlchemy mappings
→ Dictionary object entries + scope
→ PostgreSQL catalog / owner / ACL proof
→ application / API typed union
→ exact Temporal API governance
→ OpenAPI snapshot
→ Orval-generated @dante/api-client
→ current DB references / Timeline DB overlay
→ roadmap / live map / handoff
→ this closure evidence
```

Protected-main authority remains unchanged; `_34` is Timeline candidate truth only.

#### 6. Closure decision

```text
semantic freeze                         ✅ PROVEN
absolute boundary DB matrix             ✅ PROVEN
latest-start                            ✅ PROVEN
latest-completion / deadline            ✅ PROVEN
CAS / history / replay                  ✅ PROVEN
application typed rule union            ✅ PROVEN
public API compatibility                ✅ PROVEN
Dictionary / catalog / ACL              ✅ PROVEN
OpenAPI / generated client              ✅ PROVEN
deterministic generation                ✅ PROVEN
documentation reconciliation            ✅ CLOSED

B04-B Boundary / Deadline constraints   ✅ CLOSED / PROVEN
```

#### 7. Next gate

B04 remains **IN PROGRESS**. The next slice is **B04-C Windows / Preferences / Evaluation**.

B04-C must be separately frozen before implementation. It must not pull in Movement Policy (B04-D), advanced duration/spacing/relative applicability (B04-E), solver/replanning ownership (B12), or B05+.

## B04-C

[Original evidence](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-b04-c-closure-2026-09-19.md)

### Timeline / Temporal-Operational — B04-C Closure Evidence

- **Status:** ✅ CLOSED / PROVEN
- **Date:** 2026-09-19
- **Branch:** `feature/timeline-temporal-operational`
- **Scope:** B04-C Windows / Preferences / Evaluation
- **Implementation freeze:** `timeline-temporal-operational-b04-c-implementation-freeze.md`
- **Previous closure:** `timeline-temporal-operational-b04-b-closure-2026-09-19.md`
- **Generated contract commit:** `5268d9dd239ab344337cadd1dfdf312dd46ffe42`
- **Alembic authority:** `20260919_36`
- **Accepted topology:** `109|5|35|87|214|131|312|0|0|0`
- **CI:** not launched; local proof only, per workstream operating rule

#### 1. Closure decision

B04-C is CLOSED / PROVEN for the approved absolute-window and deterministic-evaluation slice.

This closure does not open or pre-authorize B04-D Movement Policy, B04-E advanced-family applicability, B04-F whole-B04 closure or B05+ work.

#### 2. Canonical semantics proven

B04-C extends Temporal Constraint without collapsing it into Schedule placement, solver output or reality state.

Permanent non-collapse remains:

```text
TemporalConstraint != Schedule
window != placement
preference != accepted Schedule
evaluation != solver decision
violation != automatic mutation
violation != Actual
violation != Outcome / failure
INFEASIBLE != reality state
```

Activated subject and shared rule limits:

```text
subject        self-owned Activity | Event
family         window
strength       hard | soft
temporal form  absolute
range          finite starts_at < ends_at
```

Activated window relation matrix:

```text
start_within              + schedule.start       ✅
completion_within         + schedule.completion  ✅
full_placement_contained  + schedule.placement   ✅
placement_overlaps        + schedule.placement   ✅
```

Frozen relation semantics:

```text
start_within:
  window.start <= schedule.start <= window.end

completion_within:
  window.start <= schedule.completion <= window.end

full_placement_contained:
  schedule.start >= window.start
  AND schedule.completion <= window.end

placement_overlaps:
  schedule.start < window.end
  AND schedule.completion > window.start
```

Endpoint-only touching is not positive overlap.

#### 3. Persistence authority

Forward migration chain added by B04-C:

```text
20260919_35 b04_absolute_window_constraints
20260919_36 b04_window_runtime_read_acl
```

B04-C adds the typed window payload surface:

```text
temporal_constraint_window_state
temporal_constraint_window_absolute_state
mutate_self_absolute_window_constraint(...)
```

The existing `temporal_constraint_state` family/facet envelope is widened only to the admitted B04-C algebra. Deferred totality rejects invalid family/payload or relation/facet combinations.

Runtime read ACL is granted only to the current-rule window tables required by the canonical application read model. History/receipt surfaces remain private except through governed capabilities.

Accepted live PostgreSQL topology:

```text
109 tables
5 views
35 routines
87 triggers
214 physical indexes
131 foreign keys
312 CHECK constraints
0 enums/domains
0 sequences
0 materialized views
0 partitioned tables
0 RLS policies
```

Compact topology:

```text
109|5|35|87|214|131|312|0|0|0
```

#### 4. Current / history / CAS / idempotency

B04-C preserves the B04-A/B state model:

```text
TemporalConstraint ScopedRecordRef identity remains stable
rule revisions append MaterialState
accepted current rule is explicit
current-history is retained
expected-state CAS protects revise/retire
operation receipt enforces idempotency
retire removes current rule without deleting identity/history
```

Revision may move between admitted typed boundary/window families through a new MaterialState without changing `constraint_ref` identity.

#### 5. Derived evaluation authority

B04-C adds deterministic backend evaluation of a candidate absolute interval against current effective Temporal Constraints for the subject.

Per-rule result:

```text
satisfied
violated
not_evaluable
```

Overall result:

```text
admissible
admissible_with_soft_violations
inadmissible
not_evaluable
```

Hard-set status:

```text
feasible
infeasible
undetermined
```

Evaluation is derived and non-persistent. No `violated`, `overdue`, `infeasible` or similar reality state is stored as canonical domain truth.

B04-C evaluation composes the already-accepted absolute boundary rules from B04-A/B with the new absolute windows. It performs no candidate search, optimization, automatic movement or solver-owned replanning.

#### 6. Public API / generated contract

Existing Temporal Constraint CRUD operationIds remain stable.

B04-C adds exactly one public operation:

```text
POST /api/v1/temporal/constraints/evaluate
temporal_evaluate_constraints
```

The create/revise/read rule contract is extended as a typed discriminated union for the four admitted window variants. Unsupported temporal forms remain fail-closed and are not silently converted to absolute instants.

Generated OpenAPI / Orval client authority:

```text
5268d9dd239ab344337cadd1dfdf312dd46ffe42
feat(temporal): generate B04-C window evaluation client
```

#### 7. Observed local proof

##### PostgreSQL / application / ACL

```text
B04-C runtime ACL + window core + evaluation + boundary regression
9 PASS / 2 deselected
```

The runtime-read hardening was proven after `_36`.

##### Current catalog / Dictionary / topology

```text
B04_C_LIVE_TOPOLOGY=109|5|35|87|214|131|312|0|0|0
B04_LIVE_TOPOLOGY=109|5|35|87|214|131|312|0|0|0
DATABASE_CURRENT_TOPOLOGY=109|5|35|87|214|131|312|0|0|0
12 PASS
```

##### API / OpenAPI

```text
24 PASS
```

This includes OpenAPI export parity, exact Temporal inventory and boundary/window API contract coverage after the B04-C union change.

##### Generated client

```text
@dante/api-client typecheck  PASS
@dante/api-client Vitest     11 PASS
generated:check              PASS / 177 deterministic files
```

#### 8. Out of scope retained

B04-C does not claim support for:

```text
date-span window constraints
floating-local window constraints
named-zone-local window constraints
coarse-local-period window constraints
persisted evaluation/violation state
automatic movement
Movement Policy
advanced duration / spacing / relative families
solver / candidate search / optimization
Actual / Outcome inference
full product constraint-management UX
```

Those remain owned by later approved blocks.

#### 9. Documentation / DB reconciliation decision

Closure requires all current representations to agree on:

```text
Alembic head      20260919_36
Topology          109|5|35|87|214|131|312|0|0|0
B04-A             CLOSED / PROVEN
B04-B             CLOSED / PROVEN
B04-C             CLOSED / PROVEN
Next gate         B04-D PRE-SCOPE only
```

The workstream roadmap, live map, handoff, DB System of Record, Timeline candidate overlay and Dictionary README are reconciled with this closure in the same documentation commit.

#### 10. Next gate

```text
B04-D Movement Policy  ⬜ NEXT
```

B04-D requires a fresh semantic/implementation freeze before any write. B04-C closure does not authorize B04-D persistence, enum shape, mutation path, API, frontend behavior or solver coupling.

## B04-D

[Original evidence](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-b04-d-closure-2026-09-19.md)

### Timeline / Temporal-Operational — B04-D Movement Policy Closure

- **Status:** ✅ CLOSED / PROVEN
- **Date:** 2026-09-19
- **Branch:** `feature/timeline-temporal-operational`
- **Previous slice:** B04-C Windows / Preferences / Evaluation ✅ CLOSED / PROVEN
- **Next slice:** B04-E Advanced-family applicability
- **Candidate PostgreSQL:** 18.6
- **Candidate Alembic head:** `20260919_39`
- **Candidate topology:** `115|5|42|89|232|152|329|0|0|0`
- **B04 execution authority:** `timeline-temporal-operational-b04-execution-plan.md`
- **Live ledger:** `timeline-temporal-operational-map.md`
- **Database overlay:** `../database/timeline-temporal-operational.md`
- **CI:** not used; local PostgreSQL gates are the closure evidence

---

### 1. Closure decision

B04-D is closed because the candidate branch now contains and proves a bounded Movement Policy capability that governs automatic changes to accepted Schedule placement without collapsing policy, Temporal Constraint, proposal, solver result or accepted effect.

```text
B04-D Movement Policy ✅ CLOSED / PROVEN
```

B04-D does **not** close B04 overall. B04-E and B04-F remain open.

---

### 2. Canonical semantic result

B04-D preserves:

```text
Temporal Constraint
= where/when a placement is valid or preferred

Schedule
= current accepted temporal assignment

Movement Policy
= whether automatic movement is admitted and through which acceptance path

proposal
= candidate effect awaiting explicit acceptance when required

accepted Schedule effect
= canonical placement mutation after all governance checks pass
```

Permanent distinctions proven by this slice:

```text
Schedule != Temporal Constraint
Schedule != Movement Policy
Temporal Constraint != Movement Policy
Movement Policy != Authority itself
Movement Policy != solver result
proposal != accepted effect
Movement Policy revision != Schedule revision
Temporal Constraint revision != Schedule revision
hard planning violation != impossible reality
soft preference violation != automatic rejection
violation != automatic mutation
```

The prototype vocabulary `locked | window | confirm | free` was not copied as a kernel enum. B04-D decomposes the governed behavior into independent typed dimensions while B04-C remains owner of validity/preference windows.

---

### 3. Frozen B04-D state model

Movement Policy is a typed Schedule-owned MaterialState facet:

```text
facet                     schedule.movement_policy
owner                     accepted Schedule
scope                     self-Person Activity/Event schedules

automatic_movement_code   blocked | automatic
acceptance_path_code      direct | confirmation_required
```

Valid combinations are bounded:

```text
blocked   + direct
automatic + direct
automatic + confirmation_required
```

`blocked + confirmation_required` is rejected because confirmation is an acceptance path for admitted automation, not a second spelling of locked state.

Movement Policy is independently revisable through expected-state CAS and retained MaterialState/current-history chronology.

---

### 4. Persistence result

Migration chain added by B04-D:

```text
20260919_37 b04_schedule_movement_policy_core
20260919_38 b04_governed_schedule_move
20260919_39 b04_schedule_move_accept_replay_fix
```

Canonical tables:

```text
schedule_movement_policy_state
schedule_movement_policy_current_history
schedule_movement_policy_mutation_operation
schedule_move_proposal
schedule_move_request_operation
schedule_move_accept_operation
```

Canonical capability / integrity routines:

```text
enforce_schedule_movement_policy_history()
mutate_self_schedule_movement_policy(...)
resolve_self_schedule_movement_policy(...)
assert_absolute_schedule_move_hard_admissible(...)
apply_governed_absolute_schedule_move(...)
request_self_absolute_schedule_move(...)
accept_self_absolute_schedule_move_proposal(...)
```

Shared control changes:

```text
material_state_address
  + schedule.movement_policy facet

enforce_material_state_totality()
  + exact Movement Policy owner/facet/payload branch
```

No generic Rule/Movement JSON root was introduced.

---

### 5. Governed movement semantics

#### 5.1 Blocked automation

```text
automatic_movement_code = blocked
→ automatic Schedule move rejected
```

Manual/explicit user Schedule paths remain distinct from automatic Movement Policy enforcement; B04-D does not reinterpret unschedule/Undo or all manual edits as automatic movement.

#### 5.2 Direct automatic movement

```text
automatic + direct
→ verify self scope
→ verify exact expected placement MaterialStateRef
→ verify current Movement Policy
→ evaluate all current hard Temporal Constraints against supplied absolute interval
→ append new Schedule placement MaterialState/current-history
→ retain immutable request receipt
```

The B04-D engine accepts or rejects a supplied candidate; it does not search for one.

#### 5.3 Confirmation-required movement

```text
automatic + confirmation_required
→ request persists schedule_move_proposal
→ Schedule placement remains unchanged
→ explicit acceptance required
→ acceptance rechecks placement basis
→ acceptance rechecks same current Movement Policy basis
→ acceptance rechecks hard Temporal Constraints
→ only then append accepted Schedule placement state
```

This makes `proposal != accepted effect` structural rather than merely conventional.

---

### 6. B04-C hard-admissibility integration

Automatic Schedule movement composes current effective hard Temporal Constraints from B04-B/C.

Supported hard rules at B04-D closure:

```text
earliest_start     + schedule.start
latest_start       + schedule.start
latest_completion  + schedule.completion
start_within              + schedule.start
completion_within         + schedule.completion
full_placement_contained  + schedule.placement
placement_overlaps        + schedule.placement
```

Behavior:

```text
hard satisfied       → may proceed if policy/CAS also permit
hard violated        → reject automatic movement
hard not evaluable   → fail closed
soft violated        → does not block movement
```

No Actual/Outcome truth is inferred from constraint violation.

---

### 7. CAS / idempotency / chronology

B04-D preserves the same governance discipline as earlier Timeline slices:

- Movement Policy create/revise/retire has operation-id replay and changed-intent collision rejection.
- Policy revise/retire requires the exact current expected MaterialStateRef.
- Automatic move request requires the exact expected current placement MaterialStateRef.
- Confirmation proposal retains the exact policy and placement basis on which it was proposed.
- Acceptance rejects stale placement or stale policy basis.
- Direct request and proposal acceptance have immutable idempotency receipts.
- Schedule placement history remains monotonic; accepted movement appends a new placement state rather than rewriting the previous one.
- `_39` fixes proposal-accept replay so replay returns the original accepted effect without PL/pgSQL output-column ambiguity.

---

### 8. Security boundary

Canonical B04-D tables remain default-deny to `dante_runtime` for direct DML/read mutation surface.

Runtime receives EXECUTE only on governed entrypoints required by the application:

```text
mutate_self_schedule_movement_policy(...)
resolve_self_schedule_movement_policy(...)
request_self_absolute_schedule_move(...)
accept_self_absolute_schedule_move_proposal(...)
```

Internal helper routines remain non-runtime surfaces:

```text
enforce_schedule_movement_policy_history()
assert_absolute_schedule_move_hard_admissible(...)
apply_governed_absolute_schedule_move(...)
```

This prevents callers from bypassing policy/hard-constraint governance through direct canonical-table mutation or the internal apply helper.

---

### 9. Public API disposition

B04-D adds no public Temporal HTTP endpoint.

Therefore:

```text
Temporal API inventory      unchanged from B04-C
OpenAPI snapshot            no B04-D churn required
@dante/api-client           no B04-D regeneration required
frontend generated client   unchanged by design
```

The capability boundary is application/PostgreSQL for this slice. Public product exposure can occur in the later owning product/integration slice without changing B04-D canonical semantics.

---

### 10. Database reconciliation

Observed PostgreSQL authority after `_39`:

```text
DATABASE_CURRENT_TOPOLOGY=115|5|42|89|232|152|329|0|0|0
```

Dictionary, SQLAlchemy mappings, Alembic and live PostgreSQL are reconciled at:

```text
115 tables
5 views
42 routines
89 triggers
232 indexes
152 foreign keys
329 CHECK constraints
0 enum/domain
0 sequences/materialized/partitioned
0 RLS
```

Six B04-D tables and seven B04-D routines are represented in the Dictionary, and shared `material_state_address` / `enforce_material_state_totality()` entries reflect the new facet.

---

### 11. Observed local proof

First B04-D functional gate after replay fix:

```text
7 passed in 14.57s
```

Covered suites:

```text
apps/backend/tests/integration/temporal/test_b04_movement_policy_core.py
apps/backend/tests/integration/temporal/test_b04_governed_schedule_move.py
apps/backend/tests/integration/database/test_b04_d_movement_catalog_probe.py
```

Final whole-catalog reconciliation gate:

```text
3 passed in 9.50s
```

Covered suites:

```text
apps/backend/tests/integration/database/test_database_current_catalog.py
apps/backend/tests/integration/database/test_b04_d_movement_catalog_probe.py
```

Proofed behaviors include:

```text
locked/blocked automation rejection
admissible direct automatic move
confirmation proposal with no immediate Schedule mutation
explicit proposal acceptance
stale placement CAS rejection
stale Movement Policy basis rejection
hard constraint rejection
soft preference non-blocking behavior
request replay
acceptance replay
Schedule history monotonicity
runtime ACL boundary
Dictionary/SQLAlchemy/Alembic/PostgreSQL exact parity
```

No CI run is claimed or required for this closure; local PostgreSQL proof was deliberately used as the faster authoritative gate.

---

### 12. Explicit non-scope / later ownership

B04-D does not implement:

```text
candidate search
optimization
conflict solving
fallback/replanning strategy
complete multi-actor Authority / Participation
provider synchronization
Session runtime
Actual / Outcome inference
date-span automatic move candidates
floating-local automatic move candidates
named-zone-local automatic move candidates
coarse-local-period automatic move candidates
advanced duration / spacing / relative Temporal Constraint families
```

Broad replanning/conflict/solver remains B12.

---

### 13. Next gate

```text
B04-A ✅ CLOSED / PROVEN
B04-B ✅ CLOSED / PROVEN
B04-C ✅ CLOSED / PROVEN
B04-D ✅ CLOSED / PROVEN
B04-E ⬜ NEXT
B04-F ⬜
```

B04-E must classify the remaining advanced-family items and activate only semantics that current canonical owners/anchors can represent and evaluate truthfully.

B05 does not begin until B04-F closes.

## B04-E

[Original evidence](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-b04-e-closure-2026-09-19.md)

### Timeline / Temporal-Operational — B04-E Closure

- **Status:** ✅ CLOSED / PROVEN
- **Date:** 2026-09-19
- **Branch:** `feature/timeline-temporal-operational`
- **Slice:** B04-E Advanced-family applicability + integration hardening
- **Previous slice:** B04-D Movement Policy ✅ CLOSED / PROVEN
- **Next slice:** B04-F Whole-B04 closure
- **Candidate DB head:** `20260919_41`
- **Candidate topology:** `116|5|43|90|233|153|331|0|0|0`
- **CI:** not used; proof executed locally against real PostgreSQL

#### 1. Closure decision

```text
B04-E ✅ CLOSED / PROVEN
B04-F ⬜ NEXT
```

B04-E activated only advanced Temporal Constraint semantics that are truthful against already-canonical facts. It did not pull Session, Actual, Occurrence, generic heterogeneous relation, or solver ownership forward.

#### 2. Frozen applicability disposition

##### TC-008 — minimum / maximum planned Schedule duration

**Implemented and proven in B04-E.**

```text
subject              self-owned Activity | Event
family               duration
constrained facet    schedule.placement
rule kind            minimum | maximum
strength             hard | soft
value                positive exact duration in microseconds
evaluable candidate  exact absolute Schedule interval
```

Permanent distinction:

```text
planned Schedule duration
!= Activity estimated effort
!= Session elapsed duration
!= Session active duration
!= Actual duration
```

##### TC-009 — minimum contiguous Session duration

**Applicability gate closed; runtime deferred to B08 Session Runtime.**

Reopening trigger: canonical Session runtime/ownership exists and the constrained contiguous Session fact can be evaluated directly.

##### TC-010 — spacing / recovery

**Applicability gate closed; runtime deferred to B06/B08/B10 according to the anchor.**

Reopening trigger: the required previous Occurrence / Session / Actual anchor is canonical, queryable, and owned by its proper block.

No synthetic Activity/Event `last_at` field was introduced.

##### TC-011 — relative before / after

**Applicability gate closed; runtime persistence deferred.**

Reopening trigger: a reviewed bounded reference/relation contract exists for the exact heterogeneous target union and referenced temporal fact.

No `related_id + type`, opaque JSON relationship payload, or generic semantic Relationship root was invented.

#### 3. Persistence authority

B04-E introduced:

```text
20260919_40 b04_schedule_duration_constraints
20260919_41 b04_duration_runtime_read_acl
```

New canonical table:

```text
dante.temporal_constraint_duration_state
```

New governed mutation capability:

```text
dante.mutate_self_schedule_duration_constraint(...)
```

Shared routines extended rather than duplicated:

```text
dante.enforce_temporal_constraint_rule_totality()
dante.assert_absolute_schedule_move_hard_admissible(...)
```

The B04-D automatic-move path therefore cannot bypass current hard duration rules.

Runtime receives only the least-privilege read needed by the canonical application read/evaluation path; history/idempotency internals remain private.

#### 4. Application/evaluation authority

`TemporalConstraintApplication` remains the single canonical read/evaluation surface for boundary, window and duration rules.

Duration evaluation is deterministic and non-persistent:

```text
minimum: candidate_duration >= required_duration
maximum: candidate_duration <= required_duration
```

Hard violations make a candidate inadmissible. Soft violations remain admissible with an explanation.

Hard-set feasibility now also accounts for duration geometry. For example, a hard minimum duration longer than the available hard placement window is reported as an infeasible planning set; it is not an Outcome or claim about reality.

#### 5. Observed proof

##### PostgreSQL core / movement integration

```text
4 passed
B04_E_LIVE_TOPOLOGY=116|5|43|90|233|153|331|0|0|0
```

Covered:

```text
create / revise / retire
current/history monotonicity
expected-state CAS
idempotent replay
hard minimum blocks automatic move
soft maximum does not block automatic move
```

##### Canonical application / regression

```text
13 passed, 3 deselected
B04_E_LIVE_TOPOLOGY=116|5|43|90|233|153|331|0|0|0
```

Covered:

```text
duration read/evaluation
soft violation explanation
hard maximum rejection
boundary + window + duration composition
hard-set infeasibility from duration/window geometry
runtime duration SELECT ACL
B04-C window evaluator regression
B04-B/A application regression
```

##### Final Dictionary / catalog reconciliation

```text
3 passed
DATABASE_CURRENT_TOPOLOGY=116|5|43|90|233|153|331|0|0|0
B04_E_LIVE_TOPOLOGY=116|5|43|90|233|153|331|0|0|0
```

Proves exact parity across:

```text
Dictionary
SQLAlchemy mappings / MetaData
Alembic head 20260919_41
real PostgreSQL 18.6 catalog
runtime ACL
```

#### 6. Public API disposition

B04-E did **not** widen the public Temporal HTTP contract. Duration is integrated into the canonical application layer and database truth, but no new public route/model was activated in this slice.

Therefore B04-E does not claim or require OpenAPI/client churn. Whole-B04 B04-F must still run the exact public API inventory/snapshot regression required by the B04 execution plan.

#### 7. Permanent non-collapse preserved

```text
Temporal Constraint != Schedule
planned duration != estimated effort
planned duration != Session duration
planned duration != Actual duration
hard violation != impossible reality
evaluation != solver decision
violation != automatic mutation
proposal != accepted effect
constraint revision != Schedule revision
```

#### 8. Closure

All B04-E owned implementation and applicability obligations are explicitly resolved.

```text
B04-A ✅ CLOSED / PROVEN
B04-B ✅ CLOSED / PROVEN
B04-C ✅ CLOSED / PROVEN
B04-D ✅ CLOSED / PROVEN
B04-E ✅ CLOSED / PROVEN
B04-F ⬜ NEXT — Whole-B04 closure
```

B04-F owns whole-block regression, public API/OpenAPI inventory verification, applicable product/manual acceptance, and final B04 documentation/closure before B05 may begin.

## B04-F

[Original evidence](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-b04-f-closure-2026-09-20.md)

### Timeline / Temporal-Operational — B04-F / Whole-B04 Closure

- **Status:** ✅ CLOSED / PROVEN
- **Date:** 2026-09-20
- **Branch:** `feature/timeline-temporal-operational`
- **Slice:** B04-F Whole-B04 closure
- **Previous slice:** B04-E Advanced-family applicability ✅ CLOSED / PROVEN
- **Next block:** B05 Product Organization ⬜ NEXT
- **Candidate DB head:** `20260920_42`
- **Candidate topology:** `116|5|44|90|233|153|331|0|0|0`
- **CI:** not dispatched; evidence is local and real-stack only

#### 1. Closure decision

```text
B04-A ✅ CLOSED / PROVEN
B04-B ✅ CLOSED / PROVEN
B04-C ✅ CLOSED / PROVEN
B04-D ✅ CLOSED / PROVEN
B04-E ✅ CLOSED / PROVEN
B04-F ✅ CLOSED / PROVEN

B04 Temporal Constraints + Movement Policy ✅ CLOSED / PROVEN
B05 Product Organization ⬜ NEXT
```

B04 is closed as typed Temporal Constraint truth plus bounded Schedule Movement Policy. It does not claim a solver, recurrence execution, Session/Actual truth, multi-actor Authority, or Product Organization.

#### 2. Final semantic and persistence authority

The completed B04 contract preserves:

```text
Temporal Constraint != Schedule
Temporal Constraint != Movement Policy
Movement Policy != Authority itself
Movement Policy != solver result
hard planning violation != impossible reality
deadline passage != Outcome
constraint revision != Schedule revision
policy revision != Schedule revision
planned Schedule duration != estimated effort != Session/Actual duration
```

The final forward-only persistence addition is:

```text
20260920_42  dante.assert_schedule_placement_hard_admissible(uuid,jsonb)
```

Canonical Schedule establish/revise paths invoke this internal, `SECURITY DEFINER` hard-admissibility guard. It rejects unevaluable or violated current hard Temporal Constraints and grants no direct EXECUTE to runtime, migrator or `PUBLIC`.

The final Dictionary/SQLAlchemy/Alembic authority is reconciled at:

```text
Alembic     20260920_42
Tables      116
Views         5
Routines     44
Triggers     90
Indexes      233
FKs          153
CHECKs       331
```

#### 3. Whole-B04 evidence

Completed B04-A through B04-E closure records remain the exact evidence for their owned typed persistence, CAS/idempotency, API/OpenAPI/client, evaluator, movement-policy and applicability obligations.

B04-F adds and records the final cross-slice proof:

```text
B04-F constrained Activity + hard-Schedule PostgreSQL integration    4 PASS
B04-focused web runtime                                               5 PASS
web TypeScript                                                        PASS
Dictionary/current-catalog reconciliation                             _42 / 116|5|44|90|233|153|331|0|0|0
```

The direct PostgreSQL guard proof covers:

```text
atomic constrained Activity creation and idempotent replay
rollback when a child constraint operation collides
absolute placement inside a hard window is accepted
absolute placement outside a hard window is rejected
floating placement against an absolute hard window fails closed
rejected establish creates no Schedule
rejected revision leaves the current placement MaterialState unchanged
```

No B04-F public API widening was introduced. The public Temporal API/OpenAPI/client contract remains the one established and proven in the applicable B04-A/B/C slices; E and F add no invented public route or prototype-only claim.

#### 4. Real-stack manual product acceptance

The user executed the accepted real local stack flow on 2026-09-20:

```text
Activity → Da collocare → Opzioni avanzate → Vincolo: Finestra
save + reload
placement inside the hard window
attempted placement outside the hard window
```

Result: **PASS**. The accepted placement persisted; the outside placement was rejected and did not replace accepted Schedule truth.

Product-boundary clarification recorded during acceptance:

```text
Fascia = B02 coarse Schedule placement (for example, Mattina)
Fascia != Temporal Constraint
Orario = B02 precise Schedule placement
```

Therefore constraint authoring intentionally appears only for an Activity selected as `Da collocare`, under `Opzioni avanzate`. The UI’s preferred-window path remains fail-closed until its non-absolute semantics are genuinely activated; it is not B04 proof.

Movement Policy enforcement is proven by canonical application/PostgreSQL tests, not misrepresented as a solver or automated product UI.

#### 5. Explicit later ownership

```text
B05  Calendar / Life Area / Tags / product organization
B06  Routine / Recurrence / Occurrence baseline
B08  Session runtime
B09  participation / multi-actor Authority maturity
B10  Actual / Outcome / Confirmation
B12  solver / replanning / candidate search
```

No B04 table, API, UI field or status is reused to pretend that one of these later-owned semantics exists already.

#### 6. Closure

All frozen B04 capability items are either implemented/proven in B04-A through B04-F or explicitly transferred with an owner and reopening trigger. Same-change Dictionary, Alembic and workstream documentation are reconciled.

```text
B04 Temporal Constraints + Movement Policy ✅ CLOSED / PROVEN
Next authorized planning boundary              B05 Product Organization
```

## B05-A

[Original evidence](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-b05-a-closure-2026-09-20.md)

### B05-A — Life Area catalog closure record

- **Status:** CLOSED / PROVEN
- **Date:** 2026-09-20
- **Branch head proved:** `2e91fe73546d03b141fc83ae5e731d1242fdc260`
- **Alembic:** `20260920_45`
- **Observed PostgreSQL topology:** `119|5|48|90|239|158|344|0|0|0`
- **CI / Actions:** not run

#### Accepted direct evidence

The user pulled the candidate branch, applied all migrations to a fresh PostgreSQL
test database and ran the complete B05-A proof block. The first `_44` run passed
seven selected tests and observed the expected topology, but exposed one generated
CHECK identifier mismatch. Forward revision `_45` renamed that already validated
CHECK without altering rows, predicate or topology. The user then ran:

```bash
uv run --locked pytest -q --no-cov -m postgres \
  tests/integration/database/test_database_current_catalog.py
```

Result: `1 passed in 6.00s`.

#### Closed obligations

- LR-12 Life Area is an actor-local product profile, never a NativeRef owner.
- Guarded create/list/rename/reorder/archive/hide-show/appearance operations are
  self-scoped, idempotent and have direct PostgreSQL proof.
- Runtime has only bounded function EXECUTE; raw profile/receipt table access is
  denied.
- Dictionary, SQLAlchemy mappings, Alembic, exact catalog tests, OpenAPI snapshot
  and generated client are synchronized at the proved head.

#### Boundary retained

B05-A does not assign Activity/Event items. B05-B owns the typed actor-local
primary-assignment relation, atomic new-item authoring, reassignment and legacy
reconciliation. Archive remains non-destructive; B05-B must reject new assignment
to an archived area while retaining prior assignments for later reads.

## B05-B

[Original evidence](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-b05-b-closure-2026-09-20.md)

### B05-B — actor-local primary Life Area assignment closure

- **Status:** CLOSED / PROVEN
- **Date:** 2026-09-20
- **Proved branch head:** `1ba879cc3874e14c355b627d5badfb7ece2f09c8`
- **Alembic:** `20260920_46`
- **Expected topology asserted by direct PostgreSQL test:** `123|5|54|90|245|170|354|0|0|0`
- **CI / Actions:** not run

The user fast-forwarded to the proved branch and ran the eight selected PostgreSQL
test modules from the B05 handoff. Result: **16 passed in 26.47s**. The first
attempt stopped during pytest collection because legacy regression tests used a
top-level helper import incompatible with the project's importlib mode. The
test-only repair was published at the proved head; all 16 tests then passed.

The selected proof includes the current whole-database/Dictionary/SQLAlchemy/
Alembic catalog, `_46` actor-local assignment/receipt and runtime ACL tests,
Life Area catalog, B04-D/E catalog regressions, Activity/Event creation and
B04-F constrained authoring. No prototype-only evidence was counted.

Two typed relations give each self-organizing Person at most one current primary
area for an Activity or Event, without becoming a Domain owner or duplicating
canonical items. All new backend creates bind an area atomically. Legacy items
remain explicitly unassigned and discoverable for reconciliation; there is no
invented default or database totality claim. Archived targets reject new
assignments; existing assignments/history remain discoverable. B04 scheduling
truth is independent of area visibility. Frontend migration remains B05-D.

Next gate: B05-C secondary actor-local multi-valued Tags, distinct from the
primary area, Goal, Plan, Context, Place and provider calendars.

## B05-C

[Original evidence](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-b05-c-closure-2026-09-20.md)

### B05-C — secondary actor-local Tags closure

- **Status:** CLOSED / PROVEN
- **Date:** 2026-09-20
- **Proved branch head:** `8d751ab22c93a64e49b02543b074d69c4fa098f4`
- **Alembic:** `20260920_47`
- **Expected topology asserted by direct PostgreSQL test:** `129|5|60|90|254|185|366|0|0|0`
- **CI / Actions:** not run

The user fast-forwarded to the proved branch and ran the ten selected direct
PostgreSQL integration test modules. Result: **26 passed in 39.12s**. This
includes the B05-C catalog and typed association proofs, B05-A/B regression,
whole-database/Dictionary/SQLAlchemy/Alembic catalog and B04/B01/B03
regressions. The reported test output is the direct proof; the topology string
is the expected value asserted by the passing catalog test, not an independent
manual inventory of the user's database.

Tags are actor-local secondary many-valued LR-12 product labels, not primary
Life Areas, Domain owners, Goal/Plan/Context/Place, Schedule or an inferred
hierarchy. The catalog has revisioned, non-destructive rename/archive and
immutable acceptance receipts; Activity and Event associations use separate
typed relations and receipts. Existing edges remain visible after archive;
new attachment to an archived Tag is refused. Operations enforce self scope,
typed item ownership, replay and runtime ACL. The migration, mappings,
Dictionary/scope, Temporal API inventory, exported OpenAPI and generated client
are present at the proved head.

Next gate: B05-D frontend product integration, including the canonical Life
Area create/read/edit and grouped/focused Timeline views, separate Tag editing,
and postponed Event rediscovery without invented clock placement. Legacy
unassigned items remain explicit; no synthetic `personale` assignment is proven.

## B05-D

[Original evidence](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-b05-d-closure-2026-09-21.md)

### Timeline / Temporal-Operational — B05-D Product Integration Closure

- **Status:** ✅ CLOSED / PROVEN
- **Date:** 2026-09-21
- **Branch:** `feature/timeline-temporal-operational`
- **Alembic source:** `20260921_48`
- **Expected topology:** `129|5|62|90|254|185|366|0|0|0`
- **CI / Actions:** not launched

#### Delivered boundary

The production Timeline now resolves canonical Activity/Event rows through the
actor-local typed Life Area assignment relation, preserves a visible explicit legacy
unassigned group, and never manufactures `personale`/Personal as a database identity.
An active canonical Life Area is required before production creation is enabled.
Hidden areas are presentation state only: the assignment and all Schedule truth remain
intact.

Secondary Tags remain independent actor-local many-valued edges. Postponed Events have
a separate Event-only discovery panel. `_48` exposes only EventRef, ScheduleRef, the
real unschedule receipt and optional primary-area basis; no placement form or clock time
is fabricated. Replan verifies the actor/Event/Schedule pair, composes the governed
unschedule Undo and normal Schedule revision in one transaction, preserves identity and
replay semantics, and re-enters B04 admissibility through the established revision path.

#### User-run proof

```text
generated source determinism                         PASS
api-client TypeScript                                PASS
web TypeScript                                       PASS
selected existing web tests                          36 PASS
B05-D organization web tests                         5 PASS
selected PostgreSQL/API/catalog tests                24 PASS (36.39s)
```

The PostgreSQL set includes B05-A/B/C, B03 Event lifecycle including the new postponed
Event discovery/replan proof, current catalog/Dictionary, B04-D/E catalog probes and
B04-F constrained application regression. The web set includes remote Event, remote
Activity, schedule-form, state, remote organization and canonical group/no-default-area
proof. The public API snapshot/client regenerated deterministically before the gate.

#### Exit decision

```text
B05-D Product Integration ✅ CLOSED / PROVEN
B05-E Whole-block closure 🟡 ACTIVE
```

B05-E still owns the whole-block reconciliation: explicit ORG/B05 ledger discharge,
manual product walkthrough and final closure decision. It does not reopen B05-D
semantics without new evidence.

## B05-E

[Original evidence](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-b05-e-closure-2026-09-21.md)

### Timeline / Temporal-Operational — B05-E Whole-Block Closure

- **Status:** ✅ CLOSED / PROVEN
- **Date:** 2026-09-21
- **Branch:** `feature/timeline-temporal-operational`
- **Persistence frontier:** Alembic `20260921_48`
- **Topology:** `129|5|62|90|254|185|366|0|0|0`
- **CI / Actions:** not launched

#### Reconciled block

B05 establishes actor-local LR-12 Life Area organization and secondary product Tags without creating a Domain owner, generic Context, Schedule truth, sharing grant or inferred default area. New Activity/Event creation binds the authorized primary Life Area atomically; historical rows remain explicit legacy-unassigned inventory until separately reconciled.

`_43`–`_45` prove the Life Area catalog lifecycle. `_46` proves typed Activity/Event primary assignment and atomic create binding. `_47` proves distinct typed secondary Tags. `_48` completes frontend integration and bounded Event-only postponed discovery/replan.

#### Evidence

```text
database/current-catalog proof                         PASS
B05-B selected PostgreSQL proof                        16 PASS
B05-C selected PostgreSQL proof                        26 PASS
B05-D generated/client/typecheck + web proof          PASS (41 selected web)
B05-D PostgreSQL/API/catalog proof                     24 PASS
real-stack manual B05-E walkthrough                    PASS
```

The completed manual walkthrough confirmed all product-facing B05 paths: Life Area/Tag organization, grouped Timeline use, Event postponement and immediate Event-only rediscovery, Activity unschedule and immediate Planning Tray refresh, restoration, and `+` creation once an active Life Area is present. No Event was represented as an Activity and no time or assignment was fabricated.

#### Closure decision

```text
B05 Product Organization ✅ CLOSED / PROVEN
Next block: B06 Routine / Recurrence / Occurrence Baseline
```

## B06-A

[Original evidence](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-b06-a-closure-2026-09-21.md)

### Timeline / Temporal-Operational — B06-A Closure

- **Status:** ✅ CLOSED / PROVEN
- **Date:** 2026-09-21
- **Branch:** `feature/timeline-temporal-operational`
- **Database head:** `20260921_51`
- **Expected topology:** `135|5|68|90|263|201|381|0|0|0`
- **CI / Actions:** none launched

#### Delivered boundary

B06-A establishes a self-owned Routine source with guarded title/lifecycle
(`active`, `paused`, `ended`), actor-local primary Life Area and secondary
Product Tags. Source commands have immutable idempotency receipts and CAS
where a source or assignment revision is meaningful.

CP6 requires a canonical Routine to carry a current `routine.recurrence`
MaterialState. Creation therefore atomically establishes a **separate**,
caller-specified initial `daily` / `floating_local` Recurrence with start date
and optional wall time. This is not an Occurrence, Activity or Schedule and
does not materialize any future instance.

The closing forward repairs are deliberately retained as migrations:

```text
20260921_49  Routine source/product capability
20260921_50  CP6-required initial Recurrence companion
20260921_51  qualified PL/pgSQL source/Life Area commands
```

No accepted migration was rewritten. The last repair preserves
`#variable_conflict error` and qualifies relation columns instead of weakening
the database guardrail.

#### Direct proof

User-run locally, with no CI/Actions:

```text
26 passed in 39.19s
```

The selection covered B06-A Routine creation/companion, self isolation,
idempotent replay/collision, lifecycle/CAS, Life Area reassignment, Tag
detach, runtime ACL and catalog reconciliation, plus affected B03–B05/B04
regressions. OpenAPI export/client generation and API-client typecheck also
completed successfully.

#### Explicitly deferred

B06-A does not author or revise general Recurrence families, generate or
materialize Occurrences, create occurrence exceptions/skips, create Schedule
placements or project recurring data into Timeline. Those boundaries remain
B06-B through B06-D.

**Next:** B06-B — full guarded Routine/Event Recurrence authoring for the four
CP6 families, effective boundaries, immutable history and explicit DST policy.

## B06-B

[Original evidence](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-b06-b-closure-2026-09-22.md)

### Timeline / Temporal-Operational — B06-B Closure

- **Status:** ✅ CLOSED / PROVEN
- **Date:** 2026-09-22
- **Branch:** `feature/timeline-temporal-operational`
- **Application proof head:** `e1f7101194f6d6445d7be906e2cd274827c6388e`
- **Database head:** `20260922_54`
- **Expected topology:** `139|5|73|92|269|209|389|0|0|0`
- **CI / Actions:** none launched

#### Delivered boundary

B06-B establishes guarded self-scoped Recurrence authoring for exactly two
source owners—Routine and Event—and all four CP6 families:

```text
calendar_wall_clock
elapsed_interval
quota_per_period
cyclic_positional
```

Each accepted mutation creates an immutable owner-bound MaterialState, closes
and opens current-history atomically, moves the bounded current facet under
expected-state CAS and records an actor-local idempotency receipt. Replaying the
same operation returns the accepted state; changed intent and stale state fail.

Named-zone calendar truth persists the IANA zone plus explicit immutable DST
policy: nonexistent civil candidates are structurally skipped and ambiguous
civil candidates resolve to exactly one declared `earlier | later` instant.
Floating-local, named-zone and absolute/elapsed semantics remain distinct.

#### Persistence authority

```text
20260922_52  immutable Routine/Event Recurrence authoring,
             owner-specific receipts and explicit DST policy
20260922_53  forward-only current-state reader repair
20260922_54  forward-only selector-validation repair
Topology     139|5|73|92|269|209|389|0|0|0
```

Runtime retains execute-only self-scoped capability access. Raw CP6 and B06-B
tables remain unavailable to the runtime role. Dictionary, SQLAlchemy mapping,
Alembic head and database catalog are reconciled.

#### Direct proof

User-run locally:

```text
2 passed in 0.58s    Pydantic/API positional non-zero contract
1 passed in 0.45s    canonical Decimal-safe idempotency fingerprint
28 passed in 41.66s PostgreSQL authoring/catalog/ACL/regression selection
API-client typecheck PASS
```

The PostgreSQL selection proves Routine/Event ownership, all four families,
named-zone DST persistence, open/until/count ranges, CAS, replay/collision,
current/history, self isolation, execute-only ACL, catalog exactness and
affected B03–B06 regressions.

#### Semantic stop-line

B06-B creates no Occurrence, fake Activity, Event instance, Schedule, Session,
Actual or Timeline expansion. One-occurrence exception/skip, explicit extra,
bounded generation checkpoint, structural exclusion and this-vs-future
reconciliation remain B06-C. Shared Occurrence Schedule, Timeline projection
and functional recurring UI remain B06-D.

**Next:** B06-C — canonical bounded Occurrence checkpoint and scope.

## B06-C

[Original evidence](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-b06-c-closure-2026-09-22.md)

### Timeline / Temporal-Operational — B06-C Closure

- **Status:** ✅ CLOSED / PROVEN
- **Date:** 2026-09-22
- **Branch:** `feature/timeline-temporal-operational`
- **Application proof head:** `ff92caf52245937f38ee91bf0bebd916fc854f79`
- **Database head:** `20260922_55`
- **Proven topology:** `145|5|87|92|285|223|408|0|0|0`
- **CI / Actions:** none launched

#### Delivered boundary

B06-C establishes the bounded self-scoped Occurrence checkpoint for Routine and
Event over immutable Recurrence history. It supports all four accepted families,
selects the exact governing MaterialState at each coordinate, and reuses or
materializes one canonical Occurrence identity under deterministic locks.

The checkpoint uses a half-open actor-zone civil range of at most 62 days and
rejects more than 10,000 evaluated Occurrences atomically. Named-zone gaps do
not generate a coordinate; overlaps resolve exactly once using the persisted
policy. Elapsed coordinates remain absolute and quota coordinates remain
flexible periods without invented slot times or ordinals.

Explicit extra, immutable skip and pre-generation structural exclusion remain
distinct operations. Accepted operations replay exactly, including empty
checkpoint results and replay after a Routine lifecycle change. Concurrent
checkpoints converge on the same canonical identities.

#### Persistence authority

```text
20260922_55  bounded checkpoint receipts/results,
             explicit-extra receipts, immutable skips and exclusions,
             fourteen self-scoped SECURITY DEFINER capabilities
Topology     145|5|87|92|285|223|408|0|0|0
```

Runtime and migrator roles have no direct access to the six B06-C control
tables. Runtime direct writes to the five CP6 Occurrence-generation tables are
retired; materialization is execute-only through the governed B06-C boundary.
Dictionary, SQLAlchemy, Alembic and the live PostgreSQL catalog reconcile.

#### Direct proof

User-run locally:

```text
generated sources deterministic/current             PASS (271 files)
API-client typecheck                                 PASS
targeted Ruff check                                  PASS
targeted Ruff format check                           PASS (4 files)
selected evaluator/API/OpenAPI tests                 22 PASS
post-fix evaluator rerun                             16 PASS
selected PostgreSQL/catalog/ACL regressions          41 proven
post-fix Occurrence PostgreSQL rerun                  3 PASS
```

The first PostgreSQL run passed 40 tests and exposed one real cyclic-read
projection defect: the shared Occurrence reader returned only the calendar
`generated_date`. The repair projects the calendar or cyclic date according to
the populated typed coordinate; the complete three-test Occurrence PostgreSQL
file then passed. The final proof also includes all-family evaluation,
revision-zone boundaries, concurrency, replay/collision, lifecycle stop,
self-isolation, Role-13 provenance and execute-only ACL.

#### Semantic stop-line

B06-C creates no Schedule placement, Timeline projection, recurring UI flow,
Activity copy, Session, Actual or Outcome. Shared Occurrence Schedule and
Timeline integration remain B06-D; whole-block reconciliation remains B06-E.

**Next:** B06-D — shared Schedule, bounded Timeline projection and functional UI.

## B06-D

[Original evidence](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-b06-d-closure-2026-09-23.md)

### Timeline / Temporal-Operational — B06-D Closure

- **Status:** ✅ CLOSED / PROVEN
- **Date:** 2026-09-23
- **Branch:** `feature/timeline-temporal-operational`
- **Application proof head:** `5abd55a2c032a1f76aa3cdc8ef15700fc7666755`
- **Database head:** `20260923_57`
- **Proven topology:** `145|5|88|92|285|223|408|0|0|0`
- **CI / Actions:** none launched; proof was user-run locally

#### Delivered boundary

B06-D extends canonical B06-C Occurrences into the existing shared Schedule and Timeline surfaces without creating a second scheduling model or browser-generated recurrence state.

The delivered flow is:

```text
real Routine / recurring Event authoring
→ explicit bounded backend checkpoint
→ canonical Occurrences
→ optional existing shared Schedule per Occurrence
→ read-only bounded Timeline projection
→ one-instance Schedule revise / unschedule / Undo
→ authoritative browser refetch
```

Routine and recurring Event authoring use real backend Recurrence operations. The browser does not manufacture future Occurrences. The visible Timeline window is checkpointed explicitly before read, and Timeline `GET` remains read-only.

#### Shared Schedule authority

Migration `_56` widens the existing self-scoped Schedule establish/revise/unschedule/Undo capabilities to derive Occurrence ownership through its Routine/Event source. Schedule identity, typed placement payloads, MaterialState/current/history, CAS, idempotency and monotonic Undo semantics remain the same authority used by Activity and Event.

An Occurrence with no current Schedule remains a valid expected Occurrence. Establishing a Schedule does not replace its source, governing Recurrence MaterialState or generation coordinate.

#### Timeline projection and least privilege

The final projection precedence is:

```text
skipped Occurrence                    → no active Timeline item
current Occurrence Schedule           → one scheduled_occurrence item
generated calendar without Schedule   → one expected calendar item
generated elapsed without Schedule    → one expected instant item
generated quota without Schedule      → one flexible-period item
generated cyclic without Schedule     → one expected date/position item
explicit extra without coordinate     → no Timeline item
structural exclusion                  → no Occurrence / no Timeline item
```

Expected coordinate and accepted placement are not emitted as duplicate cards. Quota and cyclic expectations retain their actual precision; no fake weekday, clock time or duration is fabricated.

Local proof exposed an important ACL defect in the first Timeline implementation: runtime projection attempted direct reads from B06-C provenance tables. That implementation was rejected rather than solved with broader grants. Forward migration `_57` adds exactly one bounded, self-scoped, execute-only `SECURITY DEFINER` capability:

```text
list_self_expected_occurrences_in_window(uuid,date,date,text)
```

It validates a finite positive half-open actor-zone range of at most 62 days. Runtime retains zero direct grants on the private Occurrence provenance tables. Scheduled Occurrence provenance composes the pre-existing `get_self_occurrence` capability; Routine source metadata is read through the pre-existing `list_self_routines` capability rather than direct `routine_intention` access.

Therefore `_57` changes only the routine count:

```text
145 tables
5 views
88 routines
92 triggers
285 physical indexes
223 foreign keys
408 CHECK constraints
0 enums/domains
0 sequences/materialized/partitioned
0 RLS policies
```

Dictionary, Alembic and both whole-catalog tests reconcile at `_57`.

#### Functional UI boundary

B06-D wires the existing recurrence Create intent to canonical Routine/recurring Event authoring, performs checkpoint-before-read, hydrates expected/scheduled Occurrence items, inherits source organization rather than cloning per-Occurrence organization, and provides the bounded one-instance `Pianifica` path through the existing Schedule engine.

A new Occurrence Schedule requires explicit placement information. The UI does not invent a duration. Calendar/elapsed coordinates may only seed information already contained in canonical expected truth; quota/cyclic expectations remain untimed until the user supplies a real placement. Mutations complete through authoritative invalidation/refetch rather than optimistic canonical patches.

#### Direct proof

User-run locally after the final repairs:

```text
focused Occurrence Schedule PostgreSQL test        1 PASS
B06-D backend + catalog gate                       11 PASS
web TypeScript typecheck                           PASS
focused B06-D web Vitest files                     4 PASS
focused B06-D web Vitest tests                    18 PASS
```

The final `11 PASS` PostgreSQL gate included:

```text
test_b06_occurrence_schedule.py
test_b06_recurring_authoring.py
test_database_current_catalog.py
test_current_catalog.py
```

It proves shared Schedule identity/history/replay/self-scope, recurring authoring integration and `_57` Dictionary/Alembic/PostgreSQL catalog parity. The focused web proof covers Occurrence Schedule transport, Timeline parsing, expected-Occurrence scheduling and recurring Create runtime behavior.

#### Semantic stop-line

B06-D adds no Session, Actual, Outcome, Responsibility/Participation, completion-relative or anchor-stream-relative recurrence, solver/replanning, provider synchronization, analytics or broad B07 UI redesign.

B06-D is therefore **CLOSED / PROVEN**. Whole-B06 reconciliation and the real-stack recurring Routine/Event walkthrough remain B06-E.

**Next:** B06-E — whole-block closure, broad direct local regression and real-stack recurring walkthrough.

## B06-E

[Original evidence](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-b06-e-closure-2026-09-23.md)

### Timeline / Temporal-Operational — B06-E Whole-B06 Closure

- **Status:** ✅ CLOSED / PROVEN
- **Date:** 2026-09-23
- **Branch:** `feature/timeline-temporal-operational`
- **Closing DB authority:** PostgreSQL 18.6 / Alembic `20260923_57`
- **Closing proven topology:** `145|5|88|92|285|223|408|0|0|0`
- **CI / Actions:** not used; proof is direct local user-run evidence

#### 1. Closure decision

B06 Routine / Recurrence / Occurrence Baseline is closed as a whole.

```text
B06-A Routine source core                         ✅ CLOSED / PROVEN
B06-B Recurrence authoring                        ✅ CLOSED / PROVEN
B06-C canonical Occurrence checkpoint             ✅ CLOSED / PROVEN
B06-D shared Schedule / Timeline / functional UI  ✅ CLOSED / PROVEN
B06-E whole-block reconciliation + real-stack     ✅ CLOSED / PROVEN
B06 whole block                                   ✅ CLOSED / PROVEN
```

No new persistence was required for B06-E. The closing authority remains Alembic `_57`.

#### 2. Semantic closure retained

The closure preserves the fixed non-collapse contract:

```text
Activity != Event != Routine
Routine != Recurrence
Recurrence != Occurrence
Occurrence != Schedule
Schedule != Session != Actual != Outcome
projection != canonical truth
current accepted state != latest row
idempotency key != Domain identity
```

A recurring Activity intent is authored as a Routine source; a recurring Event remains an Event source. Recurrence remains immutable owner-bound generation state. Occurrence remains the stable expected-instance identity. Schedule remains an optional accepted temporal placement of a materialized Occurrence and is not a second Occurrence identity model.

#### 3. Whole-block proof reconciled

B06-E does not replace the direct evidence of A–D; it reconciles it into the whole-block closure.

Observed user-run evidence carried forward:

```text
B06-A  26 selected PostgreSQL/catalog regressions + OpenAPI/client generation/typecheck
B06-B  1 fingerprint + 28 selected PostgreSQL/catalog regressions + API/client proof
B06-C  22 selected evaluator/API/OpenAPI tests + 41 selected PostgreSQL/catalog/ACL tests
B06-D  1 focused Occurrence Schedule PostgreSQL test + 11 backend/catalog tests
       web typecheck + 18 focused Vitest tests
```

Final B06-E repair/sanity evidence after runtime-boundary test reconciliation:

```text
generated:check                 PASS
API-client typecheck            PASS
web typecheck                   PASS
focused B06/runtime Vitest      6 files / 37 tests PASS
```

The real-stack local walkthrough was then performed against the persistent dogfood database at Alembic `_57`. The user confirmed that created Timeline/Event/recurring state survives browser reload (`F5`) and that the previously suspected disappearing-item condition is no longer reproducible. The walkthrough was accepted with no remaining B06 blocker.

#### 4. Product/runtime closure

The closed B06 product path is:

```text
Routine/Event source
→ current/effective Recurrence MaterialState
→ explicit bounded backend checkpoint
→ canonical Occurrence identity/provenance
→ optional shared Schedule
→ read-only Timeline projection
```

The browser does not manufacture canonical future Occurrences. Timeline `GET` remains read-only. Expected and scheduled projections obey single-item precedence. Quota/flexible recurrence does not gain fabricated exact time. Source Life Area/Tag organization is inherited rather than cloned onto Occurrence.

Least-privilege closure remains as proven in B06-D: `_57` exposes bounded expected-Occurrence Timeline reads through a governed execute-only capability; scheduled Occurrence provenance and Routine presentation reuse existing self-scoped capabilities rather than restoring direct runtime reads on private provenance/source tables.

#### 5. Explicitly not pulled into B06

The following remain later-owned:

```text
Session runtime / execution tracking
Actual / Outcome / Confirmation / Resolution
Responsibility / Participation / sharing authority
completion-relative or anchor-stream-relative recurrence
reminders
solver / automatic replanning / optimization search
provider / offline / multi-device synchronization
analytics / statistics / signals
broad UI/UX consolidation beyond the functional B06 proof surface
```

#### 6. Final state

```text
B06 Routine / Recurrence / Occurrence Baseline ✅ CLOSED / PROVEN
DB frontier                                  20260923_57
Topology                                     145|5|88|92|285|223|408|0|0|0
```

The next roadmap step is intentionally **not selected by this closure record**. B07 remains the documented next ordered block and B08 remains Session Runtime, but the post-B06 sequencing choice (including a possible deliberate B07 deferral in favor of B08) must be discussed and recorded separately before implementation begins.

## B09-D

[Original evidence](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-b09-d-closure-2026-09-25.md)

### B09-D — Responsibility / Participation whole-block closure record

- **Branch:** `feature/timeline-temporal-operational`
- **Baseline:** B09-C proven at Alembic `20260925_69`, topology `158|5|109|93|303|254|433`
- **State:** CLOSED / PROVEN — automated gate and user real-app walkthrough passed
- **Scope:** B09-A typed roles + B09-B guarded authoring + B09-C owner-local non-Account Persons

#### Accepted contract

B09 models one current responsible Person on an Activity or Event and required/optional expected participation of Persons in an Event. These are independent relations over existing subjects. An owner may register a native Person without creating an Account, provide an owner-local display label, correct that label under revision control, assign/remove Responsibility and establish/change/remove expected Event Participation. Authenticated API and Timeline controls must read back canonical results.

B09 establishes no invitation delivery, acceptance/decline workflow, Account collaboration, shared calendar authority, Actual attendance, Event Actual, Outcome or completion. Home `+` participant email textareas are owned by B14; they must not be represented as native Person references until that boundary is resolved.

#### Existing proven substrate

- B09-A `_66`: three typed role relations; PostgreSQL and Dictionary/catalog proof.
- B09-B `_67`–`_68`: guarded, replay-safe role mutations and Timeline authoring.
- B09-C `_69`: owner-local Person catalog, immutable create/rename receipts, NativeAddress and no Account; user-run generated check, typechecks, 7 web, 11 backend OpenAPI/API and 18 PostgreSQL tests passed on 2026-09-25. Client generated artifacts committed at `875aaf48`.

#### B09-D integrated proof

The added API/PostgreSQL test `tests/integration/temporal/test_b09_d_whole_block.py` exercises:

1. Two authenticated Accounts and one native Person referent without an Account.
2. Person creation, exact replay, operation-id reuse rejection, rename and stale revision rejection.
3. Owner-local listing and the second Account's inability to read/mutate the first Account's Person or subjects.
4. Activity and Event Responsibility, Event expected Participation, readback, requirement change, clear and remove.
5. Responsibility and Participation independence, durable native identity, and zero Actual and Session creation.

The UI test extends `responsibility-controls.test.tsx` with a created Person, label correction, persisted Responsibility and expected Participation, followed by both removals.

**Automated B09-D result (user-run, 2026-09-25):** web typecheck exit 0; focused responsibility controls and remote source tests 8 passed across 2 files (exit 0); focused PostgreSQL B09-D/B09-C/B09-B/B09-A/current-catalog suite 18 passed (exit 0). The checkout reported no changes in `git status --short`. These results validate the candidate branch only.

#### User real-app verification — required before whole-B09 closure

**State:** PASSED / USER-REPORTED 2026-09-25. The user reran the real stack after the Agenda read, card-title interaction and Person-assignment clarity repairs, then reported that everything works. The walkthrough therefore proves the expected Timeline flow: Event detail/Agenda opens; a local Person can be created and assigned as current Responsibility; expected Participation remains independently editable; and Timeline cards open by title. B15 still owns the separate whole-vertical regression.

Run the app using the existing `run-access-auth-stack.py` local workflow, then:

1. Create an Activity and an Event in a Life Area, place both on Timeline and open each detail; neither needs a Session or Actual.
2. Create a Person named Anna from the role controls. Confirm Anna appears as a selectable Person after a refresh, without signing Anna in.
3. Assign Anna Responsibility for the Activity and Event. Refresh both: the holder remains Anna. Correct Anna's local name and confirm both labels follow the correction.
4. On the Event set Anna's expected Participation to required, switch it to optional and refresh. Confirm Responsibility stays unchanged. Remove expected Participation and confirm the Event shows none after refresh.
5. Remove Event Responsibility and confirm Activity Responsibility stays with Anna. Verify the Event continues to exist and no actual attendance/completion is presented as a consequence.
6. If two authenticated Accounts are available, confirm the second Account cannot see Anna or edit the first Account's Activity/Event. The automated PostgreSQL test separately proves the access and identity boundary.

Record observed behavior and any failure precisely. No screenshot or test output may be pre-labelled PASS.

#### Closure decision

Focused automated proof and the user real-app result are recorded. B09-D and B09 are closed on this candidate branch. The local candidate branch remains separate from protected-main integration. B10 follows B09.

## B10-A

[Original evidence](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-b10-a-closure-2026-09-25.md)

### Timeline / Temporal-Operational — B10-A Closure Evidence

- **Status:** CLOSED / PROVEN
- **Date:** 2026-09-25
- **Branch:** `feature/timeline-temporal-operational`
- **Block:** B10-A — Actual / realization core
- **Proven Alembic head:** `20260925_74`
- **Proven topology:** `159|5|115|93|305|258|435`
- **Generated client commit:** `780c612dfbb48457784f0ef61cb2394c760f9e3d`
- **Manual real-app proof:** deliberately deferred to B10-E

#### 1. Closed capability

B10-A activates explicit Actual realization over the existing CP6 Actual substrate for exactly these native subject families:

```text
Activity
Event
Occurrence
```

Canonical boundaries preserved:

```text
Session END != Actual
absence of Actual = unknown
absence of Actual != realization_occurred=false
Actual != Outcome != Confirmation
current accepted state != latest row
Session evidence != Actual identity
idempotency key != Actual identity
```

The accepted realization is append-only MaterialState truth with explicit current binding/history. Optional realized timing is bounded to `instant | start_only | interval`. Optional Session evidence preserves both the exact `session_ref` and exact `session_timing_material_state_ref`.

#### 2. Persistence chain

```text
20260925_70  guarded self-scoped Actual realization authoring/read + idempotency receipt
20260925_71  exact Activity/Event/Occurrence family binding
20260925_72  forward repair for CP6 Actual/scoped-address owner creation order
20260925_73  canonical family-aware write/read signatures; retire hidden overloads
20260925_74  qualify current-history correction + canonical bounded FK name
```

Final B10-A database topology:

```text
Tables      159
Views       5
Routines    115
Triggers    93
Indexes     305
FKs         258
CHECKs      435
Enums       0
Domains     0
Sequences   0
```

Runtime does not receive raw mutation authority over the Actual realization family. Consequential writes remain behind bounded `SECURITY DEFINER` capabilities.

#### 3. Vertical surface

B10-A closes the full vertical slice:

```text
PostgreSQL / Alembic / Dictionary / SQLAlchemy
→ Actual application service
→ Activity/Event/Occurrence HTTP API
→ OpenAPI
→ generated API client
→ Timeline Actual controls
→ local automated acceptance
```

The minimal Timeline surface distinguishes:

```text
no Actual                  → unknown
realization_occurred=true  → occurred
realization_occurred=false → known non-realization
```

Outcome, Confirmation, completion/result vocabulary, finish-early semantics and broader reconciliation remain outside B10-A.

#### 4. Acceptance evidence

User-run local acceptance on 2026-09-25 established the final PostgreSQL/application/catalog gate:

```text
14 passed in 25.06s
POSTGRES TEST EXIT: 0
```

The passing command covered:

```text
tests/integration/temporal/test_b10_a_actual_realization.py
tests/integration/temporal/test_b10_a_actual_api.py
tests/integration/temporal/test_b08_a_session_runtime.py
tests/integration/temporal/test_b09_d_whole_block.py
tests/integration/database/test_current_catalog.py
tests/integration/database/test_database_current_catalog.py
```

Earlier in the same B10-A local gate, repository generation/check, API-client typecheck, web typecheck, focused web tests and OpenAPI inventory had already passed. The generated OpenAPI/Orval artifacts were then committed and pushed as:

```text
780c612dfbb48457784f0ef61cb2394c760f9e3d
feat(api-client): generate B10-A Actual contracts
```

No CI/GitHub Actions were used. Tests were run locally by the user.

#### 5. Acceptance repairs discovered by local proof

The local gate found and closed real persistence defects rather than weakening the tests:

```text
_72  owner/scoped-address creation ordering under CP6 constraints
_73  hidden PostgreSQL overloads incompatible with exact Dictionary representation
_74  PL/pgSQL Actual current-history column ambiguity
_74  overlong receipt FK name normalized below PostgreSQL identifier limit
```

Dictionary, SQLAlchemy mappings, ACL expectations and current-catalog snapshots were reconciled to the final `_74` catalog.

#### 6. Closure decision

B10-A is **CLOSED / PROVEN**.

No B10-A manual real-app walkthrough is required now. Per the workstream execution rule, the integrated real-app proof for B10 is performed only after B10-E.

Next block: **B10-B — Outcome**. Before implementation, its gate is only the proposed change/file surface for user approval.

## B10-B

[Original evidence](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-b10-b-closure-2026-09-25.md)

### Timeline / Temporal-Operational — B10-B Outcome closure evidence

Status: **CLOSED / PROVEN — 2026-09-25**

B10-B materializes contextual Outcome semantics as a distinct layer after Actual and before Confirmation.

#### Proven boundaries

```text
Actual != Outcome
Expected outcome != Outcome
Outcome != Confirmation
Outcome != Observation
Outcome does not retroactively redefine Session or Actual
absence of Outcome != implicit success/failure
current accepted Outcome state != latest row
idempotency receipt != Outcome identity
```

Outcome identity is stable for one Actual. Disposition is an append-only MaterialState facet pinned to the exact Actual realization MaterialState that it interprets. `disposition_code` remains contextual; B10-B does not introduce a universal completed/failed/skipped Outcome enum.

#### Proven persistence frontier

Published immutable chain:

```text
20260925_75  initial Outcome capability
20260925_76  forward-only Outcome disposition reconciliation
20260925_77  forward-only Outcome ScopedAddress owner-dispatch repair
20260925_78  forward-only Outcome MaterialState totality-dispatch repair
```

Proven database frontier:

```text
Alembic  20260925_78
Topology 163|5|119|93|317|268|440
```

Canonical physical family:

```text
dante.outcome
dante.outcome_disposition_state
dante.outcome_disposition_current_history
dante.outcome_disposition_operation
facet: outcome.disposition
```

#### Proven public/application surface

```text
POST /api/v1/temporal/actuals/{actual_ref}/outcome
GET  /api/v1/temporal/actuals/{actual_ref}/outcome
GET  /api/v1/temporal/outcomes/{outcome_ref}/history
```

Application/API writes carry the exact `actual_realization_material_state_ref`, preserve explicit current-state history, enforce optimistic correction through `expected_material_state_ref`, and keep Outcome distinct from Confirmation.

The B10-B vertical includes:

```text
PostgreSQL capability + forward repairs
SQLAlchemy mappings/addressing
Dictionary + scope/current-catalog reconciliation
Outcome runtime/application/API
OpenAPI inventory
remote web data source + Timeline Outcome controls
focused backend/API/web tests
generated OpenAPI/Orval client artifacts
```

#### User-local automated proof

Non-PostgreSQL gate:

```text
API generation       PASS
API client typecheck PASS
web typecheck        PASS
web tests            14/14 PASS
OpenAPI inventory    3/3 PASS
```

PostgreSQL re-proof after `_77/_78`:

```text
13 passed in 26.18s
POSTGRES TEST EXIT: 0
```

That re-proof covered focused B10-B Outcome application/API, B10-A Actual regression, B09 whole-block regression and both current-catalog checks.

Generated determinism was then re-run by the user:

```text
PASS: generated sources are deterministic and current (335 files)
GENERATED CHECK EXIT: 0
```

Generated Outcome artifacts were committed and pushed at:

```text
58757fbb  feat(api-client): generate B10-B Outcome contracts
```

No CI/GitHub Actions were used. Acceptance proof was executed locally by the user.

#### Deferred

B10-B deliberately does not add:

```text
Confirmation
B10-D reconciliation / resolution workflow
a generic Resolution ontology entity
automatic Session -> Actual
automatic Actual -> Outcome
automatic Outcome -> Confirmation
provider or AI authority over canonical result truth
integrated real-app B10 walkthrough
```

The integrated manual real-app proof remains deferred to B10-E.

#### Closure

```text
B10-A  CLOSED / PROVEN
B10-B  CLOSED / PROVEN
B10-C  NEXT — Confirmation
```

## B10-C

[Original evidence](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-b10-c-closure-2026-09-26.md)

### Timeline / Temporal-Operational — B10-C Confirmation closure evidence

Status: **CLOSED / PROVEN — 2026-09-26**

B10-C materializes contextual Confirmation as a distinct optional attestation after Outcome.

A post-closure review on 2026-09-26 found one public-contract documentation gap only: the runtime already returned `201` for creation and `200` for idempotent replay, while the generated OpenAPI artifact described the POST success only as `200`. Persistence and Confirmation semantics were not reopened. Source, OpenAPI, generated Orval artifacts and regression proof are now reconciled; B10-D is no longer blocked by B10-C artifact synchronization.

#### Proven boundaries

```text
Confirmation != Outcome
Confirmation != Authority != Verification
0..N Confirmation per exact Outcome disposition MaterialState
identity = (target MS, confirmer, purpose)
stance_code is contextual, not confirmed=true
Outcome correction does not transfer old Confirmation
current accepted Confirmation state != latest row
idempotency receipt != Confirmation identity
absence of Confirmation != false
no automatic Confirmation
```

#### Proven persistence frontier

Published immutable revision:

```text
20260925_79  Confirmation capability + scoped family/facet + dispatch
```

Proven database frontier:

```text
Alembic  20260925_79
Topology 167|5|123|93|329|279|446
```

Canonical physical family:

```text
dante.confirmation
dante.confirmation_attestation_state
dante.confirmation_attestation_current_history
dante.confirmation_attestation_operation
facet: confirmation.attestation
```

#### Proven public/application behavior

```text
POST /api/v1/temporal/outcomes/{outcome_ref}/confirmations
GET  /api/v1/temporal/outcomes/{outcome_ref}/confirmations
GET  /api/v1/temporal/confirmations/{confirmation_ref}/history
```

Write records the authenticated self as confirmer and does not require Outcome ownership. List is Outcome-owner scoped and returns 0..N, including historical pins. History is visible to the confirmer or the Outcome owner.

Runtime POST semantics proven by the API gate:

```text
new Confirmation       -> HTTP 201
idempotent replay      -> HTTP 200
validation/not-found/conflict/security failures
                       -> bounded ProblemDetails
```

The B10-C vertical includes:

```text
PostgreSQL capability
SQLAlchemy mappings/addressing
Dictionary + scope/current-catalog reconciliation
Confirmation runtime/application/API
OpenAPI inventory
remote web data source + Timeline Confirmation controls
focused backend/API/web tests
generated OpenAPI/Orval client artifacts
```

#### User-local automated proof

Original non-PostgreSQL gate, 2026-09-26:

```text
API generation       PASS
generated check      PASS (339 files)
API client typecheck PASS
web typecheck        PASS
web tests            8/8 PASS
```

PostgreSQL slice, 2026-09-26:

```text
19 passed in 29.46s
```

That slice covered OpenAPI inventory, Dictionary scope, B10-C Confirmation application/API, B10-B Outcome regression, and both current-catalog checks.

Regression slice, 2026-09-26:

```text
19 passed in 39.76s
```

That slice covered B10-A Actual, B09 Responsibility/Participation, and B08 Session.

Post-closure public-contract hardening gate, 2026-09-26:

```text
pnpm api:generate                         PASS
pnpm generated:check                     PASS — 339 files deterministic/current
pnpm --filter @dante/api-client typecheck PASS
B10-C OpenAPI contract + Temporal inventory 4 passed in 2.54s
```

No CI/GitHub Actions were used. Acceptance proof was executed locally by the user.

#### Generated client and post-closure hardening

Original generated B10-C artifacts:

```text
30f15adf  feat(api-client): generate B10-C Confirmation contracts
```

Post-closure source/test hardening:

```text
1f4c3415  fix(temporal): document B10-C confirmation HTTP outcomes
58947b45  test(temporal): freeze B10-C confirmation response contract
5d8e1b8e  test(temporal): fix B10-C problem media type assertion
```

Generated OpenAPI/Orval reconciliation produced only by repository tooling:

```text
57303315  feat(api-client): refresh B10-C response contracts
```

The generated client now exposes:

```text
200 ConfirmationResponse  idempotent replay
201 ConfirmationResponse  creation
400/401/403/404/409/422/500 ProblemDetails
```

Generated files were not hand-edited.

#### Deferred

B10-C deliberately does not add:

```text
B10-D reconciliation / resolution workflow
a generic Resolution ontology entity
automatic Outcome -> Confirmation
AI/provider as human confirmer or canonical authority
integrated real-app B10 walkthrough
```

The integrated manual real-app proof remains deferred to B10-E.

#### Closure / continuation

```text
B10-A  CLOSED / PROVEN
B10-B  CLOSED / PROVEN
B10-C  CLOSED / PROVEN
B10-C  post-closure public-contract hardening CLOSED / PROVEN
B10-D  NEXT — modification gate / reconciliation-resolution workflow
```

## B10-D

[Original evidence](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-b10-d-closure-2026-09-26.md)

### Timeline / Temporal-Operational — B10-D closure evidence

Status: **CLOSED / PROVEN — 2026-09-26**.

B10-D closes the governed Outcome reconciliation workflow over the already-proven Actual → Outcome → Confirmation chain. It does not introduce a generic ontology-level `Resolution`, does not rewrite prior truth, and does not elevate Confirmation into Authority.

#### 1. Frozen semantic contract

```text
Reconciliation != Outcome
Reconciliation != Confirmation
Reconciliation != Verification
Reconciliation != Authority
Reconciliation != universal truth
Resolution != deletion or rewrite of prior evidence
Decision != proof that something happened
```

Stable reconciliation identity:

```text
(outcome_disposition_material_state_ref, purpose_code)
```

The Outcome owner is the only resolver in this B10-D slice. Resolver identity is state data, not stable reconciliation identity. Confirmation participation does not grant resolution authority.

Outcome correction creates a new target MaterialState and therefore a different reconciliation identity. Confirmation correction does not reinterpret older reconciliation evidence.

#### 2. Published persistence

Forward-only Alembic revision:

```text
20260926_80
```

Canonical physical family:

```text
dante.outcome_reconciliation
dante.outcome_reconciliation_state
dante.outcome_reconciliation_evidence
dante.outcome_reconciliation_current_history
dante.outcome_reconciliation_operation
facet: outcome.reconciliation
```

Reconciliation evidence pins exact Confirmation attestation MaterialStates:

```text
confirmation_ref
confirmation_attestation_material_state_ref
role_code = considered | selected
```

Corrections append a new MaterialState, close the prior current-history interval, preserve prior evidence rows and require the exact expected current MaterialState. Idempotency receipts remain separate from Domain identity.

#### 3. Public capability

```text
POST /api/v1/temporal/outcomes/{outcome_ref}/reconciliations
GET  /api/v1/temporal/outcomes/{outcome_ref}/reconciliations
GET  /api/v1/temporal/reconciliations/{reconciliation_ref}/history
```

Write contract:

```text
operation_id
outcome_disposition_material_state_ref
expected_material_state_ref
purpose_code
action_code
evidence[]:
  confirmation_ref
  confirmation_attestation_material_state_ref
  role_code
```

Approved contextual actions:

```text
unresolved
select
accept_multiple
defer
escalate
```

Action/evidence rules:

```text
unresolved       -> zero or more considered evidence; zero selected
select           -> exactly one selected evidence
accept_multiple  -> at least two selected evidence
defer            -> zero selected evidence
escalate         -> zero selected evidence
```

HTTP contract:

```text
201 ReconciliationResponse  creation
200 ReconciliationResponse  idempotent replay
400/401/403/404/409/422/500 ProblemDetails
```

#### 4. Generated client

Repository generation tooling produced and committed the B10-D OpenAPI/Orval contract at:

```text
cebfb557196d3fc0f412262a1d12feae9291b875
feat(api-client): generate B10-D reconciliation contracts [skip ci]
```

Generated sources are deterministic and current at **345 files**. Generated artifacts were produced only by repository tooling; no generated file was hand edited.

#### 5. Web slice

B10-D adds the same bounded product-surface level already used for Confirmation:

```text
apps/web/src/features/temporal/remote-reconciliation-data-source.ts
apps/web/src/features/temporal/reconciliation-controls.tsx
apps/web/src/features/temporal/reconciliation-controls.css
apps/web/src/features/temporal/reconciliation-controls.test.tsx
```

The web slice preserves:

```text
absence of Reconciliation != resolved / true / false
select requires one exact selected Confirmation state
accept_multiple requires multiple selected states
current correction uses expected_material_state_ref
older Confirmation state evidence remains exact historical evidence
```

The final web checkpoint is present at branch HEAD `901139234fb418e95effd1aced6124d23b270117`.

#### 6. User-run local proof

No CI/GitHub Actions were used.

##### Persistence/runtime/API proof

Earlier B10-D local PostgreSQL gate on 2026-09-26:

```text
tests/integration/temporal/test_b10_d_reconciliation.py
tests/integration/temporal/test_b10_d_reconciliation_api.py
tests/integration/temporal/test_b10_c_confirmation.py
tests/integration/temporal/test_b10_c_confirmation_api.py

4 passed in 14.94s
```

This proves `_80`, runtime/API behavior and direct B10-C regression.

##### Final D5 closure gate

User-run final gate on 2026-09-26:

```text
@dante/web typecheck                                      PASS
reconciliation-controls.test.tsx                          3 passed
confirmation-controls.test.tsx                            3 passed
web total                                                 6 passed / 2 files
pnpm generated:check                                      PASS — 345 files deterministic/current
@dante/api-client typecheck                               PASS
B10-D + B10-C + temporal OpenAPI inventory backend gate   6 passed in 3.07s
```

This final gate proves the D3 generated contract, D4 web controls and D5 focused regression closure.

#### 7. B10-D close decision

```text
D1 scope freeze                 ✅ PROVEN
D2 persistence + backend core   ✅ PROVEN
D3 public API/generated client  ✅ PROVEN
D4 web controls                 ✅ PROVEN
D5 focused regression closure   ✅ PROVEN
```

Therefore:

```text
B10-D Reconciliation / resolution workflow ✅ CLOSED / PROVEN 2026-09-26
```

#### 8. What B10-D does not claim

```text
generic Resolution ontology entity
generic Decision engine
full Verification model
generic Provenance model
AI/provider authority
generic policy engine
full B15 Visibility/AuthZ model
automatic reconciliation when confirmations conflict
mutation/deletion of prior Outcome or Confirmation history
integrated real-app B10 acceptance
```

The integrated real-app/manual B10 walkthrough remains intentionally deferred to **B10-E**.

#### 9. Next cursor

```text
B10-A ✅ CLOSED / PROVEN
B10-B ✅ CLOSED / PROVEN
B10-C ✅ CLOSED / PROVEN
B10-D ✅ CLOSED / PROVEN
B10-E 🟨 NEXT — final integration + automated regression + single real-app proof
```

B10 as a whole is not closed until B10-E passes.

## B10-E

[Original evidence](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-b10-e-closure-2026-09-26.md)

### Timeline / Temporal-Operational — B10-E closure

- **Status:** CLOSED / USER-REPORTED ACCEPTANCE
- **Date:** 2026-09-26
- **Branch:** `feature/timeline-temporal-operational`
- **Whole B10 status:** CLOSED
- **Persistence frontier:** Alembic `20260926_80`
- **Next block:** B11 Advanced Recurrence / Conditional / Reminder

#### Scope

B10-E owned final integration and acceptance of the already-built B10 chain:

```text
Session → Actual → Outcome → Confirmation → Reconciliation
```

No new ontology or persistence layer was introduced by B10-E.

#### Automated evidence already user-run before acceptance

On 2026-09-26 the user locally reported the final B10-D/public-contract gate green:

```text
web typecheck                                      PASS
Confirmation + Reconciliation web tests           6/6 PASS
pnpm generated:check                               PASS — 345 files deterministic/current
@dante/api-client typecheck                        PASS
B10-D/B10-C/OpenAPI inventory backend gate         6/6 PASS
```

Earlier B10-D PostgreSQL/runtime/API + direct B10-C regression proof:

```text
4 passed in 14.94s
```

B10-E additionally added repository regression coverage for the whole chain in:

```text
apps/backend/tests/integration/temporal/test_b10_e_whole_block.py
apps/web/src/features/temporal/timeline-truth-inspector.test.tsx
```

Those new B10-E-specific automated tests were added to the branch but were not separately reported as user-run at closure time; this record does not mislabel them as proven locally.

#### Real-app acceptance

The B10 truth inspector is mounted from the canonical Home timeline runtime. The user performed the requested integrated real-app walkthrough and reported that everything appeared to work.

Acceptance covered the intended chain and correction boundaries:

```text
unknown Actual remains distinct from known non-occurrence
explicit Actual can be recorded
Outcome can be created/corrected for exact Actual MaterialState
Confirmation can be created for exact Outcome MaterialState
Reconciliation can be created/corrected over exact Confirmation evidence
Outcome correction does not implicitly transfer old Confirmation/Reconciliation
reload preserves accepted canonical state
```

User result: **PASS / user-reported**.

#### Permanent B10 boundaries preserved

```text
Schedule != Session != Actual
Session != Actual != Outcome
Actual != Outcome != Confirmation
Confirmation != Authority / Verification / Decision
Reconciliation != universal truth
Session END does not fabricate Actual
Actual does not fabricate Outcome
Outcome does not fabricate Confirmation
Confirmation does not grant reconciliation authority
Reconciliation does not rewrite Outcome or Confirmation history
absence at any layer is not silently converted into a negative fact
```

#### Closure decision

B10-A through B10-D remain `CLOSED / PROVEN` from their recorded local gates. B10-E is `CLOSED / USER-REPORTED ACCEPTANCE` from the integrated product walkthrough. Therefore the whole B10 block is **CLOSED** and the active implementation cursor moves to **B11**.

No GitHub Actions/CI were used.

## B11-C

[Original evidence](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-b11-c-closure-2026-09-27.md)

### B11-C — Schedule-relative personal Reminder — Technical closure

- **Date:** 2026-09-27
- **Branch:** `feature/timeline-temporal-operational`
- **Status:** CLOSED / PROVEN by user-run local automated gates
- **Scope authority:** `timeline-temporal-operational-b11-c-scope-2026-09-27.md`
- **Persistence head:** Alembic `20260927_86`
- **Whole-B11 status:** IN PROGRESS; integrated real-app walkthrough remains open

#### Implemented vertical

The stable self Person/Schedule Reminder owner has append-only configuration MaterialState and explicit accepted-current history. PostgreSQL guarded functions enforce ownership, exact-start Schedule admissibility, compare-and-swap and operation replay, and derive `pending/due/unavailable` without storing a second due-time authority. Backend/API/OpenAPI, generated client, existing-Schedule controls, Create's two-command partial-success retry, and focused tests are present. No delivery job or Actual/Outcome mutation was introduced. The published `_86` migration was not modified.

Implementation checkpoints: persistence/backend/API `9878b441`, existing-Schedule UI `9d806355`, Create retry `e9a0f760`, generated client `d0378e17`. The Dictionary/catalog reconciliation was published at `1c87cc52`, CHECK-name repair at `a332a592`, exact routine signatures and reference docs at `6610982f`, and registration of the five existing B10-D reconciliation mappings at `3fe447af`.

#### User-run proof

The user reported the focused B11-C local gate passing: 5 backend and 16 web tests, generator/determinism check, and API-client and web typechecks. The local PostgreSQL `_86` probe passed and measured:

```text
184|5|144|100|370|323|480|0|0|0
```

The first exact whole-catalog run passed 8 tests and failed 2 on five CHECK constraint names. After repair, both tests advanced past the PostgreSQL/Dictionary identifiers and exposed five existing Outcome Reconciliation mappings missing from the registry. Those were registered without changing the migration or tables. The user pulled `3fe447af` and reran:

```text
test_current_database_cross_representation_is_exact                  PASS
test_current_catalog_matches_dictionary_sqlalchemy_and_alembic      PASS
2 passed in 8.90s
```

These results establish the `_86` catalog, Dictionary, SQLAlchemy registry and Alembic head parity required by the B11-B/C verticals. No GitHub Actions or CI tests were used.

#### Remaining B11 gate

B11-A, B11-B and B11-C are technically closed. Before closing the parent B11 block, run the integrated real-app walkthrough locally across all three capabilities:

1. Author completion-relative and anchor-stream-relative Routine/Event recurrence; confirm that a qualifying Actual/anchor produces the expected Occurrence, replay does not duplicate it, and a missing Actual does not fabricate a completion-relative Occurrence.
2. Create an `actual_realization` Condition on a self-owned Activity/Event/Occurrence; confirm `indeterminate/withhold` before Actual, then evaluate again after recording/correcting Actual and inspect exact pinned evidence without an implicit Schedule or Actual mutation.
3. Create an admissible Schedule with Reminder intent, inspect its derived due state on the Timeline, revise or withdraw the Schedule, configure/disable from an existing Schedule, reload to verify canonical state, and exercise the Create partial-success retry without creating the subject twice.

Record the observed behavior in the whole-B11 closure evidence. B13/B12/B14 and deferred B07 remain separate roadmap blocks.

## B11

[Original evidence](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-b11-closure-2026-09-28.md)

### B11 — Whole-block closure

- **Date:** 2026-09-28
- **Branch:** `feature/timeline-temporal-operational`
- **Status:** CLOSED
- **Closure class:** automated gates PROVEN; final real-app acceptance USER-REPORTED PASS
- **Persistence frontier:** Alembic `20260927_86`
- **Measured whole-catalog topology:** `184|5|144|100|370|323|480|0|0|0`

#### Scope closed

B11 closes the bounded vertical:

```text
Advanced Recurrence
+ actual_realization Condition
+ self-personal Schedule-relative Reminder
```

The block preserves:

```text
Routine != Recurrence != Occurrence
Occurrence != Schedule
Schedule != Actual
Condition evaluation != implicit Schedule/Actual mutation
Reminder configuration != delivery claim
Reminder derives from the accepted Schedule exact start
```

No generic reminder delivery/automation is claimed by B11.

#### Automated proof

B11-A, B11-B and B11-C were closed through their focused local PostgreSQL/API/OpenAPI/generated-client/web gates. B11-D then exercised the integrated A/B/C chain and focused regressions.

The user-reported final B11-D local gate includes:

```text
OpenAPI inventory             7 passed
PostgreSQL integration        14 passed
deterministic generation      364 files current
api-client + web typechecks   passed
web focused/integration       24 passed
ruff rerun                    passed
```

The final isolated B11-D PostgreSQL rerun after the Advanced Recurrence read-transaction repair also passed:

```text
tests/integration/temporal/test_b11_d_whole_block.py
1 passed in 6.81s
```

#### Real-app acceptance

The initial real-app pass exposed two truthful-product defects, both repaired and published before the final run:

1. recurring Create no longer lets `Senza Life Area` reach a generic backend failure;
2. Advanced Recurrence reads execute inside a transaction when the session is configured with `autobegin=False`.

The user then restarted the disposable authenticated local stack and reported the final integrated walkthrough working. This closes the parent B11 acceptance gate as **USER-REPORTED PASS**.

The acceptance covers the product surfaces introduced by B11: recurrence configuration on the typed source selected through an Occurrence, Condition evaluation before/after explicit Actual realization, and an admissible named-zone one-time Activity with a personal Reminder tied to its accepted Schedule.

#### Evidence and next block

- B11-B proof: `docs/workstreams/timeline-temporal-operational-b11-b-proof-2026-09-27.md`
- B11-C closure: `docs/workstreams/timeline-temporal-operational-b11-c-closure-2026-09-27.md`
- B11-D closure: `docs/workstreams/timeline-temporal-operational-b11-d-closure-2026-09-27.md`
- B11-D gate: `docs/workstreams/timeline-temporal-operational-b11-d-gate-2026-09-27.md`
- real-app gate: `docs/workstreams/timeline-temporal-operational-b11-realapp-gate-2026-09-27.md`

Advance in the established order:

```text
B11 CLOSED → B13 Work Structure / Decomposition / Dependencies
```

## B11-D

[Original evidence](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-b11-d-closure-2026-09-27.md)

### B11-D — Whole-block automated integration closure

- **Date:** 2026-09-27
- **Branch:** `feature/timeline-temporal-operational`
- **Status:** CLOSED / PROVEN — user-run local gate
- **Persistence frontier:** Alembic `20260927_86`; no B11-D migration
- **Parent B11:** IN PROGRESS until final real-app acceptance

#### Evidence

The integrated PostgreSQL test at `82f763af` passed in isolation (`1 passed in 7.20s`). It follows completion-relative Recurrence from a source Routine through dependent Occurrence, Schedule/Reminder, and an Actual-backed Condition, including explicit evidence, correction, replay, and accepted-current state. The Timeline wiring at `a89d13e6` retains typed Routine/Event ownership for Recurrence and Occurrence ownership for Actual/Condition. Reminder uncertain-write replay is covered in the web gate. The full commands and scope are in `timeline-temporal-operational-b11-d-gate-2026-09-27.md` and `timeline-temporal-operational-b11-d-scope-2026-09-27.md`.

The user ran the complete automated gate locally and reported:

| Check | Result |
| --- | --- |
| B11-A/B/C OpenAPI contracts | 7 passed |
| B11-A/B/C/D and exact `_86` PostgreSQL catalog | 14 passed |
| Generated API client check | 364 files deterministic/current |
| API client and web typechecks | Passed |
| Focused web gate | 6 files, 24 passed |
| Ruff on the B11-D test after `c685d519` import-order repair | `All checks passed!` on pulled branch head `37ce469a` |

The Ruff repair only reordered an import; the other passing gates were not rerun for that edit. No CI or GitHub Actions were used. Generated client and published migrations were not hand edited.

#### Next gate

B11-D is closed. The parent B11 remains open until the user performs and reports the whole-block walkthrough in `timeline-temporal-operational-b11-realapp-gate-2026-09-27.md`. Do not label real-app behavior proven from automated results alone.

## B12-A

[Original evidence](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-b12-a-closure-2026-09-29.md)

### B12-A — Current-truth conflict diagnosis — closure

- **Status:** CLOSED / PROVEN on focused user-run local gate, 2026-09-29
- **Implementation:** `61289587e9496ed9a9543fc199ab1ddf31094355`
- **Walkthrough clarification:** `db6a568de8d2907ed99d8cdb9f91c7577a266411`
- **Source DB head:** `20260929_92`; no B12-A migration
- **Scope:** `timeline-temporal-operational-b12-a-scope-2026-09-29.md`

The authenticated Home Plan control diagnoses current Plan, linked Activity Schedule placements, supported hard Temporal Constraints and active qualified Dependencies. It reports a known hard violation, blocked prerequisite, unknown/unsupported basis or no known conflict only within supported rules. It does not search or accept a replacement Schedule, infer free capacity or mutate canonical state.

#### User-run evidence

The user pulled the branch through `db6a568` and reported the complete command output:

| Gate | Result |
| --- | --- |
| Generated-source determinism | PASS — 389 files current |
| API client and web typechecks | PASS / PASS |
| Focused web component tests | 4 passed / 2 files |
| B12-A OpenAPI contract | 1 passed |
| Ruff on changed backend paths | PASS |
| B12-A and B13-D PostgreSQL integration plus current catalog probes | 11 passed in 26.14s |

The PostgreSQL test covers Record → Mix unknown, non-occurrence blocked and corrected satisfied results alongside a hard duration violation, current Schedule/Plan non-effects, self ownership and stale Plan rejection. The generated client and web panel are checked on the same pulled worktree.

**Acceptance boundary:** This is a focused automated B12-A closure. The user explicitly reserved the real-app walkthrough for B12-D, immediately before closing parent B12. No B12-A real-app acceptance is claimed. B12-B candidate generation requires a separately approved scope; B12-C governs admission; B12-D proves their integrated product path.

## B12-B

[Original evidence](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-b12-b-closure-2026-09-29.md)

### B12-B — bounded Plan Step candidate search — closure

- **Status:** CLOSED / PROVEN on focused user-run local automated gate, 2026-09-29
- **Implementation:** `a5b487728c5c3ecc87ea76de230705cac954b47f`
- **DB head:** `20260929_92`; no B12-B migration
- **Scope:** `timeline-temporal-operational-b12-b-scope-2026-09-29.md`

The Home Plan diagnosis now offers a read-only search for up to three nearby, fixed-duration intervals for one linked Activity with one accepted absolute Schedule. Supported current hard Temporal Constraints filter the 15-minute grid in a ±12-hour start horizon; OR-Tools 9.15 CP-SAT selects the nearest alternatives. Dependency unknown/blocked, unsupported placement, model-scoped infeasibility and solver unknown are distinct. The response carries current material evidence and says capacity/availability were not assessed. No candidate changes a Schedule or becomes a Proposal/Decision.

#### User-run evidence

The user pulled through `a5b48772` and supplied the complete output from one `set -e` gate in `~/projects/dante`:

| Gate | Result |
| --- | --- |
| Generated-source determinism | PASS — 393 files current |
| API client and web typechecks | PASS / PASS |
| Focused Plan UI tests | 3 passed / 2 files |
| Ruff on changed backend paths | PASS |
| B12-B solver/OpenAPI plus B12-A contract | 8 passed in 2.35s |
| B12-B/B12-A PostgreSQL integration and current catalog probes | 11 passed in 24.63s |

The PostgreSQL case covers ordered fixed-duration hard-rule alternatives, deterministic repeatability, unchanged Plan/Schedule, unknown/unsatisfied/satisfied qualified Dependency, unsupported/unplaced Step, hard-rule model infeasibility, changed constraint evidence, cross-Person isolation and stale Plan rejection. The source/client and backend tests ran against the same pulled revision. No CI or GitHub Actions were used.

**Acceptance boundary:** This closes focused automated B12-B. The integrated real-app walkthrough is reserved for B12-D immediately before parent B12 closure. B12-C governed admission requires a separate scope approval and proof.

## B12-C

[Original evidence](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-b12-c-closure-2026-09-29.md)

### B12-C — reviewed Plan candidate admission — focused closure

- **Status:** CLOSED / FOCUSED LOCAL PROOF, 2026-09-29
- **Implementation:** `e4c79566630301275919479fcd9370e174580e9d`
- **Migration/catalog:** `20260929_93`; expected Dictionary topology `196|5|155|100|397|344|497|0|0|0`
- **Scope:** `timeline-temporal-operational-b12-c-scope-2026-09-29.md`
- **Whole-B12 acceptance:** remains B12-D, including the single real-app walkthrough

One reviewed B12-B candidate for a self-owned Plan Step can request exactly one linked Activity Schedule move. The PostgreSQL guard checks the current Plan/Dependency/Actual/Outcome/Constraint/Policy evidence and delegates the effect to B04-D in the same transaction. The Home shows current and selected intervals, a separate pending proposal and explicit confirmation, then refreshes accepted Schedule truth. Replays retain the B04-D receipt; changes and collisions are rejected. No capacity/availability or multi-Schedule admission is claimed.

#### Reported local gate

The user pulled through `e4c79566` and pasted terminal output from a `set -euo pipefail` session:

| Check | Observed result |
| --- | --- |
| Deterministic generated sources | PASS, 397 files |
| API client and web typechecks | PASS / PASS |
| Focused B12 Plan panel tests | 4 passed in 2 files |
| Ruff | PASS |
| Backend focused tests | 9 passed in 3.01s |
| Final PostgreSQL run | 19 passed in 39.83s |

The final PostgreSQL command line is not echoed in the pasted transcript, so its exact file selection cannot be reconstructed from that paste alone. The result was reported in response to the prescribed B04/B12/B13 and current-catalog gate; distinguish the reported pass from itemized test-command provenance. The authoring workspace separately passed the B12-C OpenAPI contract and solver suite (9 tests), Ruff, mypy, both typechecks, three panel tests and the 397-file generated check. No CI or GitHub Actions were used.

The `_93` catalog target is accepted on the user's reported focused gate. B12-C closes here. A whole product walkthrough and parent B12 closure still require B12-D approval, integration proof and user observation.

## B12

[Original evidence](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-b12-closure-2026-09-30.md)

### B12-D and B12 — qualified whole-block closure

- **Date:** 2026-09-30
- **Branch:** `feature/timeline-temporal-operational`
- **Status:** CLOSED / USER-REPORTED GENERAL ACCEPTANCE
- **Persistence frontier:** Alembic `20260929_93`; no B12-D schema or Dictionary change
- **CI:** not used; local automated acceptance is run by the user

#### Delivered boundary

B12-A diagnoses current Plan conflict truth; B12-B generates bounded alternatives; B12-C admits one explicitly reviewed move through the guarded B04-D operation; B12-D integrates the two linked Activities, qualified Dependency, Actual evidence, hard earliest-start rule, Movement Policy, candidate review, pending confirmation and accepted Schedule read. Alternatives and pending proposals are separate from the current Schedule. The solver does not claim capacity or availability, and no automatic multi-item move or AI scheduling authority is added.

#### Evidence and limits

B12-A/B/C passed their respective user-run focused gates, recorded in their closure documents. The original B12-D integrated candidate at `758914479f80bea378e431b31900ee3d890366f4` passed the reported full local gate: generated check (397 files), both typechecks, 11 web tests, 9 backend tests, Ruff and 20 PostgreSQL/catalog tests in 41.19s. That proof predates the real-app click-path repairs.

The original real-app preparation exposed missing authoring controls for a hard earliest-start rule and Movement Policy on a placed Activity. Later repairs added the controls and their API, followed by a fixed-Schedule action. A final correction kept creation of an unplaced Activity free of duration and zone choices, placed the zone choice beside the existing duration input under **Colloca**, and corrected the walkthrough. On the final placement correction, local web typecheck and the Planning Tray test file passed (5 tests). The earlier click-path repair had local frontend/API-client typechecks, targeted web tests and Ruff; its new backend contract/PostgreSQL tests, generated-source check and whole selected gate have no supplied user-run rerun. Do not claim those checks passed on the final candidate.

The user received the complete real-app steps and start commands, then reported “okok chiudiamo va tt diciamo cosi passiamo a sistemare quella meda di ui al prossimo step”. This is a general user acceptance to close and move on. No itemized report of the final Record/Mix candidate, pending proposal, separate confirmation, reload, or negative case was supplied. Do not describe those particular observations as individually witnessed.

#### Continuation

B12-D and parent B12 close on this **qualified user-reported acceptance**, with the affected automated rerun and itemized manual observations remaining explicit verification gaps. The next planned UI work is B14 Temporal Create Completeness: account for every editable Create field as canonical, handed off, read-only or hidden. B07 UI/UX consolidation follows B14; the user requested the UI as the next area of work. B14/B07 should keep unsupported behavior visible rather than claim that B12's missing itemized proof was performed.

## B13-A

[Original evidence](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-b13-a-closure-2026-09-28.md)

### B13-A — Work Structure Core closure

- **Date:** 2026-09-28
- **Branch:** `feature/timeline-temporal-operational`
- **Status:** CLOSED / focused local automated proof
- **Persistence frontier:** Alembic `20260928_89`
- **Catalog-verified topology:** `191|5|148|100|386|334|488|0|0|0`
- **Real-app whole-block acceptance:** reserved for B13-D

#### Scope closed

B13-A adds canonical self-owned Plan structure with internal Step references, immutable normalized revision snapshots, an explicit accepted-current binding and history, stable presentation order, and optional links to existing self-owned Activities. A Step remains distinct from an Activity; ordering does not create a Dependency. Guarded Plan operations provide idempotent creation, expected-current replacement, historical receipts, and bounded self-scoped reads. The Home panel authors and reads this canonical path.

The published migration chain is `_87` structure, `_88` replay/catalog-name repair and `_89` accepted-current update qualification. The `_88` SQL alias was corrected in its source after its first published form failed transactionally before application; the checkpoint records that exception. `_89` is a forward revision after `_88` was applied in the local gate.

#### Local proof reported by the user

```text
Python Ruff check + format             passed (checked repair/application files)
OpenAPI contract + inventory            4 passed
PostgreSQL B13-A + exact catalog        9 passed in 24.09s at _89
Web data source                          3 passed
Web Plan/Step panel                      1 passed
Web typecheck                            passed
Deterministic generated-source check     371 files current
API-client typecheck                     passed
```

The exact PostgreSQL catalog tests compare live topology, constraints, indexes, mappings, Dictionary entries, ACLs and Alembic head. The focused Plan test exercises self ownership, replay, expected-current conflict, Step reorder and history, duplicate membership/link rejection, foreign Activity rejection and cross-Plan Step rejection. The generated OpenAPI/client artifacts were committed as `96f2f7b9`.

This is a focused automated closure. There is no claim of a B13 whole-block real-app walkthrough; B13-D owns integrated A/B/C acceptance.

#### Continuation

B13-B is the next gate. Freeze qualified Dependency semantics against the current Domain/Logical/Physical authority before implementation. Dependency remains separate from containment and Step presentation order. B12 stays held until B13-D closes.

## B13-B

[Original evidence](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-b13-b-closure-2026-09-29.md)

### B13-B — Qualified Dependencies closure

- **Date:** 2026-09-29
- **Branch:** `feature/timeline-temporal-operational`
- **Status:** CLOSED / focused local automated proof
- **Persistence frontier:** Alembic `20260928_90`
- **Catalog-verified topology:** `196|5|152|100|397|344|496|0|0|0`
- **Whole-B13 real-app acceptance:** reserved for B13-D

#### Scope closed

B13-B adds self-owned, Plan-scoped qualified Dependency records between two distinct current Plan Steps that each bind a distinct real Activity. The relation preserves direction, immutable endpoint bindings, qualifier revision history, explicit current binding and operation receipts. It is neither Plan containment nor Step ordering.

The supported prerequisite qualifiers are:

```text
actual_occurred
outcome_code (exact disposition)
```

Evaluation derives from accepted current Actual/Outcome truth:

```text
satisfied | unsatisfied | unknown
```

Missing Actual/Outcome basis and a stale Outcome-to-Actual basis remain `unknown`; no dependency write creates or changes a Schedule, Actual or Outcome. Active duplicate claims are rejected, reverse claims remain distinct and cycles are explicitly visible rather than silently converted into a scheduling constraint. Plan replacement rejects removal or relinking of an endpoint used by an active Dependency, while title changes and reordering remain valid.

#### Local proof reported by the user

```text
PostgreSQL B13-B + exact catalog reconciliation    11 passed in 41.75s
```

The suite covers fresh forward migration, self ownership, replay/CAS, endpoint guards, immutable revision history and retirement, both Actual/Outcome truth tables, correction/stale-basis behavior, duplicate/reverse/cycle behavior, and the exact Dictionary/live-catalog/mapping/ACL reconciliation.

Earlier in the published candidate, the focused web gate passed **6 tests** across the Dependency data source and Plan panels; web and API-client typechecks passed. Backend OpenAPI/inventory tests, Ruff, mypy and deterministic generated-client regeneration also passed. The final commit `e19d3b0` changes only the integration test: it introduces a third Activity so the relink guard is tested without violating the separate B13-A unique Activity-per-Step invariant.

No CI/GitHub Actions were used.

#### Continuation

B13-C is next. It may add only execution-structure constraints supported by the current Product/Domain/Logical authority; it must not reinterpret or duplicate B13-B Dependency semantics. B13-D remains responsible for the complete B13 A/B/C integration gate and real-app acceptance. B12 stays held until B13-D closes.

## B13-C

[Original evidence](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-b13-c-closure-2026-09-29.md)

### B13-C — Execution Structure Constraints closure

- **Date:** 2026-09-29
- **Branch:** `feature/timeline-temporal-operational`
- **Status:** CLOSED / focused local automated proof
- **Persistence frontier:** Alembic `20260929_92`
- **Catalog-verified topology:** `196|5|152|100|397|344|497|0|0|0`
- **Whole-B13 real-app acceptance:** reserved for B13-D

#### Scope closed

An immutable self-owned Plan Step revision can carry Plan-contextual divisibility, an optional maximum count of explicitly proposed planning slices, merge compatibility and hard/soft strength. The policy requires a linked Activity and does not change that Activity's independent identity or execution history. Read-only assessment uses the exact current Plan revision and supplied candidate intervals. It reports bounded count and proposed contiguous-slice compatibility with applicable Activity Temporal Constraints; it creates no accepted Schedule, Session, Actual or Proposal.

Spacing, preparation and recovery remain unsupported and unavailable in authoring. Accepted Schedules cannot be counted as planned Sessions without Step attribution; recorded Sessions remain truthful even when a proposed planning limit would be violated. Proposal admission belongs to B12, and whole-block acceptance belongs to B13-D.

#### Local proof reported by the user

The first published `_91` gate passed the B13-C behavior and B13-A/B regression tests but failed three catalog assertions: a duplicate CHECK naming-convention prefix and one stale expected revision. Applied `_91` remains immutable. Forward-only `_92` renamed the physical CHECK to the Dictionary/ORM identifier and updated the three current-head assertions, including the B13-C stage and 497-CHECK expectation.

After pulling commit `9acc87b6d6db320bf66fa0f0e7f8ac496fbc507e`, the user ran the complete focused PostgreSQL suite at `_92`:

```text
B13-C execution structure + B13-A Plan work + B13-B Dependencies
  + both exact catalog tests + B11 catalog reconciliation probe
13 passed in 29.16s
```

The two exact catalog tests assert the live schema against the current Dictionary and SQLAlchemy mapping, including the expected topology above. The probe verifies the live Alembic head. Earlier on the published `_91` candidate, deterministic generated-client checking covered 383 files, API-client and web typechecks passed, and the focused web suite passed **11 tests**. The `_92` repair changed only migration, catalog assertions and documentation; it did not change the API, client or web implementation. No CI/GitHub Actions were used.

#### Continuation

B13-C is closed on focused automated proof. B13-D must prove the integrated B13 A/B/C product flow, negative invariants and user-run real-app acceptance before the parent B13 closes. B12 remains held until B13-D closes.

## B13-D

[Original evidence](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-b13-d-closure-2026-09-29.md)

### B13-D — Whole-block Integration / Acceptance closure

- **Date:** 2026-09-29
- **Branch:** `feature/timeline-temporal-operational`
- **Status:** CLOSED / USER-REPORTED REAL-APP ACCEPTANCE
- **Parent B13:** CLOSED on the same qualified acceptance
- **Persistence frontier:** existing Alembic `20260929_92`; no B13-D schema change
- **CI:** not used; the user runs tests locally

#### Scope delivered

The integrated candidate exercises Plan and linked Steps, a qualified directional Dependency, a Plan Step execution policy and read-only proposed-slice assessment against Activity Temporal Constraints. The Home panel now opens from an Activity title, carries the selected Activity and can link an existing same-title Step or add a new linked Step with a visible button. It no longer asks the user to copy a browser UUID.

The B13-A/B/C identities and boundaries remain distinct: Plan/Step structure is not Activity identity; ordering is not a Dependency; proposed segments are not accepted Schedule or Session; Actual is recorded separately. B13-D added no new migration or Dictionary topology.

#### Evidence and limits

The initial user-run local gate on `c7e298384a2dacc8e7a8dc64405e20a1951f0879` passed generated check (383 files), API-client and web typechecks, six web files (12 tests), backend contract/unit (3 tests), seven PostgreSQL files (14 tests in 44.24s), Ruff check and format. That run preceded the direct Activity-to-Step UX repair.

The first seven-file rerun after the initial repair reported 14 passing and one failing web test, with a jsdom scroll error. The text matcher and optional scroll call were repaired at `92bb5a92f173abac7040ff4931c441380ebd7902`; the existing-Step destination repair was published at `be4359690a2b2f2c0ff5023abbc63d00704b4ddb`. A final post-repair web rerun was requested and expected to collect 16 tests, but no result was supplied. **Do not claim the final web suite passed.**

In the user's real app, screenshots showed the `B13D Album` Plan with linked `B13D Record` and `B13D Mix` Steps. A later screenshot showed the `B13D Record → B13D Mix` Dependency, qualifier `Actual avvenuto`, evaluated `sconosciuta` before recording Actual. The complete remaining walkthrough (reorder/reload and endpoint protection, Mix policy persistence, three-slice assessment, Actual correction, retirement) was provided in one message. The user then reported `ok va chiudiamo`, accepted here as overall real-app acceptance. No separate observations for each remaining check or 90-minute Temporal Constraint setup were supplied; those individual outcomes are not asserted as independently observed.

#### Closure and continuation

B13-D and parent B13 are closed as **user-reported acceptance**, not as a fully rerun post-repair automated proof. The final seven-file web rerun remains a documented verification gap. B12 is the next workstream gate and needs its own scoped approval before implementation; it must use B13's canonical Plan, Dependency and execution-policy truth. No CI/GitHub Actions were used.

## B14-U2

[Original evidence](https://github.com/MattiaRubino/dante/blob/4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5/docs/workstreams/timeline-temporal-operational-b14-u2-closure-2026-10-01.md)

### B14 + B07 — U2 Quick Authoring Closure

- **Status:** CLOSED / PROVEN — source, persistence, API, generated client and focused local automated proof
- **Closed:** 2026-10-01
- **Branch:** `feature/timeline-temporal-operational`
- **Persistence head:** `20261001_95`
- **Catalog topology:** `196|5|157|100|397|344|503|0|0|0`
- **Generated client checkpoint:** `dd94c6ee876bf5e671a516898b064c37e2d90741`
- **CI:** not used; all reported proof was run locally by the user

#### 1. Closed contract

U2 closes the canonical Quick Create authoring path for Activity and Event while preserving the permanent temporal/domain boundaries.

The accepted product contract is:

```text
Activity/Event may exist without a Life Area assignment
absence of Life Area assignment != synthetic category
Life Area remains actor-local product organization
Tag remains secondary many-to-many organization and is outside Quick Create
location is optional for Activity and Event
description is optional canonical authoring metadata
item color override is distinct from Life Area color
new Life Area creation occurs only when the enclosing authoring command is accepted
selected existing Life Area keeps its accepted revision/color unless the user explicitly changes color
explicit Life Area color change is revision-guarded
Quick Create date/time placement maps to canonical Schedule placement
multi-day placement is explicit; no hidden end-time rollover
projection != canonical truth
Activity != Event != Routine
Occurrence != Schedule
Schedule != Session != Actual
```

#### 2. Persistence and ACL

`20260930_94` introduced:

- nullable canonical `description`, `location`, `color_code` on `dante.activity_intention`;
- nullable canonical `description`, `location`, `color_code` on `dante.event_expectation`;
- six database CHECK constraints covering descriptor metadata;
- bounded SECURITY DEFINER authoring wrappers:
  - `dante.create_self_activity_authoring(...)`;
  - `dante.create_self_event_authoring(...)`.

`20261001_95` is a forward-only ACL repair restoring the historical runtime read capability on the two descriptor tables after `_94` had revoked it too broadly. Runtime direct INSERT/UPDATE/DELETE remains denied; writes stay behind bounded capabilities.

The reconciled current topology is:

```text
tables            196
views               5
routines           157
triggers           100
physical indexes   397
foreign keys       344
check constraints  503
domain/enum          0
sequence/matview     0
policies             0
```

#### 3. Application and API

U2 adds one transactional authoring boundary for each Quick Create root:

```text
POST /api/v1/temporal/authoring/activities
POST /api/v1/temporal/authoring/events
```

The application boundary owns:

- Activity/Event creation;
- optional existing/new Life Area handling;
- revision-guarded Life Area color mutation when explicitly requested;
- optional canonical description/location/item-color metadata;
- optional accepted Schedule placement;
- idempotent replay behavior.

Legacy lower-level B01/B03 helpers remain internal compatibility capabilities; U2 supersedes the old B05 product rule that public creation must always create a primary Life Area assignment.

#### 4. Web integration

The compatible Quick Create path uses the U2 authoring endpoint and no longer blocks Activity/Event creation when Life Area is absent.

The U2 draft carries:

- explicit start/end date-time placement state;
- optional Life Area selection or new-name draft;
- accepted Life Area revision/color separately from user-modified color;
- optional item color override when no Life Area is selected;
- optional location;
- optional description.

Quick and Advanced surfaces share the same draft. Advanced intents not yet represented by the U2 DTO remain on the historical runtime path rather than being silently dropped. This fallback is deliberately temporary and belongs to the continuing U3+ UI consolidation work.

#### 5. Generated public contract

The OpenAPI and generated TypeScript/Zod client were produced only through repository generation tooling and committed at:

```text
dd94c6ee chore(api-client): regenerate B14 U2 authoring contract [skip ci]
```

The generated contract includes the U2 Activity/Event request/response models and accepted placement response union.

#### 6. Local proof reported by the user

The user-run gate reported:

```text
Alembic current                         20261001_95 (head)
focused U2/B05/B03/backend regressions  PASS before catalog reconciliation
U2 API unit contract                    PASS
web typecheck                           PASS
web focused suite                       8 files / 26 tests PASS
api-client typecheck                    PASS
generated:check                         PASS / deterministic
final current catalog pair              8 passed in 30.04s
```

The first catalog run correctly exposed stale `_93` Dictionary/topology expectations. The repository was reconciled to `_95`, including the two new routine entries and six new CHECK constraints, and the focused catalog rerun then passed `8/8`.

No GitHub Actions/CI run is used as closure evidence.

#### 7. Superseded statements

Any older workstream/Dictionary prose saying that every newly created Activity/Event must have a primary Life Area is superseded for the U2 Quick Authoring product boundary.

The retained B05 truths are:

```text
Life Area = actor-local primary organization when assigned
Tag = actor-local secondary many-to-many organization
Life Area != Tag != Context
organization != Domain ownership
```

The new truth is:

```text
0..1 primary Life Area assignment for a Quick-authored Activity/Event
0 is a valid accepted state
```

#### 8. What remains active

U2 closure does **not** close B14+B07.

The next cursor is U3+ visual/product consolidation:

- finish the fixed two-date + two-time Quick Create presentation and calendar polish;
- finish Life Area/color/location/description visual organization;
- move the broader Advanced configuration into the large shared-draft surface;
- progressively migrate remaining Advanced intents off the historical fallback without losing capability;
- continue Home/Timeline visual and interaction consolidation.

B14+B07 therefore remains ACTIVE while U2 itself is CLOSED / PROVEN.
