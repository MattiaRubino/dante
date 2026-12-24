# DANTE Workstream Records

- **Status:** CURRENT INDEX
- **Last reconciled:** 2026-12-18
- **Rule:** current subsystem/workstream files describe present truth; Git/PR/archive preserve chronology

## AI — DANTE Intelligence

[Personal knowledge · integration and outstanding coverage in the existing plan](../architecture/personal-knowledge/README.md) · [45 — HLD](../architecture/personal-knowledge/45-personal-knowledge-hld/README.md) · [46 — LLD](../architecture/personal-knowledge/46-personal-knowledge-lld/README.md) · [47 — integration](../architecture/personal-knowledge/47-personal-knowledge-integration/07-revisione.md)

[44 — execution plan](44-implementation-plan/README.md) · [Progress register](44-implementation-plan/registro.md) · [B01 work plan](44-implementation-plan/blocchi.md#piano-b01) · [B00 audit and handoff](44-implementation-plan/b00.md) · [Component map](44-implementation-plan/componenti.md) · [Transitions](44-implementation-plan/transizione.md) · [42 and 43 — target](../architecture/ai/README.md)

Candidate through 2.5. B00 closed with local database evidence. [B01 local checks](44-implementation-plan/registro.md#esito-b01) completed. [B02](44-implementation-plan/registro.md#esito-b02) completed local Home recovery checks. [B03](44-implementation-plan/registro.md#esito-b03) verified local orchestration without enabling new actions. [B04](44-implementation-plan/registro.md#esito-b04) verified Home admission, exposure and local capacity. [B05](44-implementation-plan/registro.md#esito-b05) verified local persistence and recovery. [B06](44-implementation-plan/registro.md#esito-b06) verified personal availability and interrupted checkpoints locally. [B07](44-implementation-plan/registro.md#esito-b07) connects Home availability to [global Notifications](../frontend/app-shell/notifications.md). The local profile requires an independently authorized worker and explicit confirmation. Local checks cover the service and three browsers. Operational activation remains separate. [B08](44-implementation-plan/registro.md#esito-b08) shares confirmed activity preferences across chat and account settings. Field-level changes, source withdrawal and restore checks are local to the candidate. [B09](44-implementation-plan/registro.md#esito-b09) verifies private branch search, correction handling and concurrent PostgreSQL reindexing locally. External reads remain simulated. [B10](44-implementation-plan/registro.md#esito-b10) verifies request-local recording estimates, weekly preview checks and reversible ranking with synthetic evidence. Home keeps neutral order until a family qualifies. [B11](44-implementation-plan/registro.md#esito-b11) verifies bounded planning, a single confirmed routine placement and a deferred private receipt only on explicit request. [B12](44-implementation-plan/registro.md#esito-b12) verifies silent Home suggestions, topic controls and separate requested alerts with synthetic sources. [B13](44-implementation-plan/registro.md#esito-b13) verified offline connector recovery and effect reconciliation against isolated PostgreSQL. External connectors remain disabled. Candidate head `20261223_219`. [B14 implementation and handoff](44-implementation-plan/registro.md#esito-b14) are complete. Final validation is deferred until the owner requests it. Review [outstanding requirements and deployment exclusions](44-implementation-plan/copertura.md#limiti-b14) before qualification or rollout. The legacy 2.6 qualification was never executed. The September AI files record earlier checkpoints.

## Phase 1 — Personal access, profile and settings

- [Implementation map, 1.0 inventory and proposed sequence](phase-1-access-settings.md)

## 1. Current project state

```text
Product / Domain / Logical / Physical            CLOSED / CURRENT
Engineering / Frontend / Backend CP1–CP6        CLOSED / ACCEPTED
PostgreSQL                                       18.6

Access/Auth + Shared Email                       CLOSED / INTEGRATED
PostgreSQL Recovery                              CLOSED / INTEGRATED
Platform Observability                           CLOSED / INTEGRATED
AI deterministic low-level foundation            CLOSED / INTEGRATED
Home / World Focus reconciliation                CLOSED / INTEGRATED
Pre-vertical foundation                          CLOSED / INTEGRATED

Protected-main baseline at temporal selection    Alembic 20260906_18
Integrated Timeline                              PR #92
Integrated temporal DB source                   Alembic 20261216_199
Integrated temporal topology                      249|5|280|111|506|450|621
```

## 2. Current Timeline / Temporal-Operational authority

- [Component behavior](../frontend/home/timeline.md) and [Temporal operations](../architecture/temporal-api.md)
- [Execution plan](timeline-temporal-operational-roadmap.md#b15-execution-plan)
- [Live implementation and proof ledger](timeline-temporal-operational-map.md)
- [Database record](../database/timeline-temporal-operational.md)
- [Consolidated historical evidence](timeline-temporal-operational-validation.md)

The [post-B06 scope](timeline-temporal-operational-post-b06-scope-decision-2026-09-23.md)
and archived semantic inventory retain their original scope and non-collapse decisions.
Later accepted contracts and the current plan supersede earlier NEXT markers.

## 3. Active temporal sequence

Vertical scope is bounded to:

```text
Home `+`
→ canonical create/configuration
→ Timeline representation/actions
→ required Session/Actual lifecycle
→ advanced recurrence/reminders
→ replanning/conflict/solver proposals
→ final UI/UX consolidation
```

Explicitly outside this vertical:

```text
external provider integration
native/mobile/offline/multi-device
account-to-account collaboration/chat/shared editing
broad analytics/statistics/signals
```

## 4. Current temporal gate

B15.5 closed in local scope. [B15.6 documentation and cleanup](timeline-temporal-operational-map.md#b156-documentation-and-cleanup)
is complete. See the [merge record](timeline-temporal-operational-map.md#b156-integration). The full qualification reference and owner review remain separate.

## 5. Global authority

Global current truth is owned by:

- `../PROJECT-STATUS.md` for protected-main truth plus active-candidate pointer;
- `../ROADMAP.md` for repository-level sequencing;
- executable repository truth;
- current subsystem references;
- the active bounded workstream authority while the branch remains unmerged.

Protected-main integration records remain distinct from branch candidate truth.

## 6. Documentation lifecycle rule

Before continuing any active workstream:

1. verify exact branch/worktree/remote relation;
2. read current global/subsystem authority;
3. read the active roadmap, ledger and any current handoff. For Timeline start at the component guide above.
4. use archived semantic freezes as evidence, not competing live status;
5. prefer repository/code/tests over conversation memory;
6. keep protected-main and unmerged candidate truth distinct;
7. do not mark selected/unimplemented capability as PASS;
8. update the live ledger in the same closure/reconciliation slice;
9. archive/supersede stale planning rather than leave competing live authorities;
10. do not falsify unexecuted manual/CI evidence.

## 7. Permanent rules

```text
SELECTED != IMPLEMENTED != PASS != REAL UAT != PRODUCTION DEPLOYED
UNMERGED CANDIDATE TRUTH != PROTECTED-MAIN TRUTH
CURRENT SPECIFICATION != APPEND-ONLY DIARY
APPLIED MIGRATION HISTORY IS IMMUTABLE
NO PASS WITHOUT EXECUTED EVIDENCE
planned != happened
Schedule != Session != Actual
Routine != Recurrence != Occurrence
Occurrence != Schedule
Responsibility != Participation
Activity != Event != Routine
projection != canonical truth
current accepted state != latest row
Undo != history rewind
```
