# DANTE Database Dictionary

- **Status:** CURRENT / INTEGRATED VIA PR #92
- **PostgreSQL:** 18.6
- **Protected-main Alembic head:** `20261216_199`
- **Protected-main topology:** `249|5|280|111|506|450|621`
- **Local verification:** 2026-12-18 · [migration and catalog evidence](../../workstreams/timeline-temporal-operational-map.md#b155-local-closure)
- **Schema version:** 1
- **Serialization:** JSON
- **Frozen CP6 head:** `20260826_08`

## 1. Purpose

Machine-readable companion to the current DANTE Database System of Record.

```text
Current checked-out DB Reference
≈ Database Dictionary
≈ SQLAlchemy MetaData / mappings
≈ Alembic
≈ real PostgreSQL
≈ direct tests
```

A mismatch is a defect. Protected `main` remains integration authority; candidate branch truth remains explicitly separate until integration.

## Personal world catalog

[Revision 255](tables/world_timeline_link.json) adds one table, three indexes, seven foreign keys and two checks. The runtime can select catalog display columns and select, insert or delete links. The occurrence protection function preserves local exceptions.

[Revision 254](../../../apps/backend/migrations/versions/20270114_254_world_catalog.py) adds [world](tables/world.json), [page](tables/world_page.json), [personal state](tables/world_personal_state.json), [generation](tables/world_catalog_generation.json), [receipt](tables/world_operation.json) and [removal preview](tables/world_removal_preview.json). These tables have no direct runtime grants. See the [transaction boundaries](../../workstreams/mondi/V01/database.md) and [PostgreSQL proofs](../../../apps/backend/tests/integration/database/test_world_catalog.py). The candidate adds six tables, thirteen indexes, seven foreign keys and twenty-one checks.

## Receipt access on the candidate

[Revision 253](../../../apps/backend/migrations/versions/20270113_253_actual_receipt_access.py) removes direct migrator SELECT from [Actual receipts](tables/actual_realization_operation.json). The [reconciliation ownership function](routines/_reconciliation_outcome_owned.json) records the existing runtime EXECUTE permission from revision 80. Object counts are unchanged. Compare the [effective rights matrix](../../../apps/backend/tests/integration/database/test_recovery_access.py) with `current_materialization` in [scope.json](scope.json).

## Routine inventory on the candidate

The [inventory anchor](routines/get_self_routine_inventory_seed.json) locates an existing occurrence by active routine and person. The [bounded inventory](routines/list_self_recurrence_edit_occurrences.json) still checks ownership and coverage. See [revision 231](../README.md#routine-progress-on-the-candidate).

The [scheduled occurrence reader](routines/list_self_scheduled_occurrences.json) returns direct references for one authorized person's calendar. It retains moved exceptions and excludes skipped and superseded occurrences. The service reads every current placement for each returned reference, with an overflow witness above 10,000.

The [skip reader](routines/list_self_skipped_calendar_coordinates.json) matches missing calendar candidates by source, governing state and full coordinate. It returns at most 10,001 rows including the overflow sentinel, without reasons or titles.

## Memory outcomes on the candidate

`20261223_220` adds the optional [chat disposition](tables/memory_receipt.json) and one consistency check. The existing table and runtime grants remain in place.

## Integration recovery on the candidate

`20261223_219` adds [connector_record](tables/connector_record.json). Each private mirror commits its staging position under the account lock. A separate command key retains possible exposure and correlated proof across stops or connection replacement. Only the payload, revision and change time can be updated. No provider credentials or continuation URLs.

## Private attention on the candidate

`20261223_218` adds [attention_entry](tables/attention_entry.json). The account lock serializes topic switches, individual decisions and reservations. A suggestion carries opaque references only. Reconstruct content from authorized current sources at each visit. Watch and move receipts stay independent.

## Personal placement evidence on the candidate

`20261223_217` adds [plan_move_receipt](tables/plan_move_receipt.json). Each accepted proposal binds one native operation and its material result. Deferred publication has an independent deadline, terminal state and opening time. Chat removal leaves the receipt intact.

<a id="private-work"></a>

## Private work on the candidate

`20261222_207` adds [watch epochs](tables/watch_epoch.json), [issued commands](tables/watch_command.json), [private watches](tables/private_watch.json), [revision receipts](tables/watch_revision.json), [due checks](tables/watch_check.json), [consumption decisions](tables/watch_consumption.json) and [publication receipts](tables/watch_publication.json). See [ownership and commit boundaries](../../architecture/ai/43-low-level-design/incarichi-ricevute.md#dati). `20261222_208` adds [monetary proofs](tables/chat_charge_proof.json) for unresolved [Home attempts](tables/chat_attempt.json). `20261222_209` adds the [personal guard](tables/availability_guard.json) and [invalidation trigger function](routines/invalidate_availability.json). `20261222_210` corrects UPDATE routing for non-context rows. Revision 211 records [pending and completed materializations](tables/availability_cycle.json). Revisions 212–214 add private watch evidence. Revision 215 splits [confirmed fields](tables/activity_preference.json), adds [source pointers](tables/memory_support.json) and [command receipts](tables/memory_receipt.json). Revision 216 indexes eligible [dialogue text](tables/chat_turn.json) for PostgreSQL lexical retrieval. The candidate inventory in [scope](scope.json) has 266 tables, 5 views and 281 routines (552 entries), 222 triggers, 553 indexes, 477 foreign keys and 670 checks.

The original attempt selects the tariff, units and period. The proof key binds issuer and receipt across deliveries. A distinct correction must identify the preceding proof. `settled` denotes verified financial closure after timeout, granting no publication authority. The aggregate remains the single Home budget. An overrun is retained at full value and blocks further use of that route. No new HTTP route or billing provider is enabled. After the first new movement keep compatible readers and reconciliation available on rollback.

Account and self person form the composite scope. The server verifies the source turn against its private conversation before issuance. No conversation deletion propagates. The fixed CP3 runtime role has scoped DML and no epoch issuance, activation, deletion or revision rewriting. The guard column allows row locks and can only retain its constant value. Application owners distinguish the interactive command, due worker and read-only projection. A watch consumes local checks only. Recovery needs an independent authority before any new work. No email registry changes.

## 2. Historical business-schema inventory

**PR #92 inventory** from [scope.json](scope.json), using `current_materialization`, includes 249 tables, 5 views and 280 routines (534 standalone entries), 111 triggers, 506 indexes, 450 foreign keys and 621 checks.

**Historical `_142` candidate** verified against PostgreSQL: **238 tables, 5 views, 228 routines, 103 triggers, 486 indexes, 421 foreign keys, 596 CHECK**; **471 standalone Dictionary object entries**. The Database/Domain/Logical/Physical overlay authority lives in `../timeline-temporal-operational.md`, `../../logical-model/slices/b14-session-objective-home-workspace-2026-10-11.md`, and `../../physical-model/b14-session-objective-home-workspace-2026-10-11.md`.

**Historical `_86` inventory (2026-09-27), retained as dated evidence:**

```text
tables      184
views         5
routines    144
standalone  333
triggers    100
indexes     370
FKs         323
CHECKs      480
```

No enum/domain, sequence, materialized view, partitioned table or RLS policy exists in the DANTE business-schema inventory.

## 3. Post-CP6 Timeline evolution

```text
B01 / 20260908_19
  Activity intention/create capability

B02 / 20260909_20 → 20260915_26
  shared Schedule establishment/revision/unschedule/Undo
  accepted placement forms + DST/source-intent hardening

B03 / 20260916_27 → 20260917_29
  Event expectation/shared Schedule authorization/Agenda

B04 / 20260918_30 → 20260920_42
  Temporal Constraint core, boundary/window/planned-duration semantics,
  deterministic evaluation, Movement Policy and Schedule hard-constraint guards

B05 / 20260920_43 → 20260921_48
  Life Area lifecycle, typed primary assignment, secondary Tags,
  postponed Event discovery/replan composition

B06-A / 20260921_49 → 20260921_51
  Routine source core, lifecycle and initial Recurrence companion corrections

B06-B / 20260922_52 → 20260922_54
  immutable Routine/Event Recurrence authoring, current/history/CAS,
  explicit DST policy and current-state reader validation

B06-C / 20260922_55
  bounded Occurrence checkpoint, explicit extra, skip, structural exclusion,
  62-day horizon and 10,000-Occurrence checkpoint cap

B06-D / 20260922_56 → 20260923_57
  self-owned Occurrence authorization in shared Schedule capabilities
  bounded execute-only expected-Occurrence Timeline read
  scheduled Occurrence composition through existing get_self_occurrence + Schedule
  Routine presentation through existing list_self_routines

B08-A / 20260924_58 → 20260924_61
  Session execution subject, immutable START/END transitions, exact Activity/Occurrence subject family

B08-B / 20260924_62 → 20260924_64
  Pause/Resume replay-safe transitions and elapsed/paused/active runtime metrics

B08-C / 20260924_65
  TC-009 direct Activity Session active-duration soft minimum; existing duration mutation routine forward-renamed, no object-count delta

B09-A / 20260925_66
  typed current Responsibility and expected Event Participation relations

B09-B / 20260925_67 → 20260925_68
  guarded authoring receipts and SECURITY DEFINER capabilities over the B09-A relations; `_68` forward-repairs qualified Event Participation function bodies without an object-count delta

B09-C / 20260925_69
  owner-local Person referent catalog and create/rename receipts, three bounded capabilities and widened guarded Person admissibility; user-run PostgreSQL/catalog proof passed 2026-09-25
```

B06-E whole-block closure required no new migration. The local `_86` probe measured B10-D Reconciliation `_80`, B11-A advanced Recurrence `_81`, B11-B conditional temporal `_82`–`_85`, and B11-C personal Schedule Reminder `_86`. Their 17 additional table and 21 routine entries are materialized. The first exact catalog gate exposed five CHECK-name mismatches (repaired at `a332a592`); its rerun then exposed five unregistered B10-D SQLAlchemy mappings (registered at `3fe447af`). The user-run rerun of both exact catalog tests passed on 2026-09-27; see `../timeline-temporal-operational.md` and `../../workstreams/timeline-temporal-operational-validation.md`.

The object tree and `scope.json` describe the directly measured `_86` topology. Exact names, ACLs and mapping membership passed the local catalog gate.

## 4. Persistence classification

### Activity / Event / Routine

Distinct canonical owners. No repeated-Activity shortcut replaces Routine; no Event-specific or Occurrence-specific Schedule engine exists.

### Schedule

`dante.schedule` remains the single accepted temporal-placement authority reused by Activity/Event/Occurrence where authorized.

### Temporal Constraint / Movement Policy

Constraint and Movement Policy remain independent from accepted Schedule state and from solver output.

```text
Schedule != Temporal Constraint
Schedule != Movement Policy
Temporal Constraint != Movement Policy
Movement Policy != solver result
proposal != accepted effect
```

### Life Area / Tag

Actor-local product organization structures; not new Domain roots and not generic relationship/EAV mechanisms.

### Recurrence / Occurrence

```text
Routine != Recurrence != Occurrence
Occurrence != Schedule
```

Occurrence provenance remains private. Runtime exposure is through bounded self-scoped capabilities rather than direct table SELECT grants.

## 5. Permanent non-collapse

```text
Activity != Event != Routine
Routine != Recurrence != Occurrence
Occurrence != Schedule
Schedule != Temporal Constraint
Schedule != Movement Policy
Schedule != Session != Actual
Session != Actual != Outcome
Actual != Outcome != Confirmation
Responsibility != Participation
planned Schedule duration != Activity estimated effort
planned Schedule duration != Session duration
planned Schedule duration != Actual duration
Movement Policy != solver result
proposal != accepted effect
evaluation != solver decision
solver proposal != accepted Schedule
current accepted state != newest row
idempotency key != Domain identity
projection != canonical truth
```

## 6. Proof state

```text
B01 Activity Core                     CLOSED / PROVEN
B02 Schedule Core                     CLOSED / PROVEN
B03 Event Core                        CLOSED / PROVEN
B04 overall                           CLOSED / PROVEN through `_42`
B05 overall                           CLOSED / PROVEN through `_48`
B06-A Routine core                    CLOSED / PROVEN at `_51`
B06-B Recurrence authoring            CLOSED / PROVEN at `_54`
B06-C Occurrence checkpoint           CLOSED / PROVEN at `_55`
B06-D Schedule + Timeline             CLOSED / PROVEN at `_57`
B06-E whole-block closure             CLOSED / PROVEN at `_57`
B06 overall                           CLOSED / PROVEN
B08-A/B                              CLOSED / USER-REPORTED
B08-C                                CLOSED / PROVEN `_65` — user-run local automated gate
B08-D                                CLOSED / USER-REPORTED
B09-A                                CLOSED / PROVEN `_66`
B09-B                                CLOSED / PROVEN `_68`
B09-C                                CLOSED / PROVEN `_69` — user-run local gate 2026-09-25
```

Final B06 closure evidence is owned by `../../workstreams/timeline-temporal-operational-validation.md#b06-e`. Whole-B06 closure did not change the catalog after `_57`.

## 7. Object contract

Every standalone business-schema object records semantic traceability, implementation provenance, exact structure, lifecycle/currentness semantics, ACL and proof obligations. Embedded indexes/FKs/CHECKs/triggers remain attached to their owning tables; routines remain standalone because signature/security/search-path/ACL are independently governed.

Shared entries retain original introducing provenance even when later slices extend bounded dispatchers. Later semantics/proof are updated without falsifying historical provenance.

## 8. Validation

Only internal routines may have a single leading underscore. The file stem, object name and schema-qualified key must agree. Preserve the historical label `Phase 1` for `account_profile` and the ACL label `M5-E/G` for `password_credential` only. An optional migration filename must resolve to a local revision file matching the recorded Alembic revision. Proof obligations must be unique.

Required validation remains:

```text
JSON Schema consistency
filename/object-key agreement
FK/trigger target resolution
scope counts ↔ object tree
Dictionary ↔ SQLAlchemy ↔ Alembic ↔ PostgreSQL
owner/ACL parity
routine search_path/security parity
extension-owned objects excluded correctly
```

## 9. Same-change rule

No real object → no ceremonial Dictionary entry. Every real current DANTE business object requires matching Dictionary/Alembic/SQLAlchemy/current-human-reference/direct-PostgreSQL proof in the same reviewed slice.

## 10. Historical next-boundary checkpoint (2026-09-27)

**Historical gate:** B14 Home/Session/Objective real-app user acceptance; database technical tests already passed. The following B09-C and B10 wording is historical, not a current work queue.

B09-C Person-referent implementation is closed on the user-run 2026-09-25 PostgreSQL catalog proof: `_69` topology `158|5|109|93|303|254|433`, reconciled with Dictionary and SQLAlchemy. B09-D has no schema/Dictionary delta; integrated tests and the user's B09 real-app walkthrough passed on 2026-09-25. B09 is closed; B10 follows.

Provider integration, native/offline, broad analytics and account collaboration are outside this vertical and must not create speculative Dictionary entries.

## 2026-11-22 — Open calendar renewal (`20261122_188`)

Two self-scoped state/receipt tables and three SECURITY DEFINER capabilities
persist renewable 730-coordinate allowances for open Activity/Event calendar
series. At revision 188 the expected catalog contained 245 tables,
5 views, 267 routines, 105 triggers, 502 indexes, 440 foreign keys and
613 CHECK constraints. Verify those numbers against fresh PostgreSQL before
calling the migration accepted.

B08-C / 20260924_65 reuses existing Temporal Constraint duration tables and mutation capability. It adds no physical object count; the current facet CHECK and deferred totality/mutation functions admit only the Activity-owned soft-minimum Session active-duration subset.

## 2026-11-07 — Objective verification candidate (`20261107_178`)

The independent per-Objective verification vertical adds two append-only
tables and three owner-scoped SECURITY DEFINER functions. The corresponding
Database Dictionary object entries and SQLAlchemy mappings accompany
migration `20261107_178`. The **candidate catalog expectations** in
`scope.json` are 243 tables, 5 views, 259 routines, 104 triggers, 500
physical indexes, 437 foreign keys and 608 CHECK constraints. Those
figures are *derived from migration definitions*, not yet measured against
live PostgreSQL. Run the fresh-database, Alembic drift and Database Dictionary
current-catalog checks on the same Git SHA before marking this stage accepted.
The older measured baseline above remains historical evidence, not a claim
that `_178` has passed.
