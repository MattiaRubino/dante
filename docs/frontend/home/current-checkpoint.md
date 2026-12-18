# DANTE — Home / Frontend Current Checkpoint

**Status:** CURRENT FRONTEND CHECKPOINT — TEMPORAL CANDIDATE RECONCILED  
**Navigation reconciled:** 2026-12-18\
**Protected-main baseline at temporal selection:** Alembic `20260906_18`  
**Active candidate:** `feature/timeline-temporal-operational` — see the [database reference](../../database/README.md) for current Alembic and catalog evidence

This is the current navigation checkpoint for Home/AppShell/Timeline/Temporal frontend work. Current code/tests and the active Timeline workstream outrank historical frontend-only C1/T1 labels.

## 1. Platform state

The frontend consumes the integrated platform owners for Access/Auth, Recovery, Email, Observability, OpenAPI/API-client boundaries, Intelligence foundation and the real PostgreSQL backend. Frontend code must not replace those owners with local canonical truth for convenience.

## 2. Home / Timeline / Temporal state

```text
Home/AppShell structural foundation             retained
Real Data Spine                                 ✅ B00 CLOSED / PROVEN
Activity Core                                   ✅ B01 CLOSED / PROVEN
Schedule Core                                   ✅ B02 CLOSED / PROVEN
Event Core                                      ✅ B03 CLOSED / PROVEN
Temporal Constraints + Movement Policy          ✅ B04 CLOSED / PROVEN
Life Area / Tags                                ✅ B05 CLOSED / PROVEN
Routine / Recurrence / Occurrence               ✅ B06 CLOSED / PROVEN

Session Runtime / recording / review             materialized candidate
Responsibility / Participation                   materialized candidate boundaries
Actual / Outcome / Confirmation                  materialized candidate boundaries
Advanced recurrence / reminders / replanning     implemented bounded capabilities; deferred scope separate
B15.0 baseline                                   closed with sampling limits
B15.1–B15.5                                        bounded local scope closed
B15.6                                              documentation and cleanup, integration pending
```

The old frontend-only labels:

```text
C1 OPEN
C1 MANUAL PASS NOT GRANTED
C2 BLOCKED
```

are **historical phase-time state**, not current Timeline sequencing authority. B00–B06 replaced the earlier local/pre-backend assumptions with canonical backend/persistence behavior and real recurring Timeline state.

## 3. Current authority

For present Timeline work read:

1. [B15 execution plan](../../workstreams/timeline-temporal-operational-roadmap.md#b15-execution-plan);
2. [Live ledger](../../workstreams/timeline-temporal-operational-map.md);
3. [Feature guide](timeline.md) and [API catalog](../../architecture/temporal-api.md);
4. [Audit register](../../workstreams/timeline-temporal-operational-b15-audit-register.md);
5. [Database overlay](../../database/timeline-temporal-operational.md);
6. [Current product contracts](../../product/README.md#current-temporal-product-behavior).

Historical frontend Temporal files remain useful for design rationale only when they do not conflict with the current workstream or executable truth.

## 4. Current vertical boundary

```text
Home `+`
→ create/configure canonical state
→ Timeline projection/actions
→ required Session/Actual lifecycle
→ Responsibility/Participation roles
→ advanced recurrence/reminders
→ replanning/conflict/solver proposals
→ final deferred UI/UX consolidation
```

Out of scope for the active vertical:

```text
external provider integration
native/mobile/offline/multi-device
account-to-account collaboration/chat/shared editing
broad analytics/statistics/signals
```

## 5. Presentation and feature freeze

The historical B07 deferral is not a current instruction to redesign the UI. Retain the approved [Inspector/all-day presentation](../../product/temporal/inspector-presentation.md), [date/time rules](../../product/temporal/timezone-and-time-editing.md) and [Session lifecycle](../../domain/decisions/activity-session-operational-lifecycle-v2.md). Keep temporary or disabled controls truthful: no fake persistence/provider/runtime success. New features remain frozen during B15; keep the reconciled backlog in the roadmap.

## 6. Permanent temporal distinctions

```text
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
Timeline ViewModel != application model != DTO != DB row
provider identity/state != canonical DANTE identity/state
```

## 7. World Focus boundary

World Focus remains a separate subsystem. Its historical/current contracts are not automatically reopened by Timeline work. Any future World Focus implementation resumes from then-current authority under a separately authorized scope.

## 8. Next product gate

The current scope is **B15.6 documentation and cleanup**. Follow the [live plan](../../workstreams/timeline-temporal-operational-roadmap.md#b15-execution-plan) and [validation evidence](../../workstreams/timeline-temporal-operational-validation.md), not the September `_57` frontier. The Web PASS on `9ce740743` is focused evidence only. Do not start provider integration, native app, collaboration, broad analytics or speculative schema changes.
