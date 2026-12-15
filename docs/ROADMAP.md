# DANTE Roadmap

## Current sequence — Timeline consolidation and closure

**Decision of 2026-12-15.** The owner approved B15.0–B15.6 on
`feature/timeline-temporal-operational`. New Timeline features are paused.
**B15.0 closed with documented sampling limits. B15.1 bounded audit and cleanup closed; B15.2 is next.**
The [baseline and audit findings](workstreams/timeline-temporal-operational-map.md)
record the two owner baseline runs and the read/write path review. The [B15 audit register](workstreams/timeline-temporal-operational-b15-audit-register.md) tracks confirmed findings, remaining investigations and their target phases; the engineering research is supporting evidence, not approval of every technique.
Final qualification and integration remain pending. [Project status](PROJECT-STATUS.md)
tracks protected `main`.

Follow the [B15 execution plan](workstreams/timeline-temporal-operational-roadmap.md#b15-execution-plan)
for scope and completion evidence. Measure the current experience before
cleanup, reconcile code and documentation, inventory deferred work, improve
performance, review security and operations, then qualify one final revision
before integration through a pull request. The owner can refine each phase
as findings emerge. Keep decisions in this roadmap and evidence in the
[Timeline ledger](workstreams/timeline-temporal-operational-map.md).

## Deferred work

B15.2 will reconcile this list against implementation and earlier decisions, using the [B15.1 final disposition](workstreams/timeline-temporal-operational-b15-audit-register.md#8-final-disposition-and-handoff-to-intervention-phases). No feature is automatically approved for implementation by this list.
For each item retain the reason, dependencies and condition for resuming it.
Track confirmed defects in supported flows separately for B15 triage.

| Item | Why deferred and when to revisit |
| --- | --- |
| Standalone Timer and Alarm (Sveglia) | Create reserves both entries. Keep them disabled until their dedicated workflows are defined. Existing Session timing and reminders retain their own rules. |
| Additional reminder capabilities | Check which requests remain open in B15.2. Separate future extensions from defects in existing reminder behavior. |
| Worlds and calendar objectives | Revisit how intentions map to calendar work when the Worlds workflow is defined. Preserve current recording and measurement rules. |
| External calendar providers | Plan Google Calendar, Outlook and synchronization in the provider workstream. |
| Advanced offline and multi-device synchronization | Revisit with conflict handling and synchronization policy. |
| Native/mobile, cross-account collaboration, chat and shared editing | Revisit with the relevant platform and sharing workstreams. |
| Analytics, statistics and signals | Plan separately from the technical measurements needed to qualify B15. |

## Earlier Timeline planning context

The dates, database snapshots, block labels and next-step instructions below
describe earlier milestones. Use the current sequence above for scheduling.

- **Pre-vertical integration merge:** `1ecd58145860aebfaaa3dc78933f4ee42698f33` via PR #66
- **Protected-main baseline at temporal selection:** PostgreSQL 18.6 / Alembic `20260906_18` / topology `89|5|18|77|173|91|272|0|0|0`
- **Active candidate workstream:** `feature/timeline-temporal-operational`
- **Candidate temporal DB authority:** PostgreSQL 18.6 / Alembic `20261010_141` (cumulative user-local technical gate green)
- **Candidate temporal topology:** `238|5|228|103|486|421|596|0|0|0`
- **Temporal roadmap:** `workstreams/timeline-temporal-operational-roadmap.md`
- **Temporal live map/ledger:** `workstreams/timeline-temporal-operational-map.md`
- **Post-B06 scope/sequencing decision:** `workstreams/timeline-temporal-operational-post-b06-scope-decision-2026-09-23.md`
- **Whole-B06 closure:** `workstreams/timeline-temporal-operational-b06-e-closure-2026-09-23.md`

`protected-main baseline` and `candidate branch truth` remain deliberately separate. The candidate branch is not protected-main integration until the repository integration gate actually completes.

## B14 snapshot (2026-10-11)

Technical schema/runtime and exact Dictionary/catalog gate through Alembic `_141`: **GREEN, cumulative user-local evidence**; 14 generated API artifacts pushed at `a9a8353a`. Real-app UI acceptance is **OPEN** for independent planned Session controls, main-cascade, three Home panels and persistent staged Objective value/confirmation. B15 remains open. Current detailed sequencing is governed by `workstreams/timeline-temporal-operational-roadmap.md`, `workstreams/timeline-temporal-operational-map.md` and `workstreams/timeline-temporal-operational-handoff.md`. Logical and Physical additive overlays are `logical-model/slices/b14-session-objective-home-workspace-2026-10-11.md` and `physical-model/b14-session-objective-home-workspace-2026-10-11.md`.

## 1. Historical 2026-09-23 sequence (not current block status)

```text
Product / Domain / Logical / Physical
        CLOSED / CURRENT
              ↓
Engineering + Frontend + Backend CP1–CP6
        CLOSED / ACCEPTED
              ↓
Access/Auth + Email + Recovery + Observability + AI foundation
        CLOSED / PROTECTED-MAIN INTEGRATED
              ↓
Home / World Focus + Pre-vertical Foundation
        CLOSED / PROTECTED-MAIN INTEGRATED
              ↓
TIMELINE / TEMPORAL-OPERATIONAL `+` → TIMELINE VERTICAL
        B00 Real Data Spine                         ✅ CLOSED / PROVEN
        B01 Activity Core                           ✅ CLOSED / PROVEN
        B02 Schedule Core                           ✅ CLOSED / PROVEN
        B03 Event Core                              ✅ CLOSED / PROVEN
        B04 Temporal Constraints + Movement Policy  ✅ CLOSED / PROVEN
        B05 Product Organization                    ✅ CLOSED / PROVEN
        B06 Routine / Recurrence / Occurrence       ✅ CLOSED / PROVEN

        B08 Session Runtime                         ← NEXT
        B09 Responsibility / Participation
        B10 Actual / Outcome / Confirmation
        B11 Advanced Recurrence / Reminder
        B12 Replanning / Conflict / Solver
        B07 UI/UX Consolidation v1                  ← DEFERRED
        B15 Whole Vertical Closure
```

Former B13 Provider/Offline/Multi-device and B14 Analytics/Signals are removed from the active vertical sequence. They remain future DANTE backlog concepts outside this workstream and are not B15 blockers.

## 2. Active vertical boundary

This workstream does **not** implement all of DANTE. It completes the bounded path:

```text
Home `+`
→ create/configure canonical temporal things/facets
→ backend/PostgreSQL truth
→ Timeline representation/actions
→ required Session/Actual lifecycle
→ advanced recurrence/reminders
→ replanning/conflict/solver proposals
→ final UI/UX consolidation
```

Explicitly outside the current vertical:

```text
external provider integration (Google Calendar / Outlook / sync)
native/mobile app
advanced offline / multi-device sync
account-to-account collaboration
chat/shared editing
broad analytics/statistics/signals vertical
```

## 3. Candidate database boundary

Protected-main baseline at temporal selection:

```text
Alembic  20260906_18
Topology 89|5|18|77|173|91|272|0|0|0
```

Current candidate truth after B06 closure:

```text
Alembic      20260923_57
Tables       145
Views          5
Routines       88
Triggers       92
Indexes       285
Foreign keys  223
Checks        408
```

The candidate remains unmerged branch truth. Historical migrations are immutable; later evolution is forward-only.

## 4. Completed temporal foundation

### B00 — Real Data Spine ✅

Authenticated Web → application/API → PostgreSQL truth with real reload/empty/error behavior.

### B01 — Activity Core ✅

Canonical Activity identity, create/read, unplaced state and Planning Tray behavior.

### B02 — Schedule Core ✅

One shared Schedule engine with establish/revise/unschedule/Undo/current-history/CAS/idempotency/DST semantics.

### B03 — Event Core ✅

Event remains distinct from Activity and reuses shared Schedule authority.

### B04 — Temporal Constraints + Movement Policy ✅

Typed constraints, planned-duration semantics, hard/soft deterministic evaluation and separate governed Movement Policy/proposal behavior.

### B05 — Product Organization ✅

Life Area + secondary Tag organization and postponed/TBD rediscovery without inventing placement truth.

### B06 — Routine / Recurrence / Occurrence ✅

Routine, Recurrence and Occurrence remain distinct; canonical Occurrences reuse shared Schedule; expected/scheduled Timeline precedence and persistent reload behavior are proven.

## 5. B08 Session Runtime

B08 is bounded to execution/runtime state needed by the Timeline vertical.

It must preserve:

```text
Schedule != Session
Session != Actual
planned Schedule duration != Session duration
```

No migration is pre-authorized; current Product/Domain/Logical/Physical/DB authority is inspected first.

## 6. Subsequent blocks in the original sequence

### B09 — Responsibility / Participation

Role semantics around Activity/Event/Routine/Occurrence. A participant may be a Person/referent without a DANTE Account. No collaboration/chat/shared-editing system is activated.

### B10 — Actual / Outcome / Confirmation / Resolution

Completes bounded happened-reality lifecycle. Time passage does not prove execution.

### B11 — Advanced Recurrence / Conditional / Reminder

Completes recurrence/reminder capabilities needed by `+`, editors and Timeline once required anchors exist.

### B12 — Replanning / Conflict / Solver

Deterministic-first candidate generation/optimization and governed proposals. AI may assist interpretation/explanation/ranking but is not accepted-Schedule authority.

### B07 — UI/UX Consolidation v1 — DEFERRED

Executed after B08–B12 so final `+`, editor and Timeline interaction design is consolidated once the capability vocabulary is complete.

### B15 — Whole Vertical Closure

Final whole-vertical semantic/DB/API/client/frontend/real-stack/manual/documentation reconciliation for the bounded `+`/Timeline workstream.

## 7. Stable semantic boundaries

```text
Person != Account != Principal != Actor
AuthSession != DANTE Session
Activity != Event != Routine
Routine != Recurrence != Occurrence
Occurrence != Schedule
Schedule != Temporal Constraint
Schedule != Movement Policy
Schedule != Session != Actual
Session != Actual != Outcome
Actual != Outcome != Confirmation
Responsibility != Participation
planned/intended != happened
proposal != accepted effect
evaluation != solver decision
provider identity != DANTE identity
projection != canonical truth
```

PostgreSQL remains canonical persistence authority. No generic repository/UoW/EAV/Fact/Version/relationship framework is pre-authorized.
