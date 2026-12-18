# Timeline / Temporal-Operational Vertical — Implementation Roadmap

## B15 execution plan

**Approved 2026-12-15. B15.0 closed with sampling limits. B15.1 through
B15.5 closed in bounded scope. See the [local closure](timeline-temporal-operational-map.md#b155-local-closure)
of 2026-12-18. B15.6 is limited to documentation and cleanup.**
The owner paused new Timeline features to consolidate the existing vertical.
The scope covers the Timeline and the shared DANTE systems it uses. Review
findings and proposed changes with the owner as each phase develops. Record
refinements here and evidence in the [live ledger](timeline-temporal-operational-map.md).

### B15.0 — Establish the baseline

Before cleanup, capture the candidate SHA, worktree fingerprint, environment,
build mode, data shape and repeatable journeys. Record current behavior and
known gaps, separating product latency from stack startup and test overhead.
Compare first use with repeat visits. Measure input to visible response and
time to server confirmation separately. Include request counts and sizes,
latency distributions, rendering work, memory, CPU and database activity.
Keep the same scenarios and environment available for B15.3 comparisons.

The [baseline record](timeline-temporal-operational-map.md) covers both
owner runs. Use `bd3515e9f` for UI comparisons and retain `d49f057df` as
supporting HTTP and database evidence. Both revisions run the same product.
Keep the missing initial move visit and interrupted visits out of the
latency distributions. The measured move itself completed before reload.

#### Reproduce the Timeline measurements

Run `python3 tooling/testing/run_timeline_baseline.py` from the repository root
in the owner's WSL environment on the feature branch with Docker running.
The [runner](../../tooling/testing/run_timeline_baseline.py) verifies the
six-case selection, uses a fresh control ID, loopback port and disposable
PostgreSQL 18.6 stack, builds the production Web assets and runs one Chromium
worker without retries or tracing. Keep the workstation load comparable.
The last REPORT line identifies `temp/timeline-baseline.*/TIMELINE_BASELINE.json`.
Share that JSON. The console log and browser failure artifacts stay local.

| Existing journey | Workload |
| --- | --- |
| Schedule card move | Replan by keyboard, reload, then select an adjacent day and return twice in the same week under instrumentation. |
| OBJ-08 | One live main Session with six measures through start, pause, resume and stop. |
| OBJ-12 | Five pending results, Inspector access through the right panel, confirmations, correction, deletion and re-entry. |
| 100 configured parts | One Activity with 100 named Sessions plus twelve other Activities, nested scrolling, search and partial resolution. |
| P2-A01 and P2-E01 | Native Activity and Event series, local and following changes and deletions. |

Read revision, local changes fingerprint, environment, exit code and
`gaps` first. A successful Playwright exit can still leave measurement gaps.
Use schema 2 for comparisons. Compare `coverage` for expected
inputs or Home visits, completed DOM observations and second frames.
The first Home sample belongs to the first instrumented document in
a fresh authenticated context. A later successful visit cannot replace a
missing first sample. Later navigations can involve more data.
A day selection measures the selected header state. The
[observer](../../apps/web/e2e/auth/temporal-baseline.ts) records DOM
milestones and the second animation frame as a rendering estimate. The
first ready Timeline requires the ready state and a layout box on the
Timeline surface. This may precede later recurrence materialization.
Compare `firstWindowResponseMs` separately. It measures the interval from
the navigation request to the first completed successful window response.
The instrumented move now waits for 10:15 on the same card and two frames
before the usual reload and persistence checks. Compare the move before
reload separately from the rest of that journey. Check the three rail
openings (`inspector-rail`), six confirmations (`objective`) and one
correction (`objective-correction`) in OBJ-12.
Check input markers against completed samples, since navigation can cut
observations short. A missing sample has no measured duration.

The runner maps the gap on `bd3515e9f` to diagnostic exit 2 because
the initial move setup reloaded before readiness. For B15.3, isolate
setup navigations from first-use probes and hold the first page until
the readiness observation is complete on both comparison builds. Preserve
the reload and persistence checks. Keep incomplete coverage visible.

Inspect browser Temporal requests by navigation, method and normalized
route. Within a journey, `resource` is an opaque ordinal for a method and
exact URL, including its query string. The report excludes the raw URL.
Equal ordinals identify repeat targets. Check timing, invalidations and
request bodies before calling a request redundant.
Use relative timestamps to align a click with the relevant write and
subsequent reads. HTTP timing runs from request start to response end.
The UI event time is `origin + at` relative to the scenario start.
Treat p95 from small samples as descriptive. Keep startup and automation
waits separate. Browser counters include JavaScript heap, task, script and
layout measurements. PostgreSQL deltas cover non-admin statements on the
disposable database, including scenario setup and independent verification
reads. Query IDs allow ranking within a run. The optional fixed family
labels identify function names in statements without exporting SQL text.
They can span multiple endpoints. Attributing SQL time to one
click requires a separate trace. Sustained load tests belong to B15.3.

### B15.1 — Audit, cleanup and documentation

Follow representative reads and writes from UI to PostgreSQL. Review shared
time, date and recurrence controls, rendering and styles, ownership, stale
reads, retries, cancellation, transactions, concurrency and idempotency.
Check API contracts, migrations, catalog, Dictionary, tests and tooling.
Identify duplicate logic, obsolete paths and temporary artifacts. Verify
consumers before removal, preserve applied migrations and retain useful
regression coverage. Keep each rule in its owning reference and link to it.
Record the disposition of findings and run focused checks for each change.

**Owner clarification, 2026-12-15:** keep B15.1 an audit, safe cleanup and
reference-reconciliation phase. Record technical defects and structural
improvement candidates with evidence and a destination in the
[audit register](timeline-temporal-operational-b15-audit-register.md).
The already published narrow consistency fixes are retained with their
owner-local evidence. Do not start the broad fix/refactor/performance or
security intervention wave here. Uncertain references must be verified before
removal; no accepted product behavior or disabled feature is redefined.

**Closure evidence, 2026-12-15:** [audit register A01–A30 and final disposition](timeline-temporal-operational-b15-audit-register.md#8-final-disposition-and-handoff-to-intervention-phases). Owner Web verification at `9ce740743`: 1,169/1,169 cases. Verified retirement of 15 obsolete paths at `2cb793fb6`: registry 550/550, typecheck, architecture and 28/28 focused all-day cases PASS. The bounded audit is closed, not a full release gate or an exhaustive code/security/test certification. Outstanding implementation and evidence obligations are carried forward explicitly.

### B15.2 — Reconcile deferred work

**Owner clarification, 2026-12-15:** recover, verify, document and
preserve intentionally deferred Timeline work, existing partial foundations,
design rationale and unresolved product decisions. Keep the durable single
backlog in [docs/ROADMAP.md](../ROADMAP.md#deferred-work); separate delivered
capabilities and current proof/repair obligations.

**Closure, 2026-12-15:** owner reviewed the proposed inventory, confirmed
D01–D04 and the additional Località and Persone topics, and authorized
completing the bounded documentation work. The original D01–D23 recovery
is preserved; D24–D26 recover location/travel, person/contact/participation
and additional contextual-field questions. The single roadmap distinguishes
Timeline deferrals, general product evolution, open design/compatibility
questions, and B15 repair/qualification obligations. No future detailed
behavior or implementation is approved by retention. Existing foundations
must not be reimplemented, including text location, Person referents and
expected participation. The ledger records review scope and limits.

Remaining per-field canonical/materialization/readback proof, exact DST
geometry, supported-behavior defects and A01–A30 evidence obligations are
explicitly carried to B15.3–B15.5 per their owners; none becomes optional
future product work. This closure is not exhaustive historic or code
certification. No new runtime tests were run. The next phase is B15.3;
feature freeze and B15.3–B15.6 sequence remain unchanged.

### B15.3 — Improve and verify performance

**Owner decision, 2026-12-15.** Execute exactly three packages,
[B15.3.1](#b1531--architecture-data-and-communication),
[B15.3.2](#b1532--frontend-and-responsiveness) and
[B15.3.3](#b1533--backend-postgresql-and-end-to-end-performance).
Preparation belongs to the first package and the final comparison to the third.
The [general roadmap](../ROADMAP.md#current-sequence--timeline-consolidation-and-closure)
owns the sequence and the [deferred list](../ROADMAP.md#deferred-work).
See the [Home comparison](timeline-temporal-operational-map.md#b1531-first-web-results),
[window comparison](timeline-temporal-operational-map.md#b1531-window-reads) and [validation evidence](timeline-temporal-operational-validation.md) before choosing another intervention.

Use the current regression suites alongside the baseline. The [observer](../../apps/web/e2e/auth/temporal-baseline.ts)
instruments journeys in [schedule placement](../../apps/web/e2e/auth/schedule-placement-forms.spec.ts),
[Objective recording](../../apps/web/e2e/auth/temporal-objective-recording.spec.ts),
[Session recording](../../apps/web/e2e/auth/temporal-session-recording-editor.spec.ts)
and [stateful personas](../../apps/web/e2e/auth/temporal-stateful-personas.spec.ts).
Keep the existing assertions and test identities when extending coverage.
The six-case selection is a performance sample. It cannot replace those
complete suites or the full qualification gate.

#### How to choose and verify an intervention

1. **Start from a journey.** Name the user action, what constitutes useful
   feedback, when the result becomes authoritative and what a reload must
   show. Read the relevant [product contracts](../product/README.md#current-temporal-product-behavior),
   Domain decisions, source and owning tests at the current tip. Trace the
   action through the component, request, API, transaction, response and
   any invalidations. Note which work happens concurrently. Record the
   affected [audit IDs](timeline-temporal-operational-b15-audit-register.md#8-final-disposition-and-handoff-to-intervention-phases).
2. **Measure before choosing.** Use the [existing measurement procedure](#reproduce-the-timeline-measurements).
   Establish a control on the current product before changing a path.
   Keep the historical [B15.0 reference](timeline-temporal-operational-map.md#2026-12-15--b150-closed-with-sampling-limits)
   for context. Reuse the runner and extend its probes where necessary.
   Separate setup reloads from cold visits. Observe readiness before
   navigating away. Run any changed probe on both control and candidate.
   A missing first visit stays missing. Keep all persistence checks.
3. **Compare alternatives.** Review [research v0.7](../architecture/engineering-research/README.md),
   especially section 14 of the [dossier](../architecture/engineering-research/DANTE-Engineering-Research.md)
   and the [candidate register](../architecture/engineering-research/candidate-register-v0.7.csv).
   Check each selected technique against current code, versions and primary
   evidence. Record existing coverage, expected benefit, cost, failure mode
   and how to undo it. Prefer the smallest measurable change. Discuss
   architecture, new dependencies, infrastructure or changes to visible
   behavior with the owner before adopting them.
4. **Protect the contract.** Reproduce defects before fixing them. Extend
   tests at their existing boundary and keep the
   [test registry](../development/test-case-registry.json) current under
   the [testing standard](../development/testing-standard.md). Include
   success, refusal, late response, cancellation and retry where relevant.
   Check the affected adjacent surface. Keep focused checks local to the
   change. The owner runs WSL, Docker, real PostgreSQL and real browser
   workloads. Provide exact commands and review the returned reports.
5. **Make a decision.** Repeat the matched workload. Keep changes whose
   benefit survives normal run variation and whose semantics remain intact.
   Revert or narrow regressions. If results are inconclusive, record what
   evidence is missing. Report work avoided separately from latency saved.
   A correctness fix can stand on its regression evidence even if it saves
   no time. Review the outcome before advancing.

**Measurement contract.** Pair runs by build mode, environment, seed and
data density, browser and viewport, time zone, navigation type, network
profile, worker count and instrumentation. Record the exact SHA and local
delta of each side. Keep first load, repeat navigation, warm in-document
reuse and cross-document reload separate. Capture input to useful DOM,
second animation frame as a render estimate, request start and completion,
accepted write, final reconciliation and reload. Report sample counts,
missing and failed observations, median and p95 when meaningful. Repeat
short or noisy scenarios and compare like segments. Avoid treating a
single observation or a pooled average dominated by series as typical.

Track requests by resource, document, generation and intervening write.
Measure payload bytes, overlap, errors, cancellations and stale publications.
Where available, correlate browser tasks, frames, heap and CPU with server
spans, pool and lock waits and query costs. Bound instrumentation overhead
and redact identifiers, credentials and data. Cumulative SQL execution
includes concurrent work, setup and verification. Attribute latency to an
action only after correlating the trace. Use separate load runs for
concurrency so the historical single-worker comparison remains reproducible.

#### Proposed performance budgets

These are working hypotheses for discussion, measured in milliseconds.
The reference is the schema 2 owner run at `bd3515e9f`. For navigation,
use the existing Timeline readiness marker and also verify that useful
content is present. For actions, compare the same DOM milestone unless
explicitly indicated. Keep server completion and subsequent reconciliation
visible. Confirm budgets and tail behavior after collecting matched samples.

| Journey | Reference and sample size | Proposed target | Required companion check |
| --- | --- | --- | --- |
| First Home visit per case | 1,613 median, 5 of 6 | < 800 | Distinguish initial content and final occurrence coverage. |
| Subsequent Home visits | 1,696 median, 77 of 79 | < 300 | Split warm reuse from reload. Never substitute one population for the other. |
| Already loaded day | 27 median, 4 header selections | < 50 | Measure correct day contents separately. The header alone cannot establish that budget. |
| Inspector from Timeline | 26 median, 17 | < 50 | Preserve focus, correct subject and current actions. |
| Inspector from Objectives | 685 median, 3 | < 100 | Verify the same target, including items outside the visible window. |
| Edit opens | 231 median, 10 | < 100 | Verify editable values, protected fields and scope. |
| Keyboard Activity move | 1,533 once, PUT 96 | < 100 for visual feedback | Record confirmed placement separately. Keep refusal, Undo and reload checks. |
| Start, pause and resume | 71.5–75.1, one each | < 100 | Verify actual Session state and clock after reconciliation. |
| Whole Activity series deletion | 12,603 once, HTTP | < 2,000 for HTTP completion | Match series shape. Verify graph, receipts, protected facts and reload. |

Across all Home visits the reference is 1,678 median and 2,491 p95 on
82 of 85 visits. The general aspiration of visible feedback within 100 ms
for common interactions does not imply a 100 ms database commit or a
release threshold. The table leaves unmeasured paths open for profiling.

#### B15.3.1 — Architecture, data and communication

**Closed for the selected reads, 2026-12-16.** Use the checks below
when revisiting these paths. The [ledger](timeline-temporal-operational-map.md#b1531-verification-after-the-start-change)
records measured outcomes and remaining limits.

**Purpose.** Establish which data can safely be reused, for whom, over
which interval and until which event. Begin browser and PostgreSQL tracing
here. Follow A01–A07, A15, A16 and A23. Evaluate the shared state,
projection and measurement proposals in research families F01, F02 and
F07 against the existing implementation.

**Session actions, A06.** The [card control](../../apps/web/src/features/temporal/activity-session-card-controls.tsx)
now matches the accepted mode to the current read. Reusing the component
for A → B → A waits for the replacement answer. Keep the
[shared-reader regression](../../apps/web/src/features/temporal/activity-session-card-controls.test.tsx)
and the [card and Inspector checks](../../apps/web/src/features/temporal/session-subject-controls-card.test.tsx).
Preserve last-consumer release, invalidation on policy change, recovery
and rejection ordering. In the verified browser path the cards remain
distinct and the Inspector remounts. A15 still covers a change of
signed-in owner without unmount.

**Organization data, A01.** The [Home shell](../../apps/web/src/features/home/ui/home-shell.tsx)
now owns a single [organization provider](../../apps/web/src/features/home/ui/timeline/timeline-organization.tsx)
for [Timeline](../../apps/web/src/features/home/ui/timeline/timeline-surface.tsx)
and [Context Rail](../../apps/web/src/features/home/ui/context-rail/context-rail.tsx).
One provider starts six [resource reads](../../apps/web/src/features/temporal/remote-organization.ts)
per generation. Keep the post-checkpoint refresh. A materialized instance
can acquire a new assignment while the endpoint names stay unchanged.
A successful edit of the currently assigned Area can update its displayed
color before the next resource read completes. Check the [presentation
contract](../frontend/home/timeline-context-rail.md#aree-e-colori-condivisi).

The component comparison reproduced the six duplicate starts seen on
83 baseline visits. The two latest runs each found one initial burst on
all 83 documents with organization traffic. Separate the initial
burst from invalidations, checkpoint refreshes and independent editors.
Measure canceled requests as attempts and count server work independently.
Check reorder success and refusal, colors after removing an assignment,
occurrence overrides and materialized Routine assignments in both views.
Verify first use, warm use, failure, recovery and a fresh authenticated
lifetime. Hold any cross-Home reuse until A15 is demonstrated.

**Window reads, A02.** The [runtime](../../apps/web/src/features/temporal/timeline-runtime-boundary.tsx)
starts an early read for 43 dates alongside a five-date priority checkpoint.
Each attempt owns its read signals. For a successful matching checkpoint,
the [backend](../../apps/backend/src/dante/modules/temporal/occurrence.py)
runs a per-source operation for every current recurring source. A source
can exist without an occurrence in these five days. Preserve the priority
read in that case, on replay and after a known failure of the early read.

When all three counts are zero for that exact priority range, start the
full checkpoint without another intermediate GET. The first read may
supply provisional content even if the priority response arrived first.
Do not block on that read. A full checkpoint finding a source or a change
of effective zone retires a pending preview. After a successful full
checkpoint always reload the complete window, even if both checkpoints
were empty. An authoritative failure stays visible and a delayed preview
cannot override it. The [ordering tests](../../apps/web/src/features/temporal/timeline-runtime-boundary.test.tsx)
cover cancellation, refresh, timezone and the two distinct operation IDs.
Keep the inventory fence, read-only view changes and renewal at 730.

Compare [controlled observations](timeline-temporal-operational-map.md#b1531-window-reads)
with the existing six WSL journeys. Separate source-free accounts from
those containing an active Routine or recurring Event, even on an empty
day. Confirm the first useful card, final placements, reload, move and
Undo. Distinguish requests started, cancellation and server execution.
The original HTTP trace contains no checkpoint payloads. Treat ambiguous
traffic as unclassified. Keep the measurement contract above.

**Session reads, A03/A04.** The [projection owner](timeline-temporal-operational-map.md#b1531-session-projection-ownership)
uses the distinct Activity set in the current window. Group and color
changes can rebuild the visual projection while leaving that set intact.
A named live update refreshes one Activity. A received replacement window
or a notification without a subject keeps the complete read. Preserve
the old-response and empty-coverage regressions. Confirm actual placement
for timed, all-day and mixed Activities before narrowing coverage further.

The [Inspector comparison](timeline-temporal-operational-map.md#b1531-inspector-and-live-controls)
found 101 list GETs for 100 independent rows. The mounted detail now owns
one read and indexes attempts by planned Schedule. A control observes the
canonical refresh it triggers after a command. Keep eligibility, Pause,
Stop, conflict, failed readback, manual entry and non-performance checks.
Do not infer a 100-request saving on every opening. A count-only card and
a dependent child with a stopped parent have different workloads.

**Owner measurements.** Retain `bd3515e9f` as the overall reference.
The [two controls and the reader candidate](timeline-temporal-operational-map.md#b1531-repeatability-and-session-verification)
show 2,771/2,780 Session list starts at `e9a269a20` and 1,198/1,281 at
`be1e93196`. The latter precedes the Start fix at `da323ec92`.
The [matched runs at 922af95a1](timeline-temporal-operational-map.md#b1531-verification-after-the-start-change)
passed six journeys twice with 1,189/1,207 starts. The accepted receipt
made Pausa available before the first list completed in both samples.
The [separate regressions](timeline-temporal-operational-map.md#home-regression-evidence)
cover ordering, stale writes, checkpoint stages, actual Inspector remounts
and reload. Retain the component tests for a reused control. Keep the two
unmeasured Event windows and incomplete frames visible. Carry the remaining
Edit, rail and move waits into B15.3.2 and SQL costs into B15.3.3.

**Boundaries retained.** A scheduled Activity snapshot still supplies
Area and Objective counts. An Event occurrence may override the Agenda.
Profile those reads independently of Session placement. The editor owns
attempts, outcomes, Save identity and ambiguous-write recovery. The panel
covers a date range and zone with independent server deadlines. A shared
result for any of these would need equivalent subject, occurrence,
coverage, filters, revision and expiry. A15 blocks extending storage
across owners or Home lifetimes. No new endpoint, background retention
or speculative write is part of these Web changes.

**Exit evidence.** Document the ownership and invalidation rules for the
selected paths, request counts and timing before and after, the ordering and
isolation regressions, and decisions to retain any repeated reads. Identify
remaining browser and server waits for the next packages. An unresolved
isolation risk blocks expanding the affected cache.

#### B15.3.2 — Frontend and responsiveness

**Measured scope closed 2026-12-16.** The [control and two candidates](timeline-temporal-operational-map.md#b1532-browser-work-and-confirmed-placement)
cover sibling card reads, Activity profile reuse, Objective lookup,
accepted movement, dense lane scans and date-label retention. A separate
mobile header fix restores unobstructed controls at 390 px. Carry the
remaining window, Edit, Session and deletion costs into B15.3.3.
The targets above remain proposals. Preserve explicit limits on
long-lived memory, rendering attribution and repeated-hour geometry.

**Purpose.** Reduce the wait to use the intended content and the work
the browser repeats while the user interacts. Follow A03–A05, A09–A12
and A28–A30, using research F02 and F05. Start from the remaining waits
in B15.3.1. Profile before choosing rendering changes.

| Journey | Investigation and interventions to compare | Correctness checks |
| --- | --- | --- |
| Enter Home, navigate and return | Separate bundle loading, first useful window, overlapping ranges, progressive rendering and repeat visits. Compare bounded reuse and prefetch of adjacent dates. | Show the selected date and correct content. Preserve all-day and multi-day lanes, view zone, distinct start/end zones, recurrence identity, keyboard and scroll position. |
| Open an Inspector | Compare a Timeline click with `ContextRail.openObjective`, which awaited `loadPastWorkPage` at the reviewed revision. Separate item lookup from rich detail loading. | Resolve the intended Activity or Event even outside the current window. Preserve Area, participants, Agenda, locks, focus, errors and current permissions. |
| Use panels and live controls | Profile card summaries, the Session panel, History, Da registrare, Objectives, drafts and renewals. Trace a live clock tick, a Session command and a result confirmation through all subscribers. | Verify parent/child eligibility, pause and active time, partial resolution, staged deletion and Cancel, correction, search, nested scrolling, manual results and Session-derived outcomes. |
| Create, edit, duplicate, move, resize and delete | Separate input, pending UI, accepted response and final projection. For the measured keyboard move, trace the approximately 1,342 ms between the write response and visible placement. Compare narrower updates with the current refresh. | Preserve range and series scope, protected facts, placement locks, refusal, conflict, Undo where supported, stable retry identity and reload. Never indicate final success before confirmation. |

For a proposed optimistic change, define the affected subject and revision,
its provisional representation, the authoritative response, how to handle
a later edit and how to reconcile a lost response. Test a refusal, timeout
after commit and concurrent revision. A timeout alone cannot justify a
rollback or a second write with a new identity. Keep existing confirmation
and staged Save semantics. Discuss any new visible behavior with the owner.

Use real browser traces to locate expensive renders, unnecessary clock
subscriptions, repeated overlap calculations, DOM measurements, style
recalculation, listeners or unbounded memory. Compare smaller updates,
memoization, code splitting, deferred work, virtualization or worker
offload only for measured bottlenecks. Verify the [time contract](../product/temporal/timezone-and-time-editing.md)
on 23- and 25-hour days. Reproduce the documented geometry concern before
assigning a fix. Check drag, resizing, overlay anchoring, keyboard, focus,
text overflow and scrollbars on compact and dense views. A jsdom pass
cannot establish browser geometry or canvas behavior.

**Exit evidence.** For each changed journey show input-to-content and
confirmation times, frame and resource effects, before/after behavior
under failure, and browser evidence on the affected layouts. Record any
remaining server dependency for B15.3.3 and any open reliability case for
B15.4. Keep performance findings separate from deferred design preferences.

#### B15.3.3 — Backend, PostgreSQL and end-to-end performance

**2026-12-16.** The [comparison and deletion profile](timeline-temporal-operational-map.md#b1533-postgresql-read-comparison)
support bypassing JIT only in the four measured read transactions.
Two repeats improved Home, rail lookup and confirmed movement. The
[separate write comparison](timeline-temporal-operational-map.md#b1533-activity-series-deletion)
supports one lifecycle traversal for independent, unrecorded Activity
series at revision 197. Retain the original path for complex series.
Dense reads, Edit and Create tails, the remaining load matrix
and failure recovery are explicit limits. Review these with the owner
before closing the performance sequence.

**Purpose.** Use the request traces started in B15.3.1 to remove measured
server work and verify the combined result. Follow A02, A03, A08, A10,
A14–A18 and A23. Evaluate F03, F04, F06 and F07. Coordinate operational
and isolation questions with B15.4.

1. **Attribute the wait.** Split connection acquisition, queueing, Python
   work, transaction time, SQL execution, lock waits, serialization and
   response transfer. Inspect bounded concurrency and cancellation under
   load. Compare payload and query counts per request and per journey.
   Increasing parallelism can move the queue to PostgreSQL. Measure pool
   saturation, throughput, error rate and tail latency together.
2. **Profile the three read families.** The reference attributed 228.56 s
   to scheduled windows, 67.89 s to the unstarted Session queue and 62.64 s
   to Session inputs, about 81% of 443.12 cumulative SQL seconds. Capture
   representative plans, actual rows and loops, buffers and temporary
   work on a disposable database. Check cardinality across sparse and
   dense ranges. Evaluate query shape, batching, late detail loading,
   projections and indexes against equivalent rows, role filters and write
   costs. Retain the [database reference](../database/README.md) and
   Dictionary as the owners of the schema. Use forward migrations for
   corrections. The research SQL diagnostic is a draft.
3. **Isolate whole-series deletion.** The second run measured about
   12.60 s for an Activity series versus 0.286 s for an Event series.
   Compare each entity with its own matched control. Hold occurrence count,
   materialized graph, protected history and scope constant. Separate
   per-root work from lock contention. Verify retained and deleted records,
   no resurrection after checkpoint, rollback on refusal, replay of the
   same operation, independent readback and reload. Keep serialization,
   authorization, revision checks and atomicity intact.
4. **Exercise load and longevity.** Start with empty and typical calendars.
   Suggested density steps are 100, 1,000 and 10,000 historical items.
   Record how many are actually visible. Add multiple 730-occurrence
   series, 100 planned Sessions, many Objectives and mixed Agenda, Area
   and interval data. Vary one factor at a time before combining them.
   Include slow networks, extended use, multiple tabs and concurrent
   owners with isolated fixtures. Report resource growth and recovery
   after load. These are proposed workloads, not product limits.

**Exit evidence.** Replay all six [reference journeys](#reproduce-the-timeline-measurements)
on comparable builds and report each separately. Include first and repeat
Home visits, day content, direct and rail Inspector access, Create/Edit,
move, Session and Objective actions, series acceptance and deletion. Label
extra probes and load scenarios separately. Show baseline, candidate,
sample counts, variability, missing observations, cost shifts, regressions
and a keep/revise/reject decision. Preserve evidence of unchanged facts,
permissions, refusals, replay and reload. No aggregate speedup can hide a
broken journey. Review the report and unresolved risks with the owner
before closing B15.3. Transfer security, recovery and operational items to
B15.4 and exact same-candidate verification to B15.5.

#### Recording progress and resuming safely

Keep the [ledger](timeline-temporal-operational-map.md) as the dated
record. For each intervention include the following.

- Base and candidate SHA, worktree fingerprint, environment, data shape,
  command, observer version, output location and any sampling gaps.
- Journey, finding ID, supporting research IDs, contract owner, suspected
  cause, alternatives considered, decision and reversal procedure.
- Before/after numbers with units and denominators, test results by
  boundary, failure or refusal evidence and remaining uncertainty.
- Exact next action, pending owner decision or local run, and the criterion
  for closing the current package.

Refresh the existing branch handoff at a meaningful checkpoint. A returning
chat should check the remote tip, consult the newest ledger entry and
resume the first unfinished check. If another chat advanced the branch,
compare the intervening diff and reconcile the evidence before editing.
Keep long-lived rules in their owning documents. Avoid duplicate plans,
runners and unreviewed changes to generated files.

### B15.4 — Review security, operations and reliability

**Owner direction, 2026-12-16.** Prioritize the existing Timeline workflows.
Keep series confirmation open on uncertain delivery, explain the uncertainty
and allow an explicit retry of the same reviewed command. Never automatically
submit a changed draft. Preserve the explicit logout return to Access.
Defer the broader login, profile, account replacement and expiry work to
Access. Keep those risks visible. Review further performance techniques
after this pass. See [local evidence](timeline-temporal-operational-map.md#b154-timeline-reliability).

Review authorization, owner isolation, error handling, dependencies, secrets
and supply-chain risks. Verify Docker cleanup, CI and test stability,
recovery, tracing, metrics and actionable Grafana alerts. Prioritize issues
by severity, verify fixes and record unresolved risks. Discuss external
services and configuration changes separately with the owner.

Carry A06–A08, A14–A15, A23, A26 and A29 forward. Exercise explicit
logout in a second tab while Home stays mounted, modal focus and
dismissal conflicts, and write responses lost
after commit. For series acceptance compare retry of unchanged intent,
a changed draft and a concurrent edit. Verify owner isolation, receipts,
revision checks, recovery and redacted diagnostics independently. Preserve
the distinction between pending presentation and an accepted write.
Record the reproducer, risk, remediation, verification and outstanding
decision for each confirmed issue before qualification.

### Second performance pass before B15.5

The owner asked for another optimization cycle on existing Timeline
workflows before qualification. Use the original six journeys, the
[supplement](../architecture/engineering-research/timeline-supplement-2026-12-16.md)
and [local evidence](timeline-temporal-operational-map.md#second-performance-pass).
Judge changes by user-visible latency, requests, database work and
correctness on equivalent data. Preserve current UI and domain contracts.
The [Edit and Session comparison](timeline-temporal-operational-map.md#edit-and-session-lists)
adds a bounded authenticated read. Preserve the existing single reads for
Inspector and Edit. Keep both generated operations and coverage of the
shared Session response in the full qualification inventory.

1. Reduce repeated work in the Inspector, Session reads, review queue
   and recurring checkpoints. Check rollback, replay, ownership, local
   dates and both Activity and Event scopes.
2. Measure remaining slow Edit, Create, confirmation and deletion paths
   separately. Identify the lock holder and time spent inside the
   transaction before changing scheduling. Retain serial admission.
3. Repeat with comparable source counts and occupied windows. Check
   large calendars and long sessions, distinguish missing frames from
   measured latency and report regressions alongside improvements.
   Revisit open B15.4 findings before qualification.

### Third performance pass before B15.5

The owner requested another pass on series saves, Session controls,
Home, Inspector and review traffic. Compare with the last two reports at
198 and retain the [local measurements](timeline-temporal-operational-map.md#series-saves-and-session-controls).
Check replay, protected exceptions and the fully resolved and civil-time
paths. Preserve a fresh read per mounted control. Separate command HTTP
latency from the wait for the next available control. Check long Session
histories and occupied calendars before expanding any cache lifetime.
Keep B15.5 and the full pre-main gate separate.

### Fourth performance pass before B15.5

The owner prioritizes responsive calendar cards, Session controls,
edits, Objectives and Life Area colors. Other products illustrate the
desired experience. Compare Dante with its own previous measurements.
Check both the cost of the scheduled read on dense windows and the
browser journeys. Preserve same-day and overnight items, all five
placement forms, recurring exceptions, multi-interval Activities, panel
links and current color revisions. Keep the full organization read for
Home. See [measurements and remaining checks](timeline-temporal-operational-map.md#calendar-windows-and-life-area-colors).

### Fifth performance pass before B15.5

The owner prioritizes continuous Timeline and Day. Week stays deferred.
Exercise both with the same recurring Activity, Event, Life Area color,
main Session control and single-day Objective. Bound repeated plan scans
and cancel discarded Event card reads. Compare scrolling separately from
the six journeys. Separate Activity and Event Edit, and keep fresh reads
for edits and authorization. See [measurements and remaining checks](timeline-temporal-operational-map.md#continuous-timeline-and-day).

### Sixth performance pass before B15.5

The final optimization cycle covers Activity Edit, redundant card reads
and scrolling on a populated Timeline and Day. Check origin changes,
denial, main versus planned non-performance, current Session commands,
Area colors, Objectives, date transitions and recurring edits. Keep
separate Activity and Event measurements and retain slow observations.
See [local results](timeline-temporal-operational-map.md#activity-edit-and-populated-calendars).
Review the remaining B15.4 findings before the full qualification gate.

### B15.5 — Qualify one final candidate

**2026-12-18. Local scope complete.** The [closing run](timeline-temporal-operational-map.md#b155-local-closure)
verified all 24 non-browser groups on `556e8a8d1`. The 14 browser blocks
and focused corrections retain their original evidence. No new browser
run, full field audit or owner acceptance. Keep the full qualification
criteria below as the reference. Integration remains pending.

**Historical sequence, 2026-12-16.** The [24 non-browser groups](timeline-temporal-operational-map.md#b155-local-non-browser-checks)
passed locally. Do not start GitHub Actions or hosted CI.
Review one block at a time, starting with the [Session panel](timeline-temporal-operational-map.md#b155-session-panel-and-first-home).
On 2026-12-17 the owner tried an early Chromium run of block 10,
then restored the one-block-at-a-time sequence. Do not start the
next block early. Keep measurements isolated.
The [Timeline interaction block](timeline-temporal-operational-map.md#b155-timeline-controls-and-visible-scrolling)
covers controls, hardening, interactions and the authenticated 33-card
calendar in Chromium, Firefox and WebKit. The owner deferred the Firefox
desktop comparison. [Activity, Schedule and Event journeys](timeline-temporal-operational-map.md#b155-activity-schedule-and-event-journeys)
cover unplaced Activities, placement changes, Undo, Event date spans and
confirmed deletion on all three engines.
[Life Areas and default names](timeline-temporal-operational-map.md#b155-life-areas-and-default-names)
complete block 4. Use the [browser ledger](timeline-temporal-operational-map.md#b155-timeline-browser-progress)
to track the 187 scenarios introduced on this branch across three engines.
[Draft Vault](timeline-temporal-operational-map.md#b155-draft-vault-lifecycle)
completes block 5. [All-day, Home and runtime](timeline-temporal-operational-map.md#b155-all-day-home-and-runtime)
completes block 6, including a UI-only renewal check per engine.
[Session recording and review](timeline-temporal-operational-map.md#b155-session-recording-editor)
complete block 7. [Objective recording](timeline-temporal-operational-map.md#b155-objective-recording)
completes block 8 after fixing rapid edits against an outdated result.
[User lifecycle and stateful runtime](timeline-temporal-operational-map.md#b155-user-lifecycle-and-stateful-runtime)
complete block 9. [Activity personas](timeline-temporal-operational-map.md#b155-activity-personas)
complete block 10. [Event personas](timeline-temporal-operational-map.md#b155-event-personas)
complete block 11. [Recurring Activities](timeline-temporal-operational-map.md#b155-recurring-activities)
complete block 12. [Recurring Events](timeline-temporal-operational-map.md#b155-recurring-events)
complete block 13. [Converted series](timeline-temporal-operational-map.md#b155-converted-series)
complete block 14. The local browser review covered 561/561 ordinary
executions across multiple revisions. The owner closed this campaign
and excluded another full E2E run. The [targeted review](timeline-temporal-operational-map.md#b155-targeted-review)
completed phase 1 in isolation. [Focused corrections](timeline-temporal-operational-map.md#b155-focused-corrections)
cover Inspector reads, press stability and series deletion in phase 2.
The [residual review](timeline-temporal-operational-map.md#b155-residual-review-closure)
closed individual checks and reduced reads in the review rail and closing
Inspector. Keep diagnostics separate from the ledger. The full
qualification reference below remains unfulfilled.
Defer Grafana. See [dependency review and candidate scope](timeline-temporal-operational-map.md#b154-bounded-closure-and-b155-candidate).

Reconcile documentation, migrations and catalog. Regenerate OpenAPI and
the typed client from source, verify determinism and include any required
artifacts before fixing the candidate SHA. Follow the [testing standard](../development/testing-standard.md)
for the full current inventory. The owner runs static checks, normal tests,
PostgreSQL integration and all browser groups in WSL. Record revision,
worktree fingerprint, environment, commands, results and evidence locations.
Repeat performance and stability checks and the owner's real-app review.
Requalify after source or test changes. Focused passes on different revisions
remain separate evidence.

Use `bash tooling/verify-all-current-tests-local.sh` as the full reference
under the testing standard. Verify exact case selection and skip reasons
against actual collection, including real-stack groups. Reconcile generated
drift, migration and data-bearing upgrade proof, ACLs and live catalog
with the Dictionary. Include supported field parity across creation, edits
and series scopes, duplication, Move and readback. The [B15.2 carry-over](../ROADMAP.md#b152-reconciliation-closure-and-remaining-obligations)
lists protected cases. Record open defects and coverage gaps before any
release decision.

### B15.6 — Close and integrate

**Documentation and cleanup only, 2026-12-18.** The [current ledger](timeline-temporal-operational-map.md#b156-documentation-and-cleanup)
links component behavior, all 212 Temporal operations, validation evidence
and residual limits. Pause before synchronization, PR or integration.
The remaining procedure below is conditional on the owner resolving
local-only execution versus required hosted checks.

Resolve release blockers with the owner. Preserve durable evidence, retire
temporary handoffs from active navigation and reconcile the branch against
current protected main. Follow the [integration procedure](../development/branching-and-environments.md)
for the pull request, required CI, merge and post-merge verification.
Update integrated status after checking the merged tree and main checks.
Start the next workstream from verified main.

## Earlier plans and evidence

**Historical commands notice (2026-12-15):** the 14 obsolete B14/October
local runners have been retired following the owner reverse-reference
check. Dated instructions below describe their original checkpoints;
do not execute or restore those publishers for current qualification.
See the [retirement inventory](timeline-temporal-operational-b15-audit-register.md)
and [current test standard](../development/testing-standard.md).

The B15 plan above supersedes earlier scheduling instructions. Dated results
and diagnostic leads below retain their original scope.

## 2026-11-17 — Create/Edit parity follow-up

The approved timing section now applies to advanced Event Create, ordinary
Event Edit and the Event recurring editor as well as the corresponding
Activity paths. The shared Area section also spans the Event recurring
editor. Focused Web checks passed in scratch; compare real-app geometry,
type sizes and control behavior across ordinary, selected-instance, following
and protected-from-next edit before accepting visual parity. The full 142-case
E2E run remains deferred by the owner.

## 2026-11-17 — Area and typography visual review

The owner approved a bordered Area section in advanced Create and the Edit
variants, using the existing color/selection controls, and a readable shared
scale for type choices, footer actions, inputs and section headings. The
visible Life Area name becomes “Area”; canonical/API/DB identifiers remain
unchanged. Focused frontend checks pass in scratch; a broader Web run found
one stale fixture response, corrected and rechecked 13/13. Owner-local
real-app review must qualify the layout. The full E2E inventory stays deferred.

## CURRENT 2026-11-17 — Chromium E2E, real-app review, and whole-vertical hardening

**Owner decision, 2026-11-17:** 39/39 legacy Chromium passed in 372.16 seconds;
all 103 V2 cases were observed green in separate runs. The owner defers the
expensive 142-case same-SHA run and proceeds to a manual product/layout review.
This is sufficient to continue the current review, **not** a single-run E2E
acceptance claim. The first approved layout pass standardizes full-width,
editable time-zone controls and a configurable Create/Edit text/action scale.
The owner's subsequent visual review approved one bordered Activity timing
section, a compact shared time-zone menu and aligned, numbered Activity
intervals. Focused Web checks passed in scratch; owner-local real-app visual
acceptance of this later layout is pending. The unfiltered Chromium inventory
can be revisited after changes
stabilize.

This dated plan supersedes older `CURRENT`/ `NEXT` pointers below for the active candidate. Historical gates remain historical evidence. The user approves product behavior and any UI changes before implementation; this section schedules reviews, not new product semantics.

**Current phase:** B14 + B07 consolidation has expanded across the Temporal vertical. The E2E and real-app checks qualify this broad candidate; B15 whole-vertical closure remains open until its separate acceptance gates.

1. **Complete Chromium inventory deferred by the owner.** The 142 cases comprise 39 legacy, 40 V2-P1, 40 V2-P2, 21 V2-P3 and 2 V2 runtime. The corrected Life Area case passed focused browser verification and the subsequent legacy inventory passed 39/39; the 103 V2 cases were green in separate runs. There is no same-SHA 142-case acceptance report. Preserve the separate evidence and revisit the unfiltered inventory after the manual layout/product pass; do not combine these results into a fictitious global PASS.
2. **Owner's real-world Timeline journey.** Exercise creation, recurrence, local and following edits, duplication, deletion, Sessions, Objectives and persistence in the running app. Record actual behavior and screenshots. Correct confirmed functional defects with focused PostgreSQL/API/Web regressions and recheck affected E2E cases. Do not infer visual or untested behavior from a green browser gate.
3. **User-directed UI refinement.** Review popup layout, copy, typography, sizes, positions, Timeline card density, responsive geometry, keyboard and accessibility with the owner. Define each product change with the owner before editing controls, labels, dimensions, positions or flows; verify it visually and with focused tests.
4. **Whole-vertical code and architecture review.** Trace call orchestration, ownership/authz, transaction boundaries, concurrency and idempotency across UI, API and PostgreSQL. Review duplication, stale reads, retries, cancellation and series/edit/delete interactions. Refactor only concrete findings with behavior-preserving tests and measured outcomes.
5. **Performance and bottleneck investigation.** Distinguish test-harness cost from product latency using per-case HTTP timings, backend spans, PostgreSQL query plans/locks/connection-pool telemetry and resource usage under sustained multi-user load. Existing diagnostic leads: a P3-E08 Timeline GET took about 20.5s and the follow-up read remained pending in a shared-stack run, while E08 passed in isolation; P2-E17 lost its editor under load; P2-E20 reached the 300s journey limit near the end of a long stack; an earlier run reported roughly 1,687 Session-related requests. Reproduce and classify each lead, add fast API/PostgreSQL regressions where possible, establish realistic latency/load budgets and verify the long run after a fix. Do not merely raise timeouts or treat split-run passes as proof of production capacity.
6. **DevOps and security review.** Audit disposable Docker stack/volume cleanup, E2E sharding, CI gates, observability, backup/recovery procedures, dependency updates and secrets. Assess GitHub security features and DeepSource/SonarQube for fit, coverage and cost before enabling a service; inspect auth/session, owner isolation, API authorization, dependencies and supply-chain findings. Track findings by severity and verify each remediation. No vendor choice or external integration is authorized by this planning entry.

After these reviews, reconcile Domain/Logical/Physical/Dictionary/API/UI documentation and run the repository's applicable whole-vertical gates before claiming B15 closure.


## CURRENT 2026-10-12 — Repair real-app regressions; recurring edit still open

The user's screenshots supersede the previous technical-green status as product evidence. A focused source candidate repairs Session Play after edit, missing quantity-target feedback, untimed planned Sessions in recurring Activity Create, minute alignment and scroll/date feedback. It needs the single affected local gate in `tooling/verify-b14-oct12-regressions-local.sh` and a real-app walkthrough. The read-only `Ripeti · Mai` in existing Activity Edit is a separate vertical capability: establish and bind a recurring Routine to the existing Activity with preserved history and owner/CAS semantics before exposing editing controls. Do not copy the Activity as a workaround.

## CURRENT 2026-10-11 — Generated client published; real-app acceptance next

The user pushed both generated API files at `72735407` after the green cumulative `_142` technical gate. Inspect the real application for Play on the correct Activity interval, stable card width when starting, actual time/readable card size on Stop, non-overlapping cards, and past Activity/Objective items in `Da verificare`. Keep history locks/corrections and past Event/Activity authoring as separate open product work.

## CURRENT 2026-10-11 — `_142` technical gate green, visual acceptance open

The user's complete local gate had 19/20 PostgreSQL tests passing plus green syntax, Ruff, Python unit, generated client check, API/Web typecheck, Web lint, Vitest and browser. The one stale completed-stage assertion was corrected at `f497cb0b`; user-local targeted PostgreSQL rerun passed **1 in 24.59s**. This cumulatively verifies `_142` migration and exact catalog, not the new visual behavior in the running app. Next: publish the two generated API files from the user's WSL worktree, then inspect Play, card size/actual time on Stop and the past review rail in the real app. Historical locks/corrections and past authoring remain open.

## CURRENT 2026-10-11 — Regression repair and past review candidate

The previous visual-only fix regressed Play and width: card controls treated any ended main Session on an Activity as the ended Session for every interval, while card geometry changed without rebuilding the day mapper. This candidate scopes the inline history to the Session refs projected on that card, rebuilds the adaptive time scale and day offsets from actual bounds, keeps a 94px minimum for short real Sessions, and shows real time prominently with planned time alongside. Forward migration `_142` extends the owner-only derived review queue to past Activity intervals with no Session: pending Objective review always appears; Reality review appears only under explicit `review_on_end` or `auto_confirm_outcome` policy, with manual Session recording or an explicit occurred/not-occurred decision. No elapsed plan is asserted as reality. The cumulative technical gate is green; real-app acceptance remains open. Historical protection/correction remains open.

## CURRENT 2026-10-11 — Timeline collision and stopped-control follow-up

Candidate UI/desk repair: lane assignment uses final painted card bounds; an early ended planned Session is suppressed by Schedule identity in the desk; card/Inspector controls no longer show implicit Play when their subject has a concluded Session. Workspace checks passed (16 Python unit tests, 25 Web tests, Web typecheck and Ruff). Real-app visual acceptance and a PostgreSQL-level repeat-start/history-protection contract remain open. See the live map and `timeline-session-history-protection-and-past-authoring-proposal-2026-10-11.md`; no B14/B15 completion is claimed. The approved `_141` gate below remains its own evidence.

## CURRENT VERIFIED FRONTIER — B14 live Session + Home workspace (2026-10-10)

**Technical gate GREEN for source through `b71bf532` / Alembic `20261010_141`, based on successive user-executed WSL checks; real-app visual/product acceptance remains OPEN.** The initial full gate passed PY_SYNTAX, PY_UNIT, GENERATE, GENERATED_CHECK, API_TYPECHECK, VITEST and BROWSER. The first repair completed **14 functional PostgreSQL tests**. The subsequent targeted repair passed RUFF, WEB_TYPECHECK, WEB_LINT and VITEST_CHANGED, plus **7 of 8 PostgreSQL catalog checks**. The sole remaining `test_current_database_cross_representation_is_exact` was corrected to the live exact topology and the user then ran it: **1 passed in 6.75s**. Current catalog topology is **238 tables | 5 views | 228 routines | 103 triggers | 486 indexes | 421 foreign keys | 596 CHECK**. These are cumulative local evidence, **not a fresh full-suite rerun on one commit**, and GitHub CI was not used.

**API ARTIFACTS PUBLISHED:** user committed and pushed all **14 generated OpenAPI/Orval files** (3 modified, 11 new; 1,419 insertions) to this branch in commit **`a9a8353a`**, with `[skip ci]`; the reported worktree is clean. No regeneration, CI or further automatic gates are needed for unchanged source. **IMMEDIATE NEXT:** start the usual authorized local app stack with `export DANTE_E2E_CONTROL_ID=temporal-b08-d-usertest` and `uv run --project apps/backend python tooling/run-access-auth-stack.py`, then manually accept: independent planned child Play with main disabled, main Pause/Stop cascade and independent child Resume, five-minute Session desk/right-edge placement, Stop retiring operational rows, three Home rail tabs, bounded truthful Conclusi/Da verificare, persistent Objective draft and explicit ✓ Conferma both in Home and Inspector, mobile behavior. **Do not close B14/B15 until the actual app is accepted.** All older red-gate paragraphs below are dated historical diagnostic evidence, not current action items.

## B14 WORKSPACE — ultimo gate locale e fix catalogo (2026-10-10)

**Stato: una sola verifica PostgreSQL ancora aperta.** Ultimo gate WSL sul commit `6612db6b`: `RUFF=0`, `WEB_TYPECHECK=0`, `WEB_LINT=0`, `VITEST_CHANGED=0`; `POSTGRES_CATALOG=1` con **7 passed, 1 failed**. Il test `test_current_database_cross_representation_is_exact` conteneva ancora tre literal obsoleti per `scope.json`: `physical_indexes=484`, `foreign_keys=420`, `check_constraints=593`. Il catalogo migrato e lo scope corrente concordano invece su **486/421/596**, con topology `238|5|228|103|486|421|596|0|0|0`. Il test ora verifica tutti e tre i numeri effettivi e non modifica schema né migrazioni. **Fix pubblicato, verifica ancora NON eseguita dall'utente.** Ripetere soltanto `cd apps/backend && uv run --locked pytest -q --no-cov -m postgres tests/integration/database/test_database_current_catalog.py::test_current_database_cross_representation_is_exact` dopo `git pull --ff-only origin feature/timeline-temporal-operational`. Tutti gli altri gate precedentemente verdi vanno conservati, non ripetuti. Conservare i **14 artefatti OpenAPI/Orval locali** fino al gate verde; successivamente pubblicarli, poi accettazione UI reale di Sessioni interne, tre viste e conferma Obiettivi. Niente CI/reset/clean.

## LATEST B14 WORKSPACE REPAIR EVIDENCE — user-local 2026-10-10 21:45 +02

The user's second targeted WSL repair gate at prior head `2552cb64` reported **RUFF=1, POSTGRES=1 (14 passed/2 failed), WEB_TYPECHECK=2, WEB_LINT=1, VITEST_CHANGED=1**. Both PostgreSQL failures were *only* exact database catalog assertions expecting **485** indexes where live PostgreSQL has **486**: the new `temporal_objective_input_draft` has **one primary-key index plus one owner lookup index**. The functional PostgreSQL suite (including staged/confirmed Objectives, owner isolation, independent planned Sessions and ended history) had **14 passes**. Web typecheck/Vitest were blocked by a stray closing parenthesis in `objective-controls.test.tsx`; ESLint found unsafe `String(assessment)`; Ruff found one `B023` closure capture and a blank line.

**Corrections have been saved to the same branch**: pass Activity identity explicitly into the stopped-session helper; normalize Ruff spacing; remove the extra test parenthesis; narrow the Objective draft parser's assessment type checks; reconcile Dictionary scope, catalog assertion, and current DB/roadmap/map/handoff text to **238|5|228|103|486|421|596**. The remaining user-local gate script `tooling/verify-b14-session-home-workspace-repair-local.sh` now runs the *catalog-only* PostgreSQL tests plus Ruff, Web typecheck, Web lint and changed Vitest, preserving the already green 14 functional PostgreSQL cases, API generation/check/client typecheck and browser. **These newest commits have not been user-locally verified yet.** Preserve all generated OpenAPI/Orval artifacts, no CI, reset, clean, or further API generation before green.

## B14 WORKSPACE REPAIR — 2026-10-10 (real user gate)

User pulled `63400e9b` and ran `tooling/verify-b14-session-home-workspace-local.sh`. **PASS** PY_SYNTAX, PY_UNIT, GENERATE, GENERATED_CHECK, API_TYPECHECK, VITEST, BROWSER. **RED** RUFF (imports/unused pytest), POSTGRES (migration `_139` raw `%ROWTYPE` incorrectly treated as psycopg3 placeholder; 16 fixtures blocked, not independent failures), WEB_TYPECHECK (array indexing could return undefined), WEB_LINT (typed mocks, redundant casts, React set-state-in-effect/memoization). GitHub repairs have been published for driver escaping, Ruff imports, strict TS, React draft input sync and typed mocks. **No new user-local proof yet; PostgreSQL `_139`–`_141` downstream remains unverified.** Next: `git pull --ff-only origin feature/timeline-temporal-operational` then **only** `bash tooling/verify-b14-session-home-workspace-repair-local.sh` (five checks: Ruff, full affected PostgreSQL, Web typecheck/lint and changed Vitest). No regeneration or prior-green browser rerun. Preserve all locally generated OpenAPI/Orval artifacts; no reset/clean/CI.

## CURRENT — B14 integrated Session + three-view Home workspace (2026-10-10)

**User approved complete feature; implementation CANDIDATE SAVED; user-local gate NOT YET RUN.** Accepted Domain contract: docs/domain/decisions/activity-session-live-timeline-v1.md §8 (optional main clock, independently planned internal Sessions, three-view Context Rail, persist Objective input before explicit confirmation). Candidate migration head: **20261010_141**; expected topology: **238 tables | 5 views | 228 routines | 103 triggers | 486 indexes | 421 FKs | 596 CHECK**. _139 adds owner-scoped persistent Objective input and atomic canonical confirmation; _140 adds bounded owner-only finished-work/objective queries; _141 provides trusted planned Session admission with disabled generic main capture. UI: right-edge Session desk, Stop row retirement, Conclusi / Da verificare / Obiettivi, shared Inspector/rail Objective ✓ Conferma. **New code has NOT passed local gate.** One consolidated local gate is tooling/verify-b14-session-home-workspace-local.sh; no CI. Earlier 7/7 PASS applies only to _138, not _139–_141. API client regeneration/publication and real-app user acceptance remain OPEN.

## CURRENT REAL-APP FOLLOW-UP — 2026-10-10, Session desk + Home rail

**User visual acceptance uncovered new defects after the 7/7 green technical gate:** the floating desk was anchored to the toolbar icon instead of the inner-right Timeline boundary; after Stop its row returned to `Pronta`; and Activity planned child Sessions were absent when the parent Activity did not have `live` capture enabled. The narrow `Da verificare` rail did not list every ended Session because the canonical B10 `resolution-queue` only returns governed `reconciliation_open`, `realization_review` and `objective_review` work.

**Saved fixes in progress (not yet gate-proven):** split desk icon from right-edge Timeline panel host, suppress stopped rows after fresh PostgreSQL read and optimistic command success, update responsive/browser/PostgreSQL tests, add `tooling/verify-b14-session-desk-realapp-fixes-local.sh`. **Still open by design:** internal Session activation without enabled main capture is a *separate execution-policy/schema concern*; do not bypass canonical policy to make a row appear. Context Rail three-view reorganization + two-step Objective confirmation are a **proposal**, not implemented or approved: `docs/workstreams/timeline-context-rail-three-views-proposal-2026-10-10.md`. Await product decision and user-local targeted gate. Prior `8097918d` 7/7 green gate remains valid evidence for that earlier candidate; it does not prove this new code.

## CURRENT: B14 live Session desk and reality-driven Timeline (2026-10-10)

**Status: B14 live Session TECHNICAL GATE GREEN — REAL APP ACCEPTANCE PENDING.** The user's 2026-10-10 WSL repair gate on `8097918d` reported `PY_SYNTAX=0 RUFF=0 POSTGRES=0 WEB_TYPECHECK=0 WEB_LINT=0 VITEST=0 BROWSER=0`. Prior full-gate PY_UNIT, GENERATE, GENERATED_CHECK and API_TYPECHECK were green; repair gate explicitly covered its failed components. Verified source migration frontier `20261010_138` (UUIDv7 cascading Session state + Stop of paused sessions). Precise evidence: `docs/workstreams/timeline-session-live-local-gate-2026-10-10.md`. **Seven locally generated Session panel API/Orval files remain unpublished; preserve and publish exactly those files.** The next product gate is real authorized-app Timeline behavior, not another full test rerun. Approved semantics: `docs/domain/decisions/activity-session-live-timeline-v1.md`. Historic _135/U6/M5/Bozze gates remain distinct; **do not close B14/B15 until real-app user acceptance.** No CI.

- **Status:** CURRENT EXECUTION ROADMAP — U6 continuation reconciled 2026-10-03
- **Branch/workstream:** `feature/timeline-temporal-operational`
- **Vertical boundary:** Home `+` creation/configuration → canonical temporal truth → Timeline projection/actions → bounded lifecycle completion
- **Completed functional frontier:** B12 ✅ CLOSED / qualified user-reported B12-D acceptance 2026-09-30
- **Current block:** B14 + B07 live Session desk and single-card reality projection (user-local gate pending)
- **Historical U6 checkpoint (2026-10-03):** CANDIDATE at `_103`. The user's real-app screenshots triggered Advanced Create layout and language corrections plus a canonical name for future planned Session rows. The `_102` PostgreSQL/catalog gate passed 9 tests and the atomic B08 minimum test passed (1); `_103` PostgreSQL/catalog proof and corrected real-app acceptance remain pending. See `timeline-temporal-operational-b14-u6-candidate-2026-10-02.md`.
- **Activity intervals (2026-10-05):** Branch candidate `_106` separates occupied Activity intervals (`interval`) from future planned Sessions (`planned`), replaces `Unica / Suddivisa` with `+ Aggiungi intervallo`, and projects each Activity interval as a separate Timeline card. Current semantics: `docs/domain/decisions/activity-intervals-and-sessions-v2.md`. Local migration/build/visual proof remains open; no PASS claimed.
- **Current gate:** B12-D and B12 closed on qualified user-reported acceptance; B14/B07 is a live user-directed implementation cycle
- **B14/B07 working ledger:** `docs/workstreams/timeline-temporal-operational-b14-ui-consolidation-2026-09-30.md`
- **B12 block scope:** `docs/workstreams/timeline-temporal-operational-b12-scope-2026-09-29.md`
- **B12-A scope proposal:** `docs/workstreams/timeline-temporal-operational-b12-a-scope-2026-09-29.md`
- **B12-A closure:** `docs/workstreams/timeline-temporal-operational-validation.md#b12-a`
- **B12-B scope proposal:** `docs/workstreams/timeline-temporal-operational-b12-b-scope-2026-09-29.md`
- **B12-B closure:** `docs/workstreams/timeline-temporal-operational-validation.md#b12-b`
- **B12-C approved scope:** `docs/workstreams/timeline-temporal-operational-b12-c-scope-2026-09-29.md`
- **B12-C closure evidence:** `docs/workstreams/timeline-temporal-operational-validation.md#b12-c`
- **B12-D approved scope:** `docs/workstreams/timeline-temporal-operational-b12-d-scope-2026-09-29.md`
- **B12-D implementation checkpoint:** `docs/workstreams/timeline-temporal-operational-b12-d-implementation-2026-09-29.md`
- **B12-D local gate:** `docs/workstreams/timeline-temporal-operational-b12-d-gate-2026-09-29.md`
- **B12 closure:** `docs/workstreams/timeline-temporal-operational-validation.md#b12`
- **B13-D scope authority:** `docs/workstreams/timeline-temporal-operational-b13-d-scope-2026-09-29.md`
- **B13-D candidate gate:** `docs/workstreams/timeline-temporal-operational-b13-d-gate-2026-09-29.md`
- **B13-D closure evidence:** `docs/workstreams/timeline-temporal-operational-validation.md#b13-d`
- **B13-C scope authority:** `docs/workstreams/timeline-temporal-operational-b13-c-scope-2026-09-29.md`
- **B13-C closure evidence:** `docs/workstreams/timeline-temporal-operational-validation.md#b13-c`
- **B13-B scope authority:** `docs/workstreams/timeline-temporal-operational-b13-b-scope-2026-09-28.md`
- **B13-B closure evidence:** `docs/workstreams/timeline-temporal-operational-validation.md#b13-b`
- **B13-A scope authority:** `docs/workstreams/timeline-temporal-operational-b13-a-scope-2026-09-28.md`
- **B13-A closure evidence:** `docs/workstreams/timeline-temporal-operational-validation.md#b13-a`
- **Current persistence source frontier:** B12-C / Alembic `20260929_93` (focused local proof)
- **Reported current catalog topology:** `_93` / `196|5|155|100|397|344|497|0|0|0` (focused local gate)
- **B10-D closure evidence:** `docs/workstreams/timeline-temporal-operational-validation.md#b10-d`
- **B10-E closure evidence:** `docs/workstreams/timeline-temporal-operational-validation.md#b10-e`
- **B11 closure evidence:** `docs/workstreams/timeline-temporal-operational-validation.md#b11`
- **UI consolidation:** B07 runs within the active B14 user-guided cycle
- **Live execution ledger:** `docs/workstreams/timeline-temporal-operational-map.md`
- **Validation evidence:** `docs/workstreams/timeline-temporal-operational-validation.md`

This document is the sequencing authority for the remaining Timeline / Temporal-Operational work.

---

# 0. Execution discipline

Every functional block closes vertically:

```text
current Product / Domain / Logical / Physical authority
→ persistence / Alembic / Dictionary when required
→ backend / application
→ HTTP API / OpenAPI when public
→ generated API client when public
→ frontend / real product surface when part of the block
→ local automated proof
→ documentation reconciliation
→ only then advance
```

The user runs local tests. Do not use GitHub Actions/CI unless explicitly authorized.

Published migrations are immutable. Generated API-client artifacts come only from repository generation tooling and are never hand edited.

Permanent boundaries:

```text
Domain != Logical != Physical != API DTO != frontend ViewModel
projection != canonical truth
planned/intended != happened
Activity != Event != Routine
Routine != Recurrence != Occurrence
Occurrence != Schedule
Schedule != Session != Actual
Session != Actual != Outcome
Actual != Outcome != Confirmation
Confirmation != Authority / Verification / Decision
Reconciliation != universal truth
Expected outcome != Outcome
Responsibility != Participation
Person != Account
Step != Activity
Plan != Activity
Dependency != hierarchy
ordering != dependency
decomposition != execution precedence
proposal != accepted effect
current accepted state != latest row
MaterialState payload != mutable runtime record
idempotency key != Domain identity
Undo != history rewind
editable Create intent != canonical persistence
```

---

# 1. Active execution order

Historical block identifiers are preserved. Execution order is intentionally non-numeric where dependencies require it.

```text
B00 Real Data Spine                              ✅ CLOSED / PROVEN
B01 Activity Core                                ✅ CLOSED / PROVEN
B02 Schedule Core                                ✅ CLOSED / PROVEN
B03 Event Core                                   ✅ CLOSED / PROVEN
PRE-B04 DB/API GOVERNANCE                        ✅ CLOSED / FROZEN
B04 Temporal Constraints + Movement Policy       ✅ CLOSED / PROVEN
B05 Product Organization                         ✅ CLOSED / PROVEN
B06 Routine / Recurrence / Occurrence Baseline   ✅ CLOSED / PROVEN
B08 Session Runtime                              ✅ CLOSED / USER-REPORTED 2026-09-24
B09 Responsibility / Participation               ✅ CLOSED / USER-REPORTED 2026-09-25

B10 Actual / Outcome / Confirmation / Resolution ✅ CLOSED 2026-09-26
  B10-A Actual / realization core                 ✅ CLOSED / PROVEN 2026-09-25
  B10-B Outcome                                   ✅ CLOSED / PROVEN 2026-09-25
  B10-C Confirmation                              ✅ CLOSED / PROVEN 2026-09-26
  B10-D Reconciliation / resolution workflow      ✅ CLOSED / PROVEN 2026-09-26
  B10-E Final integration + acceptance            ✅ CLOSED / USER-REPORTED ACCEPTANCE 2026-09-26

B11 Advanced Recurrence / Conditional / Reminder ✅ CLOSED / USER-REPORTED ACCEPTANCE 2026-09-28
  B11-A Advanced Recurrence                       ✅ CLOSED / PROVEN (user-run local gates)
  B11-B Conditional Temporal Behavior             ✅ CLOSED / PROVEN (focused and `_86` catalog gates)
  B11-C Schedule-relative personal Reminder       ✅ CLOSED / PROVEN (focused and `_86` catalog gates)
  B11-D Whole-block integration gate              ✅ CLOSED / PROVEN; real-app acceptance ✅

B13 Work Structure / Decomposition / Dependencies ✅ CLOSED / USER-REPORTED ACCEPTANCE
  B13-A Work Structure Core                       ✅ CLOSED / PROVEN 2026-09-28
  B13-B Qualified Dependencies                    ✅ CLOSED / PROVEN 2026-09-29
  B13-C Execution Structure Constraints           ✅ CLOSED / PROVEN 2026-09-29
  B13-D Whole-block Integration / Proof / Acceptance ✅ CLOSED / USER-REPORTED 2026-09-29
B12 Replanning / Conflict / Solver                ✅ CLOSED / QUALIFIED USER ACCEPTANCE 2026-09-30
  B12-A Current-truth conflict diagnosis           ✅ CLOSED / PROVEN 2026-09-29
  B12-B Bounded candidate generation / solver      ✅ CLOSED / PROVEN 2026-09-29
  B12-C Review / governed admission                ✅ CLOSED / PROVEN 2026-09-29
  B12-D Integration / product acceptance           ✅ CLOSED / QUALIFIED USER ACCEPTANCE 2026-09-30
B14 + B07 Product / UI Consolidation              ◐ ACTIVE — USER-GUIDED
B15 Whole Vertical Closure                        ⬜
```

Execution sequence:

```text
B09 → B10 → B11 → B13-A → B13-B → B13-C → B13-D → B12 → B14+B07 → B15
```

B13 precedes B12 so replanning/solver logic already understands canonical work structure, dependencies and execution-structure constraints. B14 and B07 now run together so field truth, product rules and UI placement are corrected in the same user-directed delivery cycle.

---

# 2. Proven foundation through B09

B00–B06, B08 and B09 are closed. Their permanent boundaries remain active in all later work.

```text
Activity may exist without Schedule
Event != Activity
Routine != Recurrence != Occurrence
Occurrence != Schedule
Schedule is accepted-placement authority
Life Area / Tags are product organization, not Domain ownership
Person != Account != Actor
Responsibility != Participation
Session != Actual
Session END != completion
```

B09 adds typed Person/Responsibility/expected Participation behavior without collapsing Person into Account or expected Participation into Actual attendance.

---

# 3. B10 — Actual / Outcome / Confirmation / Reconciliation — CLOSED

B10 added realized/reconciled truth while preserving:

```text
planned/intended != happened
Schedule != Session != Actual
Session END != completion
Actual != Outcome != Confirmation
Confirmation != Authority / Verification / Decision
Reconciliation != universal truth
Expected outcome != Outcome
no Actual != known non-realization/failure
```

## B10-A — Actual / realization core — CLOSED / PROVEN

Closure evidence: `docs/workstreams/timeline-temporal-operational-validation.md#b10-a`.

```text
Alembic  20260925_74
Topology 159|5|115|93|305|258|435
```

```text
Session END != Actual
absence of Actual = unknown
known realization_occurred=false != absence
Session evidence != Actual identity
current accepted realization != latest row
```

## B10-B — Outcome — CLOSED / PROVEN

Closure evidence: `docs/workstreams/timeline-temporal-operational-validation.md#b10-b`.

```text
Alembic  20260925_78
Topology 163|5|119|93|317|268|440
facet: outcome.disposition
```

```text
one stable Outcome per Actual
Outcome disposition pinned to exact Actual realization MaterialState
Actual correction does not reinterpret older Outcome disposition
```

The temporary `_75` vocabulary/result identity model is superseded and must not return.

## B10-C — Confirmation — CLOSED / PROVEN

Closure evidence: `docs/workstreams/timeline-temporal-operational-validation.md#b10-c`.

```text
Alembic  20260925_79
Topology 167|5|123|93|329|279|446
facet: confirmation.attestation
```

```text
identity = (target Outcome MaterialState, confirmer Person, purpose)
0..N confirmations per exact Outcome disposition MaterialState
absence of Confirmation != false
Outcome correction does not transfer Confirmation
```

The post-closure public-contract hardening is closed: OpenAPI/generated truth includes `201` creation, `200` replay and bounded ProblemDetails failures.

## B10-D — Reconciliation / resolution workflow — CLOSED / PROVEN

Scope: `docs/workstreams/timeline-temporal-operational-b10-d-scope-2026-09-26.md`.
Closure evidence: `docs/workstreams/timeline-temporal-operational-validation.md#b10-d`.

Persistence frontier:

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

Authority boundary:

```text
Outcome owner is the only resolver in B10-D
can confirm != can resolve
resolver identity is state data
```

Evidence pins exact Confirmation attestation MaterialStates. Confirmation correction does not reinterpret older reconciliation; Outcome correction does not transfer reconciliation.

Approved contextual actions:

```text
unresolved
select
accept_multiple
defer
escalate
```

Generated client commit:

```text
cebfb557196d3fc0f412262a1d12feae9291b875
```

User-run proof:

```text
PostgreSQL/runtime/API + direct B10-C regression    4 passed in 14.94s
web typecheck                                       PASS
Confirmation + Reconciliation web controls         6 passed / 2 files
generated check                                     PASS — 345 files deterministic/current
api-client typecheck                                PASS
B10-D/B10-C/OpenAPI inventory backend gate          6 passed
```

No CI/GitHub Actions were used.

## B10-E — Final integration + acceptance — CLOSED / USER-REPORTED ACCEPTANCE

Closure evidence: `docs/workstreams/timeline-temporal-operational-validation.md#b10-e`.

B10-E integrated the chain:

```text
Session → Actual → Outcome → Confirmation → Reconciliation
```

Repository integration coverage was added in:

```text
apps/backend/tests/integration/temporal/test_b10_e_whole_block.py
apps/web/src/features/temporal/timeline-truth-inspector.test.tsx
```

The B10 truth inspector is mounted from the canonical Home timeline runtime. The user performed the requested integrated real-app walkthrough and reported the flow working, including correction boundaries and reload persistence.

The B10-E-specific automated tests were added but were not separately reported as user-run at closure time; closure therefore records B10-E precisely as `USER-REPORTED ACCEPTANCE`, while B10-A through B10-D retain their `PROVEN` classifications.

Whole B10 is now CLOSED.

---

# 4. B11 — Advanced Recurrence / Conditional / Reminder — CLOSED

B11 extends recurrence and conditional/reminder behavior without RRULE-as-ontology, fake Activity materialization or an unjustified universal Reminder owner.

The editable Create reminder intent must leave B11 either:

```text
canonically supported
truthfully handed off
or hidden until supported
```

B11-A extends the B06 elapsed recurrence baseline with completion-relative and anchor-stream-relative provenance at `_81`. The user reported the focused PostgreSQL, OpenAPI, generated-client and web gates passing; generated client checkpoint `6d4c6188`. B11-B implements the bounded `actual_realization` condition at `_82`–`_85`. Its local automated gate passed (PostgreSQL 4, OpenAPI 6, web 3, generated check 361 files, both typechecks) and its generated client is at `e79f6870`; see `timeline-temporal-operational-b11-b-proof-2026-09-27.md`.

The local PostgreSQL probe measured `_86` at `184|5|144|100|370|323|480|0|0|0`. Dictionary entries and catalog tests target `_86`. The first exact gate passed 8 tests and failed 2 on CHECK names; after their repair, both tests exposed five unregistered B10-D mappings. Commit `3fe447af` registered them, and the user-run rerun passed both exact tests. B11-B is `CLOSED / PROVEN`; see its proof checkpoint and the B11-C closure record.

B11-C is a narrow self-personal Reminder configuration on an accepted Schedule with an exact start instant; see `timeline-temporal-operational-b11-c-scope-2026-09-27.md`. `_86` persistence/backend/API was published at `9878b441`; existing-Schedule and Create web checkpoints at `9d806355` and `e9a0f760`; generated client at `d0378e17`. The focused local gate passed backend 5 and web 16 tests, generation and client/web typechecks. The `_86` probe and both exact catalog tests passed; B11-C is `CLOSED / PROVEN` with evidence in `timeline-temporal-operational-validation.md#b11-c`. Integrated real-app acceptance remains the whole-B11 gate. Delivery and generic automation remain excluded.

B11-D is the closed whole-block automated integration gate; scope is `timeline-temporal-operational-b11-d-scope-2026-09-27.md`, with closure evidence in `timeline-temporal-operational-validation.md#b11-d`. It verifies A/B/C together on one canonical chain and then runs focused regressions. The integrated real-app walkthrough is performed after D, immediately before whole-B11 closure.

The B11-D backend integration test passed its first isolated local run (`1 passed in 7.20s`); the complete gate is recorded in `timeline-temporal-operational-b11-d-gate-2026-09-27.md`. The Timeline inspector routes Routine/Event Recurrence through the selected Occurrence's source while Actual/Condition remain on the Occurrence, and Reminder retry uses its existing canonical operation contract.

The user-run full gate passed OpenAPI 7, PostgreSQL 14, deterministic generation 364, both typechecks and web 24. Ruff found one import-order error in the new B11-D test, corrected at `c685d519`; the user pulled `37ce469a` and reported the Ruff rerun passing. The first B11 real-app attempt on 2026-09-28 exposed two product defects: recurring Create allowed `Senza Life Area` through to a generic failure, and Advanced Recurrence read failed with `autobegin=False`. Both repairs were published; the final isolated B11-D PostgreSQL rerun passed (`1 passed in 6.81s`) and the user reported the restarted integrated real-app walkthrough working. B11 is CLOSED / USER-REPORTED ACCEPTANCE; see `timeline-temporal-operational-validation.md#b11`.

---

# 5. B13 — Work Structure / Decomposition / Dependencies — IN PROGRESS

B13 is now the functional frontier. Gate authority for the current slice is `docs/workstreams/timeline-temporal-operational-b13-a-scope-2026-09-28.md`.

B13 permanently distinguishes:

```text
1. INTERNAL STRUCTURE
   Step != Activity
   Plan != Activity

2. COMPOSITE WORK
   real Activities retain independent identity/lifecycle/Schedule/Session

3. DECOMPOSITION / ORDERING
   decomposition != execution precedence
   ordering != dependency

4. DEPENDENCY
   Dependency != hierarchy
```

B13 is intentionally split into four coherent gates:

## B13-A — Work Structure Core — CLOSED / PROVEN 2026-09-28

Introduce the minimum canonical Plan-owned decomposition foundation: internal structural Step semantics, optional references to real Activities, explicit ordering distinct from decomposition, accepted/current-state plus history behavior, and only the API/UI needed to prove the canonical path.

Forbidden in B13-A:

```text
generic work_item/node/edge ontology
hidden dependency semantics
auto-Schedule
solver/proposal behavior
maximum Session / merge / spacing / preparation / recovery constraints
promotion of Step to universal root identity without model authority
```

The discovery checkpoint selected flat `Plan -> Step`, normalized immutable structure revisions and explicit position. Existing Plan identity is reused; optional Activity references are same-self validated without identity collapse. OpenAPI, web/API typechecks, generated client and UI test passed locally. `_88` repaired replay and catalog naming; forward `_89` qualified the accepted-current update. The final user-run focused PostgreSQL/catalog suite passed **9 tests in 24.09s** at `_89`. See `timeline-temporal-operational-validation.md#b13-a`.

## B13-B — Qualified Dependencies — CLOSED / PROVEN 2026-09-29

Scope authority: `timeline-temporal-operational-b13-b-scope-2026-09-28.md`. Forward-only `_90` implements Plan-scoped typed Actual/Outcome prerequisites, immutable qualifier history, current binding, replay/CAS receipts and bounded cycle diagnostics. The user-run focused PostgreSQL/catalog suite passed **11 tests in 41.75s**. The earlier focused web gate passed **6 tests** and both web/API-client typechecks. Dependency remains separate from containment and Step ordering; B13-D retains the whole-block real-app acceptance. See `timeline-temporal-operational-validation.md#b13-b`.

## B13-C — Execution Structure Constraints

Closed / focused proof at `_92`. The supported Plan-contextual Step policy governs proposed planning-slice count and compatible union assessment, using the existing Activity Temporal Constraint evaluator. Spacing, preparation and recovery remain unsupported and not editable. The user-run B13-A/B/C and exact catalog suite passed **13 tests in 29.16s**; focused web, generated-client and typecheck gates passed on the published implementation. See `timeline-temporal-operational-validation.md#b13-c`. Whole-B13 real-app acceptance remains B13-D.

## B13-D — Whole-block Integration / Proof / Acceptance

Scope and gate: `timeline-temporal-operational-b13-d-scope-2026-09-29.md` and `timeline-temporal-operational-b13-d-gate-2026-09-29.md`. The new whole-block PostgreSQL test and Home panel integration test bring A/B/C into one Plan chain. The initial user-run local gate passed: generated check (383 files), both typechecks, web **12**, backend contract/unit **3**, PostgreSQL **14**, and Ruff. Acceptance preparation then exposed the UUID copy/paste Activity-link flow. The direct Activity-to-linked-Step repair was used in the real app. Screenshots confirmed linked Record/Mix Steps and an `Actual avvenuto` Record → Mix Dependency evaluated as `sconosciuta`; the user then reported “ok va chiudiamo” after receiving the full walkthrough. This is user-reported acceptance, not itemized proof of every remaining manual check. The post-repair seven-file web rerun (expected 16 tests) has not been reported; do not claim it passed. See `docs/workstreams/timeline-temporal-operational-validation.md#b13-d`. B13 is closed on that qualified evidence, and B12 is next for a separately approved scope gate.

---

# 6. B12 — Replanning / Conflict / Solver — CLOSED / QUALIFIED ACCEPTANCE

Deterministic-first replanning/conflict/solver:

```text
canonical truth + constraints/preferences + B13 dependencies
→ deterministic candidate generation / optimization
→ Proposal(s)
→ optional AI interpretation/ranking assistance
→ governed acceptance
→ canonical Schedule mutation
```

```text
proposal != accepted Schedule
preferred window != accepted Schedule
fallback policy != hidden mutation
solver UNKNOWN != INFEASIBLE
AI != scheduling authority
```

B12 may not invent work structure, dependency truth or B13 execution constraints. The block scope is `timeline-temporal-operational-b12-scope-2026-09-29.md`: B12-A current-truth diagnosis → B12-B bounded solver candidates → B12-C governed admission → B12-D whole-block acceptance. B12-A is closed / proven on the user's focused automated gate: generated 389, both typechecks, web 4, contract 1, Ruff and PostgreSQL/catalog 11 passed. See `timeline-temporal-operational-validation.md#b12-a`. The whole-chain real-app walkthrough is B12-D, before closing B12. B12-B is closed / proven on the user-run focused local gate: generated 393, both typechecks, web 3, backend 8, Ruff and PostgreSQL/catalog 11 passed in 24.63s; see `timeline-temporal-operational-validation.md#b12-b`. B12-C is closed on the reported focused local gate: generated 397, both typechecks, web 4, Ruff, backend 9 and PostgreSQL 19 passed. See `timeline-temporal-operational-validation.md#b12-c`. B12-D scope was approved; the original user-run gate passed on `75891447` (web 11, backend 9, PostgreSQL/catalog 20, generated 397, both typechecks and Ruff). The user accepted closure without an itemized post-repair real-app report; the affected automated rerun is also unreported. The qualified closure is in `timeline-temporal-operational-validation.md#b12`; proof and commands are in `timeline-temporal-operational-b12-d-implementation-2026-09-29.md` and `timeline-temporal-operational-b12-d-gate-2026-09-29.md`.

---

# 7. B14 + B07 — user-guided product and UI consolidation

The user directs the backlog while using the application. The active ledger is `timeline-temporal-operational-b14-ui-consolidation-2026-09-30.md`. Every change can include UI placement, interaction rules and the owning application/persistence work required to make it real.

For every editable field visible in Create, exactly one must be true:

```text
A. canonically persisted and behaviorally proven
B. truthful handoff to owning capability
C. explicitly presentation/read-only
D. hidden/removed until supported
```

Forbidden:

```text
editable UI value
→ collected
→ silently ignored by normal submit
```

---

# 8. B15 — Whole Vertical Closure

Final whole-vertical reconciliation across migrations/catalog/Dictionary, backend/API/client, frontend, negative invariants, local automated proof and dogfood.

B15 does not reopen closed semantic boundaries without explicit evidence.


## 2026-10-06 — B14 recurring Activity candidate update

The current branch now carries the complete recurring-Activity template candidate
for Create: Activity intervals, planned Sessions, Sub-Activities, Session
settings, outcome review, Reminder lead and explicit placement protection are
inherited per materialized Occurrence. Life Area authoring is aligned with
one-off Activity Create (none / existing / create-new), the virtual unassigned
Timeline bucket is non-authorable, Timeline organization refresh follows
authoritative checkpoint/materialization, and root start-time edits preserve
duration instead of silently manufacturing an overnight interval.

This remains **candidate / unproven** until the user-run local gate and real-app
acceptance pass. Event recurrence parity is a subsequent shared-infrastructure
pass; Activity-only structure semantics must not be copied into Event.

## 2026-10-08 — B14/B07 post-create consolidation cursor

Active B14 authority: latest section of
`timeline-temporal-operational-b14-ui-consolidation-2026-09-30.md`.
Following successful focused Activity interval replan (Ruff/4 unit/
15 PostgreSQL/15 web + deterministic 483 generated output published
in `c22f04ae`) and post-create Objective ADD (web typecheck,
17/17 focused web), Inspector/Edit/Duplicate is **not** yet closed.
User-approved recurrence edit scopes are **Solo questa** and
**Questa e le prossime** only; the selected instance is always
included, other already-past instances excluded. Past factual
correction is allowed and becomes canonical; deletion of recorded
past facts is not.

Work order: M1 recurrence-instance scope targeting/preview/CAS;
M2 logical Objective definition/reality correction with immutable
history; M3 Activity residual edit surfaces; M4 faithful duplicate
and Event parity; M5 product dogfood and B15 exact whole-vertical
acceptance. These M1–M5 are OPEN; B01–B13 closures retain their
previously qualified evidence, not an invented fresh full suite.

## 2026-10-08 — M1-A green / M1-B read candidate

M1-A pure selected-instance targeting **CLOSED ON FOCUSED LOCAL PROOF**:
Ruff PASS and 18/18 unit tests reported by the user. M1 overall
remains OPEN. M1-B is a new `20261008_122` self-scoped,
non-truncating, maximum-10,000 **materialized** Occurrence inventory
read, delivered via a read-only API for Routine/Event source parity.
`materialized_only=true` and `apply_authorized=false` are explicit;
it is not a hidden bulk-edit or a guarantee that future unmaterialized
Occurrences have been updated. Database Dictionary and catalog
target 231/5/197/103/471/405/572. M1-B user-run local tests and
generated-client reconciliation remain pending. M1-C still needs
save-time CAS, future-template update, exception handling, and atomic
application for all editable Activity/Event fields. Scope truth:
`Solo questa` or `Questa e le prossime`, clicked always included,
other already-past instances never touched.

## 2026-10-08 — M1 metadata end-to-end candidate; full domain integration remains

M1-A (18 unit, Ruff) and M1-B (_122; 10 PostgreSQL,
generation/484 deterministic, API/Web typecheck) are proven
by user local output. Consolidated _123 M1 metadata integration
is published in one branch candidate with append-only edit history,
server owner/CAS/replay targeting, selected/past/future split,
future materialization and Inspector/Timeline readback, Activity
metadata scope choice, Event backend/Timeline parity and tests.
User-run gate for _123 and canonical generated artifacts remains
pending; **do not mark full B14/B07 closed**. Follow the accepted
two-scope semantics throughout M2 Objective, M3 remaining Activity
settings and M4 Event Inspector/Duplica, then M5/B15 real UX acceptance.

## 2026-10-08 — M1 _124 corrective gate, existing domain stages intact

The _123 user-run gate exposed a shared one-off Activity
profile read regression (4 failing PostgreSQL B14 tests)
and two Ruff I001; all 18 unit, 21 Web, generation 489,
API/Web typecheck passed. New _124 adds an explicit safe
one-off Activity branch and Timeline guard, with a PostgreSQL
regression case; no new object, same database topology.
M1 metadata candidate now awaits one _124 user-run whole
gate. Domain stages M2–M5 remain open by design, no
separate micro-step churn.

## 2026-10-08 — M1 metadata implementation: verified local gate / published

M1 is **CLOSED for the explicitly limited Activity/Event recurring general-metadata vertical**, not for all Activity/Event modifications. User-run proof: M1-A pure selector 18/18 unit + Ruff, M1-B 10/10 PostgreSQL + client check, _124 whole focused PostgreSQL/Vitest/API/Web/generated gates all PASS, corrective Ruff PASS. The user then committed and pushed all nine generated OpenAPI/Orval artifacts in `55a017b9`; `git status --short` printed no changes. Current DB revision _124 and exact catalog 232/5/202/103/473/408/576. Local proof is focused automated proof, **not** real-app visual acceptance.

The two scopes remain `Solo questa` and `Questa e le prossime` with clicked Occurrence included. The second also affects later future, not other already-past instances; inherited future changes use immutable source-wide profile edit revisions, owner/CAS, replay and protected conflict behavior. In M1 the edited fields are only general metadata (title, description, location, color), with Activity editor and Event API/Timeline support. M1 is NOT yet an implementation of scoped Objective, Session, Schedule, Reality policy, Life Area, Event Inspector UI or duplication changes. Continue with complete M2 Objective definition/current recorded-result correction under stable logical Objective identity, internal audit, and deterministic assessment reevaluation; then M3, M4, M5 and B15. No CI.

## 2026-10-08 — M2 whole-vertical Objective corrections candidate (_125 + _126)

M1 metadata technical closure remains backed by user local tests and published generated client. **M2 implementation candidate** is now on the branch (NOT YET USER-TESTED): append-only definition revision for the *same* logical `objective_ref`, owner/CAS/replay and immutable original Evaluation receipt; past numerical/boolean Observations can be re-evaluated deterministically after a definition correction without overwriting observations; qualitative manual judgments are never synthesized. Correcting a recorded result appends a new Observation and current Evaluation instead of deleting the historical fact.

For generated recurring Objective definitions the original materializer operation ID establishes stable template-slot provenance distinct from the mutable display order. `Solo questa` always includes selected. `Questa e le prossime` includes the selected plus only later future generated instances; other already-past instances remain unchanged. New _126 source-policy revisions cover as-yet-unmaterialized future instances, with owner/source CAS, bounded inventory, future skip/Actual/Observation/individual-revision conflict rejection and idempotent replay. Activity Objective editor now permits modifying current definitions and correcting results and shows both scopes only for verified generated Objective lineage. Manually added per-instance Objectives remain individual-only, never silently mapped to a different Objective.

_125 + _126 Database Dictionary candidate: **234 tables, 5 views, 207 routines, 103 triggers, 477 indexes, 414 FKs, 586 CHECK**. Backend, typed HTTP/API, Activity UI, and PostgreSQL/Vitest coverage are present; **one consolidated local gate is PENDING**. Generated OpenAPI/Orval client still needs local generation and eventual publication if gate passes. M3/M4/M5 and B15 remain open; no CI.

## 2026-10-08 — M2 third user local gate: actual PostgreSQL frontier (supersedes earlier "pending" notes)

User local gate on `2e5028df` reached `SYNTAX=0`, `POSTGRES=1` (**16 passed, 4 failed**), `GENERATE=0`, `GENERATED_CHECK=0`, `API_TYPECHECK=0`, `WEB_TYPECHECK=0`, `VITEST=0`. The sole Ruff failure `RUFF=1` was an import-format `I001` in `mappings/b14_create_closure.py`; the source was corrected on GitHub in `1ff3e500` but still needs local verification. Unlike the two earlier M2 gates, migrations through `20261008_126` ran and PostgreSQL executed the functional suite, so this is **not** a collection/syntax failure.

The **four remaining failures** are exactly:
1. `test_b14_m2_objective_corrections.py::test_objective_definition_and_result_corrections_are_canonical_without_deletion`
2. `test_b14_m2_objective_scope.py::test_generated_routine_objective_scope_selected_past_and_later_future`
3. `test_b14_m2_objective_scope.py::test_generated_event_objectives_share_future_scope_without_copying_results`
4. `test_database_current_catalog.py::test_current_database_cross_representation_is_exact`

The pasted gate output included the final summary and only the last 100 lines of the PostgreSQL log; the **individual failure tracebacks are not available** in the shared excerpt. Do not invent diagnoses or mark M2/test catalog green. The user's full traceback source is `/tmp/dante-m2-final.2m48YP/POSTGRES.log` in their local worktree. Read it **without re-running the suite**. `pnpm api:generate` created modified/untracked canonical OpenAPI/Orval files in the local working tree; deterministic generated check passed locally, **but these files are not yet committed/pushed**.

**Current frontier:** M1 general-metadata recurring scope is user-proven and published in `55a017b9`. M2 Objective corrections, immutable history and template-derived selected/future policy are implemented as **candidate only** on `_125/_126`; clear four PostgreSQL failures and exact Dictionary/catalog comparison, rerun one consolidated user-local gate, then publish generated client and record closure. M3 remaining Activity/Session/Life Area/Schedule edits, M4 Event Inspector and faithful Activity/Event Duplica, M5 real app/visual acceptance, and B15 whole-vertical closure remain open. Preserve approved semantics: only `Solo questa` / `Questa e le prossime`, clicked always included, other past unaffected, no deleting factual history or fabricating future Observations. User runs tests in `~/projects/dante`; no Actions/CI; no extra micro-gates.

## 2026-10-08 — M2 third PostgreSQL failure forensics and four-source fixes

The user supplied the **full `FAILURES` section** from `/tmp/dante-m2-final.2m48YP/POSTGRES.log`. Concrete root causes were confirmed, rather than guessed:
1. `test_objective_definition_and_result_corrections_are_canonical_without_deletion`: all actual HTTP recording/definition/replay/CAS checks reached their expected status; the last assertion incorrectly expected JSON numeric `6` instead of the contract's Decimal serialization string `"6"`. Test now uses `Decimal(str(...))`. The same test's subsequent internal-audit query was also preemptively repaired to use the **isolated test administrator**; `dante_runtime` must not gain raw Observation/Evaluation table SELECT.
2. `test_generated_routine_objective_scope_selected_past_and_later_future`: test setup generated a `floating_local` recurrence, but the real recurring-Activity template materializer requires an actual `named_zone` wall time and zone. Test now uses a named-zone daily recurrence (`Europe/Rome`, explicit DST policies); production materializer unchanged.
3. `test_generated_event_objectives_share_future_scope_without_copying_results`: the test attempted direct SELECT on `dante.temporal_objective` under `dante_runtime` and correctly received `InsufficientPrivilege`. Both Event and Routine tests now read **replayable B06 checkpoint identities**, linked Activity refs via `dante.list_self_routine_occurrence_activities`, and Objective refs through `dante.list_self_temporal_objectives`. Removed all raw protected-table SELECTs from the routine/event Objective-scope test; production owner ACL unchanged.
4. `test_current_database_cross_representation_is_exact`: the final ORM registry count assertion still expected 232 tables even though mapping, dictionary and live catalog all enumerate **234**. Changed only stale test literal to 234.

All fixes committed/pushed on `feature/timeline-temporal-operational` (not CI): `fae4dcbf`, `b72d7f2b`, `470fde9d`, `61dd6913`, `b5c55489`. Post-edit branch readback verified single Objective mapping classes, correct fingerprints, no test table-policy bypass, and all four corrections. **These edits have not yet been subjected to the next user-run local gate; M2 is NOT closed.** DB expected revision `20261008_126` and topology `234/5/207/103/477/414/586` remain unchanged; no speculative migrations and no role grants. Rerun the whole focused Ruff + PostgreSQL/catalog + generated API/check + API/Web TS typechecks + Vitest gate once. If green, stage and publish only deterministic generated client files, then record M2 closure. M3/M4/M5/B15 remain open.

## 2026-10-08 — M2 Objective vertical CLOSED on complete user-local focused gate

**This latest closure supersedes the earlier M2 candidate, 16/4 failing gate and four-source repair notes above; keep those sections as historical diagnosis, not as current status.** User pulled `b1599c19` and ran the whole consolidated M2 gate in `~/projects/dante`. Reported results: `SYNTAX=0`, `RUFF=0`, `POSTGRES=0`, `GENERATE=0`, `GENERATED_CHECK=0`, `API_TYPECHECK=0`, `WEB_TYPECHECK=0`, `VITEST=0`. This is locally proven *focused automated* technical closure of logical Objective definition revisions, recorded result corrections, Routine/Event generated-series selected/future inheritance, immutable audit and the exact _126 catalog comparison; it does **not** establish full product dogfood or B14/B15 closure. Generated API client was committed and successfully pushed by the user in `09dc26f9` (10 OpenAPI/Orval files; 1534 additions/23 deletions); remote branch HEAD and generated models verified after push. Canonical revision `20261008_126`; catalog expectation `234 tables / 5 views / 207 routines / 103 triggers / 477 indexes / 414 FK / 586 CHECK`, now included in a passing exact-catalog focused gate.

**New current frontier: M3** complete remaining Activity post-create edits and owner-domain integrations: rename existing planned Session display names preserving Schedule/execution identity/history; explicitly unassign/null primary Life Area with correct ownership semantics; resolve still-unhandled Create settings/temporal forms and Schedule/Reminder/policy edit paths; guard Activity retirement against past recorded-fact deletion. Apply the agreed `Solo questa` / `Questa e le prossime` scope wherever a recurring edit is supported (clicked always included, no alteration of other past instances). Inventory what already works first; no duplicate capability. After M3, M4 Event Inspector/edit and faithful Activity/Event duplication; M5 user real-stack/UI acceptance; B15 whole-vertical parity and closure. User runs local tests; no CI/Actions; consolidate complete owner-domain implementation before asking for one test gate.

## 2026-10-08 — M3 post-create Activity residual edit candidate on _127

**CURRENT STATUS: IMPLEMENTED CANDIDATE; THE USER HAS NOT RUN THE _127 LOCAL GATE.** Do not call M3 proven or B14/B15 closed. Following M2 user-green gate and generated publication `09dc26f9`, forward-only `20261008_127` adds three post-create behaviors:
- Actor-local Activity **and Event primary Life Area explicit unassignment**: four existing `life_area_ref` columns (current row + immutable operation receipts) accept NULL. The existing guarded assign functions retain self ownership, expected-revision CAS, durable operation receipt, replay/reuse rejection and monotonic revision after unassignment/reassignment; `list_self_unassigned_life_area_items` now recognizes explicitly null assignments. API/request/response/ORM, Activity editor and remote source accept NULL. No fake Life Area is created and no row deletion resets revision.
- Existing **planned Activity Session display name** can be revised through the same `activity_schedule_role` Schedule identity, using a new self-scoped `revise_self_planned_session_name` function (expected-name compare, idempotent same-target replay, validation, actor-ownership and retired guard). This is **presentation metadata**, not actual Session timing or schedule-history mutation. API, remote client, Activity editor and tests added; no history of prior *label values* is modeled in this candidate, so do not misrepresent it as a full append-only label ledger or a recurring template-wide edit.
- **Activity retirement historical-truth veto**: the existing guarded `retire_self_activity` function now rejects deletion/retirement whenever a Session (even ended), accepted Actual or recorded Objective observation/evaluation exists. The existing open-Session veto and retirement operation replay remain. Inspector explains the restriction and shows a conflict for recorded truth. Corrections to historical data continue through their own domain-owned edit endpoints.

Candidate DB topology `234 tables / 5 views / 208 routines / 103 triggers / 477 indexes / 414 FKs / 586 CHECK` at `20261008_127`; ORM, Dictionary entries, scope and exact catalog test expectations updated. The additional routine is the planned label capability; nullable columns create no new tables/constraints. Backend PostgreSQL test `test_b14_m3_residual_editor.py` checks Life Area null CAS/replay/actor isolation, Event parity, planned Schedule identity and recorded Session retirement veto; focused Web remote-contract regression added.

**Outstanding verification and scope:** no automated _127 proof yet; migrations/DB exact catalog, legacy B05/B14 and M2 regression, API generation/determinism, Web/API-client typecheck and Vitest must pass on the user local worktree before publishing canonical generated files. Remaining broad M3 questions include recurrence-template propagation for domain-owned Session name/Life Area, non-supported temporal-form UX and acceptance of historical label edits; do not claim these solved by selected-only mutations. Preserve `Solo questa`/`Questa e le prossime` for supported recurring edits with clicked included. After honest M3 gating/reconciliation, M4 faithful Activity/Event Duplica and Event Inspector and M5/B15 full product acceptance remain. No GitHub Actions or CI.

## 2026-10-08 — M3 _127 owner-domain edit vertical: user-local focused gate GREEN, client published

**This new entry supersedes all older _127 candidate/pending and 21-pass/5-fail notes; those remain historical diagnostics only.** The user pulled `d09af8a0` and ran the complete M3 WSL gate on `~/projects/dante`: `SYNTAX=0 RUFF=0 POSTGRES=0 GENERATE=0 GENERATED_CHECK=0 API_TYPECHECK=0 WEB_TYPECHECK=0 VITEST=0`. The user committed and pushed the deterministic OpenAPI/Orval artifacts in `6fdda05f` (`PUBLISH_EXIT=0`, ten generated files, 343 additions/10 deletions); verified as current remote HEAD.

M3-A **focused technical closure**: Activity/Event primary Life Area explicit unassignment with retained CAS revision/receipt; guarded planned Activity Session display-name correction on the same Schedule identity (no execution reconstruction); Activity retirement veto on already recorded Session/Actual/Objective factual truth; API/Web/client and backwards B05, B14, M2 regression + exact `20261008_127` catalog included in green gate. Canonical _127 topology `234 tables / 5 views / 208 routines / 103 triggers / 477 indexes / 414 FKs / 586 CHECK` (scope standalone total 447). No assistant-side local DB execution or manual UI acceptance claimed.

**M3-A is proven, broader M3 is NOT declared closed.** M3 remaining decision/implementation frontier: determine canonical scoped/future behavior for **new** Life Area and planned Session name edits originating from recurring templates and inspect any actual missing Schedule/Reminder/policy editing surfaces; currently following-scope on these new owner-domain edits is explicitly *disabled*, not silently performed. Evaluate applicability and protect nonselected past facts, potentially keep the domain-specific per-instance-only semantics only if explicitly accepted. Once bounded, progress to M4 faithful Activity/Event duplicate + Event Inspector, M5 real product visual/usage acceptance, B15 whole-vertical closure. Preserve no CI and user-local test authority.

## 2026-10-08 — M3-B owner-domain scope integrity candidate (no migration)

After M3-A user-green `_127` gate and published generated client `6fdda05f`, M3-B review of the actual Domain/Logical/Physical contracts, `routine_occurrence_materialization.py`, M1 `_123` and M2 `_126` established **no canonical following-series policy for Life Area or planned Session labels**. Routine materializer reads the owner's Life Area from `list_self_routines`; planned Session labels are copied from `routine_occurrence_policy.activity_template.planned_slices[].name`. Following edits cannot be safely implemented as a loop over already materialized Activity/Schedule rows: that misses future checkpoint instances and breaks owner/source CAS and historical exceptions. Routine/Event source semantics differ; do not imply parity without proof. The detailed negative-scope acceptance plan is in `docs/workstreams/timeline-temporal-operational-m3-b-owner-scope-2026-10-08.md`.

**Implemented on GitHub, newly UNTESTED:** the Activity editor now treats pending planned Session names as dirty and blocks general save and replan preview/apply until individually saved; after successful replanning it rebuilds the planned-name baseline. The recurring scope controls are visible even for Life Area/name-only drafts but disable `Questa e le prossime` when there is no supported metadata change, with explicit owner-domain-only guidance. Unsupported temporal Schedule forms are left untouched, with a non-conversion explanation. The remote Activity Inspector displays the recorded-truth retirement veto specifically instead of a generic stale conflict. Focused Vitest cases were added for draft loss, replan coexistence, recurring Life Area and Session name scopes, unsupported absolute temporal form, and retirement error/invalidation.

**State:** M3-A remains technically green; **M3-B candidate UI/guard implementation needs a fresh user-local Web typecheck and focused Vitest gate**. M3-B following-source implementation remains open: a new source policy must protect original selected Occurrence, future not-yet-generated occurrences, stable planned-template slot identity, independent per-instance edits, skip/Actual/recorded Session/Observation, owner and recurrence CAS; no such source policy is claimed or silently emulated. No new migrations or Dictionary topology changes: still `20261008_127` and `234/5/208/103/477/414/586`. M4/M5/B15 remain open. No GitHub Actions/CI; user runs local gate.

## 2026-10-08 — M3-B user local gate and Web test repair (pending rerun)

User pulled `71117ae5` and ran consolidated `/tmp/dante-m3b-gate.qlpPBc` on `~/projects/dante`. **Verified green locally:** `SYNTAX=0`, `RUFF=0`, `POSTGRES=0` (including the new negative-future-checkpoint test plus M2/M3-A regressions and exact DB catalog), `GENERATED_CHECK=0`, `API_TYPECHECK=0`. **Two Web-only failures:** `WEB_TYPECHECK=2` (`activity-inspector-actions.test.tsx:662`: array index `getAllByLabelText('Inizio')[0]` typed `HTMLElement | undefined` under strict no-unsafe-index) and `VITEST=1` (35 passed, one test failed at :717 because selected-only Life Area was *already* correctly preventing `this_and_following` and showing the general "Life Area e nomi delle Session pianificate si salvano soltanto per questa istanza" explanatory paragraph, whereas the test incorrectly expected the conditional warning shown only after an unsupported scope selection). This is **not** a PostgreSQL/schema regression.

**Code correction published:** `23daae86`, only `apps/web/src/features/home/ui/timeline/activity-inspector-actions.test.tsx`. Add explicit nonnull array index for first `Inizio` input (the Testing Library `getAllBy...` contract throws if there are zero elements) and assert the exact, reachable selected-only scope guidance. The guarded UI behavior, persistence, recurring source policy and DB code are unchanged. Remote HEAD verified at `23daae86029462c33213070ca855cb72e2e44aa8` before this documentation update. **Next action:** user runs just `pnpm --filter @dante/web typecheck` and the four M3-B focused Vitest files after `git pull --ff-only`. No reason to re-run passing PG and generated-client checks for this test-only change; no regenerated client needed. **M3-B guard subvertical NOT closed until local Web recheck passes.** This does not close the separate, unimplemented source/template `Questa e le prossime` policy for Life Area/planned Session names; full M3, M4/M5 and B15 still OPEN. No CI/Actions.

## 2026-10-08 — M3-B UI/negative-scope guard subvertical locally GREEN

**Latest acceptance supersedes earlier M3-B "pending Web recheck" entries.** The user pulled `b03d8aa4` into WSL `~/projects/dante` and ran the focused Web recheck: `WEB_TYPECHECK=0`, `VITEST=0`, 4 test files / **36 tests passed** (Activity Inspector UI 23, Remote Inspector 3, Remote Activity Settings 7, Remote Recurring Profile 3). Log directory `/tmp/dante-m3b-web-final.L8HfvO`. The preceding combined M3-B gate had already passed `SYNTAX=0`, `RUFF=0`, `POSTGRES=0` (including the new negative future-checkpoint Routine test and prior M3-A/M2 regression), `GENERATED_CHECK=0`, `API_TYPECHECK=0`; after these, **all bounded M3-B guard checks are proven green locally**. No schema/client change after the original backend green run; final Web fix was test-only `23daae86`. No new API generation or client publication required.

**CLOSED as bounded technical work:** M3-B editor safeguards, explicit individual-only mode, unsaved planned-name replan/save protection, truthful incompatible temporal-form UI, recorded-fact retirement reporting, and negative no-implicit-following provenance proof. **NOT CLOSED:** M3 following-source policy for optional Life Area or planned Session names of recurrence-derived Activity/Event Occurrences. `Questa e le prossime` remains explicitly disabled for these owner-domain fields. Future and already materialized later instances require an owner-authoritative policy, source CAS, immutable operation replay and template slot provenance. M1, M2 and M3-A remain green; broader M3 open. M4 (Event Inspector / faithful Activity/Event duplication), M5 product UI acceptance and B15 closure open. Next work: read actual Routine/Event Domain/Logical/Physical and M1/M2 source policy implementations and implement bounded canonical source policy, then one user-local gate. No CI/Actions.

## 2026-10-08 — M3 delivered scope consolidated; no more micro-stages; M4 begun

Per user priority, **stop splitting the already user-proven M3 editor implementation** and advance to one combined **M4 Inspector/Edit/Duplicate** workstream (requirements and current candidate in `docs/workstreams/timeline-temporal-operational-m4-delivery.md`). M3 delivered/proven scope: Activity/Event nullable primary Life Area owner CAS, Activity planned Session renaming without Schedule/execution identity replacement, historic-fact retirement guard, supported core policy/Reminder and replan paths, clear selected-only recurring edit guards, and safe nonconverting temporal forms. _127 exact DB catalog + generated client `6fdda05f` and M3-B 36/36 Web regression are user-verified. **M3 implementation is accepted as delivered for this bounded scope; this does NOT waive or falsely close the global source-following feature.** The missing future source policy for Life Area and planned Session names remains **explicit B14 global-scope parity debt before B15**, with `Questa e le prossime` still disabled; never silently claim it works. No user-requested additional micro-gates.

**M4 underway (NOT green):** new Event duplicate seed from persisted canonical Timeline Schedule + Agenda/Life Area/expected participants; Event Inspector duplicate action that validates participants; explicit refusal of unrepresentable absolute Schedule and Activity duplicates with visible child content, plus focused tests. This is **not full Event Inspector/Edit/Duplicate parity**: still requires Event metadata modification, full Activity hierarchy/recurrent-template fidelity, other stored Event fields and full acceptance. Defer all validation requests until a coherent M4 block is complete, then one consolidated user-local gate. M5/B15 remain open. No GitHub Actions/CI.

## 2026-10-08 — M4 whole-block candidate assembled; ONE user-local gate outstanding

The M4 Event post-create edit/duplicate vertical is assembled on the GitHub branch. This entry **supersedes the earlier incomplete-M4 candidate cursor**; no local tests are claimed for the newly added code. New canonical `20261008_128_b14_m4_event_profile.py` (only one Alembic `_128` revision) owns immutable Event metadata revision history, actor/CAS/replay, with an explicit no-unscoped-recurring-source edit veto. The Event read exposes a canonical profile revision. `event_api.py` accepts guarded Event metadata edits. Event Inspector now supports metadata Title/Description/Location/Color, existing B03 Agenda, B05 Life Area and B09 Participation owners without forging replacements for them. One new integration test `test_b14_m4_event_profile.py` covers owner, CAS, replay, history and current read.

Event Duplica uses canonical persisted Schedule placement and per-Event details, Life Area and expected participants. The Event DST disambiguation now retains the resolved earlier/later fold; cross-fold, invalid clock precision and absolute forms without faithful Create representation are rejected, never silently normalized. A new owner-scoped `remote-event-recurrence-guard.ts` checks the authoritative Event Recurrence before Duplicate, and explicitly blocks unfaithful template-to-one-off conversion; unresolved participants likewise block. Activity Duplica checks authoritative persisted child count and occurrence provenance, not just displayed subitems, and refuses structures/series that cannot be fully reconstructed, preserving all existing Actual/Observation/Evaluation/Session history. These refusals are **known capability limits**, not claims of full copying of complex trees or series.

**Canonical DB target _128:** 235 tables, 5 views, 210 routines, 103 triggers, 479 indexes, 416 FKs, 587 CHECK. Dictionary scope/routine/table and exact current catalog expectations are updated. Backend+Web tests added/extended; OpenAPI/Orval generation for the new Event profile endpoint still needs publication from user-local checkout, not a manually authored generated client.

**Single consolidated verification:** user runs `bash tooling/verify-b14-m4-local.sh` in `~/projects/dante`, with PostgreSQL, Ruff, unit, API export/client determinism, TS and relevant Vitest. Logs and concise result codes remain visible; the script conditionally publishes **only** verified generated client files after all gates pass, with no CI/Actions. If red, fix all real failures before another whole-block gate; no micro-gates. M4 is **candidate / awaiting this one local gate**, not green. Then perform M5/B15 real-UI click-through; the separate M3 global `Questa e le prossime` owner-source policy for Life Area and planned Session labels remains an explicit B14 parity debt before B15. No misleading "fully complete" claim.

## 2026-10-08 — M4 technical gate GREEN, advance to M5

The user ran the one complete M4 local gate on the repaired branch: all ten stage results zero, including PostgreSQL/catalog and deterministic API client generation, backend/Web typechecks and focused Vitest. Evidence `/tmp/dante-m4-whole.5cpYvA`; the gate published seven generated API files as `77968de6`. M4 implemented Inspector/edit and supported duplicate paths are technically verified. The current execution frontier is one integrated M5 real-app visual/keyboard acceptance followed by B15 parity review. The source-wide `Questa e le prossime` behavior for primary Life Area and planned Session labels remains guarded and unimplemented, and unsupported complex/recurring duplication explicitly refuses rather than silently losing data. Neither limitation is erased by a green gate. No extra technical micro-gates or CI.

## 2026-10-09 — M5 Session editor, validation and Objective Inspector repair candidate

User real-app screenshots exposed three defects after the green M4 technical gate: Edit's planned-Session clock controls inherited broad Timeline input/button styling, Create showed an English range paragraph with a misplaced section-wide red outline, and entering a numeric Objective observation in Inspector opened the error boundary. The Web candidate excludes the shared Session clock controls from those broad editor selectors, removes the Edit-only offset, localizes the bounded structure message, and targets the invalid Session's date/time row. Numeric Objective input now snapshots the DOM value before React's deferred state updater. A dedicated Inspector regression records `8 km`; targeted Create validation checks outside-range and reversed Session times, and a form test confirms the inline Italian error and precise invalid row.

Coding-workspace proof: Web typecheck, changed runtime/new-test ESLint and four focused Vitest files (54 tests) pass. The older Create entry test file has pre-existing ESLint violations and was excluded from this lint command; its tests are included. No user WSL run, real-app visual proof, or PostgreSQL proof is claimed for this candidate. Alembic `_129/_130` untimed planned-Session persistence and Docker-assigned acceptance port are already on branch HEAD `ec648022`, but their user-local PostgreSQL/catalog gate remains pending. M4 stays technically green, M5 remains open, and B15 parity debt for `Questa e le prossime` Life Area/planned Session labels remains unchanged. Run one consolidated affected gate after publication; no CI or extra M4 gate.

## 2026-10-09 — User-local M5/untimed acceptance gate, Ruff repair pending

After pulling `b1b74c6d`, the user's WSL gate reported 13/13 PostgreSQL integration and exact-catalog tests passing on `_130`, Web typecheck passing, and 54/54 focused Vitest tests passing. Ruff alone reported four style violations in `test_b14_u2_authoring.py`: literal dict, compound assertion, and two intentionally naive datetimes for floating-local placement. The focused repair preserves test semantics and marks those two datetimes with `DTZ001` exemptions. This repair is not yet user-local Ruff verified; no second PostgreSQL/Web run is needed solely for this test-style change. The Create entry test also emitted an existing React cross-component setState warning while all tests passed; track separately from this blocking Ruff gate. M5 visual acceptance remains open; B14 source-following Life Area/planned Session naming remains guarded.

## 2026-10-09 — M5/untimed focused technical gate GREEN

The user pulled `0754ba1e` in WSL and reran the exact focused Ruff selection; **All checks passed**. The preceding run on `b1b74c6d` had already passed 13/13 PostgreSQL integration and exact-catalog tests, Web typecheck, and 54/54 focused Vitest tests. The intervening commit changed only test lint/syntax and documentation, so this completes the bounded technical gate without repeating green PostgreSQL/Web checks. The React cross-component update warning seen in an existing Create-entry test remains a non-failing follow-up observation. Next: the user inspects planned Session clock layout in Activity Edit, the localized precise range validation in Create, and numeric Objective input/recording in Inspector in the real app. M5 visual acceptance and B14 source-following `Questa e le prossime` parity debt remain open; no CI/Actions.

### 2026-10-09 — Activity Edit planned time and Timeline runtime candidate

The Activity Edit `Orario` switch now adds or withdraws a planned Session time through coordinated preview/apply. A new guarded `_131` placement capability preserves the Schedule identity when timing an unplaced planned row, including after a previous unschedule; the edit snapshot keeps untimed planned rows visible. New planned rows may be saved without a time. Core Edit requests have bounded database and web timeouts with an Italian retry error instead of an endless spinner. Timeline Activity cards show a combined Play/Pausa button and Stop. Workspace web typecheck and 40/40 focused Vitest tests pass; Python syntax and diff checks pass. PostgreSQL/Ruff and real-app acceptance await the user's local gate. No CI/Actions.

### 2026-10-09 — M5 Edit follow-up candidate

After `5fcbe7e`, user feedback reopened Activity Edit. Candidate `_132` retires an existing planned Session separately from clearing its time, retaining Schedule history and vetoing recorded execution. The candidate also corrects the initial placement-lock revision, refreshes card/Inspector Session capability after save, creates and assigns new Life Areas in Edit, removes creation-only type controls, and tidies Description. Coding-workspace typecheck and Python syntax are green; the user-local migration, Ruff, PostgreSQL, focused Web gate and visual acceptance are pending. Objective white-page recurrence is still open pending its `Show Error` trace. M5/B15 are not closed; no CI.

### 2026-10-09 — M5 one-gate handoff

The source-generated API client and M5 repair candidate are assembled. Workspace Ruff, Python syntax, backend unit, focused Web tests, typechecks and deterministic generation passed. The single outstanding technical gate is `bash tooling/verify-b14-m5-local.sh` on the user's WSL PostgreSQL environment, followed by real-app checks. Do not close M5 or the renewed Objective crash based on the generic error-boundary screenshot. B14 source-following owner-field parity and B15 remain open; no CI.

## 2026-10-09 — M5 PostgreSQL gate failures repaired, user-local rerun pending

After the candidate commit `2a30359`, the user-local `bash tooling/verify-b14-m5-local.sh` run reported green `PULL`, `SYNTAX`, `RUFF`, `UNIT`, `GENERATE`, `GENERATED_CHECK`, `API_TYPECHECK`, `WEB_TYPECHECK`, and `VITEST` (75 focused Web tests). `POSTGRES` remained red for two verified source defects: `activity_replan_api.py` zipped all free planned-Schedule order slots against fewer new Sessions with `strict=True`; `test_database_current_catalog.py` still expected pre-_131/_132 Dictionary totals and omitted their two completed-stage markers. Both are fixed on the same feature branch by commits `604459a9` and `677ea8d1`, respectively. The first change takes exactly as many free slots as newly requested planned Sessions; the second aligns exact assertions to Alembic `20261009_132` and Dictionary `236 tables / 5 views / 214 routines / 103 triggers / 482 indexes / 420 FKs / 589 CHECK`, including `B14-PLANNED-SESSION-TIME-EDIT` and `B14-M5-PLANNED-RETIREMENT`. No database migration or generated client artifacts were modified during this repair. The `_131` `DECLARE prior record;` correction was already present on the remote branch.

**Status: REPAIR PUBLISHED / POSTGRES RERUN PENDING; NOT GREEN, NOT M5 CLOSED.** Next: the user pulls the latest feature branch and reruns the single affected PostgreSQL selection from `tooling/verify-b14-m5-local.sh` (Activity replan, U2 authoring, Activity edit snapshot, M2 objectives, current catalogs), plus the selected Ruff file check if desired. Preserve any local worktree edits before pulling; never reset or overwrite user changes. If PostgreSQL is green, accept the consolidated M5 technical candidate without rerunning unrelated previously green Web/API gates, then complete real-app visual/keyboard acceptance (including the unresolved Objective white-page report if reproducible). B14 source-following `Questa e le prossime` for Life Area and planned-Session names remains guarded and not implemented; B15 remains open. No CI/Actions.


## 2026-10-09 — M5 Objective editor one-save candidate; local verification required

The user requested direct editing of existing Objectives by expanding their row, a single **Salva modifiche** after adding/changing/removing Objectives (no intermediate confirmation), and an **×** removal affordance per row. The branch candidate implements these in `apps/web/src/features/home/ui/timeline/activity-objective-row.tsx`, `activity-edit-panel.tsx` and their style/tests. The previously separate Objective definition actions were folded into Activity Edit submit. Draft additions have no server side effects until the final Save; removal is staged and undoable. Recorded-result correction remains a separate factual-history operation and was not silently rewritten as a definition edit.

The new **Objective-only** `PUT /api/v1/temporal/activities/{subject_ref}/objective-edits` API uses a *single SERIALIZABLE database transaction* to apply all newly authored, revised and retired Objective definitions. It uses existing owner-scoped Objective create/revision/source-policy functions; the new forward-only `20261009_133_b14_objective_retirement.py` adds a retirement tombstone and an owner-scoped function with definition CAS, replay and veto of any recorded Observation/Evaluation or template-generated recurring Objective. Retired Objectives remain in historical storage, but active read/definition capabilities no longer return them. The database Dictionary, SQLAlchemy mapping and exact-catalog expectations have been reconciled to `20261009_133`: **236 tables / 5 views / 215 routines / 103 triggers / 482 indexes / 420 FKs / 589 CHECK**, standalone **456**. New Objective batch command and precise veto response are in `reality_objective_api.py`.

The remote Web Objective batch call has a bounded 20s timeout, stable per-row operation IDs and retained CAS basis for retries. The general Activity Save visually drives the Objective batch without extra buttons. **Important domain boundary:** the batch is atomic *among Objective changes*; other domain-owned edits on the same Activity continue using their established guarded commands and are **not a single cross-domain database transaction**. Do not claim a global atomic Activity save. Unsupported source-wide deletion is refused, and a recorded Objective cannot be erased. Existing selected/following Objective definition scopes remain available only with verified template provenance; the unrelated Life Area/planned Session following-source parity debt remains open.

**Current status: CODE/TEST/DOCUMENTATION CANDIDATE ONLY; ZERO NEW USER-LOCAL PROOF.** The preceding `_132` M5 PostgreSQL selection passed **26/26** in the user's WSL, but this new `_133` candidate is not covered by those 26 tests. Run **one complete local gate** via `bash tooling/verify-b14-m5-objectives-local.sh` on `~/projects/dante` (Ruff, syntax, PostgreSQL new Objective batch/history and existing regression/catalog, deterministic generated API, API/Web typechecks and focused Vitest). The script does not commit/push and does not trigger CI/Actions. A new OpenAPI/Orval client artifact is expected from `pnpm api:generate` and must be published only after a green gate; never hand-edit generated files. Follow with real-app visual/keyboard acceptance including the earlier Objective white-page report. Neither M5 nor B15 is closed.


### 2026-10-09 — M5 Objective editor first user-local gate: PostgreSQL GREEN / Web parse + Ruff repairs published

The user's first `bash tooling/verify-b14-m5-objectives-local.sh` run returned **PULL=0, SYNTAX=0, POSTGRES=0, GENERATE=0, API_TYPECHECK=0** at Alembic `20261009_133` (covering new Objective batch/retirement tests, prior M2, Activity edit snapshot and exact Dictionary/catalog). **RUFF=1** for exactly two reported issues: `RUF001` right-curly apostrophe in the new backend error text and `PT018` combined tombstone assertion in the new test. **GENERATED_CHECK=1, WEB_TYPECHECK=2 and VITEST=1** because the Activity editor had one unmatched JSX `</div>` after the Objective correction block (at the formerly reported line 1245); Vite/OXC could not parse that source. The separate unaffected Web test files passed 12 tests. User log `/tmp/dante-m5-objectives.CAzpn9`.

The three verified source failures have been corrected directly on the feature branch: remove exactly the orphan closing `</div>`, replace the ambiguous apostrophe with a straight apostrophe and split the tombstone test assertion. **These repairs have no new PostgreSQL business/schema changes** and do not justify repeating the already passing  `_133` PostgreSQL gate. No Web PASS is claimed: perform one focused **Ruff + generated/check + Web typecheck + focused Vitest** local rerun after pull, then close the technical gate only if green and publish the generated API client separately. The first generation modified two preexisting files and created four new Orval model files locally; preserve these user files and never reset/clean the worktree. Real-app acceptance/old Objective error boundary, M5 and B15 remain open; no CI.

### 2026-10-09 — M5 Objective editor second user-local gate: Web/TS tests repair published

The user pulled `b213aa7d` and ran the **focused** follow-up. **Ruff PASS**; **generated:check PASS** (OpenAPI/Orval generated files deterministic, 508 files); Vite production build PASS (chunk-size warning only). Web typecheck reported precisely **three TS2552 references** to `objective` in two new tests under the `Activity Inspector` suite: the fixture had been declared inside the preceding `Objective correction in Activity Editor` suite. Focused Vitest reported **45 passed / 3 failed**: two fixture-scope ReferenceErrors, plus an accessible-button-name mismatch (UI is `＋ Aggiungi obiettivo` while the test required exactly `Aggiungi obiettivo`). The untouched Web settings/control tests passed.

Commit `330fc5a0` moves the shared Objective fixture to module scope and adjusts the add-button query to match the visible accessible name. These are **test-only** changes; no backend/migration/business code altered. **Awaiting one focused user-local rerun of Web typecheck and focused Vitest; do not repeat already-green PostgreSQL (previous gate), Ruff or generated:check.** The generated client files remain only in the user's local worktree, pending publication; never remove them with reset/clean. Full B14 M5 and B15 closure remains dependent on real-app acceptance and previously documented scope parity.

### 2026-10-09 — Objective editor M5 focused technical gate GREEN (user WSL)

The user pulled `0d2c71c2` and reran the exact focused Web gate. **Web typecheck: PASS (exit 0); focused Vitest: 3/3 files, 48/48 tests PASS.** The preceding user-local gates on the same `_133` Objective editor candidate already proved PostgreSQL integration/catalog PASS, Ruff PASS, API typecheck PASS, and deterministic OpenAPI/Orval `generated:check` PASS (508 files). The test-only repairs `330fc5a0` do not alter backend/domain behavior. This **closes the bounded Objective-editor technical gate**; do not rerun completed PostgreSQL/Ruff/TypeScript/Vitest checks just to repeat the same evidence.

**Publication still outstanding:** Generated API artifacts exist in the user's WSL worktree, not on GitHub: tracked modifications to `packages/api-client/openapi/dante-v1.openapi.json`, `packages/api-client/src/generated/dante.ts`, `packages/api-client/src/generated/model/index.ts`; new `packages/api-client/src/generated/model/{activityObjectiveBatchCommand,objectiveBatchRetirement,objectiveBatchRevision,temporalApplyActivityObjectiveEditsBody}.zod.ts`. The client is deterministically source-generated and already checked. Publish **exactly these seven files** without resetting/cleaning any local worktree data. The GitHub connector cannot access the user's uncommitted WSL bytes. No CI. Then real-app acceptance of Objective editing (inline expansion, new, edit, X/remove/undo, Save, error/retry) remains; larger M5/B15 closure and recurring source-following parity debts remain open.


### 2026-10-09 — M5 Objective API generated artifacts PUBLISHED

The user completed the exact seven-file Orval/OpenAPI publication on the feature branch in commit `f950d22f7d51d432a02b7527dc6ee322fe06d3de` (`chore(api-client): publish B14 M5 Objective API [skip ci]`). GitHub comparison against `c44e9a0b` confirms **one commit ahead, exactly seven generated API client files**, with no other changes in that publication. The user-local command ended with no `git status --short` entries, consistent with a clean worktree at that point. **The Objective editor bounded technical gate is green, and source-generated API publication is complete.** No more migrations, Ruff, PostgreSQL, code generation, typechecks or repeated Vitest are required solely for this accepted technical gate. Next: inspect the running app and manually validate new Objective rows, direct editing, removal/reinstatement, Save, recorded-history veto and error feedback; report concrete defects before marking M5 visually accepted. The remaining B14 source-following parity and B15 close-out remain explicitly open; no CI/Actions.


### 2026-10-09 — M5 real-app visual feedback: sessions, Title, Objectives, Life Area color (candidate)

Real-app screenshots after the green `_133` Objective editor gate and published Orval client `f950d22f` exposed four remaining issues: adding timed or untimed planned Sessions reports a generic planning conflict when the Activity has placement protection enabled; Activity Edit's Title has a second nested rectangular border; existing Objectives are collapsed and show their name twice (row header plus input); newly created Life Areas from Activity Edit display a color briefly, then Timeline falls back to gray.

The bounded follow-up candidate (no schema migration or generated API changes) changes `activity_replan_api.py` so **new planned Sessions within an unchanged, already accepted Activity envelope** are authorable while the envelope is locked. Movement of *existing* Schedule coordinates, removals and interval edits continue to require unlocking; open execution/recorded Actual veto remains. New PostgreSQL regression covers a locked Activity with one new untimed and one new timed Session, verifies the envelope state is unchanged and a subsequent move still conflicts. The existing user screenshot had an enabled “Sblocca spostamenti” control; this is the identified root guard rather than a UI-only error.

The Activity Edit Title CSS now removes its nested label/input borders while preserving one controlled outer border and responsive layout. Every Objective (new and existing) shows a **single editable name field** and all its other definition controls immediately; no duplicate static heading or extra expand step. Series-origin lookup is deferred until focus, and the same Object definition CAS/one-button Save/history veto semantics remain unchanged. Activity Edit Life Area choices carry canonical revision/appearance metadata; creating a new Life Area now sets its canonical area appearance color with owner-scoped revision before assignment, and an explicitly selected color for an existing Life Area is persisted through the same capability rather than changing only the item's color. A colorless existing Life Area shows a neutral gray swatch instead of misleading orange. Failed appearance writes retain pending draft and error for retry. **Create authoring already routes new-Life-Area color through `resolve_authoring_life_area` in the existing backend; its reported real-app color behavior still needs confirmation after this fix, not a made-up backend change.**

New/refocused tests: `test_b14_activity_replan.py` locked new Session acceptance/protection veto; `activity-inspector-actions.test.tsx` always-visible Objective inputs, timed/untimed Session edits, newly created Life Area appearance and existing Life Area color change; `remote-activity-edit-settings.test.ts` appearance revision persistence/CSRF and catalog metadata. **CANDIDATE, NOT VERIFIED**: the previously green Objective gate does not prove this new behavior. One user-local affected gate should include Ruff, the new PostgreSQL test, Web typecheck and both focused Vitest files; no need to rerun earlier broad suites or regenerate the API client. Then real-app visual and persistence acceptance; M5/B15 remain open and recurring owner-field `Questa e le prossime` parity is unchanged. No CI/Actions.

### 2026-10-09 — M5 four real-app fixes: USER-LOCAL GATE GREEN, visual acceptance pending

User pulled branch to `497e8b1a` and ran `bash tooling/verify-b14-m5-ui-acceptance-local.sh` in WSL. The reported consolidated result is **PULL=0, SYNTAX=0, RUFF=0, POSTGRES=0, WEB_TYPECHECK=0, VITEST=0**; full logs at `/tmp/dante-m5-ui.xsV9uI`. The new locked-Activity timed/untimed Session regression, always-open Objective editor and Life Area appearance path are covered by this affected gate. **The M5 follow-up technical gate is VERIFIED GREEN**; do not rerun it unnecessarily.

**What is still open:** real-app manual acceptance of (1) adding both timed and untimed planned Sessions while keeping locked placement unchanged, (2) the single, correctly aligned Activity Title field, (3) always-open Objectives with only one editable name and one general Save, and (4) persistent Life Area colors after saving, Timeline refresh and reopening, including new area creation. Existing protection of historical truths and source-scoped editing rules must remain intact. Product/UI acceptance, M5 and B15 overall are **NOT YET CLOSED**, despite automated green results. User will report visual outcomes. No database revision, Orval regeneration or CI was needed for the four-defect fix.

GitHub workflow: assistant publishes docs/code to `feature/timeline-temporal-operational`; user does **explicit `git pull --ff-only origin feature/timeline-temporal-operational`** in WSL. Always provide the pull command separately before any local action.


### 2026-10-09 — B14 Draft Vault («Bozze») whole-block implementation CANDIDATE

User-approved product shift: retire “Da collocare” as an *authoring choice*; introduce an actor-owned inert Draft Vault for possible future Activity and Event, with full Quick/Advanced Create field snapshots (including uncommitted Session/Objectives/recurrence settings). `Salva bozza` beside `Aggiungi` in both Create surfaces; discard dialog now offers Save draft. Explicit Add authors accepted subject through the existing path; the original draft is removed only after success. Resume and Duplicate reopen the same Create editor; Delete removes inert snapshot. Drafts do **not** establish Activity/Event/Schedule/Session/Actual/reminders or recurrence: see `docs/domain/concepts/draft-vault.md`.

New *forward-only* PostgreSQL `20261009_134` adds `dante.temporal_draft_vault` owner-only table and 3 SECURITY DEFINER CAS/replay/list/delete functions with dante_runtime EXECUTE but no direct table privileges. New `/api/v1/temporal/drafts` authenticated API, TypeScript remote source, Home vault panel, Create integration and tests. Updated Dictionary/SQLAlchemy/catalog to **candidate 237 tables, 5 views, 218 routines, 103 triggers, 484 indexes, 420 FKs, 593 CHECK constraints** (new table + 3 funcs + 1 PK index + 4 CHECK). **Counts are expectations, not user-proven until PostgreSQL gate.** OpenAPI/Orval generated API client files must be published separately after deterministic generation. Local full affected gate scripted in `tooling/verify-b14-draft-vault-local.sh`, no CI or automatic push.

**Historical protection and gaps, explicitly OPEN:** the old planning tray holds *real* canonical unplaced/postponed Activity/Event identities. These remain distinct legacy canonical records, not silently moved or deleted as drafts; the vault exposes an explicit **Gestisci elementi già creati** handoff to the unchanged B01 placement/replan controls under a separately titled **Elementi già creati** panel (its old trigger is hidden). Inspector “Sposta in Bozze” for Activity uses existing canonical retirement guard, preserving history; moving real Event is **not yet supported** because Event has no matching safe retirement capability, so the Event Inspector visibly says “Copia in Bozze” and keeps the original. Do not treat this as Move or mark the full legacy transition accepted. Full Event move needs explicit follow-up owner-retirement capability without corrupting accepted facts. User visual and end-to-end acceptance remains **NOT VERIFIED**, including real app, keyboard interactions, and previous M5 regression checks. No new Timer/Alarm operational functionality. Avoid claiming B14/B15 or Bozze closed.

**User workflow:** Assistant writes and updates `feature/timeline-temporal-operational`; user performs explicitly displayed `git pull --ff-only origin feature/timeline-temporal-operational` in WSL. User runs a SINGLE COMPLETE local gate; do not request CI. User is not asked to push source changes except genuinely local generated OpenAPI artifacts that cannot be read by the connector.


### 2026-10-09 — Draft Vault first user-local gate FAILED; focused repair pending recheck

After pulling `16fdb7ed`, the user ran the single `tooling/verify-b14-draft-vault-local.sh` gate (log directory `/tmp/dante-draft-vault.dBVhHO`). Results: **SYNTAX=1, RUFF=1, POSTGRES=1, GENERATE=0, GENERATED_CHECK=1, API_TYPECHECK=0, WEB_TYPECHECK=2, WEB_VITEST=1**. Precisely observed root blockers: unterminated `_RETIRE` Python SQL literal in migration `20261009_134` (all 10 PostgreSQL cases could not load Alembic); misordered `draft_vault` / `confirmation` imports; incorrect `../../platform/api/web-fetch` reference from `features/temporal-create/application` (Vite build and 5 Vitest suites failed during module import). Four Web suites **ran and passed 11 tests**; the 5 unresolved suites **have not yet been verified**. Fixes were pushed in GitHub commits `dbfa1a89`, `01cf064b`, `20e5c351` respectively. This was NOT a green Draft Vault gate, and these focused fixes still need a new user-local gate. 

Seven generated API files were produced in the user's WSL (`packages/api-client/openapi/dante-v1.openapi.json`, `src/generated/dante.ts`, `model/index.ts`, plus four new `draftVaultResponse.zod.ts`, `draftVaultSaveRequest.zod.ts`, `temporalRetireDraftParams.zod.ts`, `temporalSaveDraftBody.zod.ts`). **Preserve the local modifications, do not reset them.** They are not yet published to the branch; assistant cannot read uncommitted WSL bytes through GitHub. Next: user performs explicit `git pull --ff-only origin feature/timeline-temporal-operational` (new commits do not touch generated files), then reruns the one local `bash tooling/verify-b14-draft-vault-local.sh` gate. Evaluate any newly exposed failures as one coherent repair round, not micro-gates. Overall Bozze candidate remains open, with Event Move parity and real-app visual acceptance pending.


### 2026-10-09 — B14 Draft Vault second local gate: all Web and generation GREEN, 3 PostgreSQL fixes pending

User-local run at `/tmp/dante-draft-vault.4KmEkB` after pulling `e65be88c`: `SYNTAX=0`, `RUFF=0`, `POSTGRES=1` (**7 passed, 3 failed**), `GENERATE=0`, `GENERATED_CHECK=0`, `API_TYPECHECK=0`, `WEB_TYPECHECK=0`, `WEB_VITEST=0`. All tested front-end suites, OpenAPI generation, deterministic source checks and lint pass; do not rerun them merely to prove these backend-only corrections. Two PostgreSQL failures were caused by missing explicit `session.begin()` in `draft_vault_api.list_drafts` and two read sessions of `test_b14_draft_vault.py`; this runtime has autobegin disabled. Third failure was stale hard-coded `(236,5,215)` assertions in `test_database_current_catalog.py`; other counts and the `B14-DRAFT-VAULT` stage assertion in that file would also have been stale. GitHub commits `2e12ddb8`, `6c9854f4`, `7f61a076` respectively fix all three files and all stale hard-coded catalog assertions (expect 237 tables, 5 views, 218 routines, 484 indexes, 593 checks, 237 SQLAlchemy mappings). Code review confirms the read sessions now begin explicit transactions and no old count literals remain in the focused catalog test. **Not yet re-run locally; do not mark PostgreSQL gate green.** Next: user performs *separate explicit* `git pull --ff-only origin feature/timeline-temporal-operational`, preserving the existing seven locally generated API artifacts, then runs just `cd apps/backend && uv run --locked pytest -q --no-cov --tb=short -m postgres tests/integration/temporal/test_b14_draft_vault.py tests/integration/database/test_current_catalog.py tests/integration/database/test_database_current_catalog.py`. If green, publish seven generated API client artifacts from the user's WSL and manually verify Bozze. Event Move parity and existing-items legacy handling remain open; no CI.


### 2026-10-09 — B14 Draft Vault TECHNICAL GATE GREEN (user-local WSL)

After pulling GitHub branch head `59547421`, user ran `uv run --locked ruff check` on the three amended backend files (**All checks passed!**) and `uv run --locked pytest -q --no-cov --tb=short -m postgres` across `test_b14_draft_vault.py`, `test_current_catalog.py`, `test_database_current_catalog.py`: **10 passed in 23.76 seconds**. This completes the PostgreSQL repair gate. The immediately preceding full Draft Vault gate had **SYNTAX=0, RUFF=0, GENERATE=0, GENERATED_CHECK=0, API_TYPECHECK=0, WEB_TYPECHECK=0 and WEB_VITEST=0**; the only failing component was PostgreSQL, now green. **Technical candidate gate is GREEN based on those combined user-local results.** Do not request redundant full reruns for unchanged Web/source.

**Release handoff NOT YET COMPLETE:** Orval/OpenAPI generator created **seven local uncommitted artifacts in user's WSL**, not yet in GitHub feature branch: `packages/api-client/openapi/dante-v1.openapi.json`, `packages/api-client/src/generated/dante.ts`, `packages/api-client/src/generated/model/index.ts`, `packages/api-client/src/generated/model/draftVaultResponse.zod.ts`, `packages/api-client/src/generated/model/draftVaultSaveRequest.zod.ts`, `packages/api-client/src/generated/model/temporalRetireDraftParams.zod.ts`, `packages/api-client/src/generated/model/temporalSaveDraftBody.zod.ts`. Preserve and publish **only** these generated files with `[skip ci]`; they are the deterministic result of the passing generator and are not GitHub-accessible until user uploads or pushes them. Avoid reset/clean of user worktree. Assistant documents green gate on remote, then user explicitly pulls docs (pull does not overlap the seven generated paths); user can push precisely those seven files or supply the generated artifacts for assistant to publish. Once generated artifacts are published, manually accept Create Quick+Advanced Save, durable vault reload, Resume, Duplicate, explicit Add/consume, Delete, legacy existing-item placement, guarded Activity move. Real-app user acceptance **PENDING**; Event canonical Move is not supported (Copy into Bozze preserves original). This does not close overall B14/B15 or previous M5 visual acceptance.


### 2026-10-09 — B14 Draft Vault generated client PUBLISHED; TECHNICAL GATE COMPLETE, visual acceptance OPEN

The user successfully rebased their local `chore(b14-drafts): publish generated API client [skip ci]` commit onto GitHub `3f25c130` and pushed it as **`a3271cf9`** to `feature/timeline-temporal-operational`. GitHub comparison confirms this was precisely **one commit containing seven generated client files**: OpenAPI `dante-v1.openapi.json`, generated `dante.ts`, `model/index.ts`, and four newly generated draft Zod models. The user's `git status` reported **clean and aligned with origin**. Together with prior user-local proof (**10 PostgreSQL tests passed, Ruff green, full Draft Vault Web/Typecheck/Generate gates green**), **Draft Vault candidate technical verification and generated artifact publication are COMPLETE**. Do not repeatedly ask for old gates, commits or CI.

**NEXT: real-app acceptance, NOT YET CLAIMED**. Ensure the actual local DANTE database is migrated to `20261009_134` before running the app (the previous PostgreSQL pytest gate created temporary migrated databases, not necessarily the persistent local instance). Check Quick and Advanced Create → Save draft without operational persistence; refresh/reopen saved drafts; Resume full configuration; Duplicate retains original; Add explicit confirm consumes only source draft after accepted creation; Delete requires confirmation; locked inert Session/notification/recurrence behavior; and legacy canonical ‘Elementi già creati’ remain distinct, safely placeable. Retire an existing Activity only where history guard permits. Existing Events currently support **Copia in Bozze**, not canonical Move; Event retirement parity and prior M5 real-app verification remain open. No Timeline/Home H0 cosmetic refactor, no CI. Assistant source/docs pushes require user-visible, standalone `cd ~/projects/dante && git pull --ff-only origin feature/timeline-temporal-operational` before local app check.
