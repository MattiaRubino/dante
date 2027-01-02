# DANTE Database System of Record

[DANTE AI · HLD / LLD](../architecture/ai/README.md) · [Candidate and delivery status](../workstreams/44-implementation-plan/b00.md)

- **Status:** Protected source through [PR #94](https://github.com/MattiaRubino/dante/commit/950384e7c899c0054c5eb50641e62151610f2fac). Candidate source through `20270114_254` in [current_materialization](dictionary/scope.json) and the [migration chain](../../apps/backend/migrations/versions/). Installed revisions require separate evidence.
- **PostgreSQL:** 18.6
- **Protected-main Alembic head:** `20261218_202`
- **Protected-main topology:** `250|5|280|111|507|451|629`
- **Historical Timeline verification (199):** 2026-12-18 · [migration and catalog evidence](../workstreams/timeline-temporal-operational-map.md#b155-local-closure)
- **Timeline record:** [Recurring profile inventory and earlier revisions](timeline-temporal-operational.md)
- **Historical B10-C proven topology (2026-09-26):** `20260925_79` / `167|5|123|93|329|279|446`; historical `_142` candidate topology `238|5|228|103|486|421|596` (user-local catalog gate green)
- **Persistence doctrine:** `../development/backend-cp6-02-postgresql-persistence-constitution.md`
- **Persistence ADR:** `../decisions/ADR-010-postgresql-persistence-constitution.md`
- **Timeline workstream authority:** `../workstreams/timeline-temporal-operational-map.md`

## Personal world catalog

[Revision 255](../workstreams/mondi/V01/timeline.md) adds scoped Timeline links and read access to catalog display columns only. No runtime permission to remove worlds or their contents.

[Revision 254](../../apps/backend/migrations/versions/20270114_254_world_catalog.py) creates the six [V01 catalog relations](../workstreams/mondi/V01/database.md) with scoped ownership, an initial page checked at commit, independent personal state and technical receipts. No runtime access, backfill, Timeline links or application activation. The [candidate dictionary](dictionary/README.md#personal-world-catalog) records the delta. Preserve the schema on application rollback.

## Actual receipt access

[Revision 253](../../apps/backend/migrations/versions/20270113_253_actual_receipt_access.py) revokes the migration login's direct SELECT on [Actual operation receipts](dictionary/tables/actual_realization_operation.json). The login already lacks direct schema usage. Alembic explicitly assumes `dante_owner` and the application continues to use the owner functions. The migration checks for residual column access and changes no business rows or function grants. Retain the restriction on application rollback.

The [Outcome ownership check](dictionary/routines/_reconciliation_outcome_owned.json) has allowed runtime execution since revision 80. The [reconciliation service](../../apps/backend/src/dante/modules/temporal/reconciliation_runtime.py) supplies the authenticated person. The function tests the Outcome and its Actual before listing reconciliations. No runtime table access follows from this EXECUTE grant. [PostgreSQL evidence](../workstreams/44-implementation-plan/registro.md#permessi-ricevute).

## Personal occurrence inventory

Apply [revision 252](../../apps/backend/migrations/versions/20270112_252_scheduled_occurrences.py) before deploying the new availability reader. It adds one [owner-scoped reader](dictionary/routines/list_self_scheduled_occurrences.json) with a fixed search path and an EXECUTE grant to `dante_runtime`. It changes no placements, copies no history and requires no backfill. Earlier readers can continue using their existing functions. Keep the new function in place on application rollback. Database corrections go forward.

The service supplies the authorized person. The reader starts with that person's Event and Routine sources and returns only direct Occurrence references with current placements. It excludes skips and superseded occurrences. Neither original dates nor current lifecycle can rule out a moved exception. Temporal follows all current schedules for each reference and treats the 10,001st placement as overflow. Activity roles and the initial Event binding retain their separate paths.

## Connector access coordination

[Revision 251](../../apps/backend/migrations/versions/20270111_251_connector_access.py) extends the kind check on [connector_record](dictionary/tables/connector_record.json). ACCESS and MIRROR each have one slot per owner and connection. EFFECT keeps its separate per-command key. The owner lock serializes reservations and replacement. The access slot stores an opaque claim, scope digest, generation, expiry, state and verification count. Credentials remain with the adapter. A retired mirror bars reuse even after a late success. Existing evidence and privileges stay intact. Upgrade readers before enabling managed connections. Older readers cannot enforce this barrier. No external connector is enabled.

## Connector mirror generation

The [private mirror](dictionary/tables/connector_record.json) uses the existing bounded format-1 JSONB record. The journal computes a local consistency stamp over the persisted JSON values excluding the stamp itself, the row version, grant binding and execution fence. Readers validate the retirement barrier separately. A missing stamp or a mismatch requires a new baseline. A committed invalidation clears the old continuation even if policy later returns to its former values. The first read of a legacy mirror can therefore replace its derived state. Keep older strict readers off these records during rollout. No catalog change or migration is required.

[Retirement](../../apps/backend/src/dante/modules/integrations/synchronization.py) checks the identity fields independently of the disposable pages. It leaves separate effect records intact. This check provides neither remote erasure evidence nor an independent restore authority.

## Proven non-dispatch

[Revision 250](../../apps/backend/migrations/versions/20270110_250_unsent_attempt.py) replaces only the outcome check on [chat_attempt](dictionary/tables/chat_attempt.json). The [mapping](../../apps/backend/src/dante/platform/database/mappings/chat.py) accepts `not_sent` only with a finished, versioned allocation, zero charge and no measured counters. Preserve attempt, invocation, ordinal, original maximum and quota evidence. The [ledger](../../apps/backend/src/dante/modules/chat/ledger.py) requires a matching local non-dispatch receipt when settling a pending attempt. [Technical windows](../../apps/backend/src/dante/modules/chat/quota.py) exclude this outcome. A remote rejection or historical zero charge cannot establish non-dispatch. Recovery retains the distinction in the debit state. An unsent attempt is absent from remote acceptance counts.

MIG-B, unchanged ACLs and topology `286|5|284|222|600|502|712`. Drain old workers, schedule an exclusive table lock and validation scan, apply the forward migration and check the catalog before deploying matching writers and readers. There is no historical inference or downgrade. Keep old evidence on recovery and correct forward. Only disposable PostgreSQL was upgraded. [Checks and limits](../workstreams/44-implementation-plan/registro.md#picchi-rettifiche).

## Operational incident journal

[Revision 249](../../apps/backend/migrations/versions/20270109_249_service_incidents.py) adds [service_incident](dictionary/tables/service_incident.json) for the latest observation, escalation baseline and continuous recovery, and [service_alert](dictionary/tables/service_alert.json) for pending transitions in group order. Trusted configuration supplies the service, operator, fault class and allowed impact codes. These rows have no chat, account, personal notification or message fields. The first observation and its alert commit together. The sender leases the oldest alert, commits before transport, then checks the exact generation and receipt against database time. The recipient must deduplicate the stable delivery reference. Runtime updates on alerts are limited to lease columns.

Both tables start empty. There is no inferred history. Preserve them on rollback and use a forward correction. Candidate tests cover empty installation and upgrade from 248 on disposable PostgreSQL only. [Evidence and deployment limits](../workstreams/44-implementation-plan/registro.md#produttori-servizio).

## Isolated recovery evidence

The [physical recovery test](../../apps/backend/tests/integration/database/test_restore_manifest.py) runs only in the disposable PostgreSQL fixture. It verifies a streaming base backup, compares complete archived segments byte for byte, restores named points on private Unix sockets with archiving disabled and checks loss of an intermediate WAL segment. After promotion it compares the requested cluster and timeline with the restored cluster and the immediate parent in the promoted timeline history. The fork position must match the end of replay and the selected record. It also checks the candidate migration head, reader version and application constraint definitions against the source. Restored copies never run application workers. A matched database position alone cannot authorize reopening. The [withdrawal check](../../apps/backend/src/dante/modules/chat/restore.py) requires independent confirmation and a fresh read of chat and memory dependencies. [Scope and evidence](../workstreams/44-implementation-plan/registro.md#manifesto-ripristino). No schema, privilege or operational recovery policy changes.

For a physical replay, pin the expected [catalog fingerprint](../../apps/backend/src/dante/platform/recovery/restore_catalog.py) for the chosen point independently of the restored instance. Query both catalogs with `search_path = pg_catalog, pg_temp` and the same PostgreSQL version. The [manifest](../../apps/backend/src/dante/platform/recovery/restore_manifest.py) requires a match on the schema, relations, columns, defaults, constraints, indexes, triggers, routines, rules, row policies and recorded object privileges in the Dante namespace. A missing migration table or invalid, unready or retired index yields no fingerprint. Physical identifiers bind this comparison to one cluster lineage. No application rows enter the digest. Verify role membership, actual authority, isolation and outstanding withdrawals separately before reopening. [Targeted evidence](../workstreams/44-implementation-plan/registro.md#catalogo-ripristino).

For physical recovery, collect `RECOVERY_EVIDENCE` on the isolated source and replay under the same trusted search path. It reads the object catalog and a separate service-role fingerprint in one statement. Retain the expected pair outside the replay. A role configuration inconsistent with provisioning yields no access fingerprint. Changes to connection limits, database ACLs or default grants affect that fingerprint. A missing or mismatched value prevents a database match. Do not populate missing historical evidence from the restored target. The check neither reads application data nor changes grants. Live session identity, business permissions, external fencing and release approval remain separate. [Role evidence](../workstreams/44-implementation-plan/registro.md#ruoli-ripristino).

The [offline panel reconciliation](../../apps/backend/src/dante/modules/chat/move_recovery.py) requires the table owner, a dedicated READ COMMITTED transaction, excluded producers and an independently attested final panel head. It takes a non-waiting SHARE ROW EXCLUSIVE table lock, streams one owner's receipts and updates only the four delivery columns under a savepoint. Reread the inventory before accepting it. Missing native operations require separate replay. [Private diagnostics](../../apps/backend/src/dante/modules/chat/move_diagnosis.py) read the latest charge proof per attempt and count publications by exclusive deadline independently of first opening. [Evidence](../workstreams/44-implementation-plan/registro.md#consegna-oltre-copia). No new grants or migrations.

The [isolated promotion rehearsal](../workstreams/44-implementation-plan/registro.md#interdizione-primario) starts a physical standby on a private Unix socket in the disposable test container. It uses a dedicated test role and probe schema, verifies that disabling login leaves an existing transaction live, and fences only that test session before promotion. It checks refusal on the replacement and the original source, and independent delivery checks over loopback. A technical write on the isolated copy does not authorize application traffic. No persistent cluster, migration or application privilege is changed.

## Future watch capacity

[Revision 248](../../apps/backend/migrations/versions/20270108_248_watch_calendar.py) binds new timed native commitments on [private_watch](dictionary/tables/private_watch.json) to an execution pool, policy revision and service envelope in microseconds. The three fields are either absent together or present together. A partial index serves active commitments by scope, state and deadline. Candidate topology is `284|5|284|222|597|501|710`. No new worker privileges or background jobs.

Drain incompatible readers and writers before enabling timed confirmations. Provision a single cadence, service envelope, maintenance calendar and reopening policy for each pool revision across replicas. Keep control capacity separate. Existing rows retain their original unpriced status. They can still be stopped, but a timed extension needs a fresh commitment. Preserve the pool while referenced. A new duration or revision cannot silently reprice an active commitment. Verify the [admission and recovery checks](../workstreams/44-implementation-plan/registro.md#capacita-futura) before enabling traffic. The migration is forward only.

## Shared watch rotation

[Revision 247](../../apps/backend/migrations/versions/20270107_247_watch_rotation.py) adds [watch_rotation](dictionary/tables/watch_rotation.json) and a nullable estimate on [execution_slot](dictionary/tables/execution_slot.json). Topology at revision 247 was `284|5|284|222|596|500|709`. Existing physical permits retain their identity and have no inferred service debit. The queue starts empty. No service is enabled by the migration.

Drain previous readers before enabling rotation for a pool. Apply the forward revision before starting new readers. Use the same revision and timing bounds throughout the pool. Reconcile outstanding permits independently after recovery. Changing the pool revision invalidates previous turns, without clearing physical occupancy. Retire expired rows during the next rotation or by owner maintenance when decommissioning an idle pool. A ticket authorizes no dispatch. See [scheduling](../architecture/ai/43-low-level-design/21-capacita.md#c21-04) and [isolated evidence](../workstreams/44-implementation-plan/registro.md#rotazione-lettori).

## Shared Home quotas

[Revision 245](../../apps/backend/migrations/versions/20270105_245_home_quota.py) adds [chat_quota_policy](dictionary/tables/chat_quota_policy.json), admission evidence on [chat_turn](dictionary/tables/chat_turn.json) and transfer evidence on [chat_attempt](dictionary/tables/chat_attempt.json) in MIG-B. See the [limits](../../apps/backend/src/dante/platform/database/mappings/billing.py) and [chat mappings](../../apps/backend/src/dante/platform/database/mappings/chat.py). Topology at revision 245 `283|5|284|222|593|499|707`. Revision 1 adds no limits to the existing Home ceiling. Historical allocations stay unversioned. Recovery uses their original creation times and treats unmeasured, unbounded use conservatively.

[Revision 246](../../apps/backend/migrations/versions/20270106_246_home_history.py) adds two partial indexes for legacy reads on creation time. The turn index excludes unpaid turns. The attempt index includes rejected and unresolved attempts without a technical timestamp. Schedule index creation with room for write locks on both tables, then refresh statistics and check selective windows on representative history. Candidate topology `283|5|284|222|595|499|707`.

Drain all earlier chargeable writers before relying on enforcement. Keep workers on the same Home project, database and process ceiling. The policy owner must take `pg_advisory_xact_lock(126581,203)` in a transaction before reading the maximum revision and inserting the next complete revision. Append only. Never change or remove historical versions. Runtime can read the policy and stamp new allocations but cannot edit a stamp. A missing policy or isolated project blocks new spending. Keep the project isolated after restore until the [independent comparison](../architecture/ai/43-low-level-design/24-recupero.md#c24-05) includes the versioned limits and technical usage.

The [Home monetary contract](../architecture/ai/43-low-level-design/22-risorse.md#unita-home) fixes the unit of existing monetary fields on [turns](dictionary/tables/chat_turn.json), [attempts](dictionary/tables/chat_attempt.json), [proofs](dictionary/tables/chat_charge_proof.json) and [quotas](dictionary/tables/chat_quota_policy.json) at one billionth of a US dollar. Check the signed bigint range on individual fields and corrected turn totals. PostgreSQL sums bigint fields as numeric. Keep project aggregates exact. No schema conversion or rewrite of historical values is required.

Project and per-account amounts are cumulative in nano-USD. For a trailing window in seconds, set at least one request or token cap. Null omits that constraint and zero denies consumption. These are internal ceilings for [private Home](../architecture/ai/43-low-level-design/22-risorse.md#c22-05). Separate operators, external traffic and provider billing periods require independent reconciliation.

## Shared execution capacity

[Revision 244](../../apps/backend/migrations/versions/20270104_244_execution_capacity.py) adds [execution_pool](dictionary/tables/execution_pool.json) and [execution_slot](dictionary/tables/execution_slot.json) with [ORM mappings](../../apps/backend/src/dante/platform/database/mappings/capacity.py) in MIG-B. Topology at revision 244 `282|5|284|222|589|497|704`. Both tables start empty. No process limits or hardware profile are inferred during migration.

Before enabling [coordinated watch workers](../../apps/backend/src/dante/modules/watches/runtime.py), drain older workers. Provision one owner-managed pool per physical resource boundary. Use the same scope, units and revision for all competing workers. Independently partition actual connection capacity for controls and check peak connection counts during rollout. Drain outstanding slots before changing limits and increment the policy revision. Runtime may increment the serialization counter and insert or remove physical permits. It cannot change limits or edit an existing permit.

After process loss, compare occupied rows with trusted executor state. Elapsed time, disconnected clients and lost responses do not establish termination. Release only the exact permit after confirmed completion or containment. Preserve unresolved occupancy through restart. After restore keep execution fenced until outstanding work has been independently reconciled. [Operational limits](../architecture/ai/43-low-level-design/21-capacita.md#c21-04).

For a previously cleared private watch scope use the [guarded restart](../../apps/backend/src/dante/modules/watches/resumption.py) with a live local feed from an independent authority. Database readiness and admission of a worker are separate observations. An isolated epoch cannot reopen itself. Recheck the authority after blocking writes, before observing the calendar and when publishing. Count only the earliest actionable check per active mandate, with expired mandates reported separately. [Recovery procedure](../architecture/ai/43-low-level-design/riapertura.md#registro).

On a guarded restart, compare each PostgreSQL authorization timestamp with the independent local clock sample, including after waits. Distinguish a due check with an outstanding physical permit from other due work. The queue checks the indexed pair `(scope, attempt)` before selecting a candidate, then rechecks capacity under lock. A retained permit cannot unblock later positions of that mandate. [Recovery timing and queue evidence](../workstreams/44-implementation-plan/registro.md#tempo-ripristinato). No additional grants, indexes or migrations.

## Shared Home budget recovery

[Revision 243](../../apps/backend/migrations/versions/20270103_243_chat_budget_control.py) adds [chat_budget_control](dictionary/tables/chat_budget_control.json) and its [mapping](../../apps/backend/src/dante/platform/database/mappings/billing.py) in MIG-B. Topology at revision 243 `280|5|284|222|587|496|702`. The ordinary upgrade seeds one open HOME row at generation zero. Runtime has read access only. Missing or isolated control denies chargeable admission and dispatch. A receipt, stop or financial correction remains possible.

For [Home recovery](../architecture/ai/43-low-level-design/24-recupero.md#c24-05), regenerate the independent attestation with `home-charges:v5:usd_nano` and `home-quotas:v3` on both readers. Older attestations cannot authorize comparison or release under this protocol. The cut binds the owner, the recorded attempt outcome, its creation and completion times independently of the quota window, and the UTC recording time of each movement. An identical monetary settlement can still have a different deadline basis. Equal payments and total tokens do not establish equal cache reads, cache writes or reasoning counts. Missing counts remain distinct from zero. This change concerns recovery evidence only. Existing payment rows remain unchanged.

Drain older versions before rollout. After a restore keep traffic and workers fenced externally, upgrade the copy if necessary, then commit [operator isolation](../../apps/backend/src/dante/modules/chat/charge_recovery.py) before starting any service. A restored row can predate an isolation decision. Follow the [independent comparison protocol](../architecture/ai/43-low-level-design/24-recupero.md#c24-05) before explicit release. The migration cannot establish independent custody or fence another host.

## Private plan watches

[Revision 242](../../apps/backend/migrations/versions/20270102_242_plan_watch.py) adds [plan_watch](dictionary/tables/plan_watch.json) and its [mapping](../../apps/backend/src/dante/platform/database/mappings/attention.py) in MIG-B. Topology at revision 242 `279|5|284|222|586|496|701`. Upgrade before using the [internal plan condition](../../apps/backend/src/dante/modules/watches/plan_watch.py). The table starts empty. No interval watch, message or recommendation authorizes a plan check. The runtime can insert and read, then update only progress and publication fields. A reserved position survives an interrupted calculation. A single terminal receipt binds the confirmed scope and the published intervals. No placement is written to the calendar.

New confirmations use `sample-plan/v2` in the existing `terms_ref` column. A v1 offer alone cannot create a watch. Only a committed row with exactly reproducible v1 terms may replay, sample or disclose its original receipt under a current grant. Never rewrite a historical key, reorder indexed windows or infer a missing confirmation. Drain v1 writers before switching and keep the historical reader for outstanding rows. [Replay evidence](../workstreams/44-implementation-plan/registro.md#identita-monitoraggi) and [owner key checks](../workstreams/44-implementation-plan/registro.md#chiavi-proprietari).

Keep producers disabled without an independent grant, matching owner history, authorized input and dedicated capacity. Stop new admissions and sampling before withdrawing the reader. Retain receipts across restart and reconcile the independent history before resuming after restore. A schema reversal requires a forward revision. No scheduler or public channel is enabled by migration. See [candidate evidence](../workstreams/44-implementation-plan/registro.md#piano-condizionale).

## Private recording origins

[Revision 241](../../apps/backend/migrations/versions/20270101_241_recording_origins.py) adds the [estimate read](dictionary/routines/list_self_activity_estimate_attempts.json) and a lookup index on [editor receipts](dictionary/tables/session_editor_operation.json). The read uses current owner-scoped attempts. Initial timer or manual capture and subsequent corrections are separate facts. Missing or conflicting origins remain unknown. No data backfill, raw operation grants or change to the editor API.

## Private observation progress

[Revision 240](../../apps/backend/migrations/versions/20261231_240_attention_progress.py) adds [attention_progress](dictionary/tables/attention_progress.json) and its [mapping](../../apps/backend/src/dante/platform/database/mappings/attention.py). Candidate topology `278|5|283|222|584|495|696`. Upgrade before enabling the [local reader](../../apps/backend/src/dante/modules/watches/progress.py). The table starts empty. Existing samples, publications and attention slots provide no initial history. The runtime can select and insert, and update only the position, boundary, batch and timestamp. Owner, stream, topic and history are immutable.

One row per account, person, kind and stream records the last verified contiguous position. The independent issuer supplies the initial boundary, bounded observations, their revision and the next cut. Recheck under the account lock after writing. Do not retain source payloads. A matching replay consumes no new position. Verify eligibility and budget separately, including on replay. A position proves neither notification nor delivery. Restore with owner history and attention receipts, and block on missing independent authority. To stop, disable the injected reader and keep the cursor. Forward revisions only.

## Private delegation ledger

[Revision 239](../../apps/backend/migrations/versions/20261230_239_delegation_record.py) adds [delegation_record](dictionary/tables/delegation_record.json) and its [mapping](../../apps/backend/src/dante/platform/database/mappings/delegation.py). Candidate topology `277|5|283|222|583|494|694`. The table starts empty. Existing appointments, preferences, watches and connection grants confer no delegation. Runtime can read and insert rows and update only the payload, timestamp and version. Install the schema and compatible readers before enabling any issuer. Keep earlier workers away from delegated connector effects, including the optional mandate reference and proven unsent outcome. No downgrade.

[Enforcement](../../apps/backend/src/dante/modules/integrations/delegation.py) checks the independent issuer within the owner and history boundary. A local action, its members and all civil balances commit together. An external reservation shares the attempt transaction. Preserve it until proven unsent or reconciled with a correlated terminal outcome, even after revocation. Restore the ledger, owner state and connector journal together. Internal consistency cannot prove the absence of newer operations outside a backup. Keep outputs closed without independent continuity. See [migration and recovery checks](../../apps/backend/tests/integration/database/test_delegation_quota.py) and [connector evidence](../../apps/backend/tests/integration/database/test_connector_recovery.py).

## Governed plan receipts

[Revision 238](../../apps/backend/migrations/versions/20261229_238_plan_decision_receipt.py) extends [plan_move_receipt](dictionary/tables/plan_move_receipt.json). Candidate topology `276|5|283|222|581|493|691`. A confirmed Plan Step has no fabricated occurrence. Its private receipt uses `plan:<proposal>` and the original `b12c-confirm:<operation>` decision. The origin constraint keeps a materialized occurrence mandatory for existing Home records. No change to grants, opening rules or retention. The engine can register a local card or its deferred obligation at explicit acceptance. The initial request cannot promise either on behalf of another decision path. No new UI or API option. Require a coordinated upgrade before enabling writers. Preserve both kinds of receipt on recovery. There is no downgrade.

## Deferred period review

[Revision 237](../../apps/backend/migrations/versions/20261228_237_period_review_work.py) adds [memory_period_work](dictionary/tables/memory_period_work.json) for the existing voluntary equivalent-plan choice. Topology at revision 237 `276|5|283|222|581|493|690`. Upgrade before enabling new application instances. Earlier writers may omit the optimization. No historical enrollment or backfill is required. The source remains authoritative and readers can always verify it synchronously. An old binary cannot remove this forward revision. During isolated restore discard these disposable receipts before reopening work. See the [owner and worker contract](../architecture/personal-knowledge/46-personal-knowledge-lld/14-consolidamento-ritiro.md#lavoro-fasce).

## Private copy retirement

[Revision 235](../../apps/backend/migrations/versions/20261227_235_memory_cleanup.py) introduces [memory_copy](dictionary/tables/memory_copy.json). Candidate topology `275|5|283|222|578|490|689`. Drain old workers and upgrade PostgreSQL before deploying the writer, recovery reader or cleanup task. Existing rows need no backfill. The runtime can select, insert and delete individual immutable handles. Pending obligations make rollback unsafe. Verify the current catalog, runtime grants and ownership, then run the [focused recovery checks](../workstreams/44-implementation-plan/registro.md#ciclo-conoscenza).

For [ordinary command receipts](dictionary/tables/memory_receipt.json) provision `DANTE_MEMORY_RECEIPT_KEYS` in the server secret store. The first pair is active. Each pair consists of a nine-digit identifier, a colon and an independent 32-byte key encoded as unpadded base64url. Separate pairs by commas. Never reuse an identifier or an authentication key. Deploy a ring containing both keys with the previous one first, switch every writer to the new first key and keep prior versions available for retained receipts and recovery. No configured ring retains the unkeyed v2 writer for compatibility and cannot verify keyed receipts. Check the ring before opening the writer. Never remove the configuration to roll back. Historical replays select the original format. Recovery requires the original format and the key under separate custody.

Local handles grant no right to export or transmit. Discard them during isolated reconciliation. The independent checkpoint includes external obligations and must match before reopening. A missing external record or missing key leaves recovery unverified. Do not equate an expired deadline or a dead process with remote erasure.

## Monthly session projections

Revision 234 replaces the previously stored answer for completed, month-bound calendar totals with the same localized fallback used by activity reads. The authorized latest turn recomputes from current recordings. No new object, grant or change to the inventory. Drain older writers before applying. This data revision is forward only. Reconstructing old totals from stale replies would defeat withdrawal.

## Preference subjects on the candidate

[Revision 233](../../apps/backend/migrations/versions/20261226_233_preference_targets.py) extends [activity_preference](dictionary/tables/activity_preference.json) in place. Exactly one of `target_ref` (Activity), `routine_ref` (Routine) or `event_ref` (Event) must identify a native subject of the same person. Only an Activity accepts EXCLUDE. The owner checks the live recurrence and the applied receipt for first adoption. A foreign key alone cannot prove recurrence. Existing Activity keys and receipts survive the forward upgrade. No synthetic Activity or extra runtime grant. Drain pre-233 writers and clients before enabling series preferences. Reconcile the independent restore checkpoint for the changed projection. The [candidate inventory](dictionary/scope.json) has 274 tables, 5 views, 283 routines, 222 triggers, 576 physical indexes, 489 foreign keys and 688 checks.

## Routine progress on the candidate

[Revision 231](../../apps/backend/migrations/versions/20261225_231_routine_inventory_seed.py) adds one [self-scoped read](dictionary/routines/get_self_routine_inventory_seed.json) for the existing routine inventory. It reuses the source index and keeps skipped and unscheduled occurrences reachable. No new table, direct table permission or data backfill. The deployment remains forward-only.

[Revision 232](../../apps/backend/migrations/versions/20261226_232_calendar_skip_coverage.py) exposes [skipped coordinates](dictionary/routines/list_self_skipped_calendar_coordinates.json) for availability proofs on self-owned events and routines. The candidate has 274 tables, 5 views and 283 routines.

## Activity time restrictions

Revision `20261223_224` extends the value constraint on [activity_preference](dictionary/tables/activity_preference.json). A permanent EXCLUDE row has its own dimension per civil band. Duration, preferred start, weekly overrides and their source links remain independent. Owner revisions, the activity availability trigger and existing privileges still apply. The schema counts do not change. Drain old readers before enabling writes. Deploy the forward migration and matching readers together. Downgrading would lose the meaning of existing restrictions.

## Protected self declarations

Revision [20261224_229](../../apps/backend/migrations/versions/20261224_229_health_storage.py) adds the nullable collection revision on [permission](dictionary/tables/memory_health_permission.json), [authenticated receipts](dictionary/tables/memory_health_receipt.json) and [current sealed declarations](dictionary/tables/memory_health_statement.json). At revision 229 the candidate had 274 tables, 5 views, 281 routines, 222 triggers, 572 indexes, 487 foreign keys and 687 checks. No chat import or new grant. The permission revision is independent of the collection revision. Full revocation removes the receipts and cascades to the envelopes within the same transaction. No key is required to revoke. The runtime cannot update either new relation in place.

Stop earlier writers before upgrading. Schedule the permission table lock, deploy matching readers and writers and verify the upgraded catalog. Recovery uses the v7 manifest across permission, receipts and statements. Retain the prior attestation, reconcile the old cut under the corresponding version before upgrade and obtain an independent v7 checkpoint of the verified cut before resuming recovery. Never promote a restored copy to its own authority. Forward recovery only. Keys and positive input remain synthetic under [D5](../architecture/personal-knowledge/47-personal-knowledge-integration/03-consegna.md#d5).

## Personal times and optional origin

[Revision 236](../../apps/backend/migrations/versions/20261228_236_habit_origins.py) replaces the unique source lookup with a non-unique index on the same three columns of [memory_habit_origin](dictionary/tables/memory_habit_origin.json). The entry primary key, revision and owner constraints, privileges and object counts are unchanged. Drain older readers and writers, allow for the table lock and index build, upgrade before enabling multi-time intake and verify catalog parity. No value or link is rewritten. Recover forward because many entries can now share a turn.

Revision `20261225_230` widens only the situation check on [saved habitual times](dictionary/tables/memory_habit.json). All seven recurring weekdays are distinct from the usual time and from home and office. No backfill or chat reclassification. The same owner, origin, revision, generation and privileges remain in force. Object counts are unchanged. Drain old readers and writers, allow for the table lock and validation scan, apply the forward migration, then enable matching readers, client and writers together. Recovery after admitting new values requires a compatible release or forward repair.

Revision `20261224_228` lets the owner correct [a saved time](dictionary/tables/memory_habit.json) without waiting on the original conversation or turn. Apply before enabling the new writer. The runtime can update only the current minute, revision, generation, timestamp and correction flag. The [optional link](dictionary/tables/memory_habit_origin.json) follows the revision by foreign key cascade. It cannot be edited directly or recreated by correction. The upgrade retains existing rows and validates the new constraint in the same transaction. Allow for the table locks during deployment. Object counts are unchanged.

Revision `20261224_227` separates retention while paused from withdrawal. Both deny active use. Previous grants and denials retain their exact scope, with no automatic resume. Deploy the new writers with the schema, as earlier writers cannot represent pause or resume.

Revision `20261224_226` adds [purpose-specific permission](dictionary/tables/memory_health_permission.json) without backfill. Absence denies access. One current decision per account and self person, including a withdrawal revision, is bound to the independent recovery manifest. No medical value or conversation text belongs here. Stop older workers before upgrade and reconcile permission state before restoring service. The migration alone never enables collection. See [D5](../architecture/personal-knowledge/47-personal-knowledge-integration/03-consegna.md#d5).

Revision `20261224_225` introduces [current times](dictionary/tables/memory_habit.json) and [optional origins](dictionary/tables/memory_habit_origin.json). Stop old writers and readers before cutover. Apply the forward revision before Home traffic. Under the owner lock convert only verified pointers, including corrections. Use the compatible `statement_v1` reader for prior pointers even when the live input parser changes. Never reparse a converted time to retrieve, correct or erase it. Roll back on contention and retry. The v5 policy records inaccessible counts without retaining pointer values. A conversation withdrawal removes explanation only. Personal erasure removes both rows. Reconcile the independent recovery manifest before reopening. Never downgrade to a reader that depends on a turn.

## Historical source-dependent declarations

Revision `20261223_223` adds a nullable [owner control](dictionary/tables/account_application_context.json) and column-level runtime UPDATE. The v4 reader evaluates new eligible declarations when the column is NULL. It maps v1 and v2 pointers and denials to their original lunch scope, including disabled v1 consent. No transcript backfill. Drain older readers and writers before enabling v4 writes. Preserve v3 partial denials. The bounded document stores group controls, a lower bound for future time preference evidence, live source pointers by habit and condition, and optional manual corrections. A unique source turn cannot fill two slots. [Receipts](dictionary/tables/memory_receipt.json) distinguish source registration from settings commands. Counts are unchanged. Apply the forward revision before serving these reads or accepting commands. Reconcile the new recovery manifest before reopening restored data.

## Cross-chat summaries on the candidate

The [conversation mapping](../../apps/backend/src/dante/platform/database/mappings/chat.py) defers the isolation flag and disables eager loading of server defaults on insert. This lets the upgrade fixture persist an earlier conversation on revision 217 without selecting a future column. The nullable flag and isolation checks still require revision 222 or later. Daily episode handling explicitly reloads the flag, including after the initial flush. An unloaded attribute is never evidence of a non-isolated conversation.

`20261223_222` adds nullable [account permission](dictionary/tables/account_application_context.json) and [chat isolation](dictionary/tables/chat_conversation.json), with column UPDATE for the runtime. Only explicit account opt-in enables the projection. The existing [receipt constraint](dictionary/tables/memory_receipt.json) includes both decisions. No additional relations or constraint counts. The current turn stores a content-free version binding, never another chat’s messages or summary. Apply the forward revision before exposing the new API. No deployment implied.

## Home plan presentation on the candidate

`20261223_221` adds nullable `chat_turn.presentation_state` and grants runtime updates on that column. The application stores opaque display events on the originating turn and the optional reply reference on a later turn. A confirmed choice between equivalent plans can link the existing presentation to its activity for review. The eligibility link is cleared on group rejection, blocking, base adoption or erasure in scope. A proposal identifier binds confirmation to live evidence. A clarification can reference two source turns in the same conversation. Only a fresh read of the active branch can supply their content. For a month correction the same projection can bind the civil month of an overall session read or the separate scoped activity or routine reference. An explicit request to find time for a monthly recording target can additionally bind the requested minutes, civil windows, originating session, agreed recovery month and opaque references for recovery or splitting. It contains no calculated total or free slots and does not widen access. Older turns without a binding cannot supply the scope. A request to search again belongs to `timeline_action` and grants no approval. It serializes competing acknowledgements under the conversation lock, bounds distinct surface receipts to 64 per proposal and clears them with the chat. The proposal and its native receipt retain their own lifecycle. Historical turns remain null. Apply before enabling the new API. No new tables, indexes or constraints. [Dictionary](dictionary/tables/chat_turn.json) · [Implementation status](../workstreams/44-implementation-plan/registro.md#presentazione-home).

Home stores the server-only [action binding and per-part result](../architecture/ai/43-low-level-design/07-esecuzione.md#c07-06) in the existing `chat_turn.timeline_action` text. The application version is independent of the database revision. No DDL, grants or backfill. Historical receipts without the new binding are readable. Pending projections without it cannot authorize a new effect. Keep readers and writers compatible during rollout. Older readers reject new fields, so do not roll back one reader in isolation.

For a series with a separate declaration, the same action binds the preview and records personal attempts, disposition and any adopted revision. Only the Memory owner receipt establishes persistence. The internal `availability_receipt` binds the historical reading and offer to the issuing chat, turn and request. A separate check binds the service epoch. Missing legacy evidence cannot authorize new work. Independent watch revisions and personal receipts retain their own lifecycle. Deploy compatible readers together before writing these projections.

## Memory outcomes on the candidate

`20261223_220` adds a nullable disposition to the immutable [memory receipt](dictionary/tables/memory_receipt.json). Apply the forward revision before enabling the new reader and writer. No backfill. Existing receipts and settings commands never attest a chat mutation. Deletion of a conversation disables access through the chat reader. No preference value or title is retained in the receipt.

## Integration recovery on the candidate

`20261223_219` adds [connector_record](dictionary/tables/connector_record.json). Each private mirror commits its staging position under the account lock. A separate command key retains possible exposure and correlated proof across stops or connection replacement. Only the payload, revision and change time can be updated. No provider credentials or continuation URLs.

The local `EFFECT` format 1 payload can include `verification` with the original sync and status profiles. The patch profile remains in the attempt. Missing or cleared verification preserves historical replay and excludes technical reuse. No DDL change or backfill is required. Drain older strict payload readers before enabling writers of this extension. Rolling back to a reader that rejects the extension is unsafe once a new payload exists.

The optional offline creation profile stores a separate create-only attempt without an invented pre-change window. It does not qualify a patch path. For a stopped pending operation, the optional `cancellation` object records the independently authorized cancellation attempt and a receipt flag under the same owner lock. Only a correlated acknowledgment sets this flag. Neither value changes the original outcome. No new table, credential, external route or migration. Drain incompatible readers before using either extension.

An optional `format_failure` records only the phase of a permanent response format failure (`patch`, `create` or `status`). Absent on older payloads and omitted when unset. Quarantine stops automatic polling without losing the attempt. A later authenticated terminal proof may reconcile it. The field contains no remote text. Apply the same strict-reader drain before enabling this writer. No DDL change.

A private format-1 mirror stores its exact sync profile in `source_profile`. A historical mirror without that evidence is readable for control but cannot supply a view, a continuation, a subscription or a write basis. Rebuild under the current scope and grant. Drain older strict readers before emitting the optional field. The independent effect ledger remains available subject to its own authorization. See [the generation checks](../workstreams/44-implementation-plan/registro.md#profilo-generazione). No DDL change.

The optional format-1 connector effect flags `delivery_disputed` and `group_error` are absent when false. Readers accept old documents. Drain older strict readers before enabling compound receipt ingestion. A delivery dispute clears only the delivery verdict. A batch error cannot substitute for correlated terminal evidence. See [the receipt checks](../workstreams/44-implementation-plan/registro.md#esiti-connettore). No DDL change.

## Private attention on the candidate

`20261223_218` adds [attention_entry](dictionary/tables/attention_entry.json). The account lock serializes topic switches, individual decisions and reservations. A suggestion carries opaque references only. Reconstruct content from authorized current sources at each visit. Watch and move receipts stay independent.

## Personal placement evidence on the candidate

`20261223_217` adds [plan_move_receipt](dictionary/tables/plan_move_receipt.json). Each accepted proposal binds one native operation and its material result. Deferred publication has an independent deadline, terminal state and opening time. Chat removal leaves the receipt intact.

When the history after a placement commit is incomplete, keep traffic, dispatch and ordinary recovery workers fenced. Use [historical_sessions](../../apps/backend/src/dante/modules/chat/move_receipt.py) only on the isolated connection pool with an independently verified native fact or no proof. It sets PostgreSQL transactions to read-only repeatable read. A live authorization transaction is still required for [private disclosure](../../apps/backend/src/dante/modules/chat/history.py). Reconcile charges on a separate authorized accounting transaction. No recovery flag in the copy, invoice or notice authorizes reopening. [Scope and limitations](../architecture/ai/43-low-level-design/24-recupero.md#c24-08).

## Private dialogue search on the candidate

`20261223_216` adds one partial GIN expression index on [chat_turn](dictionary/tables/chat_turn.json). The original turn remains authoritative. Its visibility, branch and recipient checks remain mandatory. See [search and rebuild](../workstreams/44-implementation-plan/produttori.md#ricerca-b09).

## Private memory on the candidate

`20261223_215` splits each confirmed [preference](dictionary/tables/activity_preference.json) into independent duration and start-period versions. [Owner generations](dictionary/tables/account_application_context.json), [receipts](dictionary/tables/memory_receipt.json) and [source links](dictionary/tables/memory_support.json) protect use and withdrawal. A scheduled preference uses the existing `since_at` for civil validity and `confirmed_at` for knowledge. Its effective date creates no Schedule or Recurrence. Drain earlier readers, writers and pending work before upgrade, including clients that cannot distinguish a pending field from the current base. Obsolete confirmation tokens cannot approve the new field semantics. There is no downgrade to a reader that could lose a suspension. The local restore manifest v9 binds chat identity, title digest, admission metadata, source times, proposal scope, controls, protected statements and receipts, and the typed preference subject introduced in revision 233. It also binds the first model attempt used to verify a direct source, including identity, strategy, outcome, model, route, policy and tariff. Before reopening, check the uninterrupted receipt sequence from generation 2, the latest owner revision, all retained receipt formats and the presence of their configured key identifiers. Each post-migration preference must match its owner’s edit receipt. These checks also apply during a pause and when no withdrawal remains to replay. Earlier fingerprints cannot attest this version. Never issue a replacement fingerprint solely from restored data. A restore requires separate reconciliation under [H24](../architecture/ai/43-low-level-design/riapertura.md#ritiri).

## Private availability receipts

Revision `20261222_212` adds a nullable historical receipt on `chat_turn` without backfill or new grants on watch state. Revision `20261222_213` records a bounded failure cause on `private_watch`. Older rows with no proven cause remain unclassified. Revision `20261222_214` persists the first opening of a single card on `private_watch`. No backfill or change to the publication itself. Topology counts are unchanged. Drain older chat deleters before writing receipts. Application deletion must clear the receipt alongside the text. Independent commands retain their existing scope and references. Keep writers closed during rollback and correct forward.

## Personal availability on the candidate

`20261222_209` seeds a [revision for each person](dictionary/tables/availability_guard.json) under writer exclusion. [Invalidation](dictionary/routines/invalidate_availability.json) covers the bindings, current history and payloads listed by the [migration](../../apps/backend/migrations/versions/20261222_209_availability.py). [Revision 210](../../apps/backend/migrations/versions/20261222_210_availability_updates.py) isolates context-field resolution on UPDATE. Revision 211 fences the gap between a native checkpoint and its dependent policy. Use head for every writer. Candidate topology `264|5|281|222|546|473|666`. Direct SQL and invoker or definer paths share row triggers. Runtime has no revision write grant. Keep strong readers off while draining old writers, during bulk maintenance with triggers disabled and after restore until the owner reconciles history and advances the epoch.

Before issuing a protected answer, [Temporal](../../apps/backend/src/dante/modules/temporal/availability.py) checks all 111 trigger bindings, their events and unconditional coverage, and the revision 210 function definition and execution settings. A conditional trigger, column restriction or changed function invalidates that proof. A forward change to the function or bindings requires a coordinated reader update and requalification. Drain protected readers before maintenance. The catalog check cannot recover missed writes.

## Private watch expansion on the candidate

`20261222_207` adds seven [scoped relations](dictionary/README.md#private-work) for the first local obligation. `20261222_208` records verified post-timeout monetary evidence under the existing Home owner. Candidate topology `262|5|280|111|543|471|664`. The expansion issues no epochs, converts no historical actions and enables no producers. Installed revisions require independent verification.

## Shared PC database workflow

The owner uses one persistent DEV/UAT database on the development PC. Apply each
forward revision to two independent PostgreSQL clusters using the same migration
image. The second cluster is a clean local reference for future production.
The [launcher](../../tooling/uat.sh) and [pair checks](../../infra/uat/databases.sh)
operate under the same exclusive lock. This workflow leaves remote deployment
and protected-main promotion unchanged.

| Purpose | Lifetime and data | Isolation |
| --- | --- | --- |
| Automated TEST | Each runner creates a disposable cluster, uses synthetic data and removes its own container and volume at teardown. | No persistent database credentials. |
| DEV/UAT · `dante_uat` | Persistent working account, personal data and any deliberately retained synthetic account. The application uses this database. | [UAT stack](../../infra/compose/uat.yaml), external volume `dante-uat-tunnel_uat-pg`. |
| Local PROD · `dante_prod` | Persistent schema plus migration-owned reference data. Keep it free of accounts, sessions, conversations and test fixtures. | [Separate Compose project](../../infra/compose/prod-local.yaml), internal network, external volume `dante-prod-local_prod-pg`, independent secrets. No application, tunnel or published port. |

Use the WSL checkout, Docker, the local PostgreSQL 18.6 image and the backend
virtual environment. Follow [shared PC setup](../workstreams/phase-1-access-settings.md)
for the application. After the first UAT initialization, run `bash tooling/uat.sh db-init`
**once** with UAT running. This creates the reference cluster and migrates both.
Never use initialization to repair a missing database. Preserve each volume
with its matching cluster identity and keys. PROD local keeps them under
`~/.local/share/dante/prod-local/` and `~/.config/dante/secrets/prod-local/`.

| Command from the repository root | Use |
| --- | --- |
| `bash tooling/uat.sh db-update` | Apply compatible database-only changes with the current application still serving. A pending Home or plan receipt transition through 238 requires the coordinated update. |
| `bash tooling/uat.sh update` | Coordinate schema and application changes. Build first, then stop the application for migration and select the new release after verification. |
| `bash tooling/uat.sh db-check` | Compare the repository head, both live revisions, cluster identities, volume names, schema-only dumps including ownership and grants, installed extension versions and absence of accounts in the reference. Both clusters must be running. |
| `bash tooling/uat.sh backup` | Create an additional private DEV/UAT recovery archive. |

The local launcher checks [index readiness](../../infra/uat/check_release_indexes.sql) before provisioning the pair and again in the final comparison, including the compatible path. Initial setup checks UAT after provisioning. A missing result, a catalog error, an unfinished build on a Dante relation or an index that is invalid, unready or no longer live blocks the check. Wait for in-flight DDL or have the owner diagnose and repair the failed build before retrying. Never infer index usability from matching dumps. Run all changes under the deployment lock. Do not start independent DDL or workers during this window.

For a coordinated Home update the local launcher verifies the API is stopped and checks for remaining runtime connections (including idle connections), prepared runtime transactions, running chat turns and [occupied execution slots](../../infra/uat/check_home_drain.sql) before provisioning and again before activating the release. A failed check blocks activation. Do not clear the rows or terminate sessions to satisfy the check. Resolve the outstanding work under the compatible release and repeat the coordinated check. On a first setup use matching application and database revisions before creating the reference. These checks cover the controlled local stack only. Separately verify old consumers and external queues at release. See [C09-08](../workstreams/44-implementation-plan/registro.md#fermo-lettori).

After the first successful drain, the launcher creates a durable `home-update.pending` directory under the locked local UAT state directory before provisioning. An interrupted update can leave the database ahead of the selected application image. While pending, the launcher blocks start, build, init, db-init, db-update and the runtime check. Status, stop, backup and db-check remain available. Resolve the cause and rerun `bash tooling/uat.sh update`. The launcher repeats both checks, verifies the selected metadata and flushes it before removing the empty marker. Never remove the marker by hand to start a previous release.

The local launcher runs [the Home reader probe](../../infra/uat/check_home_reader.py) on the selected API image before init and start and on a new build before selection or coordinated migration. The probe reads synthetic records with the installed backend and verifies the migration graph includes revision 238. It uses standard input, a read-only container and no network, credentials or application database. Unknown fields, missing controls, unavailable images and unexpected output block activation. A stale selection can be replaced via the coordinated update. The probe covers the selected local reader only. Verify each other consumer independently.

Both update paths check a fresh database and a data-bearing upgrade on disposable
PostgreSQL first. Before changing the DEV/UAT revision the launcher creates a
private custom archive and verifies it with `pg_restore`. It upgrades DEV/UAT
first and then local PROD. Only the migration code travels between environments.
The comparison strips the random PostgreSQL 18 dump guards and preserves DDL
and grants. It does not compare personal data. A clean reference cannot recover
lost working data. Protect archives separately and rehearse restores in isolation.

The two upgrades are separate transactions. On failure inspect the error and the
two revisions, correct the cause and rerun the update. A committed migration
requires a forward correction. Never reset a volume, stamp over drift or copy
user data to make a check green. Stop and investigate unexpected identity changes.

After an interrupted test run, preview abandoned databases with
`apps/backend/.venv/bin/python -I tooling/testing/cleanup_postgres.py`.
Repeat with `--apply` after the test runners exit. The tool selects only exited
test containers at least six hours old with matching image, database, mount,
name and test metadata. It refuses to force removal. Unidentified volumes,
LOCAL development, recovery rehearsals and the two persistent clusters stay outside
its scope. Never use global Docker volume pruning for this workflow.

## 1. Authority model

```text
Product / Domain / Logical / Physical
→ PostgreSQL Persistence Constitution / ADR-010
→ current human DB reference + Dictionary semantic contract
→ Alembic forward evolution
→ SQLAlchemy mappings / MetaData
→ real PostgreSQL catalog
→ direct tests
```

Permanent invariant:

```text
CURRENT DB REFERENCE
≈ DATABASE DICTIONARY
≈ SQLALCHEMY
≈ ALEMBIC
≈ REAL POSTGRESQL
≈ DIRECT TESTS
```

Protected `main` remains integration authority. Candidate truth is never relabeled as protected-main truth before merge/readback.

## 2. Historical Timeline migration graph through B10-C

This graph records the September checkpoint only. For the integrated source use the [database overlay](timeline-temporal-operational.md), the actual migration tree and the [Dictionary scope](dictionary/scope.json).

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
20260925_70 B10-A guarded Actual realization authoring/read
    ↓
20260925_71 B10-A exact Activity/Event/Occurrence subject-family authority
    ↓
20260925_72 B10-A Actual/scoped-address owner creation-order repair
    ↓
20260925_73 B10-A canonical family-aware Actual function signatures
    ↓
20260925_74 B10-A current-history qualification + canonical receipt FK name
    ↓
20260925_75 → 20260925_78 B10-B Outcome disposition
    ↓
20260925_79 B10-C Confirmation attestation
```

No accepted historical migration was edited, rebased, renumbered or flattened. B10-A/B10-B acceptance repairs are forward-only. `_79` is the proven B10-C candidate head.

## 3. Historical B10-C proven topology (2026-09-26)

At the historical `_142` checkpoint the branch-candidate topology was **238 tables, 5 views, 228 routines, 103 triggers, 486 indexes, 421 FKs, 596 CHECK**; the targeted catalog gate passed on 2026-10-11. The full 2026-10-12 repository gate remains RED.

### Historical topology

```text
167 tables
5 views
123 routines
93 triggers
329 physical indexes
279 foreign keys
446 CHECK constraints
0 enums/domains
0 sequences
0 materialized views
0 partitioned tables
0 RLS policies
```

User-run PostgreSQL/application/catalog proof on 2026-09-25 established B10-A `_74` at `159|5|115|93|305|258|435`:

```text
14 passed in 25.06s
POSTGRES TEST EXIT: 0
```

The accepted B10-A vertical also passed repository generation/check, API-client typecheck, web typecheck, focused web tests and OpenAPI inventory during the same local acceptance cycle. Generated OpenAPI/Orval artifacts are committed at `780c612d`. No CI/GitHub Actions were used.

User-run local proof on 2026-09-26 established B10-C `_79` at `167|5|123|93|329|279|446`. That cycle passed generation/check (339 files), API-client typecheck, web typecheck, focused web tests, OpenAPI inventory, B10-C Confirmation, and B10-B/B10-A/B09/B08/current-catalog regressions. Generated OpenAPI/Orval artifacts are committed at `30f15adf`. No CI/GitHub Actions were used.

## 4. Timeline persistence classification

### B01 Activity

Activity is a NativeRef owner and may exist without Schedule. Activity identity is not Schedule identity.

### B02 Schedule

`dante.schedule` is the shared accepted-placement authority. Current/history/CAS/idempotency/Undo remain independent from the subject identity.

### B03 Event

Event remains a distinct NativeRef owner while reusing shared Schedule authority.

### B04 Temporal Constraint / Movement Policy

Constraint, policy, solver proposal and accepted placement remain separate concepts.

```text
Schedule != Temporal Constraint
Schedule != Movement Policy
Movement Policy != solver result
proposal != accepted effect
```

### B05 Product Organization

Life Area and Tags are actor-local product organization, not Domain identity owners.

### B06 Routine / Recurrence / Occurrence

```text
Routine != Recurrence != Occurrence
Occurrence != Schedule
```

Canonical Occurrences reuse the existing shared Schedule engine. No `occurrence_schedule` authority exists.

### B08 Session Runtime

B08 reuses the CP6 Session timing substrate and adds bounded subject/operation persistence and capabilities.

```text
Activity   → Session subject
Occurrence → Session subject
Schedule   ≠ Session subject/owner
```

Session START on an unplaced Activity is valid and does not fabricate Schedule. Session END creates no Activity completion, Occurrence resolution, Actual or Outcome.

### B09 Person referents / Responsibility / Participation

`_66`–`_69` materialize typed responsibility/expected-participation relations and owner-local Person referents without collapsing Person into Account. The local Person label is presentation, not universal identity. B09-D adds no database objects.

### B10-A Actual realization — closed / proven

B10-A activates explicit Actual realization over the existing CP6 Actual substrate for Activity, Event and Occurrence.

Canonical family:

```text
actual
actual_realization_state
actual_realization_timing
actual_realization_session_basis
actual_realization_current_history
actual_current_realization
actual_realization_operation
```

The new `actual_realization_operation` table is an immutable self-scoped idempotency receipt. Runtime does not receive raw mutation authority over the Actual realization family; consequential writes remain behind bounded `SECURITY DEFINER` capabilities.

Canonical semantics:

```text
Actual owner identity is stable for the subject realization context
realization state is append-only MaterialState truth
current accepted realization is explicit current binding/history
no Actual = unknown
realization_occurred=false = known non-realization
optional timing = instant | start_only | interval
optional Session evidence preserves exact Session + exact Session timing MaterialState
```

Permanent boundaries:

```text
Schedule != Session != Actual
Session END != Actual
Session evidence != Actual identity
Actual != Outcome != Confirmation
Expected outcome != Outcome
current accepted state != latest row
idempotency key != Domain identity
```

## 5. Permanent non-collapse invariants

```text
Activity != Event != Routine
Routine != Recurrence != Occurrence
Occurrence != Schedule
Schedule != Temporal Constraint
Schedule != Movement Policy
Schedule != Session != Actual
Session != Actual != Outcome
Actual != Outcome != Confirmation
Expected outcome != Outcome
Responsibility != Participation
planned Schedule duration != Session duration
window != placement
preference != accepted Schedule
evaluation != solver decision
solver proposal != accepted Schedule
current accepted state != newest row
idempotency key != Domain identity
projection != canonical truth
```

## 6. Proof state

```text
B01–B06                               CLOSED / PROVEN
B08                                   CLOSED / USER-REPORTED / PROVEN SUBBLOCKS
B09-A `_66` persistence              ✅ CLOSED / PROVEN 2026-09-25
B09-B `_67`–`_68` authoring         ✅ CLOSED / PROVEN 2026-09-25
B09-C `_69` Person referents         ✅ CLOSED / PROVEN 2026-09-25
B09-D whole-block integration         ✅ CLOSED / USER-REPORTED 2026-09-25
B10-A `_70`–`_74` Actual core        ✅ CLOSED / PROVEN 2026-09-25
B10-B `_75`–`_78` Outcome            ✅ CLOSED / PROVEN 2026-09-25
B10-C `_79` Confirmation             ✅ CLOSED / PROVEN 2026-09-26
```

B10-A closure evidence is recorded in `../workstreams/timeline-temporal-operational-validation.md#b10-a`. B10-B closure evidence is recorded in `../workstreams/timeline-temporal-operational-validation.md#b10-b`. B10-C closure evidence is recorded in `../workstreams/timeline-temporal-operational-validation.md#b10-c`. The integrated B10 real-app walkthrough remains deferred until B10-E.

## 7. Current database cursor

**Integrated source:** see the current header, [Dictionary scope](dictionary/scope.json) and [database overlay](timeline-temporal-operational.md). The latest owner catalog evidence cited above is at `c13c35e0e`; the B15.1 Web run does not repeat those database assertions. At `9ce740743`, the static Dictionary tree contains 249 tables, 5 views and 280 routines (534 standalone entries), consistent with the declared scope. No backend, migration, Dictionary or generated API changes occurred between the B15.0 reference `bd3515e9f` and this Web audit candidate. This is static source consistency, not a fresh live catalog PASS. Current sequencing is in the [B15 plan](../workstreams/timeline-temporal-operational-roadmap.md#b15-execution-plan); generated drift and the complete catalog gate remain B15.5 obligations.

**Historical B14 cursor (2026-10-11):** `_141` and topology `238|5|228|103|486|421|596` were the earlier local technical gate. The B14 Logical/Physical overlays and generated publication `a9a8353a` remain historical evidence, not the current frontier.

**Historical B10-C cursor (2026-09-26):** Confirmation was proven at `_79`; the instruction to await B10-D approval was only valid at that checkpoint.

Do not infer a generic Outcome status enum from UI labels alone.

```text
Actual != Outcome
Expected outcome != Outcome
Outcome != Confirmation
Session END != Outcome
absence of Outcome != implicit success/failure
```
