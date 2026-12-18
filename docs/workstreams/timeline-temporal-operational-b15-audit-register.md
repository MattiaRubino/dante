# Timeline / Temporal — B15 audit register

**Status:** Branch-local register, 2026-12-18. **B15.1 through
[B15.5](timeline-temporal-operational-map.md#b155-local-closure) closed in bounded scope.
All 24 non-browser groups passed on `556e8a8d1`. Preserve the limits
on field coverage, browser revisions and owner acceptance. Grafana deferred.
Local testing only. [Session panel and first Home](timeline-temporal-operational-map.md#b155-session-panel-and-first-home)
opens the browser review. [Timeline controls and visible scrolling](timeline-temporal-operational-map.md#b155-timeline-controls-and-visible-scrolling)
tracks fixture isolation, viewport coverage and the deferred Firefox follow-up.
[Activity, Schedule and Event journeys](timeline-temporal-operational-map.md#b155-activity-schedule-and-event-journeys)
cover persisted placement, deletion and the Event time zone picker.
[Life Areas and default names](timeline-temporal-operational-map.md#b155-life-areas-and-default-names)
passed 12/12 after isolating accounts and enabling both WebKit cases.
[Draft Vault](timeline-temporal-operational-map.md#b155-draft-vault-lifecycle)
passed 21/21 after correcting WebKit setup and reads of removed subjects.
[All-day, Home and runtime](timeline-temporal-operational-map.md#b155-all-day-home-and-runtime)
passed 48/48, including three renewal UI checks with controlled responses.
Account overlap and WebKit setup were corrected.
[Session recording and review](timeline-temporal-operational-map.md#b155-session-recording-editor)
isolates editor accounts from lifecycle and matrix accounts, checks the
visible control in the interval case and prevents stale Activity reads
after confirmed instance and series deletion.
[Objective recording](timeline-temporal-operational-map.md#b155-objective-recording)
prevents a second action against a stale result after an accepted write.
All three browsers passed the delayed-read probe and the full block.
[User lifecycle and stateful runtime](timeline-temporal-operational-map.md#b155-user-lifecycle-and-stateful-runtime)
passed 32/32 after separating the daily series accounts and waiting for
the surviving copy before an independent reload after deletion.
An accepted Event series deletion no longer refreshes the removed
Event's readers. A single occurrence deletion still refreshes the Event.
[Activity personas](timeline-temporal-operational-map.md#b155-activity-personas)
passed 60/60, including the early Chromium project counted once.
[Event personas](timeline-temporal-operational-map.md#b155-event-personas)
passed 60/60 with separate checks for Agenda, Objectives and duplication.
[Recurring Activities](timeline-temporal-operational-map.md#b155-recurring-activities)
passed 60/60 after stabilizing Inspector actions and limiting compilation
costs in Objective queries. Keep the first A19 protection signal on watch.
[Recurring Events](timeline-temporal-operational-map.md#b155-recurring-events)
passed 60/60 after synchronizing Inspector actions and the post-delete
Timeline check. [Converted series](timeline-temporal-operational-map.md#b155-converted-series)
passed 63/63 after stabilizing card clicks and local Event title entry.
Deletion notifications now exclude the removed Event or Occurrence
while retaining refreshes for surviving readers.
The [browser ledger](timeline-temporal-operational-map.md#b155-timeline-browser-progress)
records 561/561 across 14 blocks. Qualification on one revision remains open.
The [targeted review](timeline-temporal-operational-map.md#b155-targeted-review)
isolates the remaining costs and display limitations. Keep the 16
persona repeats and separate Rome DST diagnostic outside the ledger.
[Phase 2](timeline-temporal-operational-map.md#b155-focused-corrections)
covers initial Inspector reads, measured card heights during a press and
transaction-local planning for Activity series deletion.
[Residual review](timeline-temporal-operational-map.md#b155-residual-review-closure)
covers paired rail notifications, closing Inspector reads, Firefox,
WebKit navigation and the one-Event repeated-hour control.
[Sixth performance pass](timeline-temporal-operational-map.md#activity-edit-and-populated-calendars) covers Activity Edit, main marks and scrolling with 33 cards before B15.5.
Keep the [fifth pass](timeline-temporal-operational-map.md#continuous-timeline-and-day) on continuous Timeline and Day.
Retain the [fourth performance pass](timeline-temporal-operational-map.md#calendar-windows-and-life-area-colors).
Keep the [series and Session comparison](timeline-temporal-operational-map.md#series-saves-and-session-controls).
Retain the earlier [Edit and Session lists](timeline-temporal-operational-map.md#edit-and-session-lists) comparison.**
The [PostgreSQL comparison](timeline-temporal-operational-map.md#b1533-postgresql-read-comparison)
records the read change and pool experiment. The [A16 follow-up](timeline-temporal-operational-map.md#b1533-activity-series-deletion)
compares the new series writer on matching data.
See the [frontend comparison](timeline-temporal-operational-map.md#b1532-browser-work-and-confirmed-placement)
for the later A03/A04/A11/A12 changes. The initial findings below
describe the reviewed revision.
**Reviewed source:** `9ce7407439c3af5643098e503fd5ff72d919dbd1` on
`feature/timeline-temporal-operational`. This register indexes findings,
not new product decisions, architecture approvals or release qualification.
**Supplemental static review:** `b2f95a5a23b28f5748069ab63913bcb151ee749d`;
this intervening commit changes only documentation.
**Final bounded audit and cleanup validation:** `2cb793fb630a2a3b89eb49bf074f8a8ba3d3a70b`.
The 1,169-case owner execution anchor remains `9ce740743`; the separate
28-case cleanup verification is at `2cb793fb6`. Do not combine them into
a full gate on the final candidate.

## 1. Scope, evidence and disposition

The owner clarified that B15.1 covers audit, safe cleanup and documentation.
Retain the already executed narrow correctness changes and their regressions;
do not turn this phase into the later implementation wave. B15.2 reconciles
deferred work and triages supported-flow defects; B15.3 is measured
performance work; B15.4 is security, operations and reliability; B15.5
qualifies one candidate; B15.6 integrates protected main.

- [B15 plan](timeline-temporal-operational-roadmap.md#b15-execution-plan)
  owns sequence; [ledger](timeline-temporal-operational-map.md) owns
  dated execution evidence. The [validation dossier](timeline-temporal-operational-validation.md)
  preserves historical records.
- [Engineering research v0.7](../architecture/engineering-research/README.md)
  and its [102-candidate register](../architecture/engineering-research/candidate-register-v0.7.csv)
  contain wider alternatives, experiments and source limitations. Do not copy
  all 102 entries into an approved implementation backlog. One finding may
  require multiple candidates; one candidate may cover multiple findings.
- [Current product contracts](../product/README.md#current-temporal-product-behavior),
  [Database reference](../database/README.md), [testing standard](../development/testing-standard.md)
  and [documentation lifecycle](../development/documentation-lifecycle-policy.md)
  remain authorities. Preserve the differences between Activity, Event,
  Routine, Recurrence, Occurrence, Schedule, Session, Actual, Outcome and
  Confirmation; preserve owner scope, MaterialState, CAS and idempotency.
- Source paths below are repository-relative unless a Markdown link is used.
  The static review is bounded to the active Timeline and shared systems it
  consumes. It is not a line-by-line audit of every monorepo file, a security
  certification or a live PostgreSQL inspection.

Classification: **CONFIRMED** is supported by code, history or an observation;
**RISK** means a plausible gap with an explicit reproduction obligation;
**RETAIN** means distinct valid behavior or a useful existing guard;
**CANDIDATE** is an unapproved engineering approach. A confirmed structural
observation is not automatically a measured bottleneck or a confirmed
security exploit. Execution results use the testing standard's vocabulary.

## 2. Evidence anchors

| Evidence | Source / scope | Interpretation |
| --- | --- | --- |
| B15.0 second baseline | `bd3515e9f`, six journeys; 82/85 completed Home DOM observations | Median Home 1,678 ms; window GET median 1,076 ms; the initial move setup visit is missing. Keep missing samples out of distributions. |
| Read workload | B15.0: 8,894 Temporal HTTP attempts, 2,889 Activity Session GETs, 2,468 organization GETs | Combined 60.2% by request count, not measured share of CPU or latency. Each of six organization targets started twice on the 83 navigations with organization traffic. |
| Database workload | B15.0: 134,255 calls; scheduled window family 228.56 s across 295 calls | Includes setup, independent verification reads and other journeys; not a single-interaction profile. |
| B15.1 fixes | `ed69b121`, `df5bb15c`, `9ce740743` | Read ordering, capability cache lifecycle and Save identity fixes; see ledger for exact scopes. |
| Owner verification | `9ce740743`, WSL log `Markdown incollato(20261215-155121).md` | Filename 548 PASS; registry 550/550 (486 UNREVIEWED); typecheck PASS; 148/148 files and 1169/1169 tests in 36.53 s. 66 recording-editor and 9 Activity card cases PASS. |
| Owner cleanup verification | `2cb793fb6`, WSL log shared 2026-12-15 | Fast-forward and diff check PASS; 548 filenames, 550 registered/discovered, 486 UNREVIEWED; Web typecheck PASS; architecture PASS (1,387 modules / 4,138 dependencies); four all-day files / 28 cases PASS in 6.20 s. |
| Static source inventory | Complete Git tree at reviewed SHA: 4,189 entries including directories; 198 migration Python files, 599 generated client files | Dictionary standalone entries 249 tables + 5 views + 280 routines = 534. No backend, migrations, Dictionary or generated client delta from `bd3515e9f` to `9ce740743`. |
| Older DB acceptance | `c13c35e0e`, 35 targeted PostgreSQL tests, including both catalog modules, PASS | Revision `20261213_196`, topology 249/5/280/111/506/450/621. Not a new run at the current SHA. |
| Documentation | 14 active entry-point documents; 98 ordinary relative Markdown links checked against the complete tree | Existing path targets, not a proof of anchors, inline-code paths or all documentation. |

Do not merge results from different SHAs into an invented full gate.
The original baseline collection is not a fresh measurement of the B15.1
candidate. The Web run does not cover browser geometry, real transactions,
live catalog, build, lint/format, sustained load or cross-account security.

## 3. Read/write/consistency findings

### A01 — Duplicate organization snapshot (INITIAL BURST VERIFIED, BEHAVIOR CHECKS OPEN)

The original Timeline and Context Rail readers each fetched the same
six-resource catalog, as observed in the B15.0 navigations. One mounted
Home now owns the read, cancellation and refresh. The
[component comparison](timeline-temporal-operational-map.md#b1531-first-web-results)
counts 6 initial requests instead of 12. Checkpoint, invalidation and
reorder still refresh both views. The [owner comparison](timeline-temporal-operational-map.md#b1531-owner-comparison)
found each of six paths once on 83 navigations with organization traffic.
Keep explicit color, assignment and cross-owner checks. No cross-Home reuse.

### A02 — Timeline read/checkpoint choreography (CONFIRMED; B15.3)

The [original observation](timeline-temporal-operational-map.md#priorities-for-b153)
showed two identical window GETs before readiness on 78 of 82 visits.
The [A02 comparison](timeline-temporal-operational-map.md#b1531-window-reads)
reproduced the ordering with controlled responses. The Web runtime now
omits the intermediate GET only for a matching priority checkpoint with
zero sources, occurrences and replays and no known preview failure or
zone mismatch. No answer is reused across attempts. Keep both checkpoint
operations, per-tab ordering, the 730 allowance and the final full read.
The owner run observed 249 window starts and 257 scheduled SQL calls.
The first usable DOM marker improved. A pending request disappearing
cannot establish that its database work was avoided.

### A03 — Per-subject reads and heavyweight card data (CONFIRMED; B15.3)

`timeline-card-details.ts`, `activity-session-card-controls.tsx`,
`activity-planned-sessions-card-detail.tsx`, `session-subject-controls.tsx`
and `timeline-surface.tsx` in the Home/Temporal owners. A timed card can
request an Activity edit snapshot for Area/Objective counts, execution
policy, non-performance, children and Session list. Timeline also reads
Session lists for unique Activity refs to project factual placement.
The baseline's 2,889 Session GET attempts make this a priority lead.
Candidate: separate summary/Inspector/editor contracts and batch reads;
retain per-occurrence and per-attempt identities, correct outcome and
Agenda counts, explicit absence and readback. Quantify payload and query
cost before introducing another read model.

The [planned Inspector](timeline-temporal-operational-map.md#b1531-inspector-and-live-controls)
now owns one list for all named rows. Keep independent editor, occurrence,
panel and card evidence. Review repeated Activity edit snapshots and Event
detail payloads after measuring the current readers.

### A04 — Invalidation breadth and asynchronous ordering (CONFIRMED; B15.3)

`timeline-invalidation.ts` has separate global Timeline and planning
listener sets; Session/Review events add other refreshes. The prior audit
counted 48 Timeline writers in 23 files and 28 planning writers in 12
files at its earlier checkpoint. The same command may signal and reload.
Keep accepted edit effects observable in every reader. Profile fan-out,
superseded reads and stale publication separately. Candidate: scoped
invalidation by subject/revision/date and coalescing after auditing every
consumer. Retain the session panel's queued-follow-up and command version
guards. Do not confuse a repeated URL with a redundant read.

The [Session projection](timeline-temporal-operational-map.md#b1531-session-projection-ownership)
now reloads one named subject and still replaces the complete set on a
new window or unnamed notification. Live controls await their own event
readback. Retain the broader Timeline and planning buses until each writer
and dependent reader has an explicit replacement.

### A05 — Earlier ordering fixes (CONFIRMED, RETAIN; qualification B15.5)

`ed69b121` adds `use-timeline-snapshot.ts` and targeted guards across
Objectives, reality, participants, Agenda, Session panel/controls,
non-performance, drafts and renewals. Current owner Web run includes
those cases. Generation checks and identity binding are not general
request deduplication. Retain negative/late-success/late-error assertions.
For later shared-state work check same-subject refresh, changed subject,
current failure, unmount and owner transition explicitly.

### A06 — Activity capability lifetime (CONFIRMED, RETAIN; B15.3/B15.4 follow-up)

`df5bb15c` corrects obsolete rejection eviction, bounds the shared
capability read to mounted consumers and invalidates displayed permission
on accepted policy change. Exact module isolated red/green and three
new component regressions are in the ledger; the owner run is green.
Do not reintroduce a permanent ref-only cache. Account change in a still
mounted document is not resolved by per-component lifetime; see A15.

**B15.3.1 follow-up.** The [original probe](timeline-temporal-operational-map.md#open-a06-regression-before-expanded-reuse)
at `ce7993ea5` became permanent coverage for shared consumers, card and
Inspector. Matching the read identity removes the stale action on A → B → A
in component tests. The [browser sequence](timeline-temporal-operational-map.md#home-regression-evidence)
uses distinct cards and remounts the Inspector between subjects. A15 remains open.

### A07 — Recording Save retry identity (CONFIRMED, RETAIN; B15.4 follow-up)

`9ce740743` binds operation identity to serialized request intent,
including target/revisions, instants, pauses, outcomes and staged deletions.
The old scattered reset approach missed two Cancel actions for drafted
absence. Two new component cases and existing replay/readback cases PASS
in the owner Web run. `session_api.py` / `session_runtime.py` enforce
SERIALIZABLE factual writes, target and operation checks and canonical
readback; do not weaken operation reuse rejection. Lost-response recovery
remains distinct from retrying a rolled-back transaction. Keep exact
request identities on identical retries and do not infer rollback from
network errors.

### A08 — Series preview/accept and outcome unknown (RETAIN + RISK; B15.2/B15.4)

`recurring-series-editor.tsx`, `remote-recurring-series-edit.ts`,
`temporal-occurrence-inventory-fence.ts`, `recurring_series_edit.py`.
Same-tab lease spans preview/review/accept; backend has scoped receipt
lookup, revision and fingerprint CAS, SERIALIZABLE mutation and bounded
retry of SQLSTATE 40001. Protected facts and converted first Event are
explicit exceptions. Current editor discards review after acceptance
error. If commit succeeds but response is lost, the next preview may be
stale despite a valid backend replay path. Reproduce commit-then-lost-
response, changed draft, stale preview and another-tab edits before
designing recovery. Do not blanket retry or silently accept new intent.
No proven persistence defect claimed in this static review.

## 4. Shared controls and rendering

### A09 — Clock, duration and civil-time separation (RETAIN; B15.1 review)

`features/temporal/time-segment.tsx` is the shared segmented input;
`objective-measure.ts` validates durations with safe-integer seconds.
`temporal-create-field-shared.ts` authors wall-clock duration, deliberately
not elapsed named-zone duration. `packages/time/src/index.ts` supplies
civil, named-zone and elapsed/double-zone operations.
`session-recording-time-rules.ts` works in absolute milliseconds and
preserves the minute minimum, pause gaps and parent boundaries. The
single start/end rules, midnight, DST gaps/folds, inclusive date-span
and historical factual correction have different contracts; do not
unify functions just because their inputs are strings or times.
Existing focused tests include field-shared, recurrence series time,
recording time rules, editor and schedule tests. A full cross-editor
boundary matrix must preserve those differences. Review any remaining
parser aliases before removal.

### A10 — Recurrence admission / finite bounds (RETAIN; B15.1 review)

Create/conversion `temporal-create-calendar-recurrence-fields.tsx`
and `recurring-series-editor.tsx` use the shared
`capTemporalRecurrenceCount` for the expected-count input, with max 730.
`recurring-series-bounds.ts` uses remaining inclusive/exclusive counts
and advances the boundary for from-next. The 730 open-series allowance,
30 remaining-occurrence warning and date-bounded mode are distinct
from finite input clamping. Retain positive and over-limit regressions,
DST and selected/past/protected cases. This is not a new allowance or
a proposal to cap date-bounded series. Real PostgreSQL renewal and
expiry remain part of their existing test owners.

### A11 — Timezone offset cache (CONFIRMED structure; B15.3)

`features/temporal-create/ui/temporal-time-zone-control.tsx` has a module
Map keyed by zone ID + date, and creates an Intl.DateTimeFormat for a miss.
No eviction is present in the examined helper. This is display offset
data, not account-scoped facts or Schedule authority. It uses noon UTC
for a date label; do not equate that label with exact resolved start/end
instants on a transition date. Profile many dates, zones, long sessions,
and repeated menus before selecting a bounded strategy. Preserve search
by GMT prefix, DST date-sensitive labels, dual-zone support and
Cancel/OK versus immediate Timeline zone behavior.

### A12 — Layout and measurement ownership (CONFIRMED structure; B15.3)

`timeline-day-stream.tsx`, `timeline-surface.tsx`,
`model/timeline-layout.ts` and associated CSS/model. Existing day windowing
and RAF-based handling reduce mounted scope, but overlap placement scans
previously assigned entries; geometry and card measurements can repeat
as details and runtime clocks change. Do not claim a measured complexity
or universal speedup from static source. Profile dense calendars,
long/overlapping events and independent clock updates. Preserve lane
ordering, semantic Area grouping, ruler mapping, focus, drag and
Inspector anchoring. Compare algorithm, render and layout separately
before adopting workers, containment or finer virtualization.

### A13 — All-day hook residual (CLOSED; retirement and focused verification PASS)

`apps/web/src/features/home/ui/timeline/timeline-date-lane-details.ts`
was introduced in `84963351` with its bar metadata consumer. The original
import/call and metadata were removed in `879e2eed`; the latter also added
the no-Area/Objective-metadata regression. The current lane and inspected
surface/day-stream/overlays do not call the hook. Its old Map still
contains obsolete-rejection eviction and has no independent invalidation
lifetime. Owner WSL `B15.1-REFERENCE-AUDIT.txt` at `8f8e8e7f` confirms the only
tracked non-doc reference is the hook declaration itself; the dynamic
import inventory has no consumer or glob loader for this module.
The Vite config uses route auto-splitting, not feature-directory loading.
Remove this orphan only; active bar, Inspector, Session controls and tests
are unchanged. Focused post-removal verification PASS at `2cb793fb6` (A22.3). The later November compact bar contract supersedes the older
October metadata prose; the documentation-only reconciliation is made
against the approved ledger and Inspector presentation, not a new
visual choice. Retain the all-day geometry/runtime tests.

## 5. Auth, backend and persistence boundaries

### A14 — Auth / context is a per-request boundary (RETAIN; B15.4)

`apps/backend/src/dante/context/dependencies.py` admits session cookie,
rejects ambiguity, derives authenticated principal/context and checks
CSRF for mutating context. `context/service.py` resolves account and
self-person context. `session_api.py`, `execution_policy_api.py`,
`occurrence_api.py` and Temporal `api.py` consume these dependencies;
existing ACL and owner-scoped database capability checks remain
authoritative. Audit individual route coverage, context binding, role
grants, CSRF, replay, error exposure and revocation in B15.4. Do not
interpret a visible control or frontend route as server authorization.

### A15 — Mounted Auth owner change (RISK, high priority verification; B15.4)

`apps/web/src/routes/_app.tsx` and `_app.home.tsx` mount AppShell/Home
without an explicit route-level Auth guard in the examined files;
`features/access/application/auth-session.ts` commits the auth query
after canceling its stale reads, not all Temporal state. The app-shell
account logout button is intentionally unavailable while Access has
the real logout flow. Per-subject state/caches do not generally carry an
Auth session generation. Same-origin credentials on a new fetch are
not proof that an already rendered projection has been cleared.
Reproduce mounted Home in tab A, logout/expiry/account change in tab B,
late old responses, navigation and new mutations; inspect canonical
owner rejection and local stale visibility independently. This is a
potential client confidentiality/correctness gap, not proof of a server
authorization bypass. Decide the proper Auth lifecycle owner in B15.4;
do not add a standalone Home-only security fix based on this observation.

### A16 — SQL, materialization and whole-series deletion (CONFIRMED workload; B15.3)

`application.py` uses owner-scoped scheduled and expected projections.
`routine_occurrence_materialization.py` coordinates source gates and
downstream checkpoints; `occurrence.py` evaluates recurrence history
and allowance before per-candidate writes. Existing serial ordering and
advisory/transaction locks protect deletion and materialization. A whole
series deletion traverses many lifecycle graphs; prior E2E slow-delete
evidence and B15.0 make it an important measurement workload. Capture
query plans/rows/buffers, statement families, lock wait, pool wait,
transaction duration and WAL separately on disposable data. Candidate
set-based operations or coverage/rank optimizations must retain the
same authoritative history/protection and whole-transaction outcome.
No SQL plan or live lock diagnosis was executed in this B15.1 pass.

### A17 — DB representation and current cursor (CONFIRMED static; B15.5)

`docs/database/dictionary/scope.json`, last numbered migration
`apps/backend/migrations/versions/20261213_196_deferred_session_deletions.py`,
`test_database_current_catalog.py` and current DB header agree on the
recorded revision/topology. 534 actual standalone JSON entries match
the declared 249/5/280. Embedded object counts are declared and have
historical owner catalog evidence; they were not freshly recomputed
from live PostgreSQL. Reconcile stale current-text `_141`/`_142`
navigation, not the applied migrations. Run Alembic heads, exact
Dictionary/mapping/live-catalog assertions and required upgrade proof
at the designated gate. No schema or migration modification here.

### A18 — API client and operation inventory (RETAIN; B15.5)

`test_temporal_openapi_inventory.py` freezes semantic route/operation IDs
and rejects retired withdrawal routes. `tooling/check-generated.mjs`
snapshots/regenerates and restores generated sources; 599 generated
client files exist. No client or backend changed since B15.0. That is
not proof they were synchronized at the baseline. Do not hand-edit
generated files or treat successful Web typecheck as drift proof.
Regenerate OpenAPI and Orval on the final source, verify byte-level
determinism and review resulting diff before the full gate.
Raw Web data adapters remain distinct from the generated contract;
review response validation and read models in later owning phases.

## 6. Documentation, tests and tooling

### A19 — Current-reference drift (CONFIRMED, documentation reconciliation)

The DB index's current header was revision 196 but its inner cursor was
141/142. Physical and Logical indexes still advertised October as
current, Home checkpoint still advertised B08 NEXT at 57, and frontend
entry map still routed to the historical B07 deferral. Product index
did not link several current contracts. This checkpoint relabels dated
facts as history, points present navigation to the owning references,
and reconciles the all-day prose in A13. Preserve closed Domain/Logical/
Physical model decisions and protected-main status; no global model
reopening or product/implementation change.

### A20 — Test registry / semantic quality (CONFIRMED inventory; B15.1/B15.5)

Owner log reports 550 registered/discovered files and 486 UNREVIEWED.
Exact reconciliation at `b2f95a5a`: the tracked tree and both discovery
implementations account for 548 filename-guard paths and 550 registry
paths. The two registry-only paths are `tests/prototypes/frontend-preprod-contracts.py`
and `tests/prototypes/world-focus-preprod-contracts.py`, explicitly added
by `verify_test_integrity.py`; both have their own official gate group.
No naming-only path exists in the tracked tree. Registry statuses are 64
QUALIFIED and 486 UNREVIEWED. These are file counts, not case counts. A green file is not automatic QUALIFIED.
The two newly verified owners have appended 9ce740743 evidence in
their existing registry audit notes; retain their statuses. Further
semantic review of test intent, refusal, cross-boundary scenarios,
fixtures and overlap belongs to the affected follow-up changes and
B15.5 under the mandatory test standard. Full-registry semantic qualification has not been achieved.
No assertion removal, skip, xfail or threshold change authorized.

A bounded path-based inventory of Home/Temporal/Temporal Create Web tests,
Temporal PostgreSQL integration, and the named Temporal/Timeline/Draft
Vault/Activity/Event/Schedule browser paths identifies 274 registry records
(223 UNREVIEWED, 51 QUALIFIED). This deliberately excludes some shared
and backend unit owners; it is not the complete Temporal contract graph.
A green component suite does not establish real-stack coverage.

**2026-12-18.** Structural check on `556e8a8d1` matched 552 registered files
to 552 discoveries. 481 entries still carry UNREVIEWED. This check covers
registration and imports. It cannot certify the assertions in each file.

### A21 — jsdom and i18next warnings (CONFIRMED test-log observations; B15.1/B15.5)

**2026-12-18.** Web passed 1,721 cases. The log still contains 11
i18next initialization warnings and 31 unavailable canvas context messages.
No suppression added. Keep the limits on translation and graphics evidence.

The earlier 1169-pass run reported `NO_I18NEXT_INSTANCE` in some
component tests and unavailable Canvas context in jsdom. These are
test-environment warnings, not demonstrated product bugs. Audit
whether each owning test asserts localized text/graphics or only
structural state. Use real translation initialization or a deliberate
fixture and real browser graphics verification where needed; do not
mute warnings globally or replace graphics with mocks and claim a
browser PASS. Checked representative current files: Home page, Create
entry authoring and all-day layer explicitly initialize the real Web i18n
fixture/language; Event/Activity Inspector and ContextRail have different
adapter mocks and no equivalent initialization in the inspected source.
Investigate actual translation boundary rather than changing production
copy to satisfy tests. Keep structural jsdom checks distinct from
browser graphics and localized accessible-name acceptance.

### A22 — Older runners and temporary artifacts (CLOSED for identified paths; verification PASS)

Tree inventory includes 12 old `tooling/verify-b14-*-local.sh` scripts
and dated `tooling/testing/verify_static_repair_20261013.sh` /
`verify_work_handoff_20261014.sh`. They may contain useful focused
acceptance, historical commands or stale executable references.
The authoritative gate is the 27-group `verify-all-current-tests-local.sh`
with complete/parallel wrappers, not the name of a legacy runner.
Check reverse references, actual command inventory and unique evidence
before archive/removal. Do not remove executable regressions or
migration files merely because their names are old. Research scripts
under docs are non-authoritative experiments, not registered tests.
No repository-wide absence/temporary-file certification yet.

#### A22.1 — Actual runner command inventory at `b2f95a5a`

All 14 listed legacy scripts were read. Every explicitly extracted
repository-relative Python/TypeScript source/test/migration path resolves
in the complete tracked tree (static check, not execution or dynamic
reference proof). Their selected test files remain valuable; the scripts
are not separate sources of contract truth.

| Runner scope | Observed side effects / disposition |
| --- | --- |
| `verify-b14-m4-local.sh` | Pull, API generation and conditional add/commit/push of generated API files. Historical publisher; do not use as a current check. |
| `verify_static_repair_20261013.sh`, `verify_work_handoff_20261014.sh` | Pull, whole-tree formatting, conditional `git add -u`, commit and push. Historical mutating repair; not general validators. |
| `verify-b14-m5-local.sh`, `verify-b14-m5-objectives-local.sh` | Pull and API generation; focused historical evidence; not the canonical current qualification. |
| `verify-b14-m5-ui-acceptance-local.sh` | Pull and selected PostgreSQL/Web checks. |
| `verify-b14-draft-vault-local.sh`, `verify-b14-session-home-workspace-local.sh`, `verify-b14-session-live-local.sh`, `verify-b14-session-panel-local.sh` | API generation and selected tests; generation changes local artifacts. Preserve explicit generated-client review discipline. |
| `verify-b14-oct12-regressions-local.sh`, `verify-b14-session-desk-realapp-fixes-local.sh`, `verify-b14-session-home-workspace-repair-local.sh`, `verify-b14-session-live-repair-local.sh` | Focused historical tests/quality checks; no executable automatic Git publication identified. |

Canonical `verify-all-current-tests-local.sh` declares exactly 27 groups;
`run_parallel_gate.py` derives its inventory from it and offers a 24-group
no-browser option, which cannot qualify browser acceptance. The three
browser groups are separate Session-panel fixture, non-auth fixture and
real-stack routes. Do not equate the former with real PostgreSQL or all
three real-stack browser projects. Historical one-shot scripts must not
be run just to find out if they are still needed. At that earlier review these scripts were candidates, not yet removed.
The owner reference proof and retirement disposition follow below.

Root Prettier and ESLint configuration explicitly excludes `docs/`;
backend Ruff gate runs within `apps/backend`. The imported research
scripts are outside the registered test discovery roots and do not add
production dependencies or qualify the application. Keep their evidence
classification; do not move them into executable tests by accident.

#### A22.2 — Owner reverse references and bounded retirement

Owner supplied `B15.1-REFERENCE-AUDIT.txt` at `8f8e8e7f7c8ab3c8c6bec0f2f2a17a40a4c3cc89`: one
non-doc match (the orphan hook definition), 12 documentation files,
21 dynamic/type import lines, none loading this orphan. No executable
caller of any of the 14 legacy runner basenames was found. Vite config
and current gate review support the result; arbitrary external scripts
and ignored local files are outside the evidence. All 64 distinct
explicit test targets extracted from the scripts are still registered.
None of the 15 retired paths is a registered test. The current 27-group
gate, parallel/complete wrappers, underlying tests, registry, generated
client, migrations and product contracts are preserved. Historical
compile/format/auto-publication commands can be recovered at the pinned
predecessor; they are not current gate groups.

| Retired path | Original blob |
| --- | --- |
| `apps/web/src/features/home/ui/timeline/timeline-date-lane-details.ts` | `4d5c206f53f1bd79060f340ad4de04be4391de39` |
| `tooling/testing/verify_static_repair_20261013.sh` | `88a88a08ece94ffe65d86d2eb8c1049a9f55cbbd` |
| `tooling/testing/verify_work_handoff_20261014.sh` | `7f9a184e567c72d037a2b6dc44231dac900d3689` |
| `tooling/verify-b14-draft-vault-local.sh` | `8ba192e2149b1e65ffbeb0ad8cc571c4403543fe` |
| `tooling/verify-b14-m4-local.sh` | `9fe369e633b001fa01d1089b63112dbbd8949776` |
| `tooling/verify-b14-m5-local.sh` | `492b132c57264a329fd61a2df07cff0f67ec6ea1` |
| `tooling/verify-b14-m5-objectives-local.sh` | `82b476ff7567734f659577833893f5c3e0455a08` |
| `tooling/verify-b14-m5-ui-acceptance-local.sh` | `e7b8a8ca9776f86f5aa5dd0098b70ee1de7f7e62` |
| `tooling/verify-b14-oct12-regressions-local.sh` | `97ee898686d08265d744caf90267da827a8cf2ba` |
| `tooling/verify-b14-session-desk-realapp-fixes-local.sh` | `82ea3d67e3ce35186c6e80d981dc1eaef1faeabb` |
| `tooling/verify-b14-session-home-workspace-local.sh` | `28013d50c9913b8dd441fd13908a76c1fda79156` |
| `tooling/verify-b14-session-home-workspace-repair-local.sh` | `0cbca9a8894bd927edfb10d352bc51bd39d6d9a7` |
| `tooling/verify-b14-session-live-local.sh` | `daa4caa797d78df799c486e6b4acc56dd5c17e20` |
| `tooling/verify-b14-session-live-repair-local.sh` | `b7d95a161480ab4ba6495889b7a533d9cd8bdf01` |
| `tooling/verify-b14-session-panel-local.sh` | `52fa49130ae58b76a37045f4a35b7c3a4dee25ff` |

Recovery: [pinned predecessor](https://github.com/MattiaRubino/dante/tree/8f8e8e7f7c8ab3c8c6bec0f2f2a17a40a4c3cc89)
contains the exact old bytes; use `git show 8f8e8e7f7c8ab3c8c6bec0f2f2a17a40a4c3cc89:<old-path>`
for inspection only, not to execute obsolete publishers. Use the
[current testing standard](../development/testing-standard.md) and
[canonical gate](../../tooling/verify-all-current-tests-local.sh).
Older documents with active-sounding commands receive dated supersession
notices; existing dated evidence remains intact. The already explicit
historical Session live gate and Session panel scope are left unchanged.
Focused checks were NOT_RUN at publication; the owner subsequently
executed them successfully, as recorded below.

#### A22.3 — Owner-local focused verification at `2cb793fb6`

Guarded clean-branch fast-forward from `8f8e8e7f7` to `2cb793fb6`;
`git diff --check HEAD^ HEAD`, filename/registry checks and Web
`tsc --noEmit` completed successfully. Architecture checker reported
no dependency violations (1,387 modules, 4,138 dependencies).
Vitest 4.1.11: layout 5, runtime 10, state 5, layer 8 = 28/28,
4/4 files in 6.20 s. The command returned to the shell with `set -e`.
No database, browser or full release gate claimed. The retirement
removed 15 files / 1,244 lines (one unused Web module and 14 obsolete
runners); 10 documentation files were reconciled. The 550 registered
test paths and 27 canonical gate groups are preserved. No additional
runtime behavior change. A filename scan of the final 3,951 tracked
blobs (4,175 tree entries) found no tmp/temp/scratch/backup/__pycache__,
*.bak/*.orig/*.rej/*.pyc or test-results/playwright-report paths under
the checked patterns. This is not a scan of ignored files, all possible
temporary names, or sensitive-content detection.

### A23 — Baseline coverage and observability (CONFIRMED limits; B15.3/B15.4)

Keep the baseline's exact SHA, journey definitions, WSL environment,
missing first move-setup sample and distinction between DOM and second
frame. Preserve no-store/canonical confirmation; correlate HTTP spans,
database family timings, pool and lock observations before causal
attribution. Existing instrumentation and research notes are useful,
but the imported research is not direct runtime evidence. Re-run
matched cold/warm, typical/dense, slow network, concurrency and long
session scenarios at the relevant phase. Review privacy, sampling,
resource limits and alerts separately. Never infer CPU/latency
savings from the number of HTTP requests alone.

### A24 — Full release and environment-dependent acceptance (OPEN; B15.5)

The last owner Web check does not exercise fresh migrations, real
catalog, browser interaction, deployment configuration, provider/native
acceptance or the 27-group full gate. Run targeted acceptance only
when required by subsequent changes; final qualification must use one
SHA/worktree fingerprint, all mandatory groups and honest failures.
Retain B15.0 as the comparison reference, not the current release gate.

### A25 — Browser gate proof strength (CONFIRMED structural gap; B15.5)

`tooling/testing/run_real_stack_playwright.py`: lines 82–175 verify exact
Chromium planning/partition identities from `--list`; lines 278–341
use a count for each normal project and the concrete number of
`<testcase>` elements for JUnit. The fast Chromium completion at
1096–1102 also compares counts and a global skip threshold, not the
individual identity of every JUnit case. A report replacing one expected
case with another duplicate could preserve the count; a new skip could
replace an old skip without exceeding four. This is a limitation of
the verification invariant, not evidence that any actual Playwright run
lost or duplicated a case. The one-worker, no-project serial fallback
at 1254–1269 returns Playwright exit status directly and does not apply
the independent per-project JUnit check in that branch.

Before final qualification, consider matching the collected and recorded
case identities per project and partition, with multiplicity, reviewed
skip IDs/reasons and explicit complete coverage. Preserve all three
browser projects, zero retries, independent test accounts, real DB
isolation and the partial-diagnostics distinction. Regression obligations:
same-count missing/duplicate case, changed skip identity, interrupted
report, project substitution, filtered selection and serial/parallel
equivalence. Do not alter the runner or accepted test outcomes during
this audit. The 39/103/142 numbers remain historical, not the current
live Playwright inventory. Obtain actual collection output before
B15.5, not a regex estimate.

### A26 — Coverage owner reconciliation (RETAIN + gaps; B15.2/B15.4/B15.5)

Current source inspected at `b2f95a5a`; these are existing assertions,
not a new execution result.

| Concern | Existing owner and evidence in source | Remaining proof |
| --- | --- | --- |
| Recording retry after lost successful response | `e2e/auth/temporal-session-recording-editor.spec.ts:2066–2138`: actual route.fetch then abort, canonical committed record, identical retry payload and unchanged recordings | Retain and rerun after final source; add staged-deletion and changed-intent ambiguous outcomes where not already covered. Do not duplicate the simple lost-response journey. |
| Stale recording correction | Same file 2144–2214: second page, changed material state, stale 409, draft remains, canonical reread unchanged | Distinct from Auth account change or cross-device identity. |
| Recording time/children | Existing 66 component cases; time rules 17 PASS in owner log; E2E cases include DST repeated hour, 100 children, paused intervals and deferred removal | Browser/PG run on final candidate. Preserve editable invalid drafts and no mutation before Save. |
| Finite all-day recurrence and renewal | `e2e/auth/temporal-all-day-regressions.spec.ts:325–358` verifies 730 input clamp and last of three bars; 365–457 intercepts renewal HTTP for the UI 30→29 and conflict states | UI interception is not a real 730-expiry/renewal transaction proof. PG owner `test_occurrence_checkpoint.py` has the open allowance, replay and concurrent checkpoint cases; retain those and current browser journeys. |
| Structural series review | `temporal-occurrence-inventory-fence.test.ts:224–287` asserts preview → accept → queued checkpoint ordering; separate cases cancel/reject and retain 409. PG scoped edit owner tests protected future/selected/local cases | Same-tab mocks are not cross-tab DB proof. Unknown successful accept response remains A08; separate from already covered recording lost response. |
| Draft capacity atomicity | `e2e/auth/draft-vault-real-lifecycle.spec.ts:600–684` checks full-capacity Move 409, original remains, one deletion frees slot and retry accepts | Retain real-stack verification, distinguish three non-auth stress journeys in `draft-vault-new-stress.spec.ts`. |
| Objective result veto | PG `test_objective_atomic_edit.py` has atomic edit/retirement replay and recorded-result veto; `temporal-stateful-runtime.spec.ts` has Event Objective and live Activity factual preservation | Current real stack/PG, manual product acceptance, owner-scoped access. |

The full recording spec also contains real hard-delete and recurrence
isolation cases. Do not add a new file for every gap when an existing
owner already exercises the invariant. Assertions, fixtures, refusal
and exact execution evidence must all be checked before QUALIFIED status
changes. No registry status promotion in this supplemental pass.

### A27 — Active navigation recheck (CONFIRMED bounded)

Ten current entry-point documents (docs/Product/Frontend/Home/Database/
Logical/Physical indexes, this register, active handoff and active plan)
were checked against the complete `b2f95a5a` Git tree: 110 relative
Markdown links resolve and all 14 linked heading anchors match the
target heading or explicit ID (three anchor target documents). Handoff
and roadmap checks use their current portions rather than old dated
instructions. This is a bounded path/heading check, not a full Markdown
renderer or semantic audit of every historic reference. Git tree has
4,190 entries including directories. The one commit between owner-tested
`9ce740743` and `b2f95a5a` changes 13 documentation files only.
Protected main read independently as `981f6cf9ad985d0b811bc4172c12a7529fbc9b15`;
candidate ahead 4,773, behind zero at this review. Do not infer the
owner's current local state from the remote tree.

### A28 — CSS ownership and cascade layering (CONFIRMED structure; B15.2/B15.3)

At `2cb793fb630a2a3b89eb49bf074f8a8ba3d3a70b`, the complete tree has 71 CSS files (581,426 source
bytes) and 370 TS/TSX files including tests under Home, Temporal and
Temporal Create. This is a path inventory, not shipped CSS, coverage,
bundle or runtime cost. Read 12 principal CSS owners in detail
(timeline.css, home.css, home-m1.css, activity-edit-panel.css,
activity-session-recording-editor.css, timeline-material.css,
timeline-tokens.css, timeline-reference-lock.css, temporal-panel-controls.css,
temporal-create-u1-polish.css, temporal-editor-section-typography.css,
temporal-create-time-visual-parity.css). Review relevant imports and
representative geometry/authoring assertions separately.

- `home-page.tsx:1–5` imports the Home base, M1, skin, U1 layout and
  central-stage geometry. `timeline-surface.tsx:24` imports timeline.css;
  `timeline-header.tsx` imports timeline-material.css and
  timeline-reference-lock.css, which imports timeline-tokens.css.
  Actual output ordering must be checked in a production build, not
  assumed solely from individual import statements.
- `timeline-material.css:10–24` fixes desktop Home Timeline height;
  `timeline-reference-lock.css:395–424` intentionally supersedes that
  constraint for the resolved Home row and absolutely positions its
  internal frame. `timeline.css:525+` defines base frame sizing.
  Moving/removing one rule may restore an old height feedback loop.
- The base card heading/time/title and reference-lock variants share
  selectors and properties; layout, compact Week, identity badges and
  lower details have deliberate distinctions. Example: the card
  heading changes flex to grid under scoped reference-lock rules.
- Shared `temporal-panel-controls.css:428–570` defines the Advanced/Edit
  interval grid with distinct remove-track, medium and narrow cases.
  Its repeated selectors and !important declarations are evidence of
  cascade layering, not proof of dead CSS. Activity Edit imports
  multiple Create layers at lines 61–83; recording editor imports its
  own plus U1/core/date-picker CSS at 27–30. Preserve shared scale,
  Quick compact mode, semantic Life Area colors, visible error states
  and reduced-motion behavior. Existing !important rules include
  accessibility/motion and intentional focus/geometry overrides.
- `timeline.css` is 86,094 bytes / 3,447 lines; base Home files
  are 36,481 and 33,797 bytes. Size alone does not establish a bottleneck.
  `timeline.css` uses will-change for transform and drag left/top,
  and blur for floating controls; `home-m1.css` uses size containment
  on the rail. Profile layers, paint, geometry and actual loaded CSS
  before choosing any containment or compositing changes.

Disposition: retain all active styles now. B15.2 reviews ownership and
needed consistency corrections; B15.3 may simplify measured expensive
or redundant style/render paths with computed-style equivalence and
browser proof. No blanket !important removal, no arbitrary breakpoints,
no visual redesign. Full selector reachability/coverage requires actual
browser state and is not certified by this audit.

### A29 — Shared component and modal ownership (CONFIRMED duplication; RISK; B15.2/B15.4)

Existing shared authorities already include TemporalAuthoringTitleRow,
TemporalCreateDatePicker, TemporalTimeZoneControl, TimeSegment,
ExistingRecurrenceControl and the authoring typography/control layers.
ActivityEditPanel uses those rather than independent replacements.
Retain these and the deliberate clock/duration/civil-time boundaries
(A09–A10). Review component extraction only where contract parity is real.

Compared five confirmation components: TemporalDeleteDialog,
SessionAttemptDeleteDialog, ObjectiveRecordingDeleteDialog,
UnsavedChangesDialog and DraftVaultCapacityDialog. Session and Objective
deletion confirmations have near-identical portal/focus/Tab/Escape/busy
mechanics and share the session-attempt-delete class names, but their
domain intents are different. ObjectiveRecordingDeleteDialog does not
import that CSS directly; it relies on the surrounding import graph
(ObjectiveControls and use-objective-recording-edit are consumers).
A standalone or lazy-loaded consumer may lack the stylesheet: verify,
do not assert it currently fails. TemporalDeleteDialog has arbitrary
choices and backdrop dismissal; UnsavedChangesDialog is nested locally
and parent-managed. DraftVaultCapacityDialog restores focus and handles
Escape in a React handler but has no explicit Tab trap in its own source.
Check actual parent/inert behavior before classifying a keyboard defect.

`timeline-overlays.tsx:831–852,914–965` manages body/root scroll lock,
inert siblings and document capture focus/Escape; nested dialogs use
window capture or local handlers. Series review has its own document
capture handler (recurring-series-editor.tsx:505–532). This is a
coordination risk for nested portals, busy or replaced modal, disconnected
opener and keyboard return, not proof of a reproduced focus escape.
Possible common lifecycle primitive after reproduction; keep confirmation
copy, exact scopes, transactional veto, Save-only staging, independent
Objective versus Session outcome and explicit cancellation unchanged.

### A30 — Visual/component verification ownership (RETAIN + gaps; B15.2/B15.5)

Source review at `2cb793fb6`; no new browser execution.

| Existing owner | Evidence in source / use |
| --- | --- |
| `apps/web/e2e/timeline-hardening.spec.ts` | Actual browser computed styles/rects: scope replaces Inspector, current-time line, actions/title/Area rows, equal Session controls, list scrolling and Objective truncation, Edit interval/button scale, card drag and marker geometry. Fixture, not PG proof. |
| `apps/web/e2e/temporal-create-unified-ui.spec.ts` | Quick/Advanced symbols, all-day Create/Edit grids, title geometry, time fields, shared typography, Activity/Event recurrence and palette, responsive controls; actual browser assertions. |
| `timeline-inspector-header-layout.test.tsx`, all-day layer/layout/runtime/state and model tests | Structural/order and pure geometry contracts. Header checks recording duration before intervals and no Activity-only controls for Event. jsdom is not computed browser layout. |
| `temporal-delete-dialog.test.tsx`, `objective-recording-delete-dialog.test.tsx`, `draft-vault-capacity-dialog.test.tsx` | Existing Escape/cancel/busy, portal/focus return and Objective Tab checks; capacity content/dismissal. Extend existing owners for missing nested real-browser focus, not a duplicate blanket suite. |
| `apps/web/e2e/auth/temporal-objective-recording.spec.ts` | 20 named V2-OBJ real journeys in source: five manual results, edit and removal, numeric/duration boundaries, reload, live six measures, main/child non-performance, 40+ results, protected recurring facts, duplication, hard deletion, stale cross-tab and atomic Activity edit. Preserve these as distinct real-stack obligations. |

For a later CSS/modal/shared-control change, compare fixture browser
geometry and real-stack cases on the same candidate; include Day/Week,
all-day/multi-day, narrow and desktop widths around existing breakpoints,
Quick/Advanced/Create/Edit/Inspector, long localized labels, focus and
keyboard, pending/refused actions, and reduced motion. Check actual
CSS import graph, effective values and old/new screenshots before
retiring selectors. No new visual acceptance or native-device proof.
No test assertion or registry qualification status altered in closure.

## 7. B15.1 closure checklist (bounded scope)

- [x] Pin active branch/source, preserve prior evidence and record the
  latest owner Web verification.
- [x] Review representative Timeline, organization, Session recording,
  series preview/accept, cache and Auth boundary flows; classify
  their findings, guardrails and destination phases.
- [x] Inspect shared clock, duration, civil time and recurrence
  boundary owners; distinguish intentional domain differences from
  candidate duplication. Record risks for later verification.
- [x] Reconcile the identified current-document cursors and all-day
  presentation contract; retain historical evidence.
- [x] Compare static migration/Dictionary/generated inventory to current
  recorded evidence, without asserting a fresh live catalog PASS.
- [x] Obtain exact branch-wide references for A13 and A22; review dynamic
  discovery, test ownership and historical documentation. Retire only the
  15 verified paths; post-removal validation PASS at `2cb793fb6`.
- [x] Complete bounded residual style, component, test-owner and tooling
  review (A28–A30, A22.3); record structural observations, actual proof
  and follow-up obligations. No exhaustive selector or monorepo audit.
- [x] Recheck bounded active navigation paths and anchors (A27); previous
  reconciliation retained historical sections. Full historic-document
  compaction and unique-evidence review remain required for retirement.
- [x] Read all 14 candidate legacy runner command bodies, map current gate
  ownership and flag mutating runners (A22.1); classify JUnit proof gap
  and existing high-risk test owners (A25–A26). Reference proof and
  retirement recorded in A22.2.
- [x] Record final disposition for every finding (§8) and hand off to
  B15.2 without broad implementation. The 486 UNREVIEWED registry
  files are not semantically qualified by this review.

B15.1 is closed for the agreed bounded audit, cleanup and current-reference
reconciliation. It does not certify performance, security or release
readiness. No open audit finding is silently treated as fixed.


## 8. Final disposition and handoff to intervention phases

The following covers all 30 findings exactly once. Closure here refers
to completing the audit/disposition, not resolving all implementation
risks. The [B15.2 inventory](../ROADMAP.md#deferred-work) now separates
supported-behavior repairs from owner choices and deferred features.
The original review labels below retain their historical scope. Use the
current plan for interventions and verification.

| ID | Disposition | Owning next work / evidence |
| --- | --- | --- |
| A01 | SHARED HOME READS VERIFIED | Six paths once per initial burst. Retain color, conflict, reorder, recurring assignment and override tests. Refresh after checkpoints. |
| A02 | CHECKPOINT PATHS VERIFIED | Two matching window starts without sources, three with a source outside priority. Batch ordered candidate calls in groups of at most 64. Retain final read, rollback and replay. |
| A03 | BOUNDED REUSE VERIFIED | Keep Inspector and editor reads independent from grouped Timeline lists. Check membership for Draft visibility. Read scope protection and state in parallel, rejecting mismatched revisions. |
| A04 | BOUNDED REFRESH VERIFIED | Group up to 24 Timeline subjects. Preserve newer named reads, broad invalidation and recovery of surviving siblings. Keep delayed Pause, timed and all-day isolation and one rail refresh per accepted replan. |
| A05 | RETAIN VERIFIED FIX | 9ce740743 Web PASS; B15.5 same-candidate qualification. |
| A06 | COMPONENT AND BROWSER CHECKED | Inspector remounts in the tested path. Keep same-mounted identity tests. A15 covers mounted Auth changes. |
| A07 | REAL RETRY CHECKED | Recording POST committed before delivery failure. Identical retry retained one fact and the pending sibling. Preserve stale-clock checks. |
| A08 | BOUNDED RECOVERY VERIFIED | Keep manual same-intent retry, stale preview and competing tab 409, owner-scoped replay and fresh four-day readback. Recovery lasts for the open review. |
| A09 | RETAIN DISTINCT CONTRACTS | B15.2 review genuine shared-control defects, B15.5 cross-editor time proof. |
| A10 | RETAIN DISTINCT CONTRACTS | Compare owned recurring Event profiles across 197 and 198 around the Rome clock change. Keep scope, exclusion and allowance proof in B15.5. |
| A11 | BOUNDED OFFSET RETENTION | Two dates with a per-menu cap. Recheck fractional zones and transition dates after eviction. No heap-size claim. |
| A12 | DENSE PLACEMENT VERIFIED | Group ranks and one collision scan per card. Retain browser geometry checks. Exact repeated-hour geometry and per-component costs remain open. |
| A13 | CLOSED | Orphan retired; 2cb793fb6 focused PASS. |
| A14 | RETAIN AUTHORITY | Temporal dependency inventory and targeted PostgreSQL actor tests recorded. Keep request-level context and write guards. Wider ACL review remains open. |
| A15 | EXPLICIT LOGOUT FIXED / HIGH RESIDUAL | Home and Inspector leave on same-origin logout in three browsers. Keep expiry, missed notifications and account replacement with the later Access review. |
| A16 | READ AND BOUNDED WRITE CHANGES VERIFIED | Local JIT policy includes Session impact. Reuse accepted Occurrence instants in 198 and inventory instants after anchor validation in 199. Retain independent Activity traversal and ordered deletion for real attempts and subtrees. Complex series, dense filtering and lock attribution remain open. |
| A17 | STATIC RECONCILED / PROOF OPEN | B15.5 migration/live Dictionary/catalog/upgrade proof. |
| A18 | RETAIN / PROOF OPEN | B15.5 generated drift and operation inventory. |
| A19 | CLOSED IN REVIEWED CURRENT SCOPE | Historical evidence retained; pre-main compaction separately under lifecycle policy. |
| A20 | INVENTORY RECONCILED / SEMANTIC PROOF OPEN | 552/552 and 486 UNREVIEWED after the read-transaction regression. Continue affected test-owner review through B15.5. |
| A21 | OPEN TEST-FIXTURE QUALITY | B15.5 verify localization and Canvas boundary, no masking. |
| A22 | CLOSED IN IDENTIFIED SCOPE | 14 obsolete runners removed and focused checks PASS; gate/test targets preserved. |
| A23 | LOCAL SIGNALS CHECKED | Separate scope choice and enabled title from the historical Edit container. Count grouped and single Session requests. Keep incomplete frames, missing HTTP durations and modified-source diagnostics visible. External alert delivery, broader log review and restore rehearsal remain open. |
| A24 | OPEN RELEASE ACCEPTANCE | B15.5 full qualification, B15.6 protected-main verification. |
| A25 | OPEN GATE INVARIANT | B15.5 exact case/skip coverage proof. |
| A26 | LOCAL REGRESSIONS CHECKED | PostgreSQL image and web fixture failures reproduced and addressed locally. The Session block includes fixture and authenticated Chromium checks. The complete same-candidate run remains open. Hosted CI excluded by owner. |
| A27 | CLOSED BOUNDED NAVIGATION | Checked paths/anchors; pre-main historical compaction remains separate. |
| A28 | MOBILE HEADER CORRECTED | Narrow header overflow reproduced and fixed. Retain center hit tests. Other CSS changes require separate evidence. |
| A29 | BOUNDED DIALOG CHECKS | Keep Escape, focus loop and return, manual retry and mobile Draft dismissal. Other nested dialogs remain outside this proof. |
| A30 | OWNERS RETAINED / PROOF OPEN | B15.2 identify required fixes, B15.5 browser and real-stack validation. |

The owner completed the [B15.2 reconciliation](../ROADMAP.md#b152-reconciliation-closure-and-remaining-obligations).
Follow the [three-package plan](timeline-temporal-operational-roadmap.md#b153--improve-and-verify-performance).
Use the [Session comparison](timeline-temporal-operational-map.md#b1531-repeatability-and-session-verification)
at `be1e93196` for reader counts and the [matched Start measurements](timeline-temporal-operational-map.md#b1531-verification-after-the-start-change)
at `922af95a1` for feedback after acceptance. A15 still blocks wider reuse.
Match each selected intervention to the contract,
the affected journey and its controls. Preserve the reference workload,
refusal and replay tests. Recheck dated research findings before changing
code. Keep new features frozen.

**Limits at B15.1 closure.** The static review sampled the active Temporal vertical and
shared owners, not every line, style or test in the monorepo. The
owner Web suite (1,169) and the all-day cleanup suite (28)
are different source anchors. No new PostgreSQL, actual browser,
production build or security/load proof was obtained in this closure.
No new code/test/tool changes accompany the closure docs. Unresolved
risks and proof obligations above are mandatory inputs to later scopes.
