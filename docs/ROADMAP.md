# DANTE Roadmap

## AI delivery on the candidate branch

[42 and 43](architecture/ai/README.md) govern AI design. [44](workstreams/44-implementation-plan/README.md) orders B00–B14 within the AI workstream. IDs are local to this plan. [B00](workstreams/44-implementation-plan/b00.md) records the delta from protected main through candidate 2.5. Qualification previously scheduled as 2.6 remains unexecuted and its criteria follow [the transition plan](workstreams/44-implementation-plan/transizione.md). [B01](workstreams/44-implementation-plan/registro.md#esito-b01) completed local Home authorization checks after the [database comparison](workstreams/44-implementation-plan/riscontri-b00.md#r2). [B02](workstreams/44-implementation-plan/registro.md#esito-b02) added private receipt recovery across pages and verified the Home flow locally. [B03](workstreams/44-implementation-plan/registro.md#esito-b03) verified native routing and synthetic clause interpretation without enabling new actions. [B04](workstreams/44-implementation-plan/registro.md#esito-b04) verified Home admission, cost reconciliation and local capacity limits. [B05](workstreams/44-implementation-plan/registro.md#esito-b05) verified local durable work and conservative recovery on isolated PostgreSQL. [B06](workstreams/44-implementation-plan/registro.md#esito-b06) verified personal availability and recovery across Temporal writers on isolated PostgreSQL. [B07](workstreams/44-implementation-plan/registro.md#esito-b07) connects Home availability to [global Notifications](frontend/app-shell/notifications.md). The local profile requires an independently authorized worker and explicit confirmation. Local checks cover the service and three browsers. Operational activation remains separate. [B08](workstreams/44-implementation-plan/registro.md#esito-b08) shares confirmed activity preferences across chat and account settings. Field-level changes, source withdrawal and restore checks are local to the candidate. [B09](workstreams/44-implementation-plan/registro.md#esito-b09) verifies private branch search, correction handling and concurrent PostgreSQL reindexing locally. External reads remain simulated. [B10](workstreams/44-implementation-plan/registro.md#esito-b10) verifies request-local recording estimates, weekly preview checks and reversible ranking with synthetic evidence. Home keeps neutral order until a family qualifies. [B11](workstreams/44-implementation-plan/registro.md#esito-b11) verifies bounded planning, a single confirmed routine placement and a deferred private receipt only on explicit request. [B12](workstreams/44-implementation-plan/registro.md#esito-b12) verifies silent Home suggestions, topic controls and separate requested alerts with synthetic sources. [B13](workstreams/44-implementation-plan/registro.md#esito-b13) verified offline connector recovery and effect reconciliation against isolated PostgreSQL. External connectors remain disabled. Candidate head `20261223_220`. [B14 handoff](workstreams/44-implementation-plan/registro.md#esito-b14) records the first local delivery. [Integrated completion](workstreams/44-implementation-plan/registro.md#completamento) remains in progress. Final validation is deferred until the owner requests it. Review [outstanding requirements and deployment exclusions](workstreams/44-implementation-plan/copertura.md#limiti-b14) before qualification or rollout. The first complete new capability is a private conditional alert in B07. Full Temporal chat coverage and Worlds remain separate. The Timeline ledger below retains its own sequence.

## Phase 1 — Personal access, profile and settings

**Branch preparation, 2026-12-18.** The owner selected a PC-hosted first
phase after Timeline integration. The [implementation map and plan](workstreams/phase-1-access-settings.md)
cover a private domain rehearsal, authentication, user profile, settings
and recovery. One persistent PC-hosted DEV/UAT serves development and
owner trials on desktop and mobile. Automated tests retain disposable data.
The 1.3 review covers the single-PC rehearsal. A second real identity
remains untested at the Access boundary.
External hosting, AI and Worlds remain separate.

## Current sequence — Timeline consolidation and closure

**Decision of 2026-12-15.** Consolidate the existing Timeline vertical on
`feature/timeline-temporal-operational` before expanding its product scope.
**2026-12-18. B15.3 through [B15.5](workstreams/timeline-temporal-operational-map.md#b155-local-closure)
closed in bounded local scope. All 24 non-browser groups passed on
`556e8a8d1` after the Vite security update. B15.6 covers [documentation and cleanup](workstreams/timeline-temporal-operational-map.md#b156-documentation-and-cleanup).
Integrated through [PR #92](https://github.com/MattiaRubino/dante/pull/92). The [browser ledger](workstreams/timeline-temporal-operational-map.md#b155-timeline-browser-progress)
covers 14 blocks across revisions and 561 of 561 Timeline
browser executions. Three cover the renewal UI with controlled responses.
The [Session recording editor](workstreams/timeline-temporal-operational-map.md#b155-session-recording-editor)
passed 60/60. [Objective recording](workstreams/timeline-temporal-operational-map.md#b155-objective-recording)
passed 60/60 after fixing successive edits against an old result revision.
[User lifecycle and stateful runtime](workstreams/timeline-temporal-operational-map.md#b155-user-lifecycle-and-stateful-runtime)
passed 32/32. [Activity personas](workstreams/timeline-temporal-operational-map.md#b155-activity-personas)
passed 60/60. [Event personas](workstreams/timeline-temporal-operational-map.md#b155-event-personas)
passed 60/60. [Recurring Activities](workstreams/timeline-temporal-operational-map.md#b155-recurring-activities)
and [Recurring Events](workstreams/timeline-temporal-operational-map.md#b155-recurring-events)
each passed 60/60. [Converted series](workstreams/timeline-temporal-operational-map.md#b155-converted-series)
passed 63/63. All counts are per block. Qualification on one revision remains open.
The owner closed the E2E campaign and excluded a full rerun.
The [residual review](workstreams/timeline-temporal-operational-map.md#b155-residual-review-closure)
closed the individual checks after two more read corrections. Headed
Firefox scrolling passed in WSLg with a remaining frame pacing cost.
The repeated-hour test confirmed one card per Event. Keep serial
creation and current display semantics. Grafana remains deferred.
The [sixth performance pass](workstreams/timeline-temporal-operational-map.md#activity-edit-and-populated-calendars)
covers Activity Edit, shared card reads and 33 mounted cards before B15.5.
Week remains deferred.**
Keep the [fifth pass](workstreams/timeline-temporal-operational-map.md#continuous-timeline-and-day)
on continuous scrolling and Day.
Retain the [fourth pass](workstreams/timeline-temporal-operational-map.md#calendar-windows-and-life-area-colors)
on calendar windows and Life Area colors.
Keep the [read results](workstreams/timeline-temporal-operational-map.md#b1533-postgresql-read-comparison)
and [Activity series deletion](workstreams/timeline-temporal-operational-map.md#b1533-activity-series-deletion).
Median Home readiness fell from 1045 ms to
225 and 228 ms in two runs. Entry from Objectives fell from 656 ms to
about 41 ms. Keep the existing transaction and ownership boundaries.
The whole Activity series DELETE took 2.24 s versus 12.63 s in the
matched browser journeys. Only independent unrecorded leaves share
one traversal. Series with real Sessions or decomposition keep the original path.
Preserve the [frontend evidence](workstreams/timeline-temporal-operational-map.md#b1532-browser-work-and-confirmed-placement)
and the [Start and ordering checks](workstreams/timeline-temporal-operational-map.md#home-regression-evidence).
[Project status](PROJECT-STATUS.md)
continues to describe protected `main`.

The objective is to shorten the wait between an action and useful, correct
feedback. A fast empty shell leaves the user waiting for the calendar.
A card that moves immediately but returns to the wrong day after reload is
a regression. For every change we therefore check what the user sees, when
the server accepts the action and what survives a fresh read.

### Decisions and evidence carried forward

| Stage | What was established | How the next stage uses it |
| --- | --- | --- |
| B15.0 · Baseline | Six real-stack journeys ran in the owner's WSL environment. The second run captured Home readiness on 82 of 85 visits. | Retain both reports. Compare the same journeys and keep missing or interrupted samples visible. Use a matched new control run for changed instrumentation. |
| B15.1 · Audit, cleanup and documentation | The bounded review traced reads and writes, protected several out-of-order reads and recording retries, and retired verified obsolete code and runners. A01–A30 each have a disposition. | Check each relevant finding against current code. Open risks still need reproduction. Keep established tests, product rules and data ownership intact. |
| B15.2 · Deferred work | The owner reviewed the [single inventory](#deferred-work) of 26 topics. It distinguishes existing foundations, intentional deferrals and unresolved choices. | Leave new features frozen. Fix defects in supported behavior in the owning B15 phase. Preserve the inventory and its rationale through integration. |

### B15.3 performance sequence

The three packages are ordered by dependency. Profiling starts across the
whole request path in the first package. A database bottleneck found during
a browser investigation can be addressed at its source as soon as the
evidence supports it. Record the dependency and compare the affected
journey before continuing. Measurement, research, regression tests,
documentation and cleanup are part of each package.

1. **[B15.3.1 — Architecture, data and communication](workstreams/timeline-temporal-operational-roadmap.md#b1531--architecture-data-and-communication).**
   The Home shell shares organization reads. An empty priority checkpoint
   can reuse an early window only under the verified source and coverage
   conditions. The Inspector groups Session reads. A fresh Start receipt
   supplies the token for Pause while reconciliation continues. Retain the
   [ordering and isolation regressions](workstreams/timeline-temporal-operational-map.md#home-regression-evidence)
   and the separate B15.4 check for a change of signed-in owner.
2. **[B15.3.2 — Frontend and responsiveness](workstreams/timeline-temporal-operational-roadmap.md#b1532--frontend-and-responsiveness).**
   Sibling Activity cards share simultaneous reads and the Inspector
   reuses the displayed profile. Edit still reads a fresh revision.
   The rail verifies the intended subject and accepted replans send one
   refresh. Dense placement needs fewer scans and offset labels are
   bounded to two dates. Retain the browser checks and measure remaining
   waits against the same content, confirmations and reloads.
3. **[B15.3.3 — Backend, PostgreSQL and end-to-end performance](workstreams/timeline-temporal-operational-roadmap.md#b1533--backend-postgresql-and-end-to-end-performance).**
   Four read transactions avoid PostgreSQL JIT compilation. The same
   six journeys were repeated and a separate two-owner burst checked
   connection pressure. Keep the read change. Review the tails of Edit,
   Create and Session actions, dense calendars, varying checkpoint counts
   and the remaining per-root cost for complex series.

Use the [execution plan](workstreams/timeline-temporal-operational-roadmap.md#b15-execution-plan)
for workloads, proposed budgets, test owners and completion criteria.
The [audit register](workstreams/timeline-temporal-operational-b15-audit-register.md#8-final-disposition-and-handoff-to-intervention-phases)
routes technical findings. The [research dossier](architecture/engineering-research/README.md)
supplies alternatives to evaluate. The [ledger](workstreams/timeline-temporal-operational-map.md)
records the chosen intervention, rejected alternatives, revision and
results. Review material architecture or product choices with the owner.
Selecting this sequence leaves technology choices and numerical targets
open to measurement.

### From performance to protected main

**B15.4 — Security, operations and reliability.** Keep Timeline first.
Preserve the manual retry of an identical reviewed series edit, conflict
checks, Session receipts, focus and explicit logout cleanup. Keep broader
account switching, expiry and profile UX for the later Access review.
Retain the server authorization, dependency and cleanup review. Keep
Grafana configuration and live alerts for later. Enforce data isolation
during performance work as well.

**Before B15.5** measure and improve existing interactions again.
Check recurring Activity and Event edits, Session and review reads,
checkpoint work, lock waits and slow actions. Preserve all write and
ownership guarantees. See the [plan](workstreams/timeline-temporal-operational-roadmap.md#second-performance-pass-before-b155)
and [Edit and Session evidence](workstreams/timeline-temporal-operational-map.md#edit-and-session-lists).

**B15.5 — Full qualification reference.** The [local closure](workstreams/timeline-temporal-operational-map.md#b155-local-closure)
covers the technical checks and prior browser campaign. Single-revision
browser coverage, complete field parity and owner review remain unverified.
The following describes the full standard for any later release decision.

Reconcile current documentation,
migrations, database catalog and Dictionary. Regenerate OpenAPI and the typed
client from source and check reproducibility. Pin the resulting revision
and worktree fingerprint. Run the full current test inventory, including
normal tests, disposable PostgreSQL, browser journeys and the owner's
real-application checks. Compare performance and stability again. Account
for missing, skipped and failed cases. Requalify after changes. Keep earlier
focused results attached to their own revisions.

**B15.6 — Integrated.** See the [merge verification](workstreams/timeline-temporal-operational-map.md#b156-integration),
[functional guide](frontend/home/timeline.md), [API catalog](architecture/temporal-api.md)
and [local verification policy](development/branching-and-environments.md#local-verification-policy).
The owner accepted the recorded scope for integration. The full qualification
reference remains separate. No deferred item is activated by the merge.

## Deferred work

**Current/evolving backlog — B15.2 consolidated, 2026-12-15.**
Recovery source snapshots: `40c818c3625a3edc97b8090aff01a23d364ae611`,
`c1637908255ded0c7ce76a113de88bb9503c6f73` and
`8f97041a44cfccedf4834d004c95491fbf29f915` (documentation-only recovery
successors). This is the single durable roadmap owner for deferred work,
not a branch handoff or implementation approval. Keep it through Timeline
integration and reconcile it whenever a later accepted capability changes
an item. Preserve detailed design in its owning Product/Domain/Architecture
references and pinned historical source links.

The owner reviewed the inventory on 2026-12-15 and expressly confirmed
retaining Timer/Sveglia, imminent Session attention, reminders/notifications,
confirmation/review, Località and Persone. The owner then authorized closing
the bounded reconciliation with the remaining proposals preserved, not
implementing or selecting their detailed designs. In particular, location
alerts, maps/providers, invitation channels, Task semantics, timed Agenda,
advanced fields and configurable preferences remain questions to discuss,
not approved product rules. No feature or behavior change is authorized by
this closure.

The seven original macro areas are expanded into independently resumable
topics. Distinguish:
- **DEFERRED**: future capability intentionally outside the current vertical.
- **PARTIAL / RESERVED**: bounded foundations or presentation exist, but
  the broader capability is not authorized or proven.
- **OWNER DECISION**: retained discussion or alternative, not a selected
  product requirement. Do not silently decide it.
- **BOUNDARY / FOLLOW-UP**: deliberate current limitation to preserve;
  revisit only if a later scope requires it.

An old OPEN note does not prove a feature is still absent. A supported
behavior defect, missing qualification or security risk belongs to the
[B15 audit disposition](workstreams/timeline-temporal-operational-b15-audit-register.md#8-final-disposition-and-handoff-to-intervention-phases),
not to optional future functionality. New ideas from engineering research
are not automatically backlog requirements.

| ID | Topic | Disposition / next owner |
| --- | --- | --- |
| D01 | Standalone Timer and Alarm (Sveglia) | DEFERRED — dedicated time tools |
| D02 | Configurable imminent-Session lead and notification behavior | DEFERRED / OWNER DECISION — Session attention policy |
| D03 | Reminder delivery, precision and inheritance | PARTIAL — notification/reminder vertical |
| D04 | Confirmation policy and grouped review cadence | PARTIAL / OWNER DECISION — Outcome/Confirmation |
| D05 | True Sub-Activity authoring and decomposition | PARTIAL — Activity/work structure |
| D06 | Canonical unplaced/postponed work and flexible placement | BOUNDARY / FOLLOW-UP — Planning |
| D07 | Advanced recurrence and conditional automation | PARTIAL — Recurrence/Condition |
| D08 | Multi-interval conflict diagnosis and broader replanning | PARTIAL — Plan/Solver |
| D09 | Planned execution structure and split/merge lineage | PARTIAL — Plan/Session |
| D10 | Draft/Duplicate fidelity and legacy forms | BOUNDARY / FOLLOW-UP — Draft Vault |
| D11 | Worlds, goals, programs and calendar links | DEFERRED — World/Goal workstreams |
| D12 | Grouped calendar views and saved focus presets | PARTIAL / OWNER DECISION — calendar organization |
| D13 | External calendar providers | DEFERRED — integration hub |
| D14 | Advanced offline and multi-device synchronization | DEFERRED — synchronization |
| D15 | Native/mobile product | PARTIAL — mobile |
| D16 | Cross-account collaboration and shared editing | DEFERRED — collaboration/authorization |
| D17 | Analytics, statistics and signals | DEFERRED — intelligence/read models |
| D18 | Quick capture, attachments and voice | PARTIAL — capture |
| D19 | Global Search, command and governed AI authoring | PARTIAL — Search/AI |
| D20 | Global typography preference, Objective Unit wrapping and remaining visual decisions | OWNER DECISION — product/design system |
| D21 | Today and full-page temporal workspace | PARTIAL / RESERVED — Today/temporal frontend |
| D22 | Global Create and task entry | PARTIAL / RESERVED — AppShell/capability owners |
| D23 | Meeting lifecycle and optional timed Agenda evolution | DEFERRED / OWNER DECISION — Event/Work |
| D24 | Structured location, travel context and possible location alerts | PARTIAL / OWNER DECISION — Location and integration capabilities |
| D25 | Person/contact management, invitations and actual participation | PARTIAL / OWNER DECISION — Person/Participation; D16 for collaboration |
| D26 | Additional Activity/Event contextual fields | OWNER DECISION — owning Event/Activity, Resource, Attachment and Visibility contracts |

### Inventory classification after owner review

| Category | Existing item IDs | Interpretation |
| --- | --- | --- |
| Timeline-specific deferred/partially enabled work | D01–D09, D18, D24, D25 | Preserve existing foundations and explicit exclusions; revisit with owner-defined scope. D06/D08 also retain present planning boundaries. |
| General DANTE evolution | D11–D17, D19, D21, D22 | Future workstreams, not unfinished current Timeline behavior. |
| Open design/compatibility questions | D10, D20, D23, D26 | Preserve alternatives and existing limits, not commitments to build them. |
| Supported-behavior repair, performance, security and acceptance | A01–A30 in the B15 audit register, plus current contract proof obligations | Not optional feature backlog; resolve or explicitly disposition in B15.3–B15.6. |

The classifications are navigation aids, not implementation order or an
approval of every sub-item. D01–D04 and D24–D25 are owner-confirmed
retentions; the detailed policies in those entries remain subject to review.
D12 also retains secondary Tag organization: the B14-U2 contract expressly
kept Tags outside Quick Create, not outside the entire native organization
kernel. Revisit authoring/filtering surfaces only with an accepted scope.

### D01 — Standalone Timer and Alarm (Sveglia)

The earlier roadmap explicitly reserved Timer and Alarm while deferring
their dedicated workflows. Current product Create registry
[`temporal-create-type-registry.ts`](../apps/web/src/features/temporal-create/ui/temporal-create-type-registry.ts)
lists only Activity and Event; it does not register Timer or Alarm as
usable native authoring kinds. The actual shared Create UI
[`temporal-create-core-u2.tsx:851–879`](../apps/web/src/features/temporal-create/ui/temporal-create-core-u2.tsx#L851-L879)
contains disabled Timer and Sveglia buttons, each labelled Prossimamente.
This does not establish a backend Timer/Alarm implementation or a global
shell entry. Leave those controls truthful and disabled. Existing Activity Session
timers and Schedule-relative Reminder are different concepts and must
remain functional under their own rules.

Resume only after the owner defines the standalone tools' identity,
lifecycle, duration or wall-clock meaning, persistence, dismissal,
repeat/notification behavior, and foreground/background/device rules.
These are questions to settle, not preapproved specifications. Do not
create fake Activities/Sessions or pretend a disabled entry executes.
Source: [pre-B15.2 deferred list](https://github.com/MattiaRubino/dante/blob/40c818c3625a3edc97b8090aff01a23d364ae611/docs/ROADMAP.md#deferred-work)
and [current Session contract](domain/decisions/activity-session-operational-lifecycle-v2.md).

### D02 — Imminent Session attention and configurable lead

Existing Session Panel has an approved five-minute availability preview:
`PREVIEW_LEAD = timedelta(minutes=5)` in
[`session_panel_api.py`](../apps/backend/src/dante/modules/temporal/session_panel_api.py).
The current [Session contract](domain/decisions/activity-session-operational-lifecycle-v2.md#reminder)
explicitly says configurable lead is future policy, not a Reminder
attached to a named Session. Main Play makes configured named rows
available immediately even outside the preview; Pause/Resume/Stop rules,
independent internal-only Sessions, real attempt history, and accepted
intervals must stay distinct. Do not revive the obsolete timed internal
Session model.

Retain the October owner discussion about an imminent-Session popup,
groups by Activity, Play/Pausa/Stop and eventual configurable five-minute
lead. Automatic opening, placement, notification/dismissal behavior and
what happens after expiry were discussed, not established here as new
accepted UI. Recheck the latest product preference when reopening.
Current Panel grouping and manual recording already exist; do not
reimplement them as future features. The October discussion is recovered
from conversation context, not an independently verified Git decision.
Resume with a scoped attention-policy decision, then test early starts,
plan moves, expiry, pause and recorded/non-performed states without
implicit execution or Schedule mutation.

### D03 — Reminder delivery, precision and inheritance

B11 delivered bounded personal Schedule-relative Reminder configuration:
stable owner/Schedule identity, versioned enable/disable, lead minutes,
current accepted Schedule basis and derived pending/due/unavailable state.
Create/Edit `Ricorda` retains its existing applicability. Configuration
does not prove a delivered notification. B11's recorded automated and
owner-reported real-app closure stays historical evidence, not proof on
the final B15 candidate.

Preserve the explicitly excluded extensions: push/email/OS/provider
delivery; outbox/worker, delivery retry/dedup and receipts; recurrence
without an accepted Schedule; all-day/floating precision; configurable
global inheritance. No per-named-Session Reminder is authorized.
The [B14-U3 owner scope](https://github.com/MattiaRubino/dante/blob/c1637908255ded0c7ce76a113de88bb9503c6f73/docs/workstreams/timeline-temporal-operational-b14-u3-handoff-2026-10-01.md)
also explicitly deferred push/email/desktop notification execution until
the rest of the product surface was settled. The product-level hierarchy,
quiet hours, max repetition and priority thresholds are retained in
[Confirmation and Reminders](product/v1-confirmation-and-reminders.md).
Review precise eligibility with the current Session/series contracts
before defining a notification workstream. Delivery identity and effect
reconciliation must be explicit, not inferred from due time.
Sources: [B11-C scope](https://github.com/MattiaRubino/dante/blob/40c818c3625a3edc97b8090aff01a23d364ae611/docs/workstreams/timeline-temporal-operational-b11-c-scope-2026-09-27.md)
and [B11 closure](https://github.com/MattiaRubino/dante/blob/40c818c3625a3edc97b8090aff01a23d364ae611/docs/workstreams/timeline-temporal-operational-b11-closure-2026-09-28.md).

### D04 — Confirmation policy and review cadence

Product reference retains global → category/module → Routine/program →
individual-item configuration, immediate/later/daily/weekly or cycle
review, review only if future planning is affected, silent unconfirmed
state, explicitly selected automatic outcomes and provisional inference
from trusted data. Proposed defaults and examples are not universally
approved auto-completion rules. Existing B10, manual Objective results
and Session review are bounded canonical capabilities, not this generic
attention/confirmation system. The current [Context Rail](frontend/home/timeline-context-rail.md)
already provides Cronologia, Da registrare and Obiettivi with direct
recording/editor actions; the old read-only Da verificare limitation is
superseded. Do not reintroduce it.

Resume after product policy and precedence review. Group unresolved
items without creating fake facts or duplicate reminders; preserve the
source, actor, explicit confirmation and correction history. Passing time
does not create Session/Actual/Outcome or Non svolta. Preserve
[the current operational Session lifecycle](domain/decisions/activity-session-operational-lifecycle-v2.md)
and [Objective authority](domain/decisions/confirmed-objective-edit-and-recurring-protection-v1.md).
Source: [Confirmation and Reminders](product/v1-confirmation-and-reminders.md).

### D05 — True Sub-Activity authoring

The bounded Domain design treats a Sub-Activity as a real Activity in a
typed direct-parent relation, one direct parent and one level of
decomposition. Plan Step is not Activity; a named execution Session is
not Sub-Activity. Child planning must respect parent containment.
Parent/child reality and completion policies are explicitly typed;
no accidental inheritance or automatic creation of facts.

The canonical kernel exists, but
[`temporal-create-advanced-activity-structure.tsx`](../apps/web/src/features/temporal-create/ui/temporal-create-advanced-activity-structure.tsx)
explicitly excludes Sub-Activity authoring in Create during product
consolidation. The current named Session and multi-interval models are
not a substitute. Retain the existing safeguards against lossy duplicate
or Move of child-Activity graphs. Resume after an explicit authoring,
edit, inheritance, rendering, historical and deletion review; arbitrary
recursive work trees require a separate semantic decision.
Source: [bounded Sub-Activity/Session design](domain/decisions/activity-subactivity-session-bounded-v1.md),
with newer [Session lifecycle](domain/decisions/activity-session-operational-lifecycle-v2.md)
controlling actual runtime behavior.

### D06 — Canonical unplaced/postponed work and flexible placement

The October owner decision replaced new `Da collocare` authoring with
inert Bozze. Existing canonical unplaced/postponed Activity/Event records
are not drafts and must never be silently converted/deleted. The
[`timeline-planning-tray.tsx`](../apps/web/src/features/home/ui/timeline/timeline-planning-tray.tsx)
and backend Planning Tray remain separate capabilities; the October ledger
records the `Elementi già creati` handoff. Verify actual active access and
owner-local legacy data before changing that workflow. A migration or
conversion is not authorized by this backlog.

B04-F delivered a bounded open/window/deadline authoring path and left
preferred-window fail-closed at that checkpoint. The current draft model
still names preferred-window; this is not evidence that the broader
authoring/solver path is active. Preserve the product distinction among
hard window, deadline, preferred window and Movement Policy. Reopen
flexible planning only with accepted UI/Domain scope and canonical
readback; do not treat an unavailable preferred-window as implemented
or a stale historical control as a current requirement.
Sources: [Draft Vault limitations](domain/concepts/draft-vault.md#9-explicit-limitations-and-follow-ups),
[Scheduling Flexibility](product/v1-scheduling-flexibility.md),
[B04-F closure](https://github.com/MattiaRubino/dante/blob/40c818c3625a3edc97b8090aff01a23d364ae611/docs/workstreams/timeline-temporal-operational-b04-f-closure-2026-09-20.md).

### D07 — Recurrence and conditional automation beyond the bounded families

Completion-relative and anchor-stream-relative recurrence were deferred
by B06, then activated by B11-A; do not list them as wholly unimplemented.
B11-B activated a bounded `actual_realization` Condition with pinned
evidence. Generic trigger/state/threshold automation, arbitrary expression
language, generic Rule/Policy/Trigger/Workflow engine, AI-driven truth and
automatic canonical mutation were excluded. These exclusions are reserved
design territory, not approval of a universal automation engine.

The 2026-10-05 [Activity Repeat decision](https://github.com/MattiaRubino/dante/blob/c1637908255ded0c7ce76a113de88bb9503c6f73/docs/workstreams/timeline-temporal-operational-activity-repeat-create-2026-10-05.md#what-is-deliberately-not-exposed-here)
explicitly preserves a separate advanced Routine/DANTE authoring flow,
not extra choices in ordinary scheduled-Activity Ripeti:

| Retained family | Intended distinction |
| --- | --- |
| Quota per period | E.g. three training sessions per week; expectation is not three accepted placements. |
| Elapsed interval | E.g. every 12 elapsed hours; distinct from civil-clock recurrence across DST. |
| Cyclic positional | Shift cycles/repeated positional sequences. |
| Completion-relative | E.g. 30 days from the previous qualifying Actual. |
| Anchor-stream-relative | E.g. after each qualifying photography Session. |
| Multiple wall times per civil day | E.g. 08:00 and 20:00 on one Routine policy; not unrelated Activity identities. |

The engine/model has advanced family representation; ordinary
[calendar recurrence fields](../apps/web/src/features/temporal-create/ui/temporal-create-calendar-recurrence-fields.tsx)
return null outside calendar-wall-clock, and current
[series editor](../apps/web/src/features/home/ui/timeline/recurring-series-editor.tsx)
reads the first wall time and edits a single time. This is a verified
UI boundary, not a proof that every advanced API is absent. Preserve the
actual existing advanced kernel and design rather than reimplementing
it as six independent calendar types. Dedicated Routine authoring was
explicitly deferred; no scope is approved here.

Resume only for explicit additional product scenarios, with recurrence
anchor identity, evidence/provenance, invalidation, idempotency, bounded
execution and owner authority specified. Keep current calendar recurrence,
730 allowance, DST, protected exceptions and factual history as governed by
current contracts. Do not alter them for an automation proposal.
Sources: [B11-A scope](https://github.com/MattiaRubino/dante/blob/40c818c3625a3edc97b8090aff01a23d364ae611/docs/workstreams/timeline-temporal-operational-b11-a-scope-2026-09-26.md),
[B11-B scope](https://github.com/MattiaRubino/dante/blob/40c818c3625a3edc97b8090aff01a23d364ae611/docs/workstreams/timeline-temporal-operational-b11-b-scope-2026-09-27.md),
[B11 closure](https://github.com/MattiaRubino/dante/blob/40c818c3625a3edc97b8090aff01a23d364ae611/docs/workstreams/timeline-temporal-operational-b11-closure-2026-09-28.md).

### D08 — Multi-interval planning, broader solver and replanning

B12's qualified closure delivered diagnosis, bounded alternatives and
one explicitly reviewed move through B04 admission. It did not establish
global capacity/availability, automatic multi-item moves or AI scheduling
authority. Its historical automated/real-app proof has stated limitations.
The current [Plan conflict implementation](../apps/backend/src/dante/modules/temporal/plan_conflict.py)
bounds diagnosis to 20 Steps and 40 active Dependencies, reports
`multiple_current_placements` rather than pretending a multi-interval
Activity is one evaluable interval, and distinguishes unsupported
placements/unknown basis. The [Activity interval contract](domain/decisions/activity-intervals-and-sessions-v2.md)
keeps interval occupancy, technical envelope, planned definitions and
real Session distinct.

The historical [B04-E applicability decision](https://github.com/MattiaRubino/dante/blob/c1637908255ded0c7ce76a113de88bb9503c6f73/docs/workstreams/timeline-temporal-operational-b04-e-closure-2026-09-19.md)
retains TC-009 minimum contiguous Session duration, TC-010 spacing/recovery
anchored to prior Occurrence/Session/Actual, and TC-011 relative before/after.
TC-009/010 required later canonical fact anchors; TC-011 explicitly deferred
runtime persistence until a bounded reference/relation contract existed for
the target union and temporal fact. B08/B11/B13 subsequently materialized
related kernel and assessment capabilities; the old applicability matrix is
not a current blanket absence assertion. Reconcile exact supported rule/facet
combinations before reopening them. Never invent a generic related_id/type,
last_at or opaque relationship root to shortcut anchor authority.

Retain product intent for broader day/week/date-range/program replanning,
bounded flexibility, compatible split/shorten/merge, fallback and smallest
useful scope. Do not treat proposals as accepted Schedule or relax hard
constraints. Resume after multi-interval/all-day/availability and
dependency representation is reviewed, with explicit proposal, expected
state, human acceptance and exact affected-source proof. The research
solver fast path is an optional engineering candidate, not a reason to
expand product scope. Sources: [B12 closure](https://github.com/MattiaRubino/dante/blob/40c818c3625a3edc97b8090aff01a23d364ae611/docs/workstreams/timeline-temporal-operational-b12-closure-2026-09-30.md),
[Scheduling Flexibility](product/v1-scheduling-flexibility.md),
[solver boundary](architecture/search-observability-calendar-solver-boundaries.md).

### D09 — Work structure, execution constraints and historical split/merge

B13 delivered Plan/Step, linked Activity, qualified Dependency, execution
policy and read-only planned-slice assessment; the historical B13 closure
must not be mistaken for automatic scheduling. The scope explicitly
excluded Session split/merge correction and historical lineage,
automatic merge of planned slices/accepted Schedules, additional
Dependency qualifiers/derived global blocked state, and unbounded
cross-Plan inheritance. A hard planning constraint is not authority to
delete or block truthful actual recording. Plan Step ordering is not a
Dependency and neither constitutes a Sub-Activity.

Resume with a specific Plan/Program or Session-correction need, accepted
identity/lineage semantics and evidence-preserving rules. Keep rejected
generic work graph/root abstractions as non-goals, not implementation tasks.
Sources: [B13-C scope](https://github.com/MattiaRubino/dante/blob/40c818c3625a3edc97b8090aff01a23d364ae611/docs/workstreams/timeline-temporal-operational-b13-c-scope-2026-09-29.md),
[B13 closure](https://github.com/MattiaRubino/dante/blob/40c818c3625a3edc97b8090aff01a23d364ae611/docs/workstreams/timeline-temporal-operational-b13-d-closure-2026-09-29.md),
[Plan](domain/concepts/plan.md).

### D10 — Draft and Duplicate fidelity / legacy time forms

Current Bozze is inert, owner scoped, capped at 100 total, with explicit
CAS and atomic standalone Activity/Event Move; no future Session, accepted
identity, reminder delivery or recorded facts in a draft. The later
[Draft Vault contract](domain/concepts/draft-vault.md) supersedes October
Event copy-only limitation. Current Event Inspector imports the Move
confirmation, and the visibility helper explicitly handles standalone
Activity and Event; therefore Event Move is not an unimplemented feature
to add to this backlog. Final evidence remains B15.5.

The current [Activity duplicate converter](../apps/web/src/features/temporal-create/application/activity-duplicate-seed.ts)
explicitly sets `timeEnabled: false` for named planned definitions; the
current Session authority treats those definitions as untimed. This is
not a request to restore legacy timed Sessions. Legacy absolute/mixed-zone
and other unrepresentable forms may fail closed. Preserve explicit
limitations and the original source; reopen only for a real, accepted
compatibility requirement with a faithful representation. Do not silently
drop data, copy factual history, move a series or convert native Planning
Tray records. Capacity increase is not approved; if later authorized,
measure pagination/virtualization need first.
Sources: [Draft Vault §9](domain/concepts/draft-vault.md#9-explicit-limitations-and-follow-ups)
and [Duplicate](domain/concepts/temporal-duplicate.md).

### D11 — Worlds, goals, programs and calendar connection

Preserve the distinction between a World as the user/DANTE contextual
coordinate system and canonical Domain truth. Timeline Objective
definitions and observations are already separate from broad Goal,
Program and World lifecycle. The [World Focus current checkpoint](frontend/home/world-focus-current-checkpoint.md)
records M4/R3 closed, M5 complete contrasting Worlds not started, M6/M7
blocked by sequence; backend World implementation, real provider/LLM
execution and canonical World persistence are not authorized by that
checkpoint. Do not infer completion of Worlds from the current Home rail.
The current [Worlds route](../apps/web/src/routes/_app.worlds.tsx)
renders an Outlet only when the World Focus child route matches;
otherwise it renders AppPlaceholderPage. Thus the top-level Worlds
management surface must not be represented as operational simply because
World Focus foundations and Home entry exist. Keep Mondi/Segnali
management APIs with their owning workstreams.

The product Goal/Program references retain approval, scheduled activation,
pause/suspension (rather than destructive deletion of future work),
revisions, closure, future-item disposition, history and adaptation.
Resume after Timeline integration at the owning workstream's actual
checkpoint and owner-approved sequence, with the mapping between
intentions, goals/programs, generated work and calendar objectives
explicitly reviewed. Preserve measured/observed facts and independent
Session/Actual semantics.
Sources: [Goal and Program creation](product/v1-goal-and-program-creation.md),
[Goal and Program lifecycle](product/v1-goal-and-program-lifecycle.md),
[World Focus contract and checkpoint](frontend/home/world-focus-current-checkpoint.md).

### D12 — Grouped views, focus combinations and saved presets

The product design distinguishes a primary Life Area/context, additional
tags and links, sharing and provider calendar identity. Retain unified
chronological view, grouping by area, temporary combinations, visibility
and ordering preferences, and the later saved-focus-preset idea.
Presentation alternatives (sections, lanes, columns or compact summaries)
are not a fixed selected layout. Grouping must not hide material conflicts,
invent placements or fragment the global scheduling basis. Shared-item
filtering depends on D16. Current Life Area/Tag/filter functionality is
not declared missing; review its actual coverage before adding anything.
Source: [Calendar Contexts and Grouped Views](product/v1-calendar-contexts-and-grouped-views.md).
Resume when a concrete calendar-view or World Focus requirement and
desktop/mobile design are approved.

### D13 — External calendar providers

The explicit 2026-09-23 scope decision moved Google Calendar, Outlook,
provider import/export/sync and conflict resolution out of the Timeline
vertical. Preserve the Integration Hub modes: import, synchronized/mirrored
state, live federated read, retrieval/projection and governed action.
Provider identity/revision/ACK != native identity/current state/commit.
Keep mapped provenance, owner consent and access, recurrence exceptions,
date-only and civil time semantics, cursor/ETag/reset reconciliation,
deletion/cancellation/inaccessible distinction. OAuth/token/webhook and
delivery are separate operational/security concerns. Do not claim a live
provider or select infrastructure here.

Resume in the provider workstream with explicit scopes, mapping, conflict
policy, revocation and partial/unknown outcome proof. Sources:
[Integration Hub](architecture/integration-hub-boundaries.md),
[Calendar/Solver boundary](architecture/search-observability-calendar-solver-boundaries.md),
[post-B06 scope decision](https://github.com/MattiaRubino/dante/blob/40c818c3625a3edc97b8090aff01a23d364ae611/docs/workstreams/timeline-temporal-operational-post-b06-scope-decision-2026-09-23.md#9-removed-from-this-vertical).

### D14 — Advanced offline and multi-device synchronization

No offline-first database or advanced multi-device reconciliation was
activated by the bounded Timeline workstream. Existing retry/idempotency,
CAS and authenticated native persistence remain the foundation, not
evidence of offline correctness. Future scope must specify authority,
snapshot/delta consistency, conflict handling, stale edits, tombstones,
replay and device/account/revocation lifecycle. Do not treat local replicas
or cache as a second canonical truth. Research v0.7 contains candidate
sync architectures, ordering counterexamples and recovery tests; those
are supporting evidence, not adopted infrastructure.
Resume only with approved offline/read/write capability and explicit
convergence and access tests. Sources: [post-B06 scope decision](https://github.com/MattiaRubino/dante/blob/40c818c3625a3edc97b8090aff01a23d364ae611/docs/workstreams/timeline-temporal-operational-post-b06-scope-decision-2026-09-23.md),
[engineering research](architecture/engineering-research/README.md).

### D15 — Native/mobile

Mobile has repository foundations; the former native/mobile vertical
remains outside the current Timeline qualification. Neither responsive Web
nor component tests establish a native product. Retain existing
shared architecture and cross-platform design; review the mobile owning
checkpoint, navigation, platform lifecycle, device access, accessibility,
local time/DST and notifications before defining a native Timeline.
No stack replacement, new library or mobile scope authorized by this
record. Research v0.7 contains mobile-specific performance ideas and
device qualification limitations.
Source: [post-B06 scope decision](https://github.com/MattiaRubino/dante/blob/40c818c3625a3edc97b8090aff01a23d364ae611/docs/workstreams/timeline-temporal-operational-post-b06-scope-decision-2026-09-23.md).
Resume as its own product/platform workstream.

### D16 — Collaboration, participants, shared facts and private views

Existing Person/referent and Expected Participation (required/optional)
are not invitations, invitation acceptance, attendance, account linkage
or shared-calendar access. Future coordination may link referents to
accounts, invite, coordinate availability, share governed facts,
coordinate responsibilities, private groups and eventually opt-in
discovery. Chat/shared editing and cross-account collaboration remain
out of this vertical. Individual calendars, notes and reminders may
remain personal even when canonical event facts are shared; do not
expose another person's Timeline, private Life Areas, health, detailed
availability or unrelated planning to calculate coordination.

Resume after explicit authorization, consent, membership, visibility,
revocation and conflict/ownership contract. Product social ideas are V2
directions, not approved implementation scope. Sources:
[Adaptive intelligence and future social](product/v1-adaptive-intelligence-and-future-social.md#future-social-and-coordination-direction--v2),
[Calendar contexts](product/v1-calendar-contexts-and-grouped-views.md),
[post-B06 scope decision](https://github.com/MattiaRubino/dante/blob/40c818c3625a3edc97b8090aff01a23d364ae611/docs/workstreams/timeline-temporal-operational-post-b06-scope-decision-2026-09-23.md).

### D17 — Analytics, statistics, signals and progress

General analytics, statistics and signals were explicitly removed from
the active Timeline vertical except narrowly derived operational values.
Current Session factual duration, manual Objective results, six derived
Session measures and Timeline observability must not be relabelled as
unimplemented analytics. General read models, historical aggregations,
program/goal progress, workload and adaptive insights need their own
definitions and authority, time/zone semantics, corrections and
non-interference tests. Preserve Observation/Evaluation/Outcome
provenance and unknown/partial distinctions. Technical B15 measurements
are not personal analytics. In the current
[SignalStage](../apps/web/src/features/home/ui/central-stage/signal-stage.tsx#L43-L84)
Focus/Sleep/Spend values and details come from translation keys and
illustrative visuals; this is not a real personal analytics read model.
Preserve the distinction when connecting data and management APIs. Resume with approved metrics and product
use cases; no arbitrary schema or premature data warehouse.
Sources: [Goal/Program lifecycle](product/v1-goal-and-program-lifecycle.md),
[Objective contract](domain/decisions/confirmed-objective-edit-and-recurring-protection-v1.md),
[post-B06 scope decision](https://github.com/MattiaRubino/dante/blob/40c818c3625a3edc97b8090aff01a23d364ae611/docs/workstreams/timeline-temporal-operational-post-b06-scope-decision-2026-09-23.md).

### D18 — Quick Capture, attachments, voice and full register

The current [Quick Capture component](../apps/web/src/features/home/ui/timeline/timeline-quick-capture.tsx)
has a read-only textarea, disabled attach/voice/send and full-register
actions, and two illustrative history rows. This is a concrete
non-operational presentation boundary, not persisted personal history
or a real capture endpoint. Retain its intended role: low-friction
capture of an idea/input, followed by governed classification and
authoring as applicable. Preserve Product's text/voice/image/email
capture directions without approving a provider, attachment handling
scheme or automatic canonical mutation. A real capture workstream
must specify raw input versus accepted Activity/Event, storage,
permissions, privacy, retention, attachments, transcription,
failure/retry and provenance. Do not activate those controls on the
basis of B15.2. Sources: [Adaptive Intelligence](product/v1-adaptive-intelligence-and-future-social.md),
[Global Search and Command](product/v1-global-search-and-command.md),
[Temporal Create Q0](frontend/home/temporal-create-q0-contract.md)
as historical design context. The
[Home structural contract](frontend/home/home-structural-contract.md)
reserves a future compact representation of Capture/Resolution where
that rail is hidden. Reuse the same capability; do not make a duplicate
Timeline rail or declare the product desktop-only because the compact
composition hides it.

### D19 — Global Search, command and governed AI temporal authoring

Existing Search/AI foundations are separate from implementing all
product search/command directions in Timeline. Retain cross-domain
keyword/structured search, navigation to canonical objects, governed
commands, preview/validation/provenance/Undo, future semantic search,
decision/history/analytics queries, attachments and connected-source
search, richer multi-object simulations and saved-search suggestions.
Natural language, voice or AI drafts must converge on the same
authoritative application boundary as manual Create; no provider/model
output is a write entitlement. Maintain owner/visibility/consent,
retrieval scope and data minimization. Follow the single AI architecture
and delivery plan for sequencing and activation requirements. Research
techniques require individual evaluation before adoption.
Sources: [Global Search and Command](product/v1-global-search-and-command.md),
[Search/Calendar/Solver boundaries](architecture/search-observability-calendar-solver-boundaries.md),
[AI architecture](architecture/ai/README.md) and [implementation plan](workstreams/44-implementation-plan/README.md).

### D20 — Typography preference and remaining design discussions

November owner discussions explicitly deferred global text size and
Objective Unit wrapping until the clock/editor corrections were visually
accepted. The 2026-11-17 ledger records shared authoring CSS properties
so a later preference can change the scale without per-component edits;
later parity work changed the default appearance. Do not treat the
older font sizes as current. Keep the Objective Unit wrapping and any
remaining component color/marker harmonization as a product/design
review, not unilaterally selected dimensions or palette changes. Existing
approved layout and actual browser checks remain B15 obligations;
genuine regressions go to the B15 audit, not this optional preference.
Resume once the owner defines scope and accepts a concrete responsive,
localized and accessible visual design.
Sources: [November 6–17 handoff](https://github.com/MattiaRubino/dante/blob/40c818c3625a3edc97b8090aff01a23d364ae611/docs/workstreams/timeline-temporal-operational-handoff.md),
[authoring typography ledger](https://github.com/MattiaRubino/dante/blob/40c818c3625a3edc97b8090aff01a23d364ae611/docs/workstreams/timeline-temporal-operational-map.md),
[active Inspector presentation](product/temporal/inspector-presentation.md).

### D21 — Today and full-page temporal workspace

**Verified current boundary:** [Today route](../apps/web/src/routes/_app.today.tsx)
renders AppPlaceholderPage. The active Home Timeline is operational
within its accepted scope; the Today destination is not the same
implemented product. Preserve [Today product design](product/v1-today-experience.md):
daily overview, exact existing details/actions, unresolved state, links to
Goals/Programs/modules, conflicts and pressure, context-aware proposed
replanning, day/week/month/year horizons and relevant progress. Contextual
weather/travel/preparation/recovery are directions to review, not live
provider or solver capability claims.

The [Temporal Experience Architecture](frontend/home/temporal-experience-architecture.md)
explicitly separates the Home operational lens from the future full-page
planning/management lens. It envisages agenda/continuous/month views,
load/conflict inspection, flexible work, multi-selection, grouping,
candidate review, timezone controls and history/reconciliation. Long
horizons need changing information altitude; a year is not 365 miniature
rich day streams. The two surfaces share temporal identities, intents,
data sources, recurrence scopes, mutation/proposal lifecycle, conflict and
Detail ownership; purpose-built renderers may differ. Do not construct
two canonical temporal engines or a MegaTimeline with dozens of variant
flags. Final route naming and layout are not decided by that reference.

Resume after the owner determines Today/full-page scope, verifies the
current shared application contract, and approves layout and capability
selection. Reuse actual Timeline operations and qualification; do not
copy fixture or mock data as canonical. No implementation authorized.

### D22 — AppShell Global Create and task entry

Current [Create capability registry](../apps/web/src/app-shell/model/create-capabilities.ts)
lists event, task and capture as deferred with their respective owners.
[CreateMenuContent](../apps/web/src/app-shell/ui/create-menu.tsx) renders
the entries aria-disabled and prevents action; the global topbar mounts
this menu. This is a verified global-shell boundary, not a claim that
native Event Create is unavailable in Home. The Timeline has its own
real Activity/Event authoring capability. Preserve the intended future
global entry and distinguish a Task owner from Activity/Event/Session;
no standalone Task authoring semantics are selected here.

The [Home structural contract](frontend/home/home-structural-contract.md)
explicitly reserved Global Create persistence/entities and backend
semantics. The [Q0 Create contract](frontend/home/temporal-create-q0-contract.md)
retains future global Create, keyboard command, deterministic parser,
voice and governed AI entry points converging on the same typed
application contract. The global shell must not create parallel
Activity/Event persistence, duplicate a capture pipeline or silently
map Task to a different Domain object. Resume when the owner defines
the global launch/selection/context contract and each capability owner
is operational. Reuse validated existing Create, preserve draft and
permission boundaries, and verify navigation/focus/error behavior from
multiple destinations. D18 and D19 own the capture and AI semantics.

### D23 — Event Agenda evolution and broader meeting lifecycle

Existing Event Agenda/Scaletta remains ordered internal content without
independent ScheduleRef, EventRef, time slot or Timeline card. B03-E
explicitly retains a possible future semantic question for internal
timed segments (e.g. 09:00 Apertura and 10:15 Talk A) if required by a
later vertical. That is a conditional design alternative, not a
previously approved implementation or a missing current Agenda field.
Do not add independent Agenda-part Schedule or Event Session by
analogy to Activity intervals.

Retain the [Work and Meeting lifecycle product design](product/v1-work-context-and-meeting-lifecycle.md):
meeting purpose, preparation, links/documents/resources, availability
and focus protection, during-meeting agenda progress, decisions and
commitments, follow-up tasks linked to the meeting, recurring series
context and continuity brief. Recording/transcription and conferencing
require separate consent/provider/privacy scope (D13/D16/D18).
The bounded Timeline Event, Agenda, Expected Participation and
Objective capabilities do not imply this whole Work vertical.
Resume only with explicit Work/Event owner scope, including the
semantics of any timed segment, before/during/after linked work,
historical identity and visibility. Source:
[B03-E closure and explicit exclusions](https://github.com/MattiaRubino/dante/blob/c1637908255ded0c7ce76a113de88bb9503c6f73/docs/workstreams/timeline-temporal-operational-b03-e-closure-2026-09-18.md).

### D24 — Località, structured places and travel context

The owner explicitly recalled Località and possible related notifications
during B15.2 review and confirmed retaining this future topic. Località is
not an absent field. The [B14-U2 closure](workstreams/timeline-temporal-operational-validation.md#b14-u2)
established optional canonical location metadata for Activity and Event
(`20260930_94`, with later ACL repair); the current
[Create field](../apps/web/src/features/temporal-create/ui/temporal-create-core-u2.tsx)
is a text input writing Event location. The existing profile, duplicate and
series contracts must preserve their currently supported location metadata.
Current all-scope field/readback proof belongs to B15.5.

Retain the possible future extension to structured places: address search
and autocomplete, coordinates/maps, personal saved places, travel distance
and duration, departure or location-based alerts, relevant weather and
traffic context. These are owner-reviewed discussion topics, not a selected
provider, data model, alert policy or approved automatic location tracking.
The [Today design](product/v1-today-experience.md) and
[Work/Meeting design](product/v1-work-context-and-meeting-lifecycle.md)
provide earlier travel/weather/location context; they do not prove a live
service or an approved geofencing workflow.

Resume only after the owner defines the intended use cases, optionality,
manual versus provider-backed data, consent, data minimization, permission
and retention rules, place identity and source provenance, and notification
semantics with D03/D13/D21. Preserve free-text meaning and historical
records; no provider/network I/O inside authoritative DB transactions.
Do not infer attendance, actual movement or execution from a location or
a proposed travel time.

### D25 — Persone, contacts, invitations and participation

The owner explicitly recalled people-related fields and confirmed retaining
their further evolution. The existing
[B09-D closure](workstreams/timeline-temporal-operational-validation.md#b09-d)
already describes owner-scoped Person referents (including people without
an Account), label revision, one current responsible Person on an Activity
or Event and required/optional expected Event participation. Current
[Event participant fields](../apps/web/src/features/temporal-create/ui/temporal-create-event-participants.tsx)
list and create Person referents and stage required/optional participation;
the current series editor accepts expected participants. Do not design a
second Person identity or reimplement existing expected-participation
authoring. Effective membership/readback, scope/protected exceptions and
owner-isolation proof are still required in B15.

Retain future contact/address-book management beyond the existing scoped
referent picker, optional account linkage, invitation delivery and
acceptance/decline, actual attendance confirmation and consent-based
availability/coordination. D16 owns broader collaboration, shared editing,
chat and shared-calendar access; D03 owns notification delivery. These
are discussion directions, not an accepted invitation, directory, matching
or sharing design. The [Person](domain/concepts/person.md) and
[Participation](domain/concepts/participation.md) contracts own the
semantic boundaries: Person != Account, expected participation != response
!= actual attendance, and participation != Responsibility or authorization.

Resume after explicit owner decisions on identity/label ownership, consent,
invitation and response provenance, actual-attendance recording,
visibility/revocation, historical membership and recurrence semantics.
Do not expose another account's private calendar or treat a referent as
an authenticated user.

### D26 — Additional Activity/Event contextual fields (open questions)

The owner reviewed the possibility of additional fields beyond the currently
supported authoring scope. Retain the earlier design context for availability
(free/busy and further states), visibility and sharing, meeting/conference
links and provider integration, preparation/travel/recovery buffers,
rooms/equipment and other resources, and attachments/links associated with
accepted Activity/Event objects. These are not new approved field
requirements. Some concepts and bounded foundations already exist; do not
infer a universal runtime absence or add controls solely because an old
prototype displayed them.

The [Q0 Create contract](frontend/home/temporal-create-q0-contract.md)
explicitly excludes adding guests, attachments, conference setup and other
capabilities merely because there is UI space. The
[Work/Meeting lifecycle](product/v1-work-context-and-meeting-lifecycle.md)
and [Calendar Contexts](product/v1-calendar-contexts-and-grouped-views.md)
retain the relevant design rationale. See D08 for planning constraints,
D13 for providers, D16/D25 for visibility/participation, D18 for capture
attachments (not necessarily attachments to a native subject), D23 for
meeting workflow, and D24 for travel/place context. Existing legacy
advanced Event options intentionally removed from accepted U2 are not
reopened by this entry.

Resume only with the owning domain and explicit product decisions about
applicability, relationship identity, access, storage, lifecycle and
recurrence/duplicate semantics. Preserve current Create simplicity and
current data; do not introduce new fields or generic references in B15.

### Reconciliation of historical open items (not a second deferred list)

The following checkpoints must not be mechanically copied into future
work. This table records the first B15.2 reconciliation, not new release
acceptance:

| Historical statement | Current disposition / owner |
| --- | --- |
| B06 completion-/anchor-relative recurrence deferred | Activated in bounded B11-A; B11 proof remains historical. Broader automation only D07. |
| B07 final UI and former B13/B14 provider/analytics sequence | B07/B14 UI work delivered in subsequent milestones; original provider/analytics placeholders remain outside this vertical, D13–D17. Use current plan, not old NEXT labels. |
| Event Move unavailable; only Copia in Bozze | Later contract explicitly supports standalone Activity/Event atomic Move. Keep existing tests and B15.5 proof, do not request duplicate feature. |
| Da verificare rows read-only / internal-only manual resolution deferred | Superseded by current Da registrare and shared recording editor, explicit Non svolta and current lifecycle. Keep B15.5 proof. |
| Unica/Suddivisa disabled and multi-placement unimplemented | Replaced by current multi-interval authoring; technical envelope not occupancy. Remaining multi-interval solver limitation is D08, not reintroduction of Suddivisa. |
| Metadata-only following-series edit, Life Area/planned-name source parity open | Structural preview/accept now exists in current `recurring_series_edit.py`, including template/interval/capture/Area/agenda/reminder validation. Historical October metadata-only restriction is not a current global description. Current Event series editor also exposes expected_participants and the backend validates the structure and referent availability; old following-series participation OPEN note is not a current UI/API absence. Actual projected membership/protected exceptions and complete per-field real-stack proof still require the appropriate B15 owners. |
| October historical archive/retraction/past-authoring proposal | Retain as historical design alternatives only. Current Session/Objective/series/delete contracts control; confirmed hard deletion (including active attempts where accepted) cannot be replaced by an archive-only policy without explicit new owner decision. |
| Independent Schedule for Event Agenda part | B03-E preserves a possible future timed-segment design if required, expressly not authorized at that checkpoint. Retain the conditional design in D23, not a current deficiency or mandatory feature. |
| Full Chromium inventory and post-repair local gates deferred | Qualification work B15.5, not optional product backlog. Use actual collection and same-candidate proof, not old historical counts. |
| Shared virtual clock for deep multi-month/DST proof and multi-persona program | Test engineering follow-up, not a product feature. Reconcile with current journey matrix and real-stack suite in B15.5; don't assert absence from old handoff. |
| B15.1 A01–A30 and 102 research candidate IDs | Separate audit/evidence owners for B15.3–B15.5; do not dilute supported-behavior repairs into optional feature work. |

### B15.2 reconciliation closure and remaining obligations

Closed on 2026-12-15 in the owner-approved bounded documentation scope.
Three targeted recovery/reconciliation passes plus the owner review retain
26 independently identifiable topics, including the original seven macro
areas, partial foundations, current exclusions, and undecided alternatives.
The last pass checked the remote candidate `8f97041a4`, original pre-recovery
list, current authoring/participant components, B03/B05/B09/B10/B11/B14
closure records, current Session/Draft/timezone references and product
design for calendar, Today and meetings. It adds D24–D26 and the above
classification; it does not select new behavior or establish runtime proof.

This is not a census of every Markdown file, commit or historic chat.
Unresolved full per-field behavior/coverage proof remains a required B15
obligation, not a new feature or an implicitly green test. In particular:

- B15.3: measured request/cache/invalidation/rendering/SQL/deletion
  interventions; investigate the documented 23/25-hour DST geometry
  limitation in [the current time contract](product/temporal/timezone-and-time-editing.md)
  under A09/A11/A12 as applicable. Verify current source and reproduce before
  fixing; it is not an optional feature or a proven current failure.
- B15.4 tracks residual risks in the [register](workstreams/timeline-temporal-operational-b15-audit-register.md#8-final-disposition-and-handoff-to-intervention-phases).
  Retain cross-tab and lost-response checks. Resume wider Auth coverage
  with Access, including expiry during in-flight requests.
- B15.5: reconcile supported Activity/Event fields across Create/Edit,
  selected-only and following scopes, duplicate/Move, effective
  materialization and reload; include participants, Località, Agenda, Life
  Area/color, reminder, protection, intervals, Sessions and Objectives where
  applicable. Verify current DST cases, generated API drift, DB/migrations,
  exact test-case inventory and same-candidate browser/PG/full gate. Retain
  accepted refusals and explicitly disposition any unresolved defect before
  integration. No stale historic OPEN line alone is proof of absence.
- B15.6: preserve the durable backlog and unique source knowledge through
  the documentation lifecycle gate; reconcile protected main only after
  qualification. Newly discovered deferred decisions can be added later
  with provenance and owner review.

No application, test, migration or generated artifact change and no new
runtime execution evidence accompany B15.2 closure. New Timeline features
remain frozen. The [B15 execution plan](workstreams/timeline-temporal-operational-roadmap.md)
and [audit register](workstreams/timeline-temporal-operational-b15-audit-register.md#8-final-disposition-and-handoff-to-intervention-phases)
own the next intervention phases. The owner subsequently approved the three-package B15.3 sequence
above. Evaluate research candidates individually before adoption.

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
- **Whole-B06 closure:** `workstreams/timeline-temporal-operational-validation.md#b06-e`

`protected-main baseline` and `candidate branch truth` remain deliberately separate. The candidate branch is not protected-main integration until the repository integration gate actually completes.

## B14 snapshot (2026-10-11)

Technical schema/runtime and exact Dictionary/catalog gate through Alembic `_141`: **GREEN, cumulative user-local evidence**; 14 generated API artifacts pushed at `a9a8353a`. Real-app UI acceptance is **OPEN** for independent planned Session controls, main-cascade, three Home panels and persistent staged Objective value/confirmation. B15 remains open. Current detailed sequencing is governed by `workstreams/timeline-temporal-operational-roadmap.md`, `workstreams/timeline-temporal-operational-map.md` and `workstreams/timeline-temporal-operational-validation.md`. Logical and Physical additive overlays are `logical-model/slices/b14-session-objective-home-workspace-2026-10-11.md` and `physical-model/b14-session-objective-home-workspace-2026-10-11.md`.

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
