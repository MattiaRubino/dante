## B15.6 Integration

**2026-12-18.** [PR #92](https://github.com/MattiaRubino/dante/pull/92) merged the Timeline into protected main.
GitHub reported the PR merged. The local fast-forward matched its result.

| Verified object | Git identity |
| --- | --- |
| Merge | `ff1376fc27daa9db6fde4a87f34be678da5d978c` |
| First parent, prior main | `981f6cf9ad985d0b811bc4172c12a7529fbc9b15` |
| Second parent, reviewed Timeline tip | `ca9d369def5962fa3d4044027f6e622388b3d944` |
| Identical tree on PR tip and merge | `7b4601f22bc0e5210a965e5d01e5d39501911627` |

The PR head contained the current base, had no unresolved threads and
was merged with an expected-head guard. GitHub removed the remote source
branch automatically. The application, packages, tooling, workflows and
infrastructure matched the [24-group local run](#b155-local-closure).
A later document check passed 26 targeted tests. The stricter optional
TypeScript unused-parameter diagnostic still flags a World Focus test.
The browser campaign spans revisions. Full single-revision qualification
and owner real-app acceptance remain separate.

The owner adopted [local verification](../development/branching-and-environments.md#local-verification-policy).
Backend CI, Frontend CI and Dependency Review stayed disabled. A separate
automatic Dependabot uv graph update on the merge was
[cancelled](https://github.com/MattiaRubino/dante/actions/runs/50265907700).
Dependabot alerts and graph freshness are independent of local audit results.
Earlier checkpoints below retain their original scope, dates and limitations.

## B15.6 Documentation and cleanup

**2026-12-18 · Pre-merge documentation checkpoint.** Start with
[Timeline behavior](../frontend/home/timeline.md), the [Temporal API catalog](../architecture/temporal-api.md)
and the [database record](../database/timeline-temporal-operational.md).
The [execution plan](timeline-temporal-operational-roadmap.md#b156--close-and-integrate)
retains the remaining criteria. The [local qualification limits](#b155-local-closure)
still apply. No new browser result, AI tool authorization or integration claim.

- Inventory at `4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5` covered 212 distinct
  Temporal operations, 172 paths and 41 Python route modules, including 87
  session-context handlers and 125 with additional CSRF checks. Three POSTs
  use the former context. Check the handler before classifying a proposed effect.
- Of 115 files under the workstream prefix, 40 dated closure records are now
  indexed in [one historical evidence dossier](timeline-temporal-operational-validation.md).
  The similarly named Create mini-roadmap is a separate reference used by
  the Dictionary. Preserve scope freezes, test matrices, proof and decision
  records where they carry independent contracts or traceability.
- The three temporary handoffs are retired. For Quick and Advanced Create,
  time modes, reminder sequencing and planning, use the functional guide above.
  The [Activity and Session contract](../domain/decisions/activity-session-operational-lifecycle-v2.md)
  and [bounded hierarchy](../domain/decisions/activity-subactivity-session-bounded-v1.md)
  own the later rules on execution, containment, guard policy and truthful
  recording. Historic U3 and U5 observations are indexed in the dossier.
- The former rolling handoff mixed dated observations with obsolete next steps.
  B15 measurements, regression decisions, account allocations and constraints
  stay with their blocks below. The [deferred list](../ROADMAP.md#deferred-work)
  owns future scope. The dossier preserves access to prior diagnostics by
  revision. Use the current contracts for behavior and the testing standard
  for new evidence. Ignore historical instructions to run old scripts.
- Keep the receipt and freshness checks on writes, separate updates for
  surviving subjects and scoped invalidations. Keep the existing UI and the
  pause on broader Access, Grafana and Week work. No new feature decisions.

### Acceptance boundary

The local checkpoint predates the integration decision. See the
[merge record](#b156-integration) for the subsequent policy and result.

## B15.5 Local closure

**2026-12-18. Bounded local scope complete.**
The owner closed the [14 browser blocks](#b155-timeline-browser-progress)
and the [individual follow-ups](#b155-residual-review-closure). The 561
browser executions represent 187 scenarios on three engines across
revisions. Three renewal cases use controlled responses. None ran again
for this checkpoint. The [full qualification reference](timeline-temporal-operational-roadmap.md#b155--qualify-one-final-candidate)
still requires single-revision coverage and owner review. Keep the
[protected field cases](../ROADMAP.md#b152-reconciliation-closure-and-remaining-obligations)
visible. No claim of exhaustive parity, release acceptance or integration.

### What the Timeline preserves

The [North Star](../product/product-identity-and-north-star.md#8-effort-execution-outcome-and-progress)
distinguishes execution, outcome and progress. Continuous Timeline and
Giorno show planned Activities and Events. An Activity can have multiple
[Sessions](../domain/concepts/session.md). A recorded attempt alone cannot
establish an Objective result or Goal progress. Keep the independent
[recording and review checks](#b155-session-recording-editor) and
[Objective result checks](#b155-objective-recording).

- [Calendar reads and colors](#calendar-windows-and-life-area-colors)
  and [Activity Edit](#activity-edit-and-populated-calendars) reuse bounded
  reads. Keep fresh edit data, per-owner checks, revision invalidation
  and the distinction between the selected date and the scroll window.
- [Focused corrections](#b155-focused-corrections) reduced redundant
  Inspector reads and large-series deletion time. [Residual checks](#b155-residual-review-closure)
  covered the closing Inspector and review rail. Large deletions still
  exceeded two seconds in samples. Retain the ordered writes and existing
  retry semantics. A card can shift before a press.
- Firefox in WSLg still showed about 50 ms p95 frame intervals. Native
  graphics performance is unverified. WebKit Fetch errors clustered
  near navigation without a proven cause. One Event produced one card
  in the repeated hour. Two distinct Events can share a local label.
  No display change. Week, broader Access work and Grafana remain deferred.

### Closing evidence

WSL Ubuntu 24.04, local Docker 29.8.2, PostgreSQL 18.6, Node 24.19.0
and pnpm 11.22.0. The initial sequential selection of the 24 non-browser
groups passed on `209be353ceae53cb2da0287fde743fb21e5be66e`.
The dependency correction below prompted a second complete local run on
`556e8a8d1a26f8e546ceea8f2b96476e86227a47`, clean tree
`1326d652860384156cc48243feac56c05cdf1668`.

`python3 tooling/testing/run_parallel_gate.py --without-browser` passed
24/24 groups with stable sources. The three Playwright groups were
excluded explicitly. Local logs and group timings live in
`temp/dante-parallel-gate.c652xfl_/NORMAL_GATE_SUMMARY.md`, with the group
manifest, PostgreSQL selection and logs alongside it. The initial run
is under `temp/b155-normal-wnzi4xbo/`. Count the closing run once.

| Boundary | Passing cases |
| --- | ---: |
| Backend without PostgreSQL | 828 |
| Disposable PostgreSQL, 491 distinct tests in nine jobs | 491 |
| Evaluation and observability tooling | 22 + 7 |
| API client, i18n and time | 11 + 6 + 21 |
| Web Vitest, 253 files | 1,721 |
| **Pytest and Vitest total** | **3,107** |

- [Catalog comparison](../../apps/backend/tests/integration/database/test_database_current_catalog.py)
  and migration tests passed, including upgrade coverage. Alembic has
  one [head at 199](../database/timeline-temporal-operational.md#2026-12-16--candidate-199-recurring-profile-inventory).
  [Dictionary](../database/dictionary/scope.json) current counts match
  249 tables, 5 views, 280 routines, 111 triggers, 506 physical indexes,
  450 foreign keys and 621 checks. Docker container IDs and volume names
  matched before and after each run (226 and 228). No live user DB upgrade.
- OpenAPI and client regeneration verified 604 files without drift.
  Formatting, lint, types, architecture, build, Android Hermes bundle,
  prototype contracts and static observability checks passed. Structural
  registration matched 552/552 files, including 481 marked UNREVIEWED.
  Retain [A20 and A21](timeline-temporal-operational-b15-audit-register.md)
  limits. The Home chunk warning persists (936.08 kB minified, 268.13 kB
  gzip). Bundle sizing alone cannot measure interaction latency.

### Dependency and credential checks

- The GitHub alert snapshot had 122 entries for 102 advisory IDs.
  Comparing each affected range with the two locks identified two
  entries for [one Vite issue](https://github.com/advisories/GHSA-p4f5-76q4-ffq7)
  on 8.2.4 in the Web manifest and pnpm lock. Pin 8.2.6. The registry did
  not offer 8.2.5. Afterward 119 entries were outside the affected ranges
  and three referred to absent packages. No GitHub alert disposition.
- Frozen install, Expo dependency check, `pnpm audit` and
  `uv audit --locked` passed. No known vulnerabilities reported.
  Keep the [known React peer warning](../development/frontend-local-development.md#15-known-workspace-peer-diagnostic)
  and existing supply-chain controls.
- Gitleaks 8.30.1 reported the same 12 generic-key matches in files
  unchanged since [B15.4](#b154-bounded-closure-and-b155-candidate).
  No findings across the 19 commits after `3034e374e` through the Vite
  correction. Redacted local evidence under `temp/b155-close-209be353c/`.
  Ignored data and external secret stores remain outside this check.

## B15.5 Timeline browser progress

**Scope agreed 2026-12-16.** Count only E2E in the authenticated real-stack
suite introduced on this Timeline branch. Mark controlled responses within
that suite separately. The verified main ancestor for this inventory is
`981f6cf9ad985d0b811bc4172c12a7529fbc9b15`. The branch added 14
authenticated specs. Playwright collected 207 scenarios per engine.
Exclude the 20 pre-existing Access scenarios per engine, including the
two renamed files. This leaves 187 scenarios and 561 browser executions.
Fixture and diagnostic repetitions are recorded separately. Each row
tracks the ordinary pass of a block, even when later work changes the
candidate. Full qualification on one revision remains open.

| Block | Authenticated selection | Checked / planned | Status |
| --- | --- | ---: | --- |
| 1 | [Session panel](#b155-session-panel-and-first-home), V2-RT-02 Chromium | 1 / 1 | PASS |
| 2 | [Timeline and Giorno](#b155-timeline-controls-and-visible-scrolling), 33 cards | 3 / 3 | PASS, desktop Firefox deferred |
| 3 | [Activity, Schedule, Event](#b155-activity-schedule-and-event-journeys) | 21 / 21 | PASS |
| 4 | [Life Areas, colors and default names](#b155-life-areas-and-default-names) | 12 / 12 | PASS |
| 5 | [Draft Vault real lifecycle](#b155-draft-vault-lifecycle) | 21 / 21 | PASS |
| 6 | [All-day, Home and runtime](#b155-all-day-home-and-runtime) | 48 / 48 | PASS, includes 3 renewal UI probes |
| 7 | [Session recording editor](#b155-session-recording-editor) | 60 / 60 | PASS |
| 8 | [Objective recording](#b155-objective-recording) | 60 / 60 | PASS |
| 9 | [User lifecycle and stateful runtime](#b155-user-lifecycle-and-stateful-runtime) excluding V2-RT-02 Chromium | 32 / 32 | PASS |
| 10 | [Stateful personas V2-P1-A](#b155-activity-personas) | 60 / 60 | PASS |
| 11 | [Stateful personas V2-P1-E](#b155-event-personas) | 60 / 60 | PASS |
| 12 | [Stateful personas V2-P2-A](#b155-recurring-activities) | 60 / 60 | PASS |
| 13 | [Stateful personas V2-P2-E](#b155-recurring-events) | 60 / 60 | PASS |
| 14 | [Converted series V2-P3-A and V2-P3-E including EFIRST](#b155-converted-series) | 63 / 63 | PASS |
| **Total** | **Three engines** | **561 / 561** | **0 remaining** |

All 14 blocks have completed their focused browser checks. The results
span multiple candidate revisions. Qualification on one revision remains open.
The four panel fixture cases, 34 Timeline interaction cases and earlier
historical runs do not reduce this count.


## B15.5 Residual review closure

**2026-12-17. Local review on `9effc43a70089c9beb08a20a2cf7af3e154b297e` plus the
changes below.** This closes the individual follow-ups to the 14 blocks.
The owner excluded a full E2E rerun. Keep the 561 results across
revisions separate from release qualification and the real-app review.

- [Context Rail](../../apps/web/src/features/home/ui/context-rail/context-rail.tsx)
  invalidates old results immediately and combines paired Timeline and
  review notifications for a save into one fresh read per list. Cancel
  pending work on unmount. An independent later change still refreshes
  both. The regression initially saw four calls instead of two. Chromium
  P2-A19 went from two overlapping objective-work reads to zero.
- [Inspector snapshots](../../apps/web/src/features/temporal/use-timeline-snapshot.ts)
  discard superseded results immediately. Refresh on React commit if the
  subject is still mounted. An Inspector closing on save used to start a
  second Objective read in the regression. Firefox P2-E14 went from four
  successful overlapping Objective GETs to zero. Retain the mounted refresh,
  error recovery, stale response and deletion identity checks.
- **Reload.** From single deletion click to first window reply, P2-E14
  Firefox took 386 and 363 ms and P2-E03 Chromium 295 ms. The earlier
  isolated P2-E06 Firefox trace measured 884 ms. The multi-second tails
  did not recur here. No established cause or timeout increase.
- **WebKit.** With both fixes, P2-A06 showed ten Fetch errors within
  30 ms of navigation or document commit and zero in a separate probe
  waiting for network idle before navigation. Neither observed an
  unhandled rejection. The earlier rail-only run saw eight Fetch errors.
  Leave the production and test navigation timing unchanged. No error
  suppression, security relaxation or automatic replay.
- **Firefox scrolling.** The 33-card Timeline and Giorno journey passed
  twice in headed WSLg. Default and process-only D3D12 selection both
  yielded about 50 ms p95 on each leg. No GETs during Giorno scrolling.
  WebGL reported llvmpipe or similar by default and a generic renderer
  with the override. The about:support probe timed out. Native Windows
  GPU performance is unverified. Keep existing graphics.
- **Repeated hour.** Separate real-stack Chromium check on 25 October 2026,
  Europe/Rome. Reselect the date in Giorno because a view switch returns
  to today. One authored Event yielded one card in both views. Adding
  a second Event an hour later yielded two separately identified cards.
  Each opened its own Inspector. Both read 02:15 local. No duplicate
  from one Event. Offset labels and a 25-hour grid remain unapproved.
- Retain the [phase 2](#b155-focused-corrections) decisions on the 22
  ordered creation commands, large-series cost and movement before a
  press. No outstanding failed functional assertion in these samples.

**Evidence.** Seven isolated persona executions passed on local HTTPS
and disposable PostgreSQL 18.6. Chromium P2-A19 and P2-E03, Firefox
P2-E14 and WebKit P2-A06 after the rail fix, then Firefox P2-E14 and two
WebKit P2-A06 probes after the Inspector fix. All 77 observed Temporal
page commands excluding checkpoints returned 2xx. All 504 Temporal
writes including checkpoints carried CSRF over HTTPS. No off-origin HTTP
observed. The two headed runs and DST diagnostic are separate. Vitest
passed 126 cases in six files. Web build, typecheck, targeted lint and
formatting, architecture, registration and filename checks passed.
Local commands, logs, screenshots and measurements in
`temp/b155-closure-9effc43a7/REPORT.md`. Docker inventories matched.

## B15.5 Focused corrections

**2026-12-17. Phase 2 on `233b9686e279447a5686fb0aeb97469a9a66553f`
plus the changes below. Local WSL, production Web build, HTTPS,
synthetic users, disposable PostgreSQL 18.6.** The owner excluded the
full E2E rerun. Keep the 561 block results and the
[phase 1 measurements](#b155-targeted-review) separate from this work.

- **Inspector.** [Eligibility and planned detail](../../apps/web/src/features/temporal/activity-card-reads.ts)
  share only initial children and Session list JSON for the same Activity
  within one Inspector mount. Drop lookup entries at the microtask
  boundary. Keep independent parsing, cancellation, notification readback
  and separate editor reads. Before the fix the component regression saw
  two requests per resource. Now it sees one each and verifies fresh
  reads after a change and reopening. In both Chromium P2-A19 runs all
  seven openings issued one GET per resource. The 14 successful overlaps
  per run disappeared. Two Home objective-work overlaps remain.
- **Card press.** [Timeline and Day](../../apps/web/src/features/home/ui/timeline/timeline-day-stream.tsx)
  defer measured heights during a pending press. Keep the latest per card
  and flush after release, cancellation or handoff to the drag snapshot.
  Both release and cancellation tests previously received two premature
  measurements. In Firefox P3-A01 the extra synthetic press held the title
  center at 361.71 CSS pixels as both counters arrived. After cancellation
  it moved to 366.94. The second probe delayed the next navigation to
  observe this. Movement before a press remains possible. Layout sizes
  and readiness assertions are unchanged.
- **Whole Activity series.** [Preview and confirmation](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py)
  use `SET LOCAL jit = off` inside the series transaction, including each
  serializable retry. No change to SQL functions, fingerprints, checks or
  schema. The [database regression](../../apps/backend/tests/integration/temporal/test_temporal_hard_deletion.py)
  first needed to discard fixture pool connections, then observed JIT on
  during preview before the fix. On one backend it now observes off only
  during the series operations and restoration after success and rejection.

| WebKit P2-A06 | Phase 1 | Phase 2 |
| --- | ---: | ---: |
| Series preview first byte, range over six requests (ms) | 1972–2169 | 1445–1602 |
| Whole-series server attempt one (ms / rows) | 2980 / 7459, 2985 / 7485 | 2319 / 7410, 2388 / 7379 |
| Whole-series click to dialog close (ms) | 3054, 3058 | 2382, 2459 |

These are small, unmatched samples. Large series still have a visible
cost. Chromium P1-A19 authored and duplicated in 802 and 785 ms through
the final response. The 22 ordered commands comprise authoring, five
Objectives and eight pairs of Movement Policy and placement lock writes.
Keep the existing stop-on-refusal, operation IDs and per-command CSRF
checks. Batching needs a failure and retry contract. The repeated Rome
hour still needs a layout decision under TMP-VIEW-017.

**Focused evidence.** Seven single-worker persona runs passed. The
first Chromium P2-A19 and Firefox P3-A01 checked incremental changes.
WebKit P2-A06 ran twice after the database change. The final Firefox
P3-A01, Chromium P2-A19 and Chromium P1-A19 used the same application
code. Subsequent lint cleanup changed only a Vitest assertion wait.
All 111 Temporal page commands excluding checkpoints returned 2xx.
All 452 observed Temporal writes including checkpoints carried CSRF
over HTTPS. Eight WebKit fetch errors within 24 ms of navigation or
commit in the first A06 run, none in the repeat. Cause unresolved.

Web typecheck, targeted ESLint, production bundle check, Ruff, mypy,
filename and registry checks passed. Vitest passed 243 cases across
11 targeted files. PostgreSQL passed all 15 cases in the deletion
module, including stale, foreign, concurrent and open Session paths.
Local commands, logs and fingerprints in `temp/b155-fix-233b9686e/REPORT.md`.
Full qualification and owner real-app review remain open.

## B15.5 Targeted review

**2026-12-17. Phase 1 on `a7a0464b5752466e09e189f67dc6083d0d89649a`.**
The owner closed the block campaign and excluded a full E2E rerun.
These diagnostics leave the 561 total unchanged. They do not establish
qualification on a single revision. No product, schema or test changes.

From `apps/web`, select one case in
[the persona spec](../../apps/web/e2e/auth/temporal-stateful-personas.spec.ts)
with `--grep 'V2-P2-A19 ' --project=chromium` or the matching case and
engine below. The local observer imported the original spec. Each run
used its own HTTPS stack, synthetic accounts, fresh PostgreSQL, the
same production build, one worker and zero retries. All 16 runs passed.

| Engine | One run each | Two runs each |
| --- | --- | --- |
| Chromium | P1-A01, P1-A19, P1-E20, P3-A10 | P2-A19, P2-E04 |
| Firefox | P3-A03, P2-E06 | P3-A01, P3-A07 |
| WebKit | — | P2-A06 |

- **Stability.** No unexpected local protection in P2-A19 or missing area
  in P2-E04. On Firefox P3-A07 the slowest Activity Objective response
  started at 76 and 75 ms across six reads per run. The earlier timeout
  did not recur. Parallelism remains an unproven cause.
- **Card movement.** During one Firefox P3-A01 observation the title
  center moved from y=361.71 to 377.83 CSS pixels in 81 ms as both
  counters appeared. Ancestor scroll positions stayed fixed. The previous
  center was outside the new button. Keep the existing readiness and
  heading checks. Layout stability remains open.
- **Inspector.** In each Chromium P2-A19 run, seven pairs of Session GETs
  and seven pairs of children GETs overlapped and returned 200 twice.
  Match exact URL before the first response and reset on navigation or
  write start/response, including checkpoints.
  [Editor eligibility](../../apps/web/src/features/home/ui/timeline/activity-session-recording-editor.tsx)
  and [planned detail](../../apps/web/src/features/temporal/activity-planned-sessions-card-detail.tsx)
  both request these resources. Review sharing within one Inspector open
  with independent failure handling and fresh reads after writes.
- **Creation.** Chromium P1-A01, A19 and E20 made 3, 22 and 6 sequential
  commands respectively. Submit to last response took 273, 779 and 374 ms
  on creation and 245, 719 and 314 ms on duplication. Preserve the ordering
  and partial failure contract in any future batching work.
- **Deletion.** On isolated WebKit P2-A06 the six deletion preview GETs
  took 1972–2169 ms to first byte. Whole-series confirmation to dialog
  dismissal took 3054 and 3058 ms. The server logged 2980 and 2985 ms
  on attempt one for 7459 and 7485 rows. This cost persists without other
  stacks. P3-A10 Chromium and P2-E06 Firefox logged 670 and 202 ms for
  different series shapes. These are individual samples across different
  data sets. Preserve fingerprint and serializable deletion checks.
- **Network.** All 238 page Temporal commands excluding checkpoints
  received 2xx. All 1004 observed Temporal writes including checkpoints
  used HTTPS and carried the CSRF header. No off-origin HTTP requests
  observed. The only HTTP errors were 93 unavailable reminders. WebKit
  emitted 14 fetch errors within 12 ms of navigation or commit. They
  could not be tied individually to cancelled requests. This observation
  does not qualify security or establish a cause.
- **Rome DST.** A separate Chromium diagnostic authored five 30-minute
  Events through the real API and checked returned UTC endpoints and
  Home cards. On 29 March 2026 the crossing read 01:45–03:15. On
  25 October 2026 the 00:15 and 01:15 UTC Events both read 02:15–02:45
  at the same vertical offset in separate columns. The
  [TMP-VIEW-017 limitation](../product/temporal/timezone-and-time-editing.md)
  remains. Six selected Vitest cases passed across Event editing,
  canonical drag revision and Session reality. The filter excluded 40.

Local evidence in `temp/b155-residui-a7a0464b5/REPORT.md` includes
commands, timings, network summaries and the geometry probes. Treat the
remaining items as scoped follow-ups. No later phase ran in this review.

## B15.5 Converted series

**2026-12-17. Local block 14 on `feature/timeline-temporal-operational`,
base `4ff65c7fed38f64fefb5aa5f7c94ccfc6a65530f` plus the changes below.**
From `apps/web` run
`pnpm exec playwright test --config playwright.auth.config.ts temporal-stateful-personas.spec.ts --grep V2-P3-`.
The [journeys](../../apps/web/e2e/auth/temporal-stateful-personas.spec.ts)
use [synthetic accounts](../../apps/web/e2e/auth/temporal-stateful-journey-support.ts)
182–201, 282–301 and 382–401 on Chromium, Firefox and WebKit respectively,
plus 408, 409 and 410 for EFIRST. Each project uses one worker on a
separate HTTPS stack with disposable PostgreSQL 18.6.

The first ten Events and ten Activities in the
[matrix](../../apps/web/e2e/auth/temporal-stateful-case-matrix.ts)
start as one-offs and become daily series through Edit. Verify the
original Schedule, the distinct Event seed, independent local edits
on the first and next day, a future revision, placement counts across
five days and the effect of deleting one generated instance and the
series. EFIRST edits this and following from the original Event, then
only that Event. Verify one first-day card, effective title and agenda
and an unchanged next day. EFIRST does not delete the series.

### Block 14 findings and corrections

The first ordinary run passed 63/63. The first replay missed Firefox
A03's card before deletion. A later trace on Firefox A01 showed the
timed Activity counters arriving during the click and the grid moving.
The test now waits for those counters, checks the viewport and requires
the selected Inspector heading. Firefox E08 clicked Edit as Objectives
arrived. Conversion now uses the same toolbar readiness checks as
recurring edits. On WebKit E10 the local editor closed without issuing
a write. Reuse the Event focus and entered-value checks before Save.
The missing write is consistent with the unchanged-draft path. The
first input loss was not directly observed. Keep the response assertions.

Under three concurrent stacks Firefox A07 had a pending Objective GET
when the five-second UI assertion expired. All 21 Firefox tests passed
in isolation without changing the timeout. The cause remains open.
Keep the card shift and concurrent-load signal for review.

The pre-fix replay passed 63/63 but exposed 120 redundant page GETs
after 30 confirmed whole Event series deletions. The Inspector requested
agenda, participation, reality mode and Objectives for the removed
Occurrence. Firefox returned two 409s and one 404 for those reads.
After filtering the source Event, Firefox E02 still returned a 409
after deleting just one Occurrence. The
[Inspector](../../apps/web/src/features/home/ui/timeline/event-inspector-actions.test.tsx)
and [client](../../apps/web/src/features/temporal/remote-temporal-hard-deletion.test.ts)
regressions failed before their respective corrections.

The [notification filter](../../apps/web/src/features/temporal/timeline-invalidation.ts)
now checks both identities for Event Occurrence readers. A confirmed
single deletion excludes that Occurrence while keeping its source and
siblings live. A series deletion excludes its Event and linked readers.
The filter is scoped to one notification. Card and Inspector reads
remain specific to each Occurrence. Global readers and later refreshes
still run. No change to HTTP contracts, persistence or UI behavior.
All 145 tests in seven focused Web files passed, as did ESLint,
Prettier, typecheck and the Web build. The build still reports a
minified chunk over 500 kB.

### Block 14 measurements and review

The final ordinary tests and the isolated measured replays each passed
63/63 with matching code fingerprints, no skips and no retries.
Chromium and WebKit ran concurrently for the ordinary tests, followed
by Firefox alone. The replays used one engine at a time and allowed
650 ms only at context close. The 30 whole Event series deletions
produced zero subsequent Event or Occurrence detail reads. After the
30 single deletions, per-context identifiers confirmed zero GETs for
the removed Occurrences and 1102 GETs for other Occurrences before
the subsequent series deletion.

Values below are median / nearest-rank p95 in ms. Conversion runs
from Save click to HTTP response headers for all 21 cases per engine.
Home ends at the first observed ready frame. Other actions end at
panel display or dismissal. Total seconds include setup and teardown.

| Engine | Ordinary / replay (s) | Home | Inspector | Conversion | Local Save | Series preview | Confirm |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Chromium | 523.2 / 380.9 | 209 / 383 | 23 / 28 | 123 / 149 | 122 / 566 | 96 / 378 | 389 / 923 |
| Firefox | 519.4 / 502.2 | 316 / 547 | 29 / 55 | 113 / 161 | 111 / 260 | 129 / 247 | 411 / 879 |
| WebKit | 604.8 / 523.2 | 363 / 742 | 36 / 56 | 121 / 166 | 144 / 431 | 123 / 330 | 503 / 1364 |

Each engine provided 41 local saves, 21 previews and 21 series commits.
WebKit missed one confirmation dismissal and nine conversion dismissal
frames. Its A10 conversion took 966 ms to headers. Reload interrupted
the Event deletion frames. From click through the refreshed Home checks,
whole Event series deletion had medians of 456, 627 and 822 ms.
Opening the Activity deletion dialog took up to 3128 ms in A10 on
Chromium. Whole Activity series deletion reached 1352 ms on the server
in A06 on WebKit. Review these tails and repeated reads, including
1678–1738 Life Area GETs per engine.

All 807 observed user commands succeeded (588 HTTP 200, 219 HTTP 201).
All 120 deletion receipts were logged on attempt one. All 3464 observed
Temporal writes used HTTPS and a CSRF header. No off-origin HTTP request,
409 or 5xx was observed. The 366 reminder 404s were unavailable schedules.
Direct test API reads are separate. Of 64,152 GETs, 13,004 lacked an
observed reply. All 876 of 2657 automatic checkpoints lacking one were
interrupted or open within 150 ms of navigation, document commit or
closure. WebKit emitted 486 fetch errors within 3–60 ms of these
boundaries. On A01 and A02, allowing 650 ms before leaving Home reduced
99 to zero. Both diagnostic cases passed. No delay was added to the
tracked test.

Docker container and volume inventories matched the baseline.
Local evidence in `temp/b155-p3-4ff65c7fe/REPORT.md`,
`conversion.csv`, `refresh.csv` and `commands.csv` in the same folder.
The 14-block review is complete. Keep B15.5 open for the outstanding
performance review, single-revision gate and owner acceptance.

## B15.5 Recurring Events

**2026-12-17. Local block 13 on `feature/timeline-temporal-operational`,
base `4ff3f243c1955cf953fc1427c6c1ca5973ecfc64`.** From `apps/web` run
`pnpm exec playwright test --config playwright.auth.config.ts temporal-stateful-personas.spec.ts --grep V2-P2-E`.
The [matrix](../../apps/web/e2e/auth/temporal-stateful-case-matrix.ts)
selects E01–E20 on Chromium, Firefox and WebKit. Each uses one worker,
a separate local HTTPS stack with disposable PostgreSQL 18.6 and
[synthetic accounts](../../apps/web/e2e/auth/temporal-stateful-journey-support.ts)
142–161, 242–261 or 342–361 respectively.

The [journeys](../../apps/web/e2e/auth/temporal-stateful-personas.spec.ts)
cover daily, weekly, monthly, custom and yearly series, six all-day
Events per engine, up to ten agenda entries and five Objectives.
They check local exceptions, changes from this instance or the next,
single and whole-series deletion and absence after reload. Nine cases
per engine recolor an existing Life Area. Five check that the fifth
instance survives as an exception and that no sixth instance appears.

### Block 13 investigation and correction

The first ordinary run passed 51/60. All nine WebKit failures
(E03, E05, E06, E08–E10, E17, E19 and E20) had both DELETE responses
with HTTP 200. The independent navigation overlapped the reload
triggered by whole-series deletion. After each recurring Event deletion
the test now checks that the Inspector and removed card are gone and
the Timeline is ready before navigating again.

The next run passed 58/60. Firefox E11 missed the whole-series dialog
and E14 missed the local edit scope dialog. The Inspector toolbar can
shift while Objectives arrive. The shared helper now waits for the
objective list before recurring Event edits and deletions. Recurring
Activities still require the Session control as well. Both response
checks and independent absence assertions remain in place.

The first measured replay passed 59/60. Chromium E04 found an empty
Life Area input after appending an agenda item, before preview. The
[agenda](../../apps/web/src/features/temporal-create/ui/temporal-create-event-agenda.tsx)
schedules focus after removal and addition. The test now verifies
focus after each applicable transition and checks the appended text
before filling the area. Keep the full area name assertion. The exact
cause of the first empty value is unconfirmed. No fixed wait, retry
or product change was added.

### Block 13 measurements and review

The final ordinary tests and sequential measured replays each passed
60/60 with matching fingerprints, no skips and no retries. Ordinary
projects ran in parallel. The observer allowed 650 ms at context close
only. Times are median / nearest-rank p95 in ms. Home ends at the
first ready frame. Other interactions run from click to panel display
or dismissal. Durations in seconds include setup and teardown.

| Engine | Ordinary / replay (s) | Home | Inspector | Local Save | Series preview | Confirm |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Chromium | 735.2 / 431.3 | 160 / 230 | 18 / 24 | 66 / 531 | 80 / 574 | 172 / 1348 |
| Firefox | 882.9 / 602.7 | 264 / 344 | 25 / 75 | 86 / 318 | 248 / 531 | 418 / 1349 |
| WebKit | 863.3 / 540.0 | 305 / 667 | 29 / 48 | 87 / 345 | 104 / 572 | 191 / 1267 |

Each engine supplied 45 local saves, 49 previews and 49 confirmations.
Firefox missed two creation dismissal frames. Reload interrupted all
deletion dismissal samples. For each of the 120 deletions use the
interval from click to the next independent navigation after checking
HTTP 200, reload, card absence and Timeline readiness. This includes
Playwright polling. Server times come from the deletion logs. All
deletions succeeded on the first attempt.

| Engine | Single through checks | Series through checks | Single server | Series server |
| --- | ---: | ---: | ---: | ---: |
| Chromium | 288 / 440 | 436 / 711 | 42 / 51 | 146 / 382 |
| Firefox | 419 / 3703 | 568 / 715 | 39 / 69 | 162 / 327 |
| WebKit | 430 / 581 | 568 / 833 | 59 / 82 | 228 / 471 |

Keep the reload tail for review. Firefox E06 and E14 took 4432 and
3703 ms respectively through the single deletion checks.
E06 received HTTP 200 after 92 ms and the window response after
4395 ms. The earlier Firefox replay peaked at 1117 ms. Chromium E03
reached the first ready frame at 1488 ms but a second window request
completed at 3642 ms before the next navigation at 3692 ms.
Repeated reads also remain a review item, including 1998–2061 Life
Area requests per engine across the journeys.

All 609 observed user commands returned 200, including 147 series
commits. All 3853 Temporal writes used HTTPS and a CSRF header. No
off-origin HTTP request or 5xx was observed. Direct test API reads
are separate. The 372 reminder 404s were unavailable schedules.
8493 of 63,011 GETs and 1292 of 3244 automatic checkpoints lacked an
observed reply. All 1292 checkpoints were interrupted or still open
within 150 ms of navigation, document commit or closure. WebKit had
244 fetch errors within 3–42 ms of these boundaries. On E01 and E04
a diagnostic allowing 650 ms before leaving Home reduced 77 errors to
two. Both cases passed. No delay was added to the tracked journeys.

Docker container and volume inventories matched the baseline. Local
evidence in `temp/b155-p2e-4ff3f243c/REPORT.md` and
`temp/b155-p2e-4ff3f243c/refresh.csv`. Full qualification on one revision
remains open. Block 14 was pending at this checkpoint.

## B15.5 Recurring Activities

**2026-12-17. Local block 12 on `feature/timeline-temporal-operational`,
base `d34fb91c6a5fb504c1fab32950ffd9e0d3a45de9`.** From `apps/web` run
`pnpm exec playwright test --config playwright.auth.config.ts temporal-stateful-personas.spec.ts --grep V2-P2-A`.
The [matrix](../../apps/web/e2e/auth/temporal-stateful-case-matrix.ts)
selects A01–A20 on Chromium, Firefox and WebKit. Each uses one worker,
a separate local HTTPS stack with disposable PostgreSQL 18.6 and
[synthetic accounts](../../apps/web/e2e/auth/temporal-stateful-journey-support.ts)
162–181, 262–281 or 362–381 respectively.

The [journeys](../../apps/web/e2e/auth/temporal-stateful-personas.spec.ts)
exercise daily, weekly, monthly, custom and yearly series, including
two all-day Activities per engine. They check the first and middle
exceptions, edits from the selected instance and from the next one,
planned Sessions, Objectives, and single then whole-series deletion.
Five finite series per engine preserve the fifth instance and exclude
a sixth. Nine cases per engine recolor an existing Life Area.

### Block 12 investigation and correction

The first ordinary run passed 58/60. Firefox A04 clicked Delete while
Sessions and Objectives were shifting the toolbar. Its trace shows no
delete preflight. Chromium A19 reached the edit dialog on a different
Occurrence from the local edit but received `selected_protection=local_change`
instead of the expected unprotected scope. Keep this as an unexplained
signal. The intermediate ordinary run passed 60/60 including A19.
Read-only sampling of the disposable databases did not show an inverted
timestamp for objectives, schedules or policies created in the binding
transaction. The sampling cannot exclude other causes.

The diagnostic replay passed 59/60. Chromium A19 timed out waiting for
the Edit button to stabilize. The Activity objective read took 2.38 s.
This failure preceded the scope choice. The test now waits for the
session control and objective list before recurring Activity toolbar
actions. It still requires the exact scope, two successful deletions
and absence of the deleted items after checkpoint and reload.

On a repeatable-read snapshot as `dante_runtime`, the five-objective
verification query returned identical results with PostgreSQL JIT on,
off, off and on. Durations were 2311, 3.3, 2.5 and 2286 ms. A separate
three-objective snapshot gave 59, 13, 15 and 50 ms for Objective work.
A 100-Activity control showed no meaningful Objective work gain. Query
planning costs vary with the data and planner statistics.

Reuse the [local read setting](../../apps/backend/src/dante/modules/temporal/home_read_plan.py)
for [Objective list and batch readback](../../apps/backend/src/dante/modules/temporal/reality_objective_api.py)
and [Home Objective work](../../apps/backend/src/dante/modules/temporal/resolution_queue_api.py).
The batch setting lasts from its final projection to the end of the
enclosing transaction. No query filters, permissions, server defaults,
schema or mutation semantics changed. The [runtime-role regression](../../apps/backend/tests/integration/temporal/test_home_read_transactions.py)
first observed JIT on in the readback. It verifies JIT off, correct
values, foreign isolation and restoration on the same connection at
commit and rollback. The first 35 targeted PostgreSQL tests passed. Ruff,
mypy, Web typecheck, targeted ESLint and Prettier passed.

A second replay isolated a remaining cost in the final Activity
snapshot, even for an occurrence-profile change without an Objective
batch. The same four-objective snapshot in the runtime role took
1735, 6, 5 and 2077 ms with JIT on, off, off and on. Results matched.
[Atomic Activity Save](../../apps/backend/src/dante/modules/temporal/activity_replan_api.py)
now applies the local read policy before returning this snapshot.
The regression failed before that call and passed after it, including
a planned Session rename that retains the Objective. The expanded
PostgreSQL selection passed 53 tests, including Activity replan.

### Block 12 measurements and review

The final ordinary tests and isolated replays each passed 60/60
without skips or retries. Ordinary projects ran in parallel. For the
measurements, WebKit started after the final backend change and before
the last ordinary run. Chromium and Firefox ran after that run.
Fingerprints matched. The observer waited 650 ms only at context
close. Times show median / nearest-rank p95 in ms from click to a
visible panel or dismissal. Home ends at the first ready frame.
Durations in seconds include stack startup and teardown.

| Engine | Ordinary / replay (s) | Home | Inspector | Local Save | Series preview | Confirm | Delete series |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Chromium | 875.6 / 508.4 | 165 / 266 | 20 / 27 | 281 / 585 | 313 / 1130 | 540 / 1293 | 289 / 1256 |
| Firefox | 985.4 / 607.3 | 267 / 350 | 27 / 84 | 103 / 356 | 162 / 582 | 314 / 1217 | 316 / 1279 |
| WebKit | 928.6 / 663.1 | 319 / 657 | 34 / 60 | 125 / 440 | 359 / 829 | 465 / 1479 | 480 / 2077 |

Each engine supplied 45 local saves, 49 previews and 20 whole-series
deletions. Chromium missed one confirmation frame. All 147 series
commits succeeded. Keep the cost of large open-series previews and
deletions for review. A06 on WebKit took 3329 ms on the server for
7056 deleted rows. The five bounded series took at most 453 ms there.

The following comparison uses successful page requests from the same
19 cases per engine, excluding A19 on both sides because of its
incomplete first replay. Values are median / p95 time to first byte
in ms. Runs used independent local databases and loads varied.

| Engine | Objectives before | After | Atomic Save before | After |
| --- | ---: | ---: | ---: | ---: |
| Chromium | 109 / 2441 | 68 / 101 | 91 / 2678 | 105 / 528 |
| Firefox | 302 / 2246 | 62 / 84 | 100 / 2370 | 40 / 278 |
| WebKit | 76 / 2689 | 68 / 108 | 95 / 2838 | 48 / 368 |

The tails improved on all engines. Chromium's median atomic response
increased by 14 ms. Retain repeated reads for review. There were
1742–1784 tag reads per engine across the journeys.

All 609 user commands returned 200. All 3507 observed Temporal writes
used HTTPS and a CSRF header. No off-origin HTTP request or 5xx was
observed. Direct test API reads are separate. Each browser saw 120
reminder 404s for unavailable schedules. Of 65,732 GETs, 10,078
lacked an observed reply. Of 2898 automatic checkpoints, 1182 lacked
one, including 1181 interrupted near navigation or closure. WebKit
reported 338 fetch errors within 2–35 ms of a navigation, document
commit or closure. On A01 and A11 a diagnostic allowing 650 ms before
leaving Home reduced the error count from 105 to one, 12 ms from
navigation. Both passed. No wait was added to the tracked journeys.

The intermediate WebKit harness left one disposable database behind.
After removing only the labelled test container and its anonymous
volume, both Docker inventories matched the baseline. Local report
and comparison in `temp/b155-p2a-d34fb91c6/REPORT.md` and
`temp/b155-p2a-d34fb91c6/comparison.log`. Full qualification
on one revision remains open. Block 13 was still pending at this checkpoint.

## B15.5 Event personas

**2026-12-17. Local block 11 on `feature/timeline-temporal-operational`,
base `28ce63547846627e1df5cb27887e3542f8bd0129`.** Run
`pnpm exec playwright test --config playwright.auth.config.ts temporal-stateful-personas.spec.ts --grep V2-P1-E`
from `apps/web`. The [Event matrix](../../apps/web/e2e/auth/temporal-stateful-case-matrix.ts)
selects E01–E20 on Chromium, Firefox and WebKit. Each project uses
one worker, a separate local HTTPS stack with disposable PostgreSQL
18.6 and [synthetic accounts](../../apps/web/e2e/auth/temporal-stateful-journey-support.ts)
102–121, 202–221 or 302–321 respectively. The ordinary projects
ran concurrently on one prebuilt frontend and passed 60/60 with
no retries or skips.

The [journeys](../../apps/web/e2e/auth/temporal-stateful-personas.spec.ts)
create timed and all-day Events with up to ten Agenda entries and
five Objectives. They edit nested data, reassign the Life Area,
cancel an unsaved edit and duplicate the final state. They cancel
and then confirm deletion of the original, check its absence by API
and read the surviving copy. Each engine also checks Draft Vault
in five cases and timezone behavior in six.

### Block 11 WebKit investigation

The original ordinary run passed 60/60. Its first measured WebKit
replay passed 16/20. E11 missed the discard prompt, E12 could not
find the renamed card and E14 and E16 missed the new area color
control. In each case the failing assertion depended on the first
field changed in that edit. A four-case diagnostic reached duplication in E12
but recorded no Duplicate click at the document and no composer.
Keep the failed runs separate from the final samples.

In 80 targeted WebKit openings, isolated fills retained their values.
A separate probe focused the title as soon as the field mounted.
The [Event editor](../../apps/web/src/features/home/ui/timeline/event-inspector-actions.tsx)
mounts the fields before the [Inspector](../../apps/web/src/features/home/ui/timeline/timeline-overlays.tsx)
switches modes and focuses its close button. The probe saw focus
move from the field to that button 15–44 ms later in three captured
transitions. This establishes a timing window. The first run did
not record focus and cannot prove the cause of each failure.

P1 Event now waits for the editor mode and close-button focus,
asserts the first field value and waits for the objective list before
clicking Duplicate. The original placement, discard, color, copy and
server assertions remain. No production change, artificial delay or
retry was added. The new ordinary run passed 60/60 with no retries
or skips. Web typecheck, targeted ESLint and Prettier checks passed.

### Block 11 measurements and review

The final isolated replay passed 60/60 with no retries or skips.
One engine ran at a time on the same frontend build. The local
observer allowed 650 ms before context close and added no waits
between actions. Durations include setup and teardown under different
loads. Action times are median / nearest-rank p95 in milliseconds.
Home ends at the first ready frame. Add and Save end when the form
or editor disappears. Inspector, Edit and Duplicate end when the
target becomes visible. The observer stops after five seconds.

| Engine | Ordinary / replay (s) | Home | Add | Inspector | Edit | Save | Duplicate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Chromium | 350.8 / 247.4 | 162 / 232 | 250 / 323 | 18 / 24 | 80 / 114 | 170 / 202 | 76 / 98 |
| Firefox | 461.5 / 377.2 | 259 / 1111 | 286 / 553 | 27 / 82 | 89 / 376 | 142 / 219 | 94 / 167 |
| WebKit | 426.9 / 288.8 | 308 / 666 | 384 / 532 | 31 / 53 | 108 / 171 | 148 / 175 | 206 / 260 |

Each engine supplied 136 Inspector, 71 Edit, 41 Save and 20 Duplicate
samples. Chromium and WebKit supplied 40 Add samples each. Firefox
supplied 38 because navigation preceded the closing frame on E17
and E20. All 120 creations, including copies, returned 201.
All 19 Firefox Home samples above 650 ms came from E01 and E02.
A separate replay of those two passed with Home at 259 / 352 ms
across 28 samples. The table retains the original spike.

All 120 submissions issued sequential writes for the Event and
its Objectives. Median Add with one or two Objectives was 203 / 215 /
229 ms across Chromium, Firefox and WebKit. With five it was 296 /
330 / 455 ms. The cases differ in other fields too. Retain the
write sequence and repeated Life Area and tag reads for final review.
Each engine requested Life Areas 1,301–1,333 times and tags 1,051–1,083
times across the journeys, including repeated Home navigation.

All 726 user commands returned 200 or 201, including 123 atomic edits
and 60 deletions. The median time to first byte for atomic edits was
29 / 31 / 33 ms. The 2,961 observed Temporal writes used HTTPS and
had a CSRF header. No off-origin HTTP request, 5xx or subsequent
page GET of the deleted Event was observed. Direct API checks were
separate. Each browser saw 168 reminder 404s for unavailable schedules.
Of 39,334 GETs, 2,688 lacked an observed reply. All 55 automatic
checkpoints without an observed reply out of 2,235 were interrupted
near navigation or closure. WebKit emitted 141 fetch errors within
3–25 ms of navigation, document commit or closure. A separate local
control allowed 650 ms before leaving Home on E08 and E11. Both
passed and their combined error count fell from 38 to zero.

Docker container and volume inventories matched their starting lists.
The per-case report and submission details are local in
`temp/b155-p1e-28ce63547/REPORT.md` and
`temp/b155-p1e-28ce63547/submit.csv`. Full qualification on
one revision remains open. Block 12 has not started.

## B15.5 Activity personas

**2026-12-17. Local block 10 on `feature/timeline-temporal-operational`.**
The [Activity matrix](../../apps/web/e2e/auth/temporal-stateful-case-matrix.ts)
covers A01–A20. The [journeys](../../apps/web/e2e/auth/temporal-stateful-personas.spec.ts)
use separate synthetic accounts 122–141, 222–241 and 322–341.
Run `pnpm exec playwright test --config playwright.auth.config.ts temporal-stateful-personas.spec.ts --grep V2-P1-A`
from `apps/web` with one worker per project on separate local HTTPS
stacks with disposable PostgreSQL 18.6. Browser sign-in uses the real
HTTP endpoint in each isolated context.

All 60 ordinary cases passed without retries or skips. Count
[early Chromium](#b155-early-block-10-chromium) once. Firefox and WebKit
ran concurrently at `570e6738baa4f4c9c152b4f45e994b6683847483`.
The Activity cases cover up to seven intervals, ten planned Sessions
and five Objectives, including two all-day cases per engine. They
verify nested edits, Life Area reassignment, discarded edits, duplication
of the final state, original deletion and independent copy readback.
Five cases per engine also check Draft Vault and four check timezones.

### Block 10 measurements and review

The isolated replay at `570e6738baa4f4c9c152b4f45e994b6683847483`
also passed 60/60 without retries or skips, one browser at a time.
The local observer allowed 650 ms before context close and added no
wait between actions. Times below are median / nearest-rank p95 in
milliseconds. Home measures the first ready frame. Add and Save measure
click to form or editor disappearance. Inspector, Edit and Duplicate
measure click to visible panel or form. The observer stops after five
seconds. Direct API checks are separate. Ordinary and replay totals
include setup and teardown under different loads.

| Engine | Ordinary / replay (s) | Home | Add | Inspector | Edit | Save | Duplicate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Chromium | 425.2 / 236.8 | 158 / 237 | 535 / 709 | 20 / 27 | 29 / 44 | 176 / 211 | 62 / 74 |
| Firefox | 442.7 / 368.5 | 252 / 309 | 594 / 765 | 26 / 66 | 18 / 66 | 171 / 241 | 102 / 121 |
| WebKit | 380.1 / 328.5 | 292 / 659 | 762 / 1123 | 29 / 46 | 27 / 47 | 151 / 247 | 199 / 240 |

Each engine supplied 40 Add, 133 Inspector, 68 Edit and 20 Duplicate
samples. WebKit supplied 39 Save samples because two navigations
interrupted frame sampling. All 41 atomic edits per engine succeeded.

Keep creation with many protected placements for the final review.
The [post-create finalizer](../../apps/web/src/features/temporal-create/application/temporal-create-reality-finalizer.ts)
applies objectives and placement policies in sequence. A19 and A20
reached 22 writes per submission, including the initial creation,
five objectives and two writes for each of eight placements. All 119
submissions matched to complete request sequences were serial. One
Firefox A04 sample crossed a navigation boundary. With 13 or more
writes (24 samples per engine), median Add reached 613 / 667 / 929 ms
respectively. This is an association across different configurations.
Retain repeated Life Area and tag reads for review. Each browser saw
1,319–1,335 Life Area reads and 1,078–1,080 tag reads across the journeys,
including repeated Home navigation.

All 1,818 browser Temporal commands returned 200 or 201. All 3,895
observed Temporal writes carried HTTPS and a CSRF header. Of 2,077
automatic checkpoints, 19 lacked an observed reply near navigation or
closure. Each browser saw 125 reminder 404s for unavailable schedules.
No off-origin HTTP request or 5xx was observed. WebKit reported 25
fetch errors within 4–18 ms of navigation, document commit or closure.
A separate A09 and A13 diagnostic allowed 650 ms before leaving Home
and saw zero errors compared with eight. No tracked wait was added.

Docker container and volume inventories matched their starting lists.
No confirmed application or test defect required a change. The local
per-case report and submission details are in `temp/b155-p1a-570e6738b/REPORT.md`
and `temp/b155-p1a-570e6738b/submit.csv`. Full qualification on one revision remains
open. Block 11 was not started.

## B15.5 User lifecycle and stateful runtime

**2026-12-17. Local block 9 on `feature/timeline-temporal-operational`,
base `657e19d6c19bbbc690e8881cdbc8fbb0bee407e2` plus the test and account
changes below.** In `apps/web` run
`pnpm exec playwright test --config playwright.auth.config.ts temporal-user-lifecycle.spec.ts temporal-stateful-runtime.spec.ts`
with one project per stack. Add `--grep-invert V2-RT-02` on Chromium
only because block 1 already covers that execution. Each stack uses
a separate HTTPS port and disposable PostgreSQL 18.6, one Playwright
worker and the same prebuilt frontend. No hosted CI.

| Selection | Executions | Checks |
| --- | ---: | --- |
| [Runtime guards](../../apps/web/e2e/auth/temporal-stateful-runtime.spec.ts) | 5 | Confirmed Event Objective through Edit, live Activity Session, replan refusal, Timeline timezone change, pause and end |
| [Daily series and frequency matrix](../../apps/web/e2e/auth/temporal-user-lifecycle.spec.ts) | 12 | Activity and Event creation, policies, next occurrence and reload |
| One-off Activity and Event | 6 | Edit, duplicate, cancel deletion, delete, preserve the copy and independently read back |
| Conversion and recurring edits | 9 | First identity, local exceptions, following edits, Area changes and deletion scopes |

### Block 9 findings and corrections

- The initial ordinary run passed 32/32 but the two daily smoke tests
  shared slots 3 and 4 with the frequency matrix. A new check for
  pre-existing timed cards on the planned date failed on Chromium
  with one Activity left over. The [journey helper](../../apps/web/e2e/auth/temporal-user-journey-support.ts)
  and [local seeder](../../tooling/run-access-auth-stack.py) now reserve
  617–622 for the six daily journeys. Slots 81–101 and runtime accounts
  402–407 remain unchanged.
- The next ordinary run passed 31/32. Firefox interrupted the test's
  navigation after Event deletion. Two Home document requests were
  203 ms apart. The [Event action](../../apps/web/src/features/home/ui/timeline/event-inspector-actions.tsx)
  reloads when no deletion callback is supplied. Closing the dialogs
  alone does not establish a ready Timeline. Both one-off tests now
  check that the original is gone, the Timeline is ready and the copy
  remains before navigating again for the independent readback.
- All 32 ordinary executions then passed. A separate Chromium replay
  found an immediate navigation after saving one recurring Activity
  instance. No atomic PUT was observed before navigation and the
  revised title was missing. The journey now requires the PUT to
  return 200 and the Inspector to close before reloading. The checks
  for the changed day and the untouched following dates remain in place.
- A WebKit diagnostic also showed a date change interrupted by an
  Event series deletion reload. The same journey now checks the
  affected card disappears and Home is ready before changing dates
  after either single occurrence or whole-series deletion.
- The Firefox replay observed four 404s from the page reading the
  removed Event after the series DELETE returned 200. The
  [client regression](../../apps/web/src/features/temporal/remote-temporal-hard-deletion.test.ts)
  reproduced both reader notifications before the fix. The
  [client](../../apps/web/src/features/temporal/remote-temporal-hard-deletion.ts)
  now excludes the selected Event from that notification for a
  confirmed whole-series deletion as it already does for one-off
  removal. The Inspector sends the Event reference for a series and
  an Occurrence reference for a single instance. Removing one
  Occurrence still refreshes the shared Event. Later notifications,
  peers, global panels, deletion scope, UI and persistence are unchanged.
  The page guard starts at DELETE acceptance. A separate API read
  must still return 404. All 63 client and Event Inspector tests passed.

  The first client fix passed its unit test but Firefox still sent
  four requests. The [occurrence cards](../../apps/web/src/features/home/ui/timeline/timeline-card-details.ts)
  subscribed without the source Event key and could fall back to its
  deleted agenda. The [card regression](../../apps/web/src/features/home/ui/timeline/event-inspector-actions.test.tsx)
  failed before the key was supplied. The fallback stays available
  for temporary errors and the next refresh still reaches the card.
  Both test files then passed in full (63 tests).

### Block 9 local measurements

The final ordinary run passed 32/32 with no retries or skips. The full
instrumented replay ran one engine at a time. After the Event refresh
fix the affected recurring Event journey ran again on all three engines,
3/3 with no page reads of the removed Event. Those samples replace the
earlier three in the measurements. The replay adds 650 ms before context
close, with no delay between actions. No speedup is inferred.

| Engine | Ordinary (s) | Home | Create open | Add to close | Card to Inspector | Direct Edit | Command TTFB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Chromium | 121.2 | 190 / 313 | 14 / 25 | 103 / 223 | 20 / 25 | 74 / 111 | 48 / 350 |
| Firefox | 169.7 | 277 / 344 | 25 / 72 | 105 / 201 | 25 / 63 | 93 / 159 | 41 / 293 |
| WebKit | 165.4 | 308 / 581 | 32 / 108 | 99 / 277 | 31 / 52 | 80 / 170 | 52 / 381 |

Times are median / nearest-rank p95 in ms. Home ends at the first
ready frame. Other UI samples observe clicks to visible state changes,
including disappearance of the composer on Add. Direct Edit excludes
the recurrence scope choice and has only 8–10 samples per browser.
TTFB covers successful non-checkpoint Temporal commands with a measured
first byte. Keep the 594 ms local Event edit on Chromium, 626 ms
Activity deletion on WebKit, repeated reads and isolated long card
samples in the live Session case for final review.

All 834 observed browser Temporal writes used HTTPS and a CSRF header.
All 203 user commands received responses. Of 631 automatic checkpoints,
174 lacked an observed reply. The only Temporal HTTP errors in the
final sample were unavailable Schedule reminder reads. No off-origin
HTTP requests or 5xx responses were observed. WebKit logged 169 fetch
errors within 30 ms of navigation, document commit or closure. A separate
probe of the two daily journeys and one-off Activity with 650 ms before
leaving Home saw none. This probe overlapped ordinary work and supplies
no timing comparison. The observations cover the exercised paths only.

Build, architecture, targeted formatting, lint, web typecheck, registry
and filename checks passed. Docker container and volume inventories
matched their starting lists. Per-case report in `temp/b155-lifecycle-657e19d6c/REPORT.md`.
Full qualification on one revision remains open.

## B15.5 Early block 10 Chromium

The owner allowed overlapping ordinary checks on 2026-12-17. The initial
block 9 run and [V2-P1-A](../../apps/web/e2e/auth/temporal-stateful-personas.spec.ts)
used four separate stacks on WSL with 20 logical CPUs and about 14 GiB
of memory initially available. Samples under load showed roughly 7–8 GiB
available and no swap use. Keep the extra stack out of timing runs.

The fourth stack ran `pnpm exec playwright test --config playwright.auth.config.ts temporal-stateful-personas.spec.ts --grep V2-P1-A --project=chromium`
from `apps/web`. It completed A01–A20 in 425.2 s, 20/20 without retries
or skips. It used the initial build and already seeded accounts at
`657e19d6c19bbbc690e8881cdbc8fbb0bee407e2`. Block 9 changed other account
slots, lifecycle assertions and Event series invalidation. The
Activity-only P1-A journeys do not delete Event series. Count this
ordinary pass once. See [block 10](#b155-activity-personas) for the
remaining projects and separate timing replay. No speedup is
inferred from overlapping elapsed times. Local result in
`temp/b155-lifecycle-657e19d6c/early10/chromium.json`.

## B15.5 Objective recording

**2026-12-17. Local block 8 on `feature/timeline-temporal-operational`,
base `963a528efe8f34606bc359d07f6d07c538a8cecc` plus the row lock and
regression tests below.** From `apps/web` run
`pnpm exec playwright test --config playwright.auth.config.ts temporal-objective-recording.spec.ts`
with `--project=chromium`, `--project=firefox` and `--project=webkit` on
separate HTTPS stacks, one worker each, with disposable PostgreSQL 18.6.
The [20 journeys](../../apps/web/e2e/auth/temporal-objective-recording.spec.ts)
use [accounts 471–530](../../apps/web/e2e/auth/temporal-objective-support.ts)
and exercise [Objective editing and recurring protection](../domain/decisions/confirmed-objective-edit-and-recurring-protection-v1.md).

| Cases | Executions | Checks |
| --- | ---: | --- |
| 01–04 | 12 | Five manual result types, correction and removal, blank vs zero, range and duration boundaries, draft retention and explicit confirmation |
| 05–07 | 9 | Real clock eligibility, multiple intervals, all-day dates and local midnight |
| 08–11 | 12 | Live Session measures, independent recordings, non-performance, correction, reopening and replacement |
| 12–14 | 9 | Pending count, same-title owners, search, 43 Objectives across the 40-result page boundary and scrolling |
| 15–16 | 6 | Recurring Activity and Event, protected history and Agenda |
| 17–20 | 12 | Duplication, deletion, two-tab conflict and atomic Activity Edit |

### Block 8 finding and correction

The initial ordinary pass completed 60/60. In the separate Chromium
replay, case 03 entered 121 after saving 120. Both 90 and 120 satisfied
the range, so the existing outcome was already visible. The refreshed
row replaced the second edit before it could submit. Delaying the real
Objectives GET by 450 ms after a correction on the original build
exposed the other outcome. The first POST succeeded and the next one
sent the previous revision. The server correctly returned 409
(`temporal.objective_result.conflict`).

[Objective controls](../../apps/web/src/features/temporal/objective-controls.tsx)
now keep only the accepted row busy until a new evaluation or observation
replaces it. A refused write releases the row with its input intact.
The [component regressions](../../apps/web/src/features/temporal/objective-controls.test.tsx)
cover double confirmation, another edit or deletion while refreshing,
independent sibling input, rejection and recovery after a failed read.
The correction and deletion regressions failed on the original implementation. All 31 component
tests and seven Objective correction client tests passed after the fix.
No E2E assertion, delay, API or schema change was needed.

The delayed case 03 then passed on all three engines. Each observed
three delayed GETs and three successful correction POSTs. The full
ordinary pass on the corrected build completed 60/60 without retries
or skips. Count only those 60 executions in the ledger.

### Block 8 local measurements

The corrected build also passed 60/60 in a separate replay, one engine
at a time. Ordinary projects ran concurrently. Case 05 waits for actual
Rome time. The observer adds 650 ms before context close only. Report
median / nearest-rank p95 in ms. Home ends at the first ready frame
(98, 98 and 96 samples). Open measures a click in the Objectives panel
to Inspector rows (11 per engine). Confirm and correct end at the
updated observation with correction enabled (45 and five samples per
engine). TTFB covers positive confirmation responses. Small samples and
parallel load limit comparisons. These runs establish no speedup.

| Engine | Ordinary (s) | Home | Open | Confirm | Correct | Confirm TTFB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Chromium | 270.8 | 185 / 287 | 97 / 100 | 147 / 197 | 97 / 129 | 21 / 40 |
| Firefox | 333.4 | 276 / 327 | 139 / 201 | 155 / 203 | 92 / 111 | 19 / 36 |
| WebKit | 313.4 | 310 / 721 | 200 / 298 | 156 / 199 | 104 / 122 | 24 / 37 |

Case 14 opened the Inspector in 99 / 129 / 191 ms respectively.
Across all journeys, each browser issued 684–716 Life Area reads
and 562–569 tag reads. These counts include setup, navigation and
different subjects. Review repeated reads and WebKit Home latency
at the end. WebKit reported 17 fetch errors 3–61 ms after navigation
started. Cases 08, 15 and 16 accounted for 11. A separate local
probe of those three allowed 650 ms before leaving Home and saw
none. It overlapped the ordinary pass and provides no timing comparison.

All 1,884 observed Temporal writes from the browser carried HTTPS and
a CSRF header. All 783 user commands received responses. Of 1,101
automatic occurrence checkpoints, 40 had no observed reply around
navigation or closure. No off-origin HTTP request or 5xx was observed.
Each engine saw 68 reminder 404s for unavailable schedules, the expected
422 for the ended series in case 15 and the expected 409 for stale
deletion in case 19. These observations cover the exercised paths only.

Local per-case evidence in `temp/b155-objectives-963a528ef/REPORT.md`.
One disposable database from the initial delayed reproduction required
manual cleanup. Container and volume inventories matched the baseline
after cleanup. Full branch qualification remains open.

## B15.5 Session recording editor

**2026-12-16. Local block 7 on `feature/timeline-temporal-operational`,
base `b7bc4b7f4dee42a65ff7dbb0ebecf57f2a0c3b46` plus the test and account
corrections below.** From `apps/web` run
`pnpm exec playwright test --config playwright.auth.config.ts temporal-session-recording-editor.spec.ts`
with `--project=chromium`, `--project=firefox` and `--project=webkit` on
separate stacks. The [20 journeys](../../apps/web/e2e/auth/temporal-session-recording-editor.spec.ts)
follow the [editor matrix](../frontend/home/timeline-session-recording-editor.md)
and [Activity and Session lifecycle](../domain/decisions/activity-session-operational-lifecycle-v2.md).
One worker per project, HTTPS and disposable PostgreSQL 18.6. No hosted CI.

| Cases | Executions | Checks |
| --- | ---: | --- |
| 01–07 | 21 | Inspector and Review, explicit Save, containment and pauses, draft corrections, reopening and quick non-performance |
| 08–13 | 18 | Live elapsed time, planning locks, cancellation, cascade and resume, all-day review, removal and the repeated Rome hour |
| 14 | 3 | 100 configured parts, 12 other Activities, 98 unresolved siblings, retained Objectives and Area colour, search and two scroll regions |
| 15–16 | 6 | Invalid draft sends no command, lost response after real acceptance, unchanged retry without duplicates, two-tab conflict with draft retention |
| 17–20 | 12 | Occurrence isolation, replan and selective removal, one-off, instance and whole-series deletion with independent readback |

### Block 7 findings and corrections

- The original seven cases per browser reused accounts 82–102 reserved
  for lifecycle and matrix tests. Keep the UI sign-in and assign 596–616
  in the [journey helper](../../apps/web/e2e/auth/temporal-user-journey-support.ts)
  and [disposable seed](../../tooling/run-access-auth-stack.py). The other
  thirteen keep 432–470. Verified 60 distinct owners and unchanged
  addresses for the 21 lifecycle and 12 creation slots.
- Initial Chromium 20/20. Firefox was blocked before testing by a local
  port collision. Restarted on a free port. WebKit 19/20 because the
  interval test targeted a hidden checkbox. Check the visible label
  and use the shared helper to verify the checked state.
- The first 60 ordinary cases passed before the application correction.
  In case 20 Chromium started 13 reads returning 404 after accepted
  deletion, five after one instance and eight after the whole series.
  Firefox and WebKit each recorded 11.
- The browser regression failed on the original build. Both recurring
  Activity scopes delete the selected materialized Activity. Exclude
  that identity from stale presentation. The first fix stopped reads
  of the selected Activity but left three 404s per browser after
  whole-series deletion. An expanded regression caught reads of
  children, edit snapshot and batched Session lists.
- A series receipt only identifies the selected Activity. Refresh
  [global readers](../../apps/web/src/features/temporal/timeline-invalidation.ts)
  immediately and retain the previous Session batch membership until
  the [Timeline](../../apps/web/src/features/home/ui/timeline/timeline-surface.tsx)
  has an accepted window without the selected Activity. Notify the
  remaining Activity readers after hydration. The one-instance path
  still refreshes peers immediately. Recurring Event behavior, API,
  deletion scope, confirmation controls and persistence are unchanged.
- The [remote tests](../../apps/web/src/features/temporal/remote-temporal-hard-deletion.test.ts)
  and Inspector tests reproduced the issue before correction. Both
  files passed in full (97 tests). Targeted ESLint, Prettier, Ruff,
  web typecheck, registry, filename, architecture and build checks
  passed. The two deletion cases were measured again on all three
  engines after the final change. All six passed with zero 404s
  for Activity details or batched Session lists. Independent API probes
  still require the removed profile and Session facts to be absent.

### Block 7 local measurements

Ordinary projects ran concurrently on separate stacks. The diagnostic
replays ran one browser at a time against a prebuilt frontend.
The final ordinary and initial diagnostic passes each completed
60/60 without retries or skips. Count only the
ordinary pass. The local observer adds 650 ms before context close
and no waits between actions. Times below are median / nearest-rank
p95 in ms. Measure the first ready Home frame, an explicit editor
button click to loaded rows and Save to dialog disappearance. Exclude
failed saves and interrupted samples. Batch timing covers successful
editor commands from request start to first response byte. Setup and
direct API assertions are outside those timings.

| Engine | Ordinary (s) | Home | Editor open | Save to close | Batch TTFB |
| --- | ---: | ---: | ---: | ---: | ---: |
| Chromium | 215.0 | 185 / 269 | 34 / 50 | 76 / 125 | 24 / 76 |
| Firefox | 309.7 | 285 / 373 | 33 / 78 | 83 / 150 | 25 / 69 |
| WebKit | 274.3 | 311 / 733 | 49 / 84 | 83 / 134 | 26 / 76 |

The ordinary column uses the final build. Timing samples come from
the complete pre-fix diagnostic replay. Home samples numbered 118,
115 and 106 respectively. Each browser yielded 48 editor openings, 40
closures and 50 successful batch measurements. No speedup is inferred.

Case 14 opened the editor twice per browser, up to 165 / 213 / 314 ms
respectively. It also created 12 other Activities and observed 15 Home
loads per browser. The 1247–1267 GETs include setup, navigation and
different subjects. Keep high-volume reads, especially children and
edit snapshots, for the final review. The rapid WebKit journeys logged
54 fetch errors 3–58 ms after navigation began. Record this timing
association separately from the confirmed post-deletion 404s. The final rapid
case 20 recorded seven fetch errors on WebKit. A separate local
repeat (`settled7/`) allowed 650 ms before leaving Home and recorded
none. This probe overlapped ordinary tests and provides no timing
comparison. No wait was added to the tracked journeys.

All 1168 browser Temporal writes in the full replay carried HTTPS
and CSRF headers (342 commands and 826 checkpoints). The one user
response missing per browser was the deliberate interruption in case
15. Each browser saw the expected 409 in case 16. No off-origin HTTP
requests, storage exceptions or 5xx responses were observed. These
checks cover the exercised flows only.

Local per-case report in `temp/b155-editor-b7bc4b7f4/REPORT.md`.
Use `complete7/` for the final ordinary run, `metrics7/` for the full
diagnostic baseline, `redcase7/` and `redseries7/` for failing browser
assertions, and `finalmetrics7/` for the targeted replay. See
`final.sha256` for the tested source files. This is block evidence only.
The single-revision full gate remains open.

## B15.5 All-day, Home and runtime

**2026-12-16. Local block 6 on `feature/timeline-temporal-operational`,
base `96a8ffe8646fbc26a5664a62751f4a42291ab6b8` plus test and seed
changes.** The application, database schema and API are unchanged.
From `apps/web` run `pnpm exec playwright test --config playwright.auth.config.ts temporal-all-day-regressions.spec.ts temporal-runtime-foundation.spec.ts temporal-home-read-consistency.spec.ts --grep-invert "Timeline and Giorno preserve calendar cards"`
with one `--project` at a time. The excluded 33-card journey belongs
to block 2. Playwright listed the same 48 scenarios for the ordinary
and instrumented selections. The ledger counts the ordinary pass once.

| Selection | Executions | Boundary |
| --- | ---: | --- |
| [AD-01 to AD-05](../../apps/web/e2e/auth/temporal-all-day-regressions.spec.ts) | 18 | Activity and Event Edit, 12-bar overflow, main Session Stop, planned Session and Objective, final authorized occurrence |
| AD-06 | 3 | Authenticated Home with controlled renewal responses, including the conflict. UI evidence only |
| [Home](../../apps/web/e2e/auth/temporal-home-read-consistency.spec.ts) | 18 | Lost series response and replay, logout, Pause before delayed list, checkpoint order, conflicting Area changes and Inspector switching |
| [Runtime](../../apps/web/e2e/auth/temporal-runtime-foundation.spec.ts) | 9 | Empty authenticated Rome window with no-store, canonical Event and Schedule after reload, outage and explicit retry |

The 45 backend journeys include intentional faults. A real accepted
series command loses its first browser response. The manual retry must
replay it without duplicating any of four Schedules. Each outage test
uses the unique control label of its disposable database, verifies a
server failure, restarts that instance and requires recovery via Riprova.
No user database is stopped. AD-06 covers only the renewal interface.
Do not infer server-side renewal acceptance from those three results.

### Block 6 findings and corrections

- Initially 47/48 passed. WebKit failed to click the hidden Session
  checkbox in AD-03. Reuse the visible label and verify checked state.
  The journey still requires a persisted closed Session, the original
  day bar and no bars on the two subsequent dates.
- The all-day suite used the same 21 synthetic owners as Draft Vault.
  The WebKit outage owner also overlapped an authentication account.
  Reserve 566–586 for all-day cases and 587–595 for runtime in the
  [disposable stack](../../tooling/run-access-auth-stack.py). This
  removes cross-suite dependence when running against a shared stack.
- AD-02 previously checked only that the last created bar existed.
  Retain that assertion and require the bottom overflow bar to move
  from outside the viewport to at least 90% visible with positive inner
  scroll. Keep the existing size, count and collapse assertions.
- All 48 intermediate cases passed, but the diagnostic found four
  storage exceptions on Chromium across the series and checkpoint
  journeys. Checking the last document alone missed them. Listening
  across navigations made both cases fail. Limit the [locale initializer](../../apps/web/e2e/auth/temporal-session-recording-support.ts)
  to the configured application origin. Keep the blank page between
  reads and the regression assertions on SecurityError events.
- One delayed WebKit probe exposed a separate race in Event readback.
  The previous Home refreshed before reload and the test tried to
  consume its response after navigation. Wait for a Timeline request
  started after the main frame commits. The delayed WebKit reproducer
  passed (`fixed6/`) and the ordinary Event case passed again on all
  three engines (`recheck6/`). Only that case was rerun after this
  last test change. The two full passes below predate that change.

### Block 6 local measurements

One worker, local HTTPS and disposable PostgreSQL 18.6 per project.
The ordinary and diagnostic passes each completed 48/48 without
skips or retries. Ordinary durations include setup. The separate observer
allows 650 ms before context close. It adds no wait between user actions.
Home is the first frame reporting Timeline ready. Write timing runs
from request start to first response byte for successful Temporal
commands excluding checkpoints. Report median / nearest-rank p95 in ms
for AD-01 through AD-05 and the first two runtime scenarios. Keep
controlled, conflicting and outage paths separate. The web build is
unchanged across test-only corrections.

| Engine | Ordinary (s) | Ready samples | Home | Write TTFB | Retry to ready |
| --- | ---: | ---: | ---: | ---: | ---: |
| Chromium | 66.6 | 28 | 171 / 324 | 31 / 51 | 51 |
| Firefox | 91.6 | 28 | 273 / 334 | 23 / 35 | 69 |
| WebKit | 96.1 | 23 | 307 / 727 | 25 / 52 | 59 |

Retry to ready is a single click-to-DOM observation after PostgreSQL
restart, excluding downtime. Readiness is sampled on animation frames.
A navigation can replace a document before its ready frame is recorded.
These are local observations without a matched speed comparison.

HTTPS and a CSRF header were present on all 600 observed Temporal
writes including checkpoints and controlled requests. The only user
command missing its browser response per engine was the deliberately
interrupted series confirmation. Each engine observed the four expected
409 responses for renewal UI, competing series intent, stale Activity
Edit and Area ordering. Reminder 404s indicated absent schedules.
Server failures were confined to the deliberate database outage.
No off-origin HTTP request or storage exception was observed in the
corrected sample. Verification is limited to these paths.

WebKit reported 25 same-origin fetch errors across eight cases, 4–55 ms
after a test began leaving or reloading a document. Chromium and Firefox
reported none. Isolated WebKit repeats (`settled6/`, `more_settled6/`)
allowed an additional 650 ms before navigation. None showed those errors.
This supports a navigation timing explanation. Keep the rapid results
visible for final review. No waits entered the tracked tests. Container
and volume inventories matched the baseline after cleanup.

Retain the repeated reads and incomplete request counts in the local
report for the end-of-sequence performance review. No change was made
to access controls, cache lifetime or retry behavior.

Local evidence in `temp/b155-day-96a8ffe86/REPORT.md` includes the 48
individual results and links to the ordinary and diagnostic runs. Use
`passed6/` and `metrics6/` for the corrected tests. Earlier evidence
includes `ordinary6/` (initial failure), `verified6/` and `measured6/`
(intermediate), and `redstorage/` (two failing regression assertions).
Filename and registry integrity, architecture, targeted ESLint, Prettier,
Ruff check and format, and web typecheck passed. This block does not
qualify the whole branch on a single revision.

## B15.5 Draft Vault lifecycle

**2026-12-16. Local block 5 on `feature/timeline-temporal-operational`,
base `f9bca5e030848e4d3e104c54bb812474cc7f7e10` plus the corrections below.**
The owner deferred optional performance improvements until the end of
the browser sequence. Correct reproducible defects within each block.

The [seven real-stack journeys](../../apps/web/e2e/auth/draft-vault-real-lifecycle.spec.ts)
use separate synthetic owners 411–431 across the three engines. The
[Draft Vault contract](../domain/concepts/draft-vault.md) distinguishes
a destructive move from [Duplica](../domain/concepts/temporal-duplicate.md).

- DV-REAL-01/02 duplicate a standalone Activity or Event, save and resume
  the draft, create a new identity and verify that the original survives.
  These checks include planned Session names and order. The documented
  limitation on copying planned Session clocks remains outside this proof.
- DV-REAL-03/04 cancel and then confirm destructive moves with a paused
  Session or a recorded Objective. Check the draft, absence of the native
  original and its cards, and no pending work for the recorded Event.
- DV-REAL-05 excludes recurring sources and Occurrences from standalone Move.
- DV-REAL-06/07 use 100 real drafts. Check field retention on rejected
  Save and rollback on rejected Move. Free one slot and retry each action.

### Block 5 defects and regression evidence

**Test failure.** Initially 20/21 passed. WebKit could not click the
hidden checkbox in DV-REAL-03. Reuse the [visible Session label and checked
state assertion](../../apps/web/e2e/auth/temporal-session-recording-support.ts)
during persona setup. No forced click, extra timeout, skip or automatic retry.

**Application defect.** All seven original Chromium scenarios passed
while the browser issued 14 GETs for subjects already moved to Drafts.
The strengthened [request guard](../../apps/web/e2e/helpers/deleted-subject-reads.ts)
failed on DV-REAL-03/04/07 with six Activity and four plus four Event
reads. The independent API probes still require 404 after a committed
move. A capacity refusal never activates the guard.

1. The [move client](../../apps/web/src/features/temporal-create/application/remote-draft-vault.ts)
   now uses the same subject-specific notification as confirmed single
   deletion after validating the receipt and applying local removal. The
   [unit regression](../../apps/web/src/features/temporal-create/application/remote-draft-vault.test.ts)
   first observed two notifications for the removed Activity. Keep global,
   peer and same-ID other-kind refreshes. Both Event cases recovered.
2. Two Activity Session reads remained per engine. Removing the redundant
   global Session notification left one. The Session panel and review
   queue already subscribe to Timeline invalidation.
3. A Chromium request stack and DOM sample showed that a second interval
   card stayed mounted after closing the Inspector and read Sessions again.
   The [Timeline](../../apps/web/src/features/home/ui/timeline/timeline-surface.tsx)
   removes matching timed and date-lane cards by native identity on a
   committed move. DV-REAL-03/04 check absence before and after navigation.
   The existing recurrence boundary and server transaction are unchanged.

### Block 5 local measurements

From `apps/web` run `pnpm exec playwright test --config playwright.auth.config.ts draft-vault-real-lifecycle.spec.ts`
with `--project=chromium`, then Firefox and WebKit separately. One worker,
loopback HTTPS, production web build, fresh local stack and disposable
PostgreSQL 18.6 per project. The final ordinary and measured passes each
completed 21/21 without retries or skips. Count only the ordinary pass.

The separate repeat allows 650 ms before reloading or leaving Home
and closing the context. Home measures navigation to the first animation
frame with ready state. Vault times cover ten browser Save, Move and
consume requests per engine from request start to first response byte,
including the two expected capacity refusals. Independent API checks,
seeding and cleanup are outside this network sample. Median / nearest-rank
p95 in ms, one local run per engine.

| Engine | Ordinary | Elapsed | Home | Vault requests | GETs to removed source |
| --- | ---: | ---: | ---: | ---: | ---: |
| Chromium | 7/7 | 53.6 s | 189 / 279 | 30 / 131 | 0 |
| Firefox | 7/7 | 69.9 s | 286 / 387 | 28 / 130 | 0 |
| WebKit | 7/7 | 58.3 s | 302 / 786 | 28 / 182 | 0 |

All nine accepted moves completed without new browser requests to
the removed source. Across 153 browser writes excluding checkpoints,
147 returned 2xx and six returned the expected capacity 409. Two
Chromium DELETE requests emitted cancellation after 204 response
headers. Independent reads verified that both drafts were consumed.
The page's reminder 404 responses indicated absent schedules.
No page exception, off-origin HTTP request or 5xx was observed.
All 398 observed Temporal writes including checkpoints used HTTPS
with the CSRF header present.

Keep repeated catalog reads and cancellation counts for the final
performance review. The engines respectively completed 1,338 / 1,380 /
1,366 Temporal GETs. For 5 / 3 / 2 checkpoint requests no response
headers were observed. These observations cannot establish server work
after cancellation. The local unit run also logged missing i18next
instance warnings. No assertions were suppressed.

Local evidence in `temp/b155-vault-f9bca5e03/REPORT.md` links the
per-case results. `ordinary/` is the initial run, `red/` reproduces the
three stale-read failures, `verified/` and `final/` are intermediate
failed attempts. Use `passed/` and `final_settle/` for the corrected
candidate. The ordinary pass overlapped some static and unit checks.
Use the separate diagnostic for timings. Neither establishes a production
speedup or general security clearance.

Filename, registry, architecture, targeted ESLint and Prettier, and web
typecheck passed locally. From `apps/web`, `pnpm exec vitest run src/features/temporal src/features/temporal-create src/features/home/ui/timeline src/features/home/ui/context-rail --maxWorkers=2`
passed 1,209 tests across 141 files. Complete qualification on a single
revision remains open.

One intermediate Chromium run left its labeled disposable PostgreSQL
container and anonymous volume behind. After targeted cleanup the final
container and volume inventories matched the baseline. The cause of
that isolated teardown failure is unconfirmed.

## B15.5 Life Areas and default names

**2026-12-16. Local block 4 on `feature/timeline-temporal-operational`,
base `575a127d582605ff66c1401b47b67c1b62d75e44`.** On the original
candidate Chromium and Firefox each passed four cases. WebKit passed two
and skipped both Life Area cases. The two area scenarios shared an account
per engine. The default-name cases used slots also used by lifecycle
tests. Reserve synthetic users 554–565 in the disposable stack, one for
each case and engine. Keep existing numeric slots intact. Remove the area
project restriction. Product behavior, assertions and timeouts are unchanged.

Run from `apps/web` with `pnpm exec playwright test --config playwright.auth.config.ts temporal-create-life-area-golden.spec.ts temporal-default-row-names.spec.ts`
and select one project at a time with `--project`. Use a fresh local
authenticated stack with PostgreSQL 18.6 for each engine, one worker
and the same web build. The two area journeys check new, reused and
absent areas on one-off and recurring Activities and Events. Check the
saved references, Timeline labels and colors after reload. The other
two journeys exercise blank and explicit names on Event Scaletta rows
and planned Activity Sessions through Create, Edit and reload.

| Engine | Ordinary pass | Elapsed | First recurring Activity card | Priority / full checkpoint |
| --- | ---: | ---: | ---: | ---: |
| Chromium | 4/4 | 27.5 s | 575 ms | 196 / 1015 ms |
| Firefox | 4/4 | 34.3 s | 696 ms | 200 / 1014 ms |
| WebKit | 4/4 | 42.8 s | 735 ms | 217 / 1007 ms |

No skips, retries or flaky outcomes. The card timer includes the Playwright
click and the wait for the expected card in the DOM. It does not establish
viewport visibility or paint time. The three-day checkpoint precedes the
full 43-day checkpoint. The first card was available while full work
continued. One sample per engine cannot establish a performance trend.

**Diagnostic repeat, 12/12.** Allow 650 ms before leaving or reloading
Home and before context teardown in the local observer only. Each engine
recorded ten Home readiness samples and twelve completed user writes.
Times in ms use median and nearest-rank p95.

| Engine | Home ready | User write | Completed Temporal GETs | Completed checkpoints | Checkpoint duration |
| --- | ---: | ---: | ---: | ---: | ---: |
| Chromium | 191 / 294 | 41 / 120 | 840 | 41/44 | 29 / 637 |
| Firefox | 282 / 340 | 33 / 120 | 845 | 41/44 | 26 / 436 |
| WebKit | 313 / 606 | 42 / 137 | 845 | 41/44 | 28 / 574 |

All 36 user writes returned 200 or 201. All 168 observed Temporal writes
including checkpoints used HTTPS with a CSRF header. No off-origin HTTP
requests, page exceptions or 5xx responses were observed. The expected
provider checks returned 401 before sign-in and missing reminder schedules
returned 404. These observations cover the exercised paths only.

During rapid recurrence creation each engine had three checkpoint requests
without observed completion. Two, three and two respectively were explicitly
cancelled. The rest were still open at teardown. The
[runtime](../../apps/web/src/features/temporal/timeline-runtime-boundary.tsx)
aborts superseded reads and checkpoint attempts. A separate Chromium replay
with 2.5 seconds before subsequent creations, reload and close passed with
all checkpoints returning 200. No extra waits entered the specs. Browser
cancellation does not measure work still running on the server.

The ordinary diagnostic repeat also left 6, 9 and 9 GETs without observed
completion. The spaced replay left five. Completed GETs include test reads,
reloads and repeated refreshes of areas and assignments. Keep these counts
for a matched comparison before changing cache invalidation or freshness.
No failed save or incorrect state after reload was reproduced.

Local evidence in `temp/b155-areas-575a127d5/REPORT.md` includes per-case
durations, reads, writes, checkpoint counts, closure times and links to the
Playwright results. Filename and registry integrity checks, architecture,
targeted Prettier, ESLint, Ruff check and format, and web typecheck passed.
Container and volume inventories matched the initial state.

## B15.5 Activity, Schedule and Event journeys

**2026-12-16. Local block 3 on `feature/timeline-temporal-operational`,
base `b30cb614453dee3bd62e6eedd1abb1a766d7fb7e`.** The owner deferred
desktop Firefox scrolling from [block 2](#b155-timeline-controls-and-visible-scrolling).
A brief headless probe found no open graphics device among the seven
observed Firefox processes. It cannot establish desktop behavior.
No change to the approved appearance or graphics settings.

### Selection and corrections

| Real-stack family | Scenarios per engine | Coverage |
| --- | ---: | --- |
| [Activity](../../apps/web/e2e/auth/activity-create-read.spec.ts) | 1 | Unplaced Activity persisted via authenticated API, isolated from cards and Draft Vault |
| [Schedule](../../apps/web/e2e/auth/schedule-placement-forms.spec.ts) | 4 | Cancel and confirm deletion, keyboard replan, establishment, revision, unschedule and Undo, date span, coarse and named zone forms |
| [Event](../../apps/web/e2e/auth/event-create-read.spec.ts) | 2 | Cancel and confirm deletion, local time, keyboard move, date-only and multi-day events, reload |

The original run had 15 passes, four failures and two declared WebKit
skips. Both Event tests waited for an obsolete button in the composer
in Chromium and Firefox. The current [time zone control](../../apps/web/src/features/temporal-create/ui/temporal-time-zone-control.tsx)
opens a separate dialog. Select its local time option and confirm. Check
the accepted floating placement in both journeys. All 19 enabled cases
then passed. Replaced the two skips with the same scenarios and assertions
on WebKit using [dedicated synthetic accounts](../../tooling/run-access-auth-stack.py)
552 and 553. All 21 passed before the stronger deletion checks.

**Confirmed application defect.** A diagnostic found a 404 for the
Activity reality policy after a successful DELETE. Allowing reads to
finish before navigating reproduced five 404s on both Chromium and WebKit.
The new [browser guard](../../apps/web/e2e/helpers/deleted-subject-reads.ts)
failed on Chromium with four Event and six Activity GETs targeting
confirmed deletions. Independent API verification of the absent profile
still requires 404. The first correction fixed Event and left four
Activity reads. The second eliminated those reads too.

- For the one-off commands only, [notify readers](../../apps/web/src/features/temporal/timeline-invalidation.ts)
  after acceptance, excluding the exact deleted subject from just that
  notification. Other subjects and global reads, including the Session
  panel, still refresh. Keep occurrence and series invalidation unchanged.
  [Unit checks](../../apps/web/src/features/temporal/remote-temporal-hard-deletion.test.ts)
  cover same identifier across types, peer refresh, later reads and series.
- A stale authoritative window could also remount an Activity when
  organization data refreshed. [Timeline](../../apps/web/src/features/home/ui/timeline/timeline-surface.tsx)
  uses the existing local removal filter for a confirmed single Activity,
  including the date lane. The callback never supplies a removed native
  identity for an instance-only command. No persistence, authorization,
  deletion scope, confirmation flow or API change.

An extra rapid-navigation run on WebKit then exposed a race in the
Event test. The app reloads Home on its own after confirmed deletion.
Starting a second navigation from the test could interrupt the first.
Observe the main frame before confirming, wait for the app's reload
and check the new window response, selected date and absence of the
Schedule and card. No added sleep or retry in the tracked tests.

### Block 3 execution evidence

Ubuntu 24.04 WSL, Node 24, pnpm 11.22, Playwright 1.62.1. From
`apps/web` run
`pnpm exec playwright test --config playwright.auth.config.ts activity-create-read.spec.ts schedule-placement-forms.spec.ts event-create-read.spec.ts --project=chromium --reporter line,json`.
Repeat with firefox and webkit separately. Production web build on
loopback HTTPS port 43687, isolated API and disposable PostgreSQL 18.6
per engine, one worker, zero retries. Rebuild after product changes.
The final ordinary pass had seven passes on each engine, zero skips
and zero failures. Suite times including setup were 26.2 s Chromium,
36.0 s Firefox and 32.6 s WebKit.

The separate diagnostic uses the same scenarios without tracing and
allows 650 ms before leaving or reloading Home and closing the context.
This lets pending requests finish. These intervals are excluded from
the per-request timings. Home measures navigation to the first animation
callback with Timeline DOM ready. Mutations count browser Temporal writes
apart from occurrence checkpoints. Independent API probes are excluded.
Values in ms are local samples, including cold visits and reloads.

| Engine | Home median / p95 (23 visits) | GET p95 | Mutation median / p95 (20) | Checkpoint p95 (60) |
| --- | ---: | ---: | ---: | ---: |
| Chromium | 160.8 / 207.7 | 70.0 | 24.5 / 81.2 | 33.0 |
| Firefox | 259 / 305 | 61.0 | 21.7 / 84.1 | 29.3 |
| WebKit | 284 / 609 | 65.5 | 26.4 / 102.3 | 41.3 |

All 21 diagnostic cases passed. In WebKit, first Home per context took
587–727 ms versus 262–401 ms on later visits. Keep this cold-start
observation for comparison on the same host. Chromium recorded eight
long tasks before readiness and none starting after readiness. Event
Timing p95 was 64 / 112 / 112 ms respectively (16 ms capture threshold).
This is synthetic input timing, separate from field INP.

No new GET for a deleted subject, failed Temporal HTTP status, page
exception or off-origin browser request was observed in this repeat.
All 60 mutations and 180 checkpoint requests used HTTPS with the CSRF
header present and completed successfully. Browser cancellations involved
only GETs (6 / 30 / 14), with five further Chromium GETs lacking a
completion or cancellation observation. The explicit test API probe
for a removed Activity still returned the required 404. Original Docker
container and volume inventories matched after cleanup.

WebKit also passed all seven tests in the rapid-navigation repeat.
Two same-origin Session panel fetch errors were reported by WebKit
3 and 11 ms after reload began. Four checkpoint requests lacked a
completion observation. All 20 non-checkpoint mutations completed.
Keep these teardown observations separate from the settled sample.
Do not suppress browser errors, weaken access controls or replay writes
on the strength of a navigation cancellation.

The six organization resources still refresh with the window. Keep
the existing checkpoint and color freshness contract. Repeated reads
across navigation and mutations alone do not prove duplicate delivery.
The initial 401 responses are from the sign-in page's provider enrollment
and link checks. Both codes match [provider continuation handling](../../apps/web/src/features/access/application/auth-provider.ts).
This block provides no general security, device or whole-suite clearance.

Local evidence under `temp/b155-placement-b30cb6144/` includes the
original failures (`official/`), picker correction (`fixed/`), expanded
coverage (`complete/`), initial diagnostics (`diagnostic/`, `settled/`),
deletion regression (`red/`, `green/`, `green2/`), navigation race
(`fast_final/`), corrected ordinary and instrumented runs (`verified/`,
`rapid/`, `settle_verified/`), `verified.sha256` and `REPORT.md`.
The aggregate application and test revisions differ from earlier blocks.
Run full qualification on one revision before integration.

Focused verification passed locally. From `apps/web` run
`pnpm exec vitest run src/features/temporal src/features/home/ui/timeline --maxWorkers=4`
(1,183 tests in 140 files), `pnpm typecheck`, ESLint and Prettier
on changed TypeScript files. Repository checks covered architecture
(1,392 modules), 550 filenames, 552 registry entries, diff whitespace
and changed links. Ruff and Ruff format used the backend pyproject
for the local stack runner. An initial invocation from the repository
root without that config reported a different import grouping.
No imports changed in the runner. No GitHub Actions or hosted checks.

## B15.5 Timeline controls and visible scrolling

**2026-12-16. Block 2 on `feature/timeline-temporal-operational`,
base `d7ca508e19c76c200667bc2b6bdb239979936f84`.** Local checks only.
The block covers the three Timeline fixture files and the authenticated
Timeline and Giorno calendar case. No application, appearance, API,
migration or workflow change. Firefox frame pacing remains open.

### Two corrections to the tests

- The original 34 fixture cases all passed, yet 36 Home loads attempted
  nine ancillary GETs each against the development proxy. The original
  log recorded 324 proxy errors. An instrumented repeat saw 324 HTTP 502
  responses. Adding an HTTP assertion first reproduced nine errors in
  the group filter case. The [fixture helper](../../apps/web/e2e/helpers/timeline-fixture.ts)
  supplies empty responses for those exact same-origin GET paths only.
  It aborts and reports unexpected API requests and checks HTTP failures.
  An isolated negative probe rejected an unknown GET and a POST to an
  otherwise allowed path. The real-stack suite does not use this helper.
- The [authenticated calendar case](../../apps/web/e2e/auth/temporal-home-read-consistency.spec.ts)
  could exercise a grid below the fold. A new visibility check failed at
  ratio 0 on Chromium. A Firefox diagnostic observed the grid starting at
  y=849 in a 720 px viewport, then only partially visible on return.
  Bring it into view before timing. Require at least 99% intersection
  before and after each 60-frame movement. Preserve the 33-card check,
  eight daily series, Activity and Event colors, Session availability,
  Objective count and date changes. Count Session panel reads separately.
  Earlier timings cannot establish visible scroll performance.

### Interaction results

All 34 original titles passed without retries or skips after correction
(33.7 s). A separate diagnostic repeat passed all 34 (26.2 s). The
following values use the final document of each diagnostic case.

| Family | Cases | Assertion boundary |
| --- | ---: | --- |
| [Controls](../../apps/web/e2e/timeline-controls.spec.ts) | 5 | Time zones and reload, filters, ordering, header, split and merge |
| [Hardening](../../apps/web/e2e/timeline-hardening.spec.ts) | 20 | Inspector, Edit, Session and Objective layout, drag, keyboard, bounded window and motion |
| [Interactions](../../apps/web/e2e/timeline-interactions.spec.ts) | 9 | Overlap, drag, focus, group alignment, date changes and Undo |

The median first animation callback with a mounted card was 188 ms.
Maximum observed Chromium interaction event duration was 80 ms (16 ms
reporting threshold). No long task started after the first mounted card
during the observed journeys. No HTTP, page or console error remained.
The 5.2 s keyboard sequence includes 150 moves and two Undo actions.
Test wall time includes browser automation and waits. Keep performance
claims separate from these synthetic checks.

### Authenticated scrolling

Real local API, production web build, disposable PostgreSQL 18.6,
synthetic users, 1280 × 720 headless. Each browser had its own stack.
Run from `apps/web` on an isolated port with one worker. Use
`pnpm exec playwright test --config playwright.config.ts timeline-controls.spec.ts timeline-hardening.spec.ts timeline-interactions.spec.ts`
for the fixture and
`pnpm exec playwright test --config playwright.auth.config.ts temporal-home-read-consistency.spec.ts --grep "Timeline and Giorno" --project=chromium`
for the real case, substituting firefox and webkit in separate runs.
Build the production app again after running the fixture build.

Each cell is p95 / max in ms / intervals over 50 ms / Temporal GETs.
Timing is diagnostic. Movement and resulting data are asserted.

| Browser and run | Timeline | Giorno | Timeline return |
| --- | --- | --- | --- |
| Chromium visible | 16.8 / 16.8 / 0 / 9 | 16.7 / 16.8 / 0 / 0 | 16.7 / 16.8 / 0 / 2 |
| Chromium final | 16.8 / 16.8 / 0 / 2 | 16.8 / 16.8 / 0 / 0 | 16.7 / 16.8 / 0 / 2 |
| Firefox visible | 50.3 / 50.4 / 25 / 2 | 50.3 / 82.5 / 26 / 0 | 50.3 / 50.3 / 17 / 2 |
| Firefox final | 50.3 / 50.3 / 26 / 2 | 50.3 / 66.5 / 25 / 0 | 50.4 / 66.5 / 22 / 2 |
| WebKit visible | 19 / 20 / 0 / 2 | 18 / 19 / 0 / 0 | 17 / 22 / 0 / 2 |
| WebKit final | 17 / 20 / 0 / 2 | 17 / 17 / 0 / 0 | 23 / 49 / 0 / 2 |

All three browsers passed both runs. Travel was 2,788–2,789 px in
Timeline and 960 px in Giorno. In the final run the two GETs in each
continuous phase were Session panel reads as the viewed date changed
and returned. No Giorno GET, edit snapshot or Objective read occurred
during these measurements. Initial Home reconciliation can overlap the
first sample. One diagnostic captured the window and related reads
including areas, assignments, tags and routines. See the checkpoint in
[timeline-runtime-boundary.tsx](../../apps/web/src/features/temporal/timeline-runtime-boundary.tsx).
The sample alone cannot attribute those extra reads to scrolling.

**Open Firefox finding.** A plain scrolling element of the same size
(672 × 632) in the same headless Firefox process reached p95 17.2 ms.
The visible calendar remained near 50 ms even without tracing or network
reads in Giorno. Temporary CSS experiments implicated the combined cost
of gradients, shadows and filters. Removing several effects reached
about 17 ms in a diagnostic. Variants retaining the approved appearance
did not consistently lower p95. Preserve the current visuals. Check the
same visible journey with representative graphics acceleration before
drawing conclusions about user devices or changing the design.

### Evidence and scope

Local WSL Ubuntu 24.04, Node 24, pnpm 11.22, Playwright 1.62.1.
Frontend type check, focused lint and formatting, architecture (1,392
modules), registry (552), file names (550) and diff whitespace checked.
Evidence stays local under `temp/b155-timeline-d7ca508e1/`. Compare
`controls/` and `fixed/` for the fixture, `visibility-red/`, `visible/`
and `final/` for the calendar. See `tested.sha256`, `negative.log`,
`compare-ff.log`, `isolate.log`, `paint.log` and `tile.log`. An early
auxiliary profile failed on empty style injection after the original
assertions. Its corrected repeat completed (`ffprof2.log`). Three
temporary databases remained after intermediate runs. Removed only
those containers and anonymous volumes, then verified the original
container and volume inventories. All 37 executions passed in scope.
No case removed, skipped or marked obsolete. B15.5 remains open.

## B15.5 Session panel and first Home

**2026-12-16. Local block review on `feature/timeline-temporal-operational`,
base `516c1874731e7ca13bfa5b110cd7f0466b68ab43`.** The owner wants
confirmed issues handled in the same block, with the original assertions
preserved unless a newer product contract makes them obsolete. No other
browser block, hosted CI, PR, integration or Grafana work in this pass.
Full qualification remains open because the source and tests changed.

### What changed

- [Panel](../../apps/web/src/features/temporal/use-session-panel.ts) commands
  notify all listeners, including the originating panel. Its unconditional
  final refresh queued an extra read. The panel now reserves that second
  read for failure recovery. A rejected or uncertain command still triggers
  local reconciliation, supersedes any older read and retains its operation
  ID. No automatic replay of writes. Keep concurrent peer notifications,
  polling, CSRF and the main/child controls independent.
- [Component regressions](../../apps/web/src/features/home/ui/timeline/timeline-session-panel.test.tsx)
  first reproduced three reads instead of two including initial load.
  Check success, recovery after a 503, persistent 503 with controls disabled
  and a rejected write. The existing interaction suite covers stale reads,
  operation identity, main and internal controls, focus and time boundaries.
- [Process startup](../../apps/backend/src/dante/bootstrap/lifespan.py) consumes FastAPI's
  included route contexts before serving traffic, then collects temporary
  cycles once after initialization. This does not call endpoints, generate a
  schema, adjust automatic collection settings or cache any user data.
  [Bootstrap regression](../../apps/backend/tests/test_bootstrap.py) failed
  before preparation and again before startup collection. It checks both
  before the first readiness request with production schema exposure disabled.

### Cold and subsequent Home reads

V2-RT-02 uses the Activity card, real authenticated HTTP and disposable
PostgreSQL 18.6. It verifies live replan restrictions, zone projection,
pause, resume and persisted end. Each run below has its own server. Times
are milliseconds to Timeline DOM readiness from browser navigation.
Build and server startup are excluded.

| Stage | First Home per run | First panel GET per run |
| --- | --- | --- |
| Original, two runs | 798.8, 694.9 | 514.2, 465.9 |
| Panel fix alone | 681.5 | 445.0 |
| Panel fix and route preparation | 578.7, 493.2, 525.9 | 329.6, 271.2, 304.7 |
| With startup collection | 354.6, 331.5, 382.0 | 104.8, 100.2, 135.4 |

On the last three runs the nine later Home navigations ranged from
173.9 to 369.4 ms (median 256.2). Small local samples support a first-load
improvement only. The initial server work moves earlier. A separate local
probe measured 164 ms for route preparation, then observed a 198 ms
generation-two collection during the first Home burst with route preparation
alone. In two isolated experiments early collection took 180 and 165 ms.
These are component timings, not a measured total deployment cost.
Two new browser contexts on the same server did not reproduce that initial
burst. Keep startup latency in view for processes with frequent restarts.

The two final diagnostic repeats observed 18 and 9 cancelled GETs
(`net::ERR_ABORTED`) during editing and navigation, with no cancelled
writes. All eight captured 404 responses matched the reminder client's
`temporal.reminder.schedule_unavailable` branch. No missing mutation or
failed assertion was observed. Do not retry cancelled work or suppress other
HTTP errors based on this evidence.

### Direct panel commands

The existing [browser fixture](../../apps/web/tests-browser/session-panel/session-panel.spec.ts)
passed all four cases (9.2 s). Its API is simulated. The separate local
diagnostic reused the real-stack helpers and production build. It created
an Activity for each synthetic user, checked the main-before-child
restriction, used the panel buttons, checked command responses, then
verified two ended Sessions and no open Session via the API. Six journeys
passed, three per viewport (49.2 s). The following values are click to
updated DOM medians in ms. A 600 ms observation interval after each
assertion is excluded from that latency.

| Command | Original 1440 | Final 1440 | Original 390 | Final 390 |
| --- | ---: | ---: | ---: | ---: |
| Main start | 52.5 | 56.6 | 59.7 | 50.8 |
| Internal start | 48.0 | 42.0 | 46.0 | 43.7 |
| Internal pause | 44.0 | 43.7 | 42.7 | 43.3 |
| Internal resume | 43.8 | 42.2 | 44.4 | 40.7 |
| Internal end | 46.8 | 44.3 | 48.0 | 43.0 |
| Main end | 41.7 | 45.4 | 41.0 | 42.6 |

For 36 commands, post-command panel GETs fell from 72 to 36. All
returned 200. The 36 auth-session reads remain. Overall command median
45.2 to 43.6 ms, maximum 60.5 to 63.8 ms. The second original read
started after the DOM change. The demonstrated benefit is reduced traffic.
No panel command window recorded a console or page error, HTTP error or
long task. No physical device or cross-owner security claim.

### Session block evidence

WSL Ubuntu 24.04, Node 24, pnpm 11, Chromium 151, Playwright 1.62.1.
From `apps/web`, run `pnpm exec playwright test --config playwright.session-panel.config.ts`
and `pnpm exec playwright test --config playwright.auth.config.ts temporal-stateful-runtime.spec.ts --project=chromium --grep V2-RT-02`.
Use a fresh local port and isolated output per run. Set
`DANTE_TIMELINE_BASELINE` to an absolute local directory. Its default
file for this journey is `move.json`. The two additional repetitions
imported the same spec with request failure diagnostics. No assertions
changed. The official run and both repetitions passed on fresh stacks.

Ignored local evidence lives under `temp/b155-real-session-516c18747`
and `temp/b155-session-fix-516c18747`. The latter holds `before`, `after`,
route-only `tested` and `repeat1`/`repeat2`, final `final/official`,
`final1`, `final2` and `final/panel.jsonl`. The four implementation and
test files had the same diff SHA-256 before and after the final runs
(`563741a57a18a8ac20f62f92f06eaf95706c47ccbe985fd87bb8befea246ffdc`).
Docker container IDs and volume names matched after cleanup.

Local regression checks passed. Web ran 1,707 Vitest cases, including
17 panel cases. Backend ran 828 non-PostgreSQL cases. The focused
bootstrap and real database runtime selection passed 29 cases, including
24 also covered in the non-PostgreSQL run. TypeScript, focused ESLint,
Prettier, Ruff and formatting, backend mypy, architecture, test inventory,
test names and generated drift (604 files) passed. This is a focused
checkpoint. The full PostgreSQL and browser inventories have not been
rerun on this source.

## B15.5 local non-browser checks

**2026-12-16. All 24 local non-browser groups passed on
`3034e374e95ddb16bc23fbee79d44ffa2c453cf8`. B15.5 remains open.**
The owner requires local verification only. Do not start GitHub Actions
or hosted CI. This checkpoint predates the [Session block](#b155-session-panel-and-first-home).
Grafana remains deferred.

### Local evidence

WSL Ubuntu 24.04, local Docker, Node 24.19.0, pnpm 11.22.0, uv 0.12.5.
The local runner selected the first 24 commands and working directories
from the [test inventory](../../tooling/verify-all-current-tests-local.sh)
in order, excluding exactly the three browser groups. It checked the
clean tree and unchanged HEAD before each group and again at the end.
The inventory SHA-256 was
`af61afed0ea4d55248ec30b3754c285f745a3889b26e0386ef6d465e0db0d598`.
Ignored local evidence under `temp/b155-normal-mn_f_b36/` includes
`scope.txt`, `results.txt` and one log per group. Group durations total
1,344.4 seconds. They measure test execution time only.

| Local group | Exit | Seconds |
| --- | ---: | ---: |
| `DIFF_CHECK` | 0 | 0.0 |
| `TEST_FILE_NAMES` | 0 | 0.0 |
| `TEST_INTEGRITY` | 0 | 0.4 |
| `BACKEND_FORMAT` | 0 | 0.0 |
| `BACKEND_RUFF` | 0 | 0.0 |
| `BACKEND_MYPY` | 0 | 1.3 |
| `REPO_FORMAT` | 0 | 10.9 |
| `REPO_ESLINT` | 0 | 40.1 |
| `REPO_TYPECHECK` | 0 | 14.5 |
| `ARCHITECTURE` | 0 | 1.6 |
| `GENERATED_DRIFT` | 0 | 20.1 |
| `REPO_BUILD` | 0 | 2.2 |
| `MOBILE_BUNDLE` | 0 | 10.1 |
| `OBSERVABILITY_STATIC` | 0 | 0.4 |
| `BACKEND_NON_POSTGRES` | 0 | 37.1 |
| `BACKEND_POSTGRES` | 0 | 1177.4 |
| `EVAL_TOOLING` | 0 | 0.2 |
| `OBSERVABILITY_TOOLING` | 0 | 0.2 |
| `FRONTEND_PROTOTYPE_CONTRACT` | 0 | 0.0 |
| `WORLD_PROTOTYPE_CONTRACT` | 0 | 0.0 |
| `API_CLIENT_TESTS` | 0 | 2.4 |
| `I18N_TESTS` | 0 | 0.7 |
| `TIME_TESTS` | 0 | 0.6 |
| `WEB_VITEST` | 0 | 24.2 |

Pytest and Vitest reported 3,087 passing cases. Backend selections were
complementary (827 without PostgreSQL, 489 with PostgreSQL). Tooling
contributed 22 evaluation and 7 observability cases. API client, i18n
and time contributed 11, 6 and 21. Web passed 1,704 across 253 files.
The registry matched 552 discovered files, with 486 still marked
unreviewed. Generated drift checked 604 files. Docker container IDs
and volume names matched before and after (226 and 228 respectively).
Existing Docker resources were left in place.

### Branch automation

The first push of the tested commit inadvertently started
[run 49865447587](https://github.com/MattiaRubino/dante/actions/runs/49865447587).
It was cancelled. The remote Chromium step ran for 35 seconds before
cancellation. No remote result counts toward local qualification.
The [B02 workflow](../../.github/workflows/temporal-b02-reconciliation-one-shot.yml)
now has only a manual trigger. Leave it unused. The follow-up changes
only this trigger and documentation. These results belong to the SHA
above. Keep later browser evidence separate and verify the source diff
before resuming. No full qualification or integration claim.

## B15.4 bounded closure and B15.5 candidate

**2026-12-16. Branch-local review on feature/timeline-temporal-operational,
from `104bbfcb92e1e8b2c11f0b4408753a78b191b2f6`.** The owner approved
security and dependency work, candidate preparation and non-browser tests.
Stop before any browser group or E2E performance analysis. No change to
Grafana configuration, no deployment, PR or integration into protected main.

### Security review

Keep the [Timeline reliability evidence](#b154-timeline-reliability) and
the [audit dispositions](timeline-temporal-operational-b15-audit-register.md).
A06–A08 and A29 retain the Session, series retry and focus regressions.
A14 retains owner checks and receipt isolation. A15 retains explicit logout
cleanup. Account replacement, missed logout signals and expiry remain
with Access. A23 keeps the existing static and logging checks. The owner
defers Grafana and live alert delivery. See the [local checks](#b155-local-non-browser-checks)
for A26 resource cleanup. The owner excludes hosted CI. A recovery drill
with a populated backup remains separate from this local review.

- The GitHub default-branch inventory had 120 open alerts at inspection,
  including two critical. This is separate from the feature lockfiles and
  does not measure exploitability. The candidate started with 16 Python
  audit entries across six packages (including duplicate advisory sources)
  and 111 pnpm findings, including two critical entries.
- Update the Python locks and constraints for certifi, dnspython, joserfc,
  Mako, OpenTelemetry and urllib3. Keep the SDK and OTLP components aligned.
  `uv audit --locked` found no known vulnerabilities in 85 packages.
- Update Vite, Vitest, Zod and affected transitive dependencies. Keep
  Expo on SDK 57, with its compatible React Native patch. Preserve
  the 24-hour minimum release age and build permissions. The frozen
  install, Expo compatibility check and Android Hermes bundle passed.
  The [known workspace peer diagnostic](../development/frontend-local-development.md#15-known-workspace-peer-diagnostic)
  remains for mobile React versus web React DOM. No device claim.
- The [workspace overrides](../../pnpm-workspace.yaml) include minimatch
  11 for affected 10.x tooling and a fixed URI decoder for query-string.
  Before the [compatibility patch](../../patches/query-string@7.1.3.patch),
  a real Expo Router query parse threw TypeError because the new decoder
  has an ESM default export. The [mobile bundle check](../../tooling/check-mobile-bundle.mjs)
  now exercises the parser resolved from Router with UTF-8, repeated keys,
  literal percent, malformed input, time zones and round trips. Retire
  the patch when the upstream parser handles the fixed decoder directly.
  `pnpm audit` found no known vulnerabilities after the fixes.
- Gitleaks 8.30.1, release archive checked against GitHub SHA-256,
  with output redacted. The working snapshot had 12 generic-key matches
  across synthetic passkey data, World Focus fixture references, a Git
  revision and prose. The committed range from the verified main tip to
  the starting branch tip had one match in the same timezone prose.
  No credential identified in this review. Keep raw logs out of Git.
  The review excludes ignored local data and external secret stores.

### Qualification boundary

Use the [normal test inventory](../../tooling/verify-all-current-tests-local.sh)
on a clean, pinned feature commit. Select the first 24 groups verbatim
and record each exit, elapsed time, commit and source stability under
ignored `temp/b155-normal-*`. Include the real PostgreSQL harness,
catalog, ACL and forward upgrade checks at single head `20261216_199`
and regenerate the typed client from source. The preparatory generated
drift check verified 604 files. Keep both forward revisions and the new
generated query model. Do not mix earlier browser evidence into this gate.

**B15.5 stays open.** WEB_BROWSER_FIXTURE, WEB_BROWSER_NONAUTH and
WEB_BROWSER_REAL_STACK were NOT_RUN locally at that checkpoint.
See the [cancelled automatic run](#branch-automation).
See the subsequent [Session block](#b155-session-panel-and-first-home) for focused runs.
Recheck the [last performance review](#activity-edit-and-populated-calendars),
including separate Event Edit measurements, initial Firefox scroll and
the WebKit return. A complete gate and owner review still precede B15.6.

## Activity Edit and populated calendars

**2026-12-16. Sixth and final performance pass before B15.5 on
feature/timeline-temporal-operational, base `104bbfcb92e1e8b2c11f0b4408753a78b191b2f6`.**
Local candidate after [Continuous Timeline and Day](#continuous-timeline-and-day).
No new route, DB change, persisted cache, change to writes or new UI.
Continuous Timeline and Day remain the scope. Week remains deferred.

### Read boundaries

- [Activity Inspector](../../apps/web/src/features/home/ui/timeline/activity-inspector-actions.tsx)
  retains a known Occurrence reference from the card or the verified
  membership of this Activity and displayed profile revision. A failed
  lookup still withholds the Vault action. On Edit, read a new profile
  and current origin. With a known key, the
  [recurring reader](../../apps/web/src/features/temporal/remote-recurring-profile-edit.ts)
  starts new state and protection reads alongside the origin check.
  Only use them if that origin matches. For a changed origin, read the
  correct pair. For a one-off, discard the pair. An origin failure
  rejects the operation. Without a hint, read the origin first.
  Preserve the existing revision and protection checks and fresh
  editor, preview and save boundaries.
- [Timed Activity cards](../../apps/web/src/features/home/ui/timeline/timeline-day-stream.tsx)
  request an initial edit snapshot for Area and Objective projections.
  Use its main non-performance mark in
  [Session controls](../../apps/web/src/features/temporal/activity-session-card-controls.tsx)
  in the same commit, using the existing per-Timeline sibling read
  keyed by Activity and generation. Both backend readers use
  `list_self_session_not_performed`. Only a null planned Schedule
  identifies the main mark. Missing data or a failed snapshot falls
  back to a dedicated read. Session changes always get an independent
  fresh read. A cancelled reader cannot publish the prior mark.
  Keep capability checks and Inspector reads independent. Planned
  counts retain their own read because the placement-history filters
  in children and edit snapshots differ.
- Reuse the localized planned interval for unchanged planned day,
  endpoints and locale. Keep day labels keyed by date and language
  and the open-Activity set by displayed days. No reuse across mounts.
  Keep all prior organization invalidations and checkpoint reads,
  including assignment and color revisions after materialization.

### Six Chromium journeys

Run `python3 tooling/testing/run_timeline_baseline.py`. Reports under
`temp/timeline-baseline.<id>/TIMELINE_BASELINE.json`. Controls
`xp4sl74t` and `pfdtdu54` have localDelta
`84aae0af143c1d45262336cd54540c61890c0ffc485a7984fdcc59d19b5cc93e`.
Candidates `_rkxx_dx` and `8dqr7w8d` have localDelta
`9c0cbf89f024bf49e19fb150b53fe4707e15d06d351d4eb003eaf6fc335ba910`.
All four had stable before/after inputs, six browser cases passed
per run and zero retries. The wrapper returned nonzero with the sole
gap `Mixed or modified sources` each time. Diagnostic evidence only.

UI values use DOM measurements. Count · median / maximum in ms,
nearest-rank Home p95, GET starts including missing durations.
Both candidates captured 83/85 Home visits, missing two in P2-E01.
Frame coverage for Home was 28/30 in P2-A01 and 27 then 28 of 32 in
P2-E01. Create close frames captured 2/13 in sessions-100 and missed
OBJ-08 in the first candidate. One Session command per action per
run gives little evidence about tails.

| Measurement | Previous | Previous repeat | Candidate | Candidate repeat |
| --- | ---: | ---: | ---: | ---: |
| P2-A01 Edit DOM | 5 · 247.1 / 334.5 | 5 · 230.7 / 318.3 | 5 · 156.2 / 219.5 | 5 · 152.7 / 255.7 |
| P2-A01 first step DOM | 5 · 154.5 / 200.4 | 5 · 127.2 / 180.6 | 5 · 86.5 / 106.6 | 5 · 80.9 / 160.4 |
| P2-A01 series-edit HTTP | 3 · 299.8 / 310.9 | 3 · 283.8 / 298.7 | 3 · 293.1 / 308.0 | 3 · 285.4 / 297.4 |
| P2-E01 Edit DOM | 5 · 119.5 / 219.7 | 5 · 151.1 / 180.8 | 5 · 136.0 / 164.9 | 5 · 171.5 / 399.3 |
| P2-E01 first step DOM | 5 · 61.2 / 85.3 | 5 · 53.7 / 71.5 | 5 · 55.0 / 73.5 | 5 · 59.7 / 243.7 |
| P2-E01 series-edit HTTP | 3 · 300.8 / 308.9 | 3 · 300.7 / 310.6 | 3 · 301.4 / 321.5 | 3 · 305.7 / 310.0 |
| timeline-ready | 83 · 193.0 / 497.3 | 83 · 202.7 / 495.8 | 83 · 199.1 / 525.6 | 83 · 195.1 / 533.2 |
| Home p95 | 271.6 | 312.7 | 306.9 | 295.7 |
| day-select | 4 · 22.2 / 27.3 | 4 · 22.8 / 26.6 | 4 · 20.6 / 25.1 | 4 · 22.1 / 27.7 |
| long-task | 7 · 78.0 / 83.0 | 14 · 58.0 / 115.0 | 10 · 77.5 / 83.0 | 11 · 74.0 / 82.0 |
| edit | 10 · 201.4 / 334.5 | 10 · 188.3 / 318.3 | 10 · 150.1 / 219.5 | 10 · 162.1 / 399.3 |
| create-close | 17 · 101.3 / 351.4 | 17 · 103.3 / 372.6 | 17 · 99.9 / 445.8 | 17 · 102.6 / 346.2 |
| inspector | 17 · 23.2 / 28.9 | 17 · 23.0 / 41.6 | 17 · 23.4 / 29.6 | 17 · 23.7 / 30.6 |
| objective | 6 · 124.5 / 134.0 | 6 · 124.5 / 130.2 | 6 · 131.3 / 139.0 | 6 · 115.5 / 131.1 |
| session-Avvia | 1 · 61.9 / 61.9 | 1 · 59.4 / 59.4 | 1 · 62.3 / 62.3 | 1 · 60.8 / 60.8 |
| session-Pausa | 1 · 74.6 / 74.6 | 1 · 74.0 / 74.0 | 1 · 72.8 / 72.8 | 1 · 71.3 / 71.3 |
| session-Riprendi | 1 · 74.8 / 74.8 | 1 · 85.0 / 85.0 | 1 · 73.1 / 73.1 | 1 · 72.2 / 72.2 |
| Non-performance GETs / missing | 231 / 44 | 231 / 44 | 26 / 3 | 26 / 3 |
| Origin GETs / missing | 27 / 0 | 27 / 0 | 27 / 0 | 27 / 0 |
| State GETs / missing | 20 / 0 | 20 / 0 | 20 / 0 | 20 / 0 |
| Protection GETs / missing | 10 / 0 | 10 / 0 | 10 / 0 | 10 / 0 |
| Edit snapshot GETs / missing | 335 / 133 | 335 / 133 | 336 / 133 | 335 / 138 |
| Areas GETs / missing | 348 / 52 | 349 / 53 | 350 / 51 | 349 / 56 |
| Tags GETs / missing | 281 / 46 | 284 / 46 | 285 / 47 | 283 / 48 |
| Occurrence objectives GETs / missing | 148 / 53 | 149 / 51 | 150 / 51 | 149 / 51 |
| Children GETs / missing | 446 / 74 | 446 / 71 | 459 / 78 | 460 / 71 |
| Window GET HTTP | 163 · 61.2 / 381.3 | 165 · 62.2 / 375.4 | 164 · 64.8 / 408.7 | 160 · 62.9 / 412.7 |
| Temporal starts / missing durations | 4894 / 901 | 4921 / 913 | 4743 / 882 | 4726 / 899 |

Activity Edit opened sooner in both runs. The first step also improved.
The journeys measure these changes together. They cannot isolate the
effect of a known origin from reduced contention or rendering work.
Dedicated non-performance GETs fell by 205 each time. Overall Temporal
starts fell by 151 and 195. Activity snapshot, Area, Tag and Occurrence
Objective counts did not improve consistently. These span different
subjects, documents and invalidations. Keep the existing freshness
rules. Home and Inspector remain near the previous range.

For each of five openings per subject and run, match UI samples by
document origin. The gap between `edit-first-step` completion and the
next `edit-title-*` input includes Playwright choosing the scope.
Subtract this interval per observation before taking the median.
This estimates the two app waits through editor container visibility,
not time to a usable title or Save.

| Median ms | Previous | Previous repeat | Candidate | Candidate repeat |
| --- | ---: | ---: | ---: | ---: |
| Activity without choice gap | 194.8 | 167.4 | 120.7 | 114.4 |
| Event without choice gap | 69.1 | 79.8 | 81.9 | 101.4 |
| Event choice gap | 49.4 | 69.6 | 64.0 | 90.6 |
| Event choice to enabled title | 47.8 | 48.7 | 49.2 | 51.0 |

Event Edit rose in both comparisons. The scripted gap explains only
part of the increase. Keep the 399.3 ms outlier on the repeat and
recheck Event opening during qualification. The Event reader and
editor were unchanged in this pass.

A third candidate run `u1_tiueh` investigated the Event result on
the same localDelta. Again 6/6 completed, stable inputs and the same
nonzero wrapper gap. Home captured 83/85 DOM visits (P2-E01 30/32),
29 P2-A01 and 27 P2-E01 frames, and 2/13 sessions-100 Create close frames.
Home median 204.8 ms, p95 337.6 ms. Activity Edit rose to 233.3 ms
(first step 141.0 ms, without choice gap 168.5 ms). Event Edit reached
168.7 ms (first step 46.1 ms, without choice gap 115.8 ms, title 56.5 ms).
Do not claim a stable reduction in opening times. The request reduction
persisted with 26 dedicated mark GETs, 336 snapshots and 4,746 total
Temporal starts, 889 without durations.

### Scrolling with eight series

Expand the [two-view journey](../../apps/web/e2e/auth/temporal-home-read-consistency.spec.ts)
to four recurring Activities, four recurring Events and one single
Activity with an Objective. Assert 33 mounted cards over the continuous
window. Check each series and its Area color on both dates, Avvia and
the single-day Objective. Keep the same 60-frame movement and thresholds
for diagnostics only. Control runs used this enlarged fixture before
application changes. The smaller fifth-pass fixture is a different load.
Cells show p95 ms / maximum ms / intervals over 50 ms / Temporal GET
starts. The scroll covers 2,788–2,790 px in continuous mode and 960 px in Day
before returning. No WebKit control. The repeat follows the test fixture
correction below. Static checks and Vitest also ran during parts of the
browser suite. Use these synthetic movements to detect issues, without
inferring device frame rate or parity with other calendars.

| Browser and run | Timeline | Day | Return to Timeline |
| --- | ---: | ---: | ---: |
| chromium control | 33.3 / 33.4 / 0 / 10 | 16.7 / 16.8 / 0 / 0 | 16.7 / 16.8 / 0 / 2 |
| firefox control | 49.4 / 50.3 / 3 / 2 | 33.2 / 34.2 / 0 / 0 | 34.2 / 66.8 / 2 / 2 |
| chromium candidate | 16.7 / 16.8 / 0 / 2 | 16.8 / 16.8 / 0 / 0 | 16.7 / 16.8 / 0 / 2 |
| firefox candidate | 50.3 / 50.3 / 4 / 2 | 33.2 / 50.3 / 1 / 0 | 33.3 / 34.2 / 0 / 2 |
| webkit candidate | 27.0 / 29.0 / 0 / 9 | 24.0 / 26.0 / 0 / 0 | 25.0 / 26.0 / 0 / 2 |
| chromium repeat | 33.4 / 50.1 / 1 / 10 | 16.8 / 16.8 / 0 / 0 | 16.7 / 16.7 / 0 / 2 |
| firefox repeat | 49.4 / 50.3 / 3 / 2 | 34.1 / 49.3 / 0 / 0 | 33.2 / 34.2 / 0 / 2 |
| webkit repeat | 50.0 / 109.0 / 2 / 2 | 42.0 / 48.0 / 0 / 0 | 42.0 / 47.0 / 0 / 2 |
| chromium isolated | 16.7 / 16.8 / 0 / 2 | 16.7 / 16.8 / 0 / 0 | 16.7 / 16.8 / 0 / 2 |
| firefox isolated | 50.3 / 50.4 / 5 / 2 | 34.2 / 49.3 / 0 / 0 | 33.2 / 34.2 / 0 / 2 |
| webkit isolated | 26.0 / 30.0 / 0 / 2 | 25.0 / 25.0 / 0 / 0 | 36.0 / 61.0 / 1 / 2 |

The final isolated selection passed 3/3 on the final fixture with no
other checks running. No scroll sample started an Activity snapshot or
Objective GET. Initial loads can overlap the measurement. Day recorded
no Temporal GET starts in any sample. Chromium held near 16.7 ms in
isolation. Firefox still exceeded 50 ms during the first scroll.
WebKit reached 109 ms on the repeat and 61 ms on the isolated return.
There is no consistent cross-browser frame gain. Keep these outliers
for real-device verification before release.

### Scope and reproducibility

Same local branch base as above. Track the application and registry
diff by `git diff -- apps/ infra/ tooling/ packages/ docs/development/test-case-registry.json docs/database/dictionary/ | sha256sum`.
Include the outstanding untracked files from prior passes.

- Four initial regression failures and 134 other passes in the focused
  selection. Before implementation the first mark issued another GET
  and all three known-origin cases started only one read before origin
  delivery. After implementation 138/138, then 141/141 with additional
  denial, fallback and localized year-boundary cases. Final wider web
  Vitest PASS, 1,291 tests in 161 files. TypeScript, scoped ESLint,
  architecture, registry, filename, formatting, diff and updated link
  checks passed. Registry review is outstanding for 486 entries.
- Initial Playwright selection at diff
  `0efc0f9e71e02235ea2f7db923026d778654a06fe4fb8c210a696411c305fb5e`
  had 37 passes and one FAIL out of 38. WebKit could not click the
  hidden Sessione input during creation for the main non-performance
  reopening test. The browser never reached that test's recording flow.
  The three six-journey reports above also precede the fixture fix.
- Extract the existing label click and checked-state assertion in
  [recording support](../../apps/web/e2e/auth/temporal-session-recording-support.ts).
  Use it at the five identical input-only setup sites in the
  [recording editor suite](../../apps/web/e2e/auth/temporal-session-recording-editor.spec.ts).
  Preserve the checked state, creation data, test deadlines,
  correction, cancellation and server readback assertions. No
  application code changed after the initial Playwright selection.
- Final diff `4f52400f0f768b46af558bb39374a376fe2348c8142769ba72f30803f3073bce`.
  Playwright PASS for all five affected setups and the populated calendar
  in Chromium, Firefox and WebKit, 18/18 with zero retries, including
  the prior failure. Counts overlap. The original 38 were not rerun
  together on this final test-only change. The full pre-main gate is
  pending. Preserve the earlier B15.4 findings for review.

```sh
pnpm --filter @dante/web exec vitest run src/features/access/ src/features/home/ src/features/temporal/ src/features/temporal-create/ --maxWorkers=4
pnpm --filter @dante/web exec eslint src/features/temporal/activity-card-reads.ts src/features/temporal/activity-session-card-controls.tsx src/features/temporal/remote-recurring-profile-edit.ts src/features/temporal/remote-recurring-profile-edit.test.ts src/features/home/ui/timeline/activity-inspector-actions.tsx src/features/home/ui/timeline/activity-inspector-actions.test.tsx src/features/home/ui/timeline/timeline-day-stream.tsx src/features/home/ui/timeline/timeline-session-reality.test.ts e2e/auth/temporal-home-read-consistency.spec.ts e2e/auth/temporal-session-recording-support.ts e2e/auth/temporal-session-recording-editor.spec.ts && pnpm --filter @dante/web typecheck
pnpm architecture:check && python3 tooling/testing/verify_test_integrity.py && python3 tooling/check-test-file-names.py
pnpm format:check && git diff --check
pnpm --filter @dante/web exec playwright test --config playwright.auth.config.ts --workers 1 --retries 0 --output ../../temp/dense6-pre --project chromium --project firefox --grep "Timeline and Giorno"
pnpm --filter @dante/web exec playwright test --config playwright.auth.config.ts --workers 1 --retries 0 --output ../../temp/views6-final --grep "Timeline and Giorno|Pause uses the accepted Start|Inspector reopens a saved non-performed main|Activity Edit keeps Timeline|Switching Inspector|recurring Activity: instance-only|recurring Event: instance-only|V2-OBJ-08 |^(chromium|firefox) .*Temporal Create Life Area golden gate|^chromium .*(Main recording survives correction|Review groups unresolved Sessions|Recurring instance recording, correction|V2-OBJ-20 |V2-OBJ-01 |V2-OBJ-02 |V2-OBJ-12 |Live main on a past plan|Lost series confirmation|standalone Activity and Event: Edit)"
pnpm --filter @dante/web exec playwright test --config playwright.auth.config.ts --workers 1 --retries 0 --output ../../temp/views6-fix --grep "Timeline and Giorno|Inspector configures main and named child|Inspector distributes one child Session|Inspector preserves editable child clock|Inspector reopens a saved non-performed main|Review groups unresolved Sessions"
pnpm --filter @dante/web exec playwright test --config playwright.auth.config.ts --workers 1 --retries 0 --output ../../temp/views6-isolated --grep "Timeline and Giorno"
```

## Continuous Timeline and Day

**2026-12-16. Fifth performance pass on feature/timeline-temporal-operational,
base `104bbfcb92e1e8b2c11f0b4408753a78b191b2f6`.** Local worktree on
top of [the fourth pass](#calendar-windows-and-life-area-colors).
Two supported views in this check. Week development remains deferred.
No new migration, endpoint, persistent cache, product flow or write change.

### Calendar projection and cancellation

- [Continuous Timeline](../../apps/web/src/features/home/ui/timeline/timeline-surface.tsx)
  builds its mounted dates from the window anchor. Changing the header
  date alone no longer rebuilds the five base days. Keep the viewed date
  for Session panel reads, and actual Session data and the live clock for
  projecting reality. Day still projects into one visible day.
- [Day projection](../../apps/web/src/features/home/ui/timeline/timeline-viewport-runtime.ts)
  groups valid main Session starts by Activity before looking up plans.
  A start on the selected day can bring in a plan from elsewhere. A plan
  on the selected day can move to another day. Retain all matching dates,
  ignore malformed starts and planned parts, and skip the additional
  source scan when no eligible main Session started in the rendered days.
- [Event cards](../../apps/web/src/features/home/ui/timeline/timeline-card-details.ts)
  pass the same abort signal to Agenda and
  [Objective reads](../../apps/web/src/features/temporal/remote-reality-objective-data-source.ts).
  A discarded card or superseded read can release its pending GET.
  Keep independent fresh reads for Inspector and Edit. Aborting does
  not imply the server skipped an already started query.

### Browser exercise

The [authenticated exercise](../../apps/web/e2e/auth/temporal-home-read-consistency.spec.ts)
uses isolated users 549–551. Create a recurring Activity with live
controls and a recurring Event in the same colored Life Area plus a
single Activity with an Objective. Check one card per expected instance,
the assigned color, Avvia availability and the Objective indicator.
Scroll across a day boundary and back, switch to Giorno, scroll inside
that day, step forward and back, return to Timeline and repeat the scroll.
Check five mounted days versus one. Measure 60 animation frame intervals
per scroll and require actual travel. GET starts may include outstanding
setup or view changes. These synthetic scrolls on a small calendar cannot
measure input latency or sustained scrolling with a dense calendar on
a physical device. No frame threshold controls the test result.

Cells show p95 ms / maximum ms / intervals over 50 ms / Temporal GET
starts. No Activity edit snapshot or Objective GET started during any
sample. Initial Timeline and return traveled 1,768 px each way, Day 522 px.

| Browser and run | Timeline | Day | Return to Timeline |
| --- | ---: | ---: | ---: |
| chromium control | 16.8 / 16.8 / 0 / 10 | 16.8 / 16.8 / 0 / 0 | 16.7 / 16.8 / 0 / 2 |
| chromium control repeat | 16.7 / 16.8 / 0 / 10 | 16.7 / 16.8 / 0 / 0 | 16.7 / 16.8 / 0 / 2 |
| chromium candidate | 16.8 / 16.8 / 0 / 10 | 16.8 / 16.8 / 0 / 0 | 16.7 / 16.7 / 0 / 2 |
| firefox candidate | 50.3 / 50.3 / 9 / 9 | 33.2 / 50.3 / 1 / 0 | 33.2 / 33.2 / 0 / 2 |
| webkit candidate | 22.0 / 25.0 / 0 / 9 | 18.0 / 20.0 / 0 / 0 | 21.0 / 22.0 / 0 / 2 |
| chromium isolated repeat | 16.7 / 33.3 / 0 / 10 | 16.7 / 16.8 / 0 / 0 | 16.8 / 16.8 / 0 / 2 |
| firefox isolated repeat | 50.3 / 50.5 / 8 / 2 | 33.2 / 34.2 / 0 / 0 | 33.3 / 34.2 / 0 / 2 |

Chromium p95 was already near 16.7 ms. Firefox still exceeded 50 ms on
the first continuous scroll in isolation. No Firefox or WebKit control
was taken before this pass. Recheck first scroll and frame delivery on
representative hardware before drawing a cross-browser conclusion.

### Matched journey comparison

Read `temp/timeline-baseline.<id>/TIMELINE_BASELINE.json` in WSL.
Controls `dtnzvzek` and `48xrd5ia` share localDelta
`0616cf293f0f7182af23c642d773f1c5689fd63f10115f5eef50510756923232`.
Candidates `xp4sl74t` and `pfdtdu54` share localDelta
`84aae0af143c1d45262336cd54540c61890c0ffc485a7984fdcc59d19b5cc93e`.
Each ran six Chromium journeys successfully without retries. Sources
were stable within each run. Each wrapper returned nonzero with the
sole gap `Mixed or modified sources`. Diagnostic evidence only.

Count · median / maximum in ms, nearest-rank Home p95, GET starts
including those missing durations. Cumulative SQL overlaps. Use DOM
observations for UI. Both candidates captured 83/85 Home visits, with
two missing in P2-E01 and two further missing frames there on repeat.
Create close frames covered 2/13 in sessions-100 and were absent in
OBJ-12 on the first run and OBJ-08 on repeat.

| Measurement | Previous | Previous repeat | Candidate | Candidate repeat |
| --- | ---: | ---: | ---: | ---: |
| P2-A01 Edit DOM | 5 · 196.3 / 410.5 | 5 · 257.6 / 293.1 | 5 · 247.1 / 334.5 | 5 · 230.7 / 318.3 |
| P2-A01 series-edit HTTP | 3 · 288.7 / 292.8 | 3 · 297.7 / 302.2 | 3 · 299.8 / 310.9 | 3 · 283.8 / 298.7 |
| P2-E01 Edit DOM | 5 · 97.7 / 268.6 | 5 · 141.6 / 201.7 | 5 · 119.5 / 219.7 | 5 · 151.1 / 180.8 |
| P2-E01 series-edit HTTP | 3 · 307.1 / 308.1 | 3 · 298.4 / 322.0 | 3 · 300.8 / 308.9 | 3 · 300.7 / 310.6 |
| timeline-ready | 83 · 189.7 / 530.6 | 83 · 199.8 / 500.7 | 83 · 193.0 / 497.3 | 83 · 202.7 / 495.8 |
| Home p95 | 263.1 | 311.8 | 271.6 | 312.7 |
| day-select | 4 · 23.4 / 25.8 | 4 · 23.7 / 29.4 | 4 · 22.2 / 27.3 | 4 · 22.8 / 26.6 |
| long-task | 11 · 74.0 / 83.0 | 13 · 71.0 / 82.0 | 7 · 78.0 / 83.0 | 14 · 58.0 / 115.0 |
| edit | 10 · 186.8 / 410.5 | 10 · 197.2 / 293.1 | 10 · 201.4 / 334.5 | 10 · 188.3 / 318.3 |
| edit-first-step | 10 · 61.3 / 250.0 | 10 · 86.1 / 209.5 | 10 · 100.2 / 200.4 | 10 · 85.8 / 180.6 |
| create-close | 17 · 102.8 / 371.6 | 17 · 114.4 / 346.2 | 17 · 101.3 / 351.4 | 17 · 103.3 / 372.6 |
| inspector | 17 · 24.7 / 30.6 | 17 · 24.0 / 29.1 | 17 · 23.2 / 28.9 | 17 · 23.0 / 41.6 |
| objective | 6 · 130.6 / 152.5 | 6 · 119.5 / 129.3 | 6 · 124.5 / 134.0 | 6 · 124.5 / 130.2 |
| session-Avvia | 1 · 64.5 / 64.5 | 1 · 61.3 / 61.3 | 1 · 61.9 / 61.9 | 1 · 59.4 / 59.4 |
| session-Pausa | 1 · 90.2 / 90.2 | 1 · 71.9 / 71.9 | 1 · 74.6 / 74.6 | 1 · 74.0 / 74.0 |
| session-Riprendi | 1 · 79.5 / 79.5 | 1 · 83.9 / 83.9 | 1 · 74.8 / 74.8 | 1 · 85.0 / 85.0 |
| Edit snapshot GETs / missing | 335 / 136 | 335 / 134 | 335 / 133 | 335 / 133 |
| Areas GETs / missing | 350 / 50 | 347 / 59 | 348 / 52 | 349 / 53 |
| Tags GETs / missing | 284 / 45 | 283 / 50 | 281 / 46 | 284 / 46 |
| Occurrence objectives GETs / missing | 150 / 51 | 145 / 48 | 148 / 53 | 149 / 51 |
| Children GETs / missing | 444 / 69 | 459 / 76 | 446 / 74 | 446 / 71 |
| Window GET HTTP | 164 · 62.7 / 395.0 | 163 · 65.4 / 383.5 | 163 · 61.2 / 381.3 | 165 · 62.2 / 375.4 |
| Temporal starts / missing durations | 4918 / 898 | 4912 / 944 | 4894 / 901 | 4921 / 913 |

Home medians rose about 3 ms relative to each control. Day selection
and Inspector medians fell slightly. The combined Edit median moved in
opposite directions. Five openings per subject per run limit inference.
Activity Edit was slower than Event Edit in both runs, including the
first step. Compare the Activity profile and recurrence reads through
the scope choice and the subsequent editor reads separately.

Request volume remains similar. Both runs started 185 Activity snapshot
GETs in sessions-100 and 139 in P2-A01, out of 335. Counts span different
subjects, visits, mutations and invalidations. They do not establish
how many reads can safely be shared. Isolate same-subject overlap within
one authorization and invalidation boundary before changing freshness.
Keep the full pre-main gate and the remaining B15.4 review separate.

### Regression evidence

- Three focused failures before implementation (85 other tests passed).
  Fifty matching-day main Sessions for other Activities caused 100
  canonical basis property accesses on one unrelated plan. Day now
  visits it once, the test permits at most two accesses, and an empty
  source lookup reads none. The Event card and transport checks lacked
  cancellation. After the fixes 88/88 focused tests passed. The wider
  final Vitest selection passed 1,284 tests in 161 files after correcting
  the test fixture's optional field type and the mock abort error.
- 28/28 authenticated Playwright cases passed without retries. The
  [fourth pass](#calendar-windows-and-life-area-colors) selection plus
  the two-view exercise on Chromium, Firefox and WebKit. Two further
  isolated checks repeat cases already counted. TypeScript, scoped
  ESLint and Ruff, architecture, registry, naming, formatting, updated
  document links and diff checks passed. Registry review remains open
  for 486 entries. Full pre-main qualification remains pending.
- Tracked implementation and registry diff SHA-256
  `e01a61f7130f086ece5d2a938fa4ab909adda29a5e757e675b318a7e258dcab8`
  using `git diff -- apps/ infra/ tooling/ packages/ docs/development/test-case-registry.json docs/database/dictionary/ | sha256sum`.
  Include the previous local untracked files when reproducing this work.
  The worktree also contains forward migrations 198 and 199.

```sh
pnpm --filter @dante/web exec vitest run src/features/access/ src/features/home/ src/features/temporal/ src/features/temporal-create/ --maxWorkers=4
pnpm --filter @dante/web exec eslint src/features/home/ui/timeline/timeline-viewport-runtime.ts src/features/home/ui/timeline/timeline-surface.tsx src/features/home/ui/timeline/timeline-card-details.ts src/features/home/ui/timeline/timeline-session-reality.test.ts src/features/home/ui/timeline/event-inspector-actions.test.tsx src/features/temporal/remote-reality-objective-data-source.ts src/features/temporal/remote-reality-objective-corrections.test.ts e2e/auth/temporal-home-read-consistency.spec.ts && pnpm --filter @dante/web typecheck
(cd apps/backend && uv run --locked ruff check ../../tooling/run-access-auth-stack.py)
pnpm architecture:check && python3 tooling/testing/verify_test_integrity.py && python3 tooling/check-test-file-names.py
pnpm format:check && git diff --check
pnpm --filter @dante/web exec playwright test --config playwright.auth.config.ts --workers 1 --retries 0 --output ../../temp/views5-final --grep "Timeline and Giorno|Activity Edit keeps Timeline|Switching Inspector|recurring Activity: instance-only|recurring Event: instance-only|V2-OBJ-08 |^(chromium|firefox) .*Temporal Create Life Area golden gate|^chromium .*(V2-OBJ-01 |V2-OBJ-02 |V2-OBJ-12 |Live main on a past plan|Lost series confirmation|standalone Activity and Event: Edit)"
pnpm --filter @dante/web exec playwright test --config playwright.auth.config.ts --workers 1 --retries 0 --output ../../temp/views5-after --project chromium --grep "Timeline and Giorno"
pnpm --filter @dante/web exec playwright test --config playwright.auth.config.ts --workers 1 --retries 0 --output ../../temp/views5-fox --project firefox --grep "Timeline and Giorno"
python3 tooling/testing/run_timeline_baseline.py
```

## Calendar windows and Life Area colors

**2026-12-16. Fourth performance pass on feature/timeline-temporal-operational,
base `104bbfcb92e1e8b2c11f0b4408753a78b191b2f6`.** Local worktree on
top of the previous passes, database revision 199. No new migration,
endpoint, persistent cache or change to editing and recording flows.

### Read boundaries

- The [scheduled query](../../apps/backend/src/dante/modules/temporal/application.py)
  applies the same five overlap predicates to current placements before
  resolving profiles. Resolve each distinct in-window owned Activity
  origin once. Read all roles for those Activities in one self-scoped
  call, including intervals outside the window that suppress envelopes.
  Keep planned slices off the card list, the original first Schedule
  selection for Occurrences, subject ownership, supersession, exceptions,
  display-zone ordering and the independent expected Occurrence query.
  Restrict the Occurrence lookup to the corresponding native family.
  The converted Event lookup has at most one result by
  [seed uniqueness](../database/dictionary/tables/event_recurring_seed.json)
  and [policy revision identity](../database/dictionary/tables/recurring_structure_policy_revision.json).
  Make this bound visible to the planner. The prototype without that
  bound estimated billions of result rows. Estimates can still be low.
- The [Create Life Area picker](../../apps/web/src/features/temporal-create/ui/temporal-create-life-area-field.tsx)
  needs names, colors, revisions, order and availability. Its
  [fresh read](../../apps/web/src/features/temporal/remote-organization.ts)
  requests only Life Areas and aborts on cleanup. An obsolete response
  cannot replace the catalog. Keep full organization loads for Home
  including assignments, unassigned colors, tags, tag edges and Routines.
  No previous color is treated as an accepted new revision.
- The [shared Home provider](../../apps/web/src/features/home/ui/timeline/timeline-organization.tsx)
  compares the fresh organization result with the last accepted snapshot
  in this mount. TanStack's existing replaceEqualDeep utility detects
  identical values. Keep the previous reference only in that case, so
  Timeline and Cronologia can retain their derived data. Any difference
  publishes the full decoded result. No QueryClient or sharing between
  accounts, tabs or mounts. Retain all invalidations and denial cleanup.

### Dense calendar comparison

Local WSL, disposable PostgreSQL 18.6. In `temp/compare4.py` alternate
the previous scheduled SQL and candidate with JIT locally off in both,
ABBA three times per size and window. Drop the first block, four timed
observations per variant. Create 1, 100 and 1,000 Activities with hourly
absolute placements spread over 62 days ending 2026-10-25 in Rome,
each with a planned part. Assert identical ordered rows on every read.
Times cover the scheduled SQL call only. The first pair also used
EXPLAIN ANALYZE with buffers, outside the timed samples.

| Activities | Days | Returned | Previous median ms | Candidate median ms |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 1 | 1 | 3.45 | 3.66 |
| 1 | 7 | 1 | 2.49 | 2.75 |
| 1 | 62 | 1 | 2.37 | 0.79 |
| 100 | 1 | 2 | 10.09 | 1.07 |
| 100 | 7 | 14 | 10.12 | 1.58 |
| 100 | 62 | 100 | 10.50 | 5.17 |
| 1,000 | 1 | 17 | 268.78 | 7.24 |
| 1,000 | 7 | 119 | 265.95 | 28.53 |
| 1,000 | 62 | 1,000 | 275.92 | 210.74 |

At 1,000 Activities the one-day read fell from 126,688 shared hits
to 15,477. The full 62-day read still had 95,802. Some work still
scales with the total number of placements. The browser comparison
below uses different journeys and includes the expected read and
other traffic. It does not time rendering 1,000 simultaneous cards.

### Browser comparison

Run `python3 tooling/testing/run_timeline_baseline.py` from the root.
Compare the same six Chromium journeys in
`temp/timeline-baseline.<id>/TIMELINE_BASELINE.json`. Both intermediate
runs after narrowing the picker and scheduled query, before the Home
identity change (`mk8b0eqs` and `jczeipsf`, localDelta
`84725bcf1df7d6122019bdaa011c4eb7de712a6938e90c8c9e14de34bd6fe0f7`),
finished 6/6. Requests fell to 4,977 and 4,944, but Home medians rose to
209.1 and 221.6 ms and Activity series saves to 327.6 and 327.4 ms.
Combined Edit medians were 167.8 and 259.5 ms. Long tasks rose from
13 / 10 to 17 / 18. Retain these observations separately from the
final comparison. No general latency improvement follows from a lower
request count.

- Controls `7tmvtpy9` and `p0mcnib5` share localDelta
  `e449d8873865393436e628f82063136958fe6a288a4bd8a08a3f9c8ffcd669bf`.
- Final reports `dtnzvzek` and `48xrd5ia` share localDelta
  `0616cf293f0f7182af23c642d773f1c5689fd63f10115f5eef50510756923232`.

Each completed six Chromium journeys with stable before/after inputs,
zero retries and the sole wrapper gap `Mixed or modified sources`
(nonzero exit). Diagnostic measurements before qualification. 83 of 85
Home DOM observations, with two missing from P2-E01 in each run.
Only two of thirteen Create closes in sessions-100 have frame timing.
The final repeat also lacks Create frames in OBJ-08 and P2-E01.
Use DOM timings, count · median / maximum in ms, nearest-rank Home p95.
GET counts include starts missing durations. Cumulative SQL includes
overlapping work.

| Measurement | Previous | Previous repeat | Final | Final repeat |
| --- | ---: | ---: | ---: | ---: |
| `activities/:id/sessions` POST | 1 · 23.4 / 23.4 | 1 · 20.9 / 20.9 | 1 · 23.4 / 23.4 | 1 · 21.0 / 21.0 |
| `sessions/:id/pause` POST | 1 · 27.1 / 27.1 | 1 · 22.7 / 22.7 | 1 · 24.9 / 24.9 | 1 · 22.3 / 22.3 |
| `sessions/:id/resume` POST | 1 · 22.0 / 22.0 | 1 · 20.7 / 20.7 | 1 · 21.2 / 21.2 | 1 · 25.9 / 25.9 |
| `sessions/:id/end` POST | 1 · 17.6 / 17.6 | 1 · 21.2 / 21.2 | 1 · 22.8 / 22.8 | 1 · 34.3 / 34.3 |
| P2-A01 series-edit-preview HTTP | 3 · 50.5 / 57.1 | 3 · 53.6 / 65.4 | 3 · 49.1 / 59.3 | 3 · 57.4 / 59.1 |
| P2-A01 series-edit HTTP | 3 · 299.0 / 305.6 | 3 · 289.6 / 311.5 | 3 · 288.7 / 292.8 | 3 · 297.7 / 302.2 |
| P2-E01 series-edit-preview HTTP | 3 · 58.1 / 60.9 | 3 · 63.7 / 66.7 | 3 · 59.3 / 62.1 | 3 · 60.9 / 72.1 |
| P2-E01 series-edit HTTP | 3 · 309.8 / 311.4 | 3 · 306.8 / 319.2 | 3 · 307.1 / 308.1 | 3 · 298.4 / 322.0 |
| timeline-ready | 83 · 206.3 / 533.9 | 83 · 207.5 / 530.3 | 83 · 189.7 / 530.6 | 83 · 199.8 / 500.7 |
| Home p95 | 336.6 | 327.9 | 263.1 | 311.8 |
| day-select | 4 · 23.9 / 29.1 | 4 · 24.3 / 31.7 | 4 · 23.4 / 25.8 | 4 · 23.7 / 29.4 |
| long-task | 13 · 67.0 / 83.0 | 10 · 77.5 / 83.0 | 11 · 74.0 / 83.0 | 13 · 71.0 / 82.0 |
| edit | 10 · 184.4 / 366.3 | 10 · 198.7 / 305.9 | 10 · 186.8 / 410.5 | 10 · 197.2 / 293.1 |
| edit-first-step | 10 · 85.6 / 220.0 | 10 · 83.2 / 215.1 | 10 · 61.3 / 250.0 | 10 · 86.1 / 209.5 |
| create-close | 17 · 102.1 / 426.0 | 17 · 101.0 / 391.5 | 17 · 102.8 / 371.6 | 17 · 114.4 / 346.2 |
| inspector | 17 · 22.8 / 30.2 | 17 · 22.9 / 29.9 | 17 · 24.7 / 30.6 | 17 · 24.0 / 29.1 |
| objective | 6 · 121.2 / 135.8 | 6 · 126.5 / 132.4 | 6 · 130.6 / 152.5 | 6 · 119.5 / 129.3 |
| session-Avvia | 1 · 62.8 / 62.8 | 1 · 61.0 / 61.0 | 1 · 64.5 / 64.5 | 1 · 61.3 / 61.3 |
| session-Pausa | 1 · 90.5 / 90.5 | 1 · 75.3 / 75.3 | 1 · 90.2 / 90.2 | 1 · 71.9 / 71.9 |
| session-Riprendi | 1 · 82.8 / 82.8 | 1 · 78.9 / 78.9 | 1 · 79.5 / 79.5 | 1 · 83.9 / 83.9 |
| Session lists GETs / missing | 169 / 22 | 170 / 24 | 169 / 23 | 168 / 23 |
| Edit snapshot GETs / missing | 335 / 134 | 336 / 133 | 335 / 136 | 335 / 134 |
| Areas GETs / missing | 379 / 44 | 381 / 52 | 350 / 50 | 347 / 59 |
| Tags GETs / missing | 369 / 45 | 371 / 52 | 284 / 45 | 283 / 50 |
| Assignments GETs / missing | 373 / 45 | 375 / 51 | 288 / 44 | 287 / 50 |
| Unassigned GETs / missing | 369 / 46 | 371 / 50 | 284 / 45 | 283 / 50 |
| Routines GETs / missing | 369 / 46 | 371 / 52 | 284 / 44 | 283 / 50 |
| Tag edges GETs / missing | 369 / 45 | 371 / 52 | 284 / 45 | 283 / 50 |
| Occurrence objectives GETs / missing | 147 / 51 | 147 / 50 | 150 / 51 | 145 / 48 |
| Review GETs / missing | 159 / 40 | 159 / 41 | 159 / 40 | 160 / 41 |
| Session panel GETs / missing | 158 / 30 | 155 / 31 | 157 / 29 | 157 / 27 |
| Objective work GETs / missing | 157 / 34 | 157 / 33 | 157 / 34 | 158 / 33 |
| Children GETs / missing | 460 / 69 | 447 / 69 | 444 / 69 | 459 / 76 |
| Window GET HTTP | 162 · 63.4 / 402.8 | 164 · 66.0 / 402.7 | 164 · 62.7 / 395.0 | 163 · 65.4 / 383.5 |
| window-scheduled calls / cumulative ms | 234 / 1982.9 | 233 / 1996.5 | 235 / 1162.7 | 230 / 1114.2 |
| window-expected calls / cumulative ms | 234 / 1773.7 | 233 / 1754.6 | 235 / 1099.3 | 230 / 1806.2 |
| Temporal starts / missing durations | 5379 / 903 | 5381 / 934 | 4918 / 898 | 4912 / 944 |
| SQL cumulative seconds | 47.37 | 48.68 | 43.04 | 46.94 |

### What still needs measurement

Scheduled SQL time fell in both repeats and the six journeys started
461 and 469 fewer Temporal requests. Home medians and p95 fell.
Day selection stayed near 24 ms across four observations per run.
Inspector medians rose by 1–2 ms. Create close and Stop HTTP medians
also rose. One Session command per action per run limits interpretation.
Edit and Objective times varied. Series acceptance remained near 300 ms.
Recheck creation to visible card, cold and warm navigation and dropped
frames under sustained use on representative devices. Dense SQL and
local browser evidence do not establish parity with any other product.

### Regression checks

The [PostgreSQL regression](../../apps/backend/tests/integration/temporal/test_home_read_transactions.py)
counted eight origin calls before the change instead of two. It now
requires two owned in-window origin reads and one grouped role call,
with earlier, later and foreign placements present. The
[web regression](../../apps/web/src/features/temporal/remote-organization.test.ts)
initially failed because the narrower read was absent. It checks request
paths, signal propagation, a changed color and revision, and denial.
The [Home test](../../apps/web/src/features/home/ui/timeline/timeline-organization.test.tsx)
initially received a new object for identical data. It requires the
same snapshot after recovery from a transient failure and a different
one for a revision-only change. Four complete reads still run.

- 46 PostgreSQL cases passed. During test-only typing cleanup a direct
  cursor passed to dict.update caused TypeError. Collect the typed tuples
  before updating. Both Home tests passed again on the final test file.
  Web Vitest passed 1,282 tests across 161 files. TypeScript, scoped
  ESLint and Ruff, mypy (517 files), architecture, registry and naming
  checks passed. The registry still has 486 UNREVIEWED entries.
- Authenticated Playwright passed 25/25 without retry. Chromium,
  Firefox and WebKit covered color cancellation, stale Save and
  reassignment, pending reads while switching Inspector, OBJ-08 live
  Session measures and recurring Activity and Event editing and deletion.
  The two Life Area golden journeys ran on Chromium and Firefox.
  Additional Chromium cases covered OBJ-01/02/12, a Session cascade,
  standalone Edit and lost series confirmation. The same selection
  passed 25/25 before the identity change. Counts overlap. In the golden
  journeys, the first recurring Activity reached visible color in 692
  and 797 ms before the identity change and in 1,134 and 844 ms after
  it (Chromium then Firefox). One observation per engine per run,
  with concurrent checks. Investigate this separately from Create close.
- Source digest `54df7f1e2d29821b1a66c165020adf83e97f81d80ee3ee74b5ee64b95c17ded6`
  via `git diff -- apps/ infra/ tooling/ packages/ docs/development/test-case-registry.json docs/database/dictionary/ | sha256sum`.
  Untracked source digests as in the preceding pass. Focused runs only.
  No protected-main integration or full qualification.

```sh
(cd apps/backend && uv run --locked pytest --no-cov -q --tb=short tests/integration/temporal/test_home_read_transactions.py tests/integration/temporal/test_schedule_forms_precision_dst.py tests/integration/temporal/test_schedule_create.py tests/integration/temporal/test_schedule_place.py tests/integration/temporal/test_schedule_revision.py tests/integration/temporal/test_schedule_unschedule_undo.py tests/integration/temporal/test_occurrence_schedule.py tests/integration/temporal/test_recurring_event_create.py tests/integration/temporal/test_recurring_profile_scoped_edit.py tests/integration/temporal/test_recurring_series_bounded_event_acceptance.py tests/integration/temporal/test_recurring_series_life_area.py tests/integration/temporal/test_existing_activity_recurrence.py tests/integration/temporal/test_objective_recurring_instance_scope.py tests/integration/temporal/test_single_activity_profile_edit_guard.py)
(cd apps/backend && uv run --locked ruff check src/dante/modules/temporal/application.py tests/integration/temporal/test_home_read_transactions.py && uv run --locked ruff format --check src/dante/modules/temporal/application.py tests/integration/temporal/test_home_read_transactions.py && uv run --locked mypy src tests && uv run --locked pytest --no-cov -q --tb=short tests/integration/temporal/test_home_read_transactions.py)
pnpm --filter @dante/web exec vitest run src/features/access/ src/features/home/ src/features/temporal/ src/features/temporal-create/ --maxWorkers=4
pnpm --filter @dante/web exec eslint src/features/home/ui/timeline/timeline-organization.tsx src/features/home/ui/timeline/timeline-organization.test.tsx src/features/temporal/remote-organization.ts src/features/temporal/remote-organization.test.ts src/features/temporal-create/ui/temporal-create-life-area-field.tsx && pnpm --filter @dante/web typecheck
pnpm --filter @dante/web exec playwright test --config playwright.auth.config.ts --workers 1 --retries 0 --output ../../temp/window-stable-catalog --grep "Activity Edit keeps Timeline|Switching Inspector|recurring Activity: instance-only|recurring Event: instance-only|V2-OBJ-08 |^(chromium|firefox) .*Temporal Create Life Area golden gate|^chromium .*(V2-OBJ-01 |V2-OBJ-02 |V2-OBJ-12 |Live main on a past plan|Lost series confirmation|standalone Activity and Event: Edit)"
```

## Series saves and Session controls

**2026-12-16. Third performance pass on feature/timeline-temporal-operational,
base `104bbfcb92e1e8b2c11f0b4408753a78b191b2f6`.** Local candidate on
top of the previous passes. No UI, API or product rule changes.

### Series inventory

- On the five-instance bounded Event test, SQLAlchemy timings showed
  source lock acquisition under 1 ms, about 28 ms for profile preview
  and 56 ms for previewed acceptance. Disabling JIT in the diagnostic
  left about 26 and 53 ms. No evidence there for changing lock ordering
  or JIT. Busy concurrent sources still require separate investigation.
- The coordinate resolver checks the timezone catalog on every call.
  [Revision 199](../database/timeline-temporal-operational.md#2026-12-16--candidate-199-recurring-profile-inventory)
  uses an instant from the same authoritative inventory row after the
  selected anchor validates the zone. Keep the full path for unresolved
  coordinates, civil time and independent supersession. Repeat all checks
  in the original transaction. No preview reuse across requests.
- Local SQL experiment at 198 (`temp/compare3.py`): daily Event at
  02:30 Europe/Rome starting 2030-10-05 with the later fold selected.
  Alternate original and replacement bodies ABBA four times. Discard
  block one, six observations per variant. Roll back each serializable
  transaction and compare the entire preview, ordered accepted targets
  and revision. For five instances, median preview / direct profile
  acceptance fell from 26.53 / 27.00 to 8.35 / 8.75 ms. For 40, from
  194.36 / 193.64 to 17.59 / 18.71 ms. These two calls omit structural
  replacement, supersession, commit and HTTP.
- The [populated upgrade regression](../../apps/backend/tests/integration/temporal/test_recurring_profile_scoped_edit.py)
  first counted ten coordinate resolutions instead of two on 198.
  The same five resolved instances at 199 need two. Preserve the full
  preview including fingerprint, accepted targets, invalid zone refusal,
  prior receipt replay and foreign-owner refusal. All-day, protected
  local changes and the serialization retry retain separate tests.

### Session action ordering and web cache scope

- In the last control OBJ-08 run, Resume took 22 ms on the wire and
  108 ms to the next control. Multiple panels were queuing reads after
  the action. The [initiating control](../../apps/web/src/features/temporal/use-subject-session-list.ts)
  starts its authoritative read before sending the same synchronous
  notification. Only its own listener skips that exact event. Preserve
  peer reads, superseded-response guards, command receipts, readback
  failure recovery and current timing tokens. The [two-control test](../../apps/web/src/features/temporal/session-subject-controls-card.test.tsx)
  first saw just the two initial reads at notification. Now it sees
  the third read and the peer makes exactly one more.
- The [research dossier](../architecture/engineering-research/DANTE-Engineering-Research.md)
  distinguishes Notion's explicit offline coverage from Linear's
  metadata-first selection and authoritative tail. Neither is a general
  client cache for Dante. The [Activity capability cache](../../apps/web/src/features/temporal/activity-session-capability-cache.ts)
  shares a permission read while consumers are mounted. The
  [time zone menu](../../apps/web/src/features/temporal-create/ui/temporal-time-zone-control.tsx)
  retains offsets for two dates. Session list batching does not persist
  data across requests. Keep persistent Timeline storage, conditional
  reads and speculative prefetch deferred pending measurable benefit,
  coverage and account isolation. See [the supplement](../architecture/engineering-research/timeline-supplement-2026-12-16.md)
  and A15 in the [register](timeline-temporal-operational-b15-audit-register.md).

### Occupied calendars and long histories

- The local density diagnostic (`temp/dense3.py`, before the metrics
  adjustment) created 100 then 1,000 Activities spread over 62 days,
  each with an absolute placement and a planned part. Five reads with
  local JIT off per case, same rows within a case. At 1,000, median
  scheduled query time was 281.41 ms for one day (17 rows) and
  274.10 ms for all 62 days (1,000 rows). Both plans showed 126,688
  shared hits and up to 1,000 loops. The Session panel input took
  128.71 ms, unstarted review 143.76 ms and the single edit snapshot
  3.34 ms. These are isolated reads. Examine filtering before repeated
  per-item work on dense windows. Preserve overnight items, ownership,
  local dates and the distinct panel and review rules.
- With 24 subjects and 1, 5 and 10 attempts per subject, the intermediate
  grouped read took 5.10, 21.19 and 151.17 ms versus 67.08, 70.97 and
  86.29 ms for individual reads in series. `temp/hist3probe.py`
  alternated JIT on and off for just the metrics read. At 240 attempts
  estimated cost was 728,119 and EXPLAIN ANALYZE gave 171.16 ms
  including 156.56 ms of JIT. With local JIT off it took 12.89 ms.
  No JIT time at 24. At 120 the measured JIT cost was 9.34 ms.
- The [Session runtime](../../apps/backend/src/dante/modules/temporal/session_runtime.py)
  now uses `SET LOCAL jit = off` inside the metrics transaction for
  multiple attempts. No change for empty or single attempts, the write
  transaction or server settings. The [linked Session regression](../../apps/backend/tests/integration/temporal/test_planned_session_execution_link.py)
  first observed JIT on during the grouped read. It checks one metrics
  statement with JIT off, the same backend with JIT back on during a
  single read, the shared clock, identity, order and Schedule links.
- Final diagnostic `temp/hist3.py` on a fresh database. Use 24 live
  Activities with a soft minimum, pause and end each attempt and
  compare every field except evaluation time. Run ABBA four times per
  size, discard block one. Six observations per variant. For 24, 120
  and 240 attempts, medians for the group were 5.19, 15.58 and 21.78 ms
  versus 57.63, 102.13 and 84.71 ms for serial individual calls.
  Excludes HTTP, browser parallelism and the one-time setup.

### Browser measurements at 198 and 199

From the repository root run `python3 tooling/testing/run_timeline_baseline.py`.
Reports are local under `temp/timeline-baseline.<id>/TIMELINE_BASELINE.json`.
Both intermediate runs `nl_6z890` and `gsz8g07v` at 199 before the
multi-attempt adjustment completed 6/6. Their common localDelta was
`c9ae88939bab5c85c2faeacd8627fce5c4c14c84bef800edd14ff2687bcff0c8`.
HTTP series acceptance medians were 301.7 / 280.0 ms for Activity and
308.9 / 335.7 ms for Event. They are excluded from the final comparison.

- Controls at 198: `hglmzhui`, `j2094y0j`, localDelta
  `236b0c8ac9689a101a63a9d1f02099f968e8424c2428162346d5e78f8780e13f`.
- Final at 199: `7tmvtpy9`, `p0mcnib5`, localDelta
  `e449d8873865393436e628f82063136958fe6a288a4bd8a08a3f9c8ffcd669bf`.

Each run completed six Chromium journeys, zero retries and identical
before/after fingerprints within that run. Each wrapper returned
nonzero with the sole gap `Mixed or modified sources`. Local diagnostics
only. Two of 32 P2-E01 visits lack Home DOM timing. Only 2/13 Create
closes in sessions-100 have frame timing. Use the same DOM definitions
as the preceding comparison. Times in ms, count · median / maximum,
nearest rank for Home p95. Traffic includes starts with missing durations.
SQL seconds sum byQueryId counters including overlapping work.

| Measurement | 198 first | 198 repeat | 199 first | 199 repeat |
| --- | ---: | ---: | ---: | ---: |
| `activities/:id/sessions` POST | 1 · 21.1 / 21.1 | 1 · 24.3 / 24.3 | 1 · 23.4 / 23.4 | 1 · 20.9 / 20.9 |
| `sessions/:id/pause` POST | 1 · 17.7 / 17.7 | 1 · 20.5 / 20.5 | 1 · 27.1 / 27.1 | 1 · 22.7 / 22.7 |
| `sessions/:id/resume` POST | 1 · 25.4 / 25.4 | 1 · 22.2 / 22.2 | 1 · 22.0 / 22.0 | 1 · 20.7 / 20.7 |
| `sessions/:id/end` POST | 1 · 25.2 / 25.2 | 1 · 26.0 / 26.0 | 1 · 17.6 / 17.6 | 1 · 21.2 / 21.2 |
| P2-A01 series-edit-preview HTTP | 3 · 205.3 / 223.7 | 3 · 212.7 / 218.9 | 3 · 50.5 / 57.1 | 3 · 53.6 / 65.4 |
| P2-A01 series-edit HTTP | 3 · 742.4 / 764.1 | 3 · 743.2 / 762.9 | 3 · 299.0 / 305.6 | 3 · 289.6 / 311.5 |
| P2-E01 series-edit-preview HTTP | 3 · 215.5 / 233.5 | 3 · 222.0 / 301.0 | 3 · 58.1 / 60.9 | 3 · 63.7 / 66.7 |
| P2-E01 series-edit HTTP | 3 · 762.9 / 781.6 | 3 · 773.8 / 775.8 | 3 · 309.8 / 311.4 | 3 · 306.8 / 319.2 |
| timeline-ready | 83 · 199.8 / 517.7 | 83 · 199.4 / 555.2 | 83 · 206.3 / 533.9 | 83 · 207.5 / 530.3 |
| Home p95 | 332 | 332.6 | 336.6 | 327.9 |
| edit | 10 · 162.0 / 318.3 | 10 · 154.8 / 387.1 | 10 · 184.4 / 366.3 | 10 · 198.7 / 305.9 |
| edit-first-step | 10 · 59.8 / 194.2 | 10 · 69.7 / 213.0 | 10 · 85.6 / 220.0 | 10 · 83.2 / 215.1 |
| create-close | 17 · 103.1 / 441.1 | 17 · 101.5 / 437.6 | 17 · 102.1 / 426.0 | 17 · 101.0 / 391.5 |
| inspector | 17 · 23.5 / 28.4 | 17 · 24.3 / 30.5 | 17 · 22.8 / 30.2 | 17 · 22.9 / 29.9 |
| objective | 6 · 112.7 / 143.7 | 6 · 114.3 / 147.9 | 6 · 121.2 / 135.8 | 6 · 126.5 / 132.4 |
| session-Avvia | 1 · 61.5 / 61.5 | 1 · 66.3 / 66.3 | 1 · 62.8 / 62.8 | 1 · 61.0 / 61.0 |
| session-Pausa | 1 · 95.7 / 95.7 | 1 · 100.2 / 100.2 | 1 · 90.5 / 90.5 | 1 · 75.3 / 75.3 |
| session-Riprendi | 1 · 157.3 / 157.3 | 1 · 108.5 / 108.5 | 1 · 82.8 / 82.8 | 1 · 78.9 / 78.9 |
| Session lists GETs / missing | 170 / 21 | 169 / 23 | 169 / 22 | 170 / 24 |
| Edit snapshot GETs / missing | 335 / 133 | 336 / 135 | 335 / 134 | 336 / 133 |
| Areas GETs / missing | 381 / 50 | 383 / 51 | 379 / 44 | 381 / 52 |
| Tags GETs / missing | 371 / 50 | 373 / 51 | 369 / 45 | 371 / 52 |
| Occurrence objectives GETs / missing | 150 / 53 | 151 / 54 | 147 / 51 | 147 / 50 |
| Review GETs / missing | 160 / 41 | 160 / 42 | 159 / 40 | 159 / 41 |
| Session panel GETs / missing | 160 / 30 | 157 / 31 | 158 / 30 | 155 / 31 |
| Objective work GETs / missing | 158 / 29 | 158 / 36 | 157 / 34 | 157 / 33 |
| Children GETs / missing | 460 / 69 | 461 / 90 | 460 / 69 | 447 / 69 |
| Temporal starts / missing durations | 5412 / 925 | 5420 / 980 | 5379 / 903 | 5381 / 934 |
| SQL cumulative seconds | 48.34 | 47.8 | 47.37 | 48.68 |

### Remaining work before B15.5

- HTTP series acceptance medians fell by about 60% in both journeys.
  Three samples per type per run. Pause and Resume reached the next
  control earlier despite variable POST times. One sample per action
  per run. Stop has HTTP timing only.
- Home median rose 7–8 ms. Its p95 moved in both directions. Objective
  and combined Edit medians rose. Rounded Activity Edit medians went
  from 205 / 261 to 203 / 270 ms, Event from 103 / 135 to 139 / 154 ms.
  On the last Event run the median profile preview request took 39 ms
  versus 20 ms on both controls. Time to scope rose to 67 ms from
  43 / 44 ms. Five Edit actions per journey include scripted choice.
  Attribution is open. Investigate work pending at click time before
  changing freshness policy.
- Inspector was near 23 ms. Review, Objective work and Session panel
  GET counts were broadly stable. Many edit snapshot requests still
  lack durations. Assess repeated organization and child reads within
  one owner and one invalidation before considering a longer cache.
  No claim of a general reduction in requests or cumulative SQL time.

### Regression checks

Local WSL, disposable PostgreSQL 18.6. Before the final multi-attempt
change, 37 migration and catalog cases passed, 1,280 web tests passed
across 161 files and 17 authenticated Playwright cases passed. The four
shared browser cases covered recurring Activity and Event editing, lost
confirmation and OBJ-08 on Chromium, Firefox and WebKit. After the last
backend change, 38 Session cases, 16 recurrence cases, four Dictionary
scope cases and 11 selected authenticated Playwright cases passed. The
last browser group includes OBJ-08 and the parent/child Session journey
on all three engines. Separate runs overlap. No full qualification.

Web typecheck, scoped ESLint, scoped Ruff and format, mypy on src and
tests (517 files), architecture, registry (552/552, 486 UNREVIEWED)
and filename checks (550) passed. Local source digest
`5ec874886e578de32816910962886bb4bcdd406afe4218605ea046067b03afae` using
`git diff -- apps/ infra/ tooling/ packages/ docs/development/test-case-registry.json docs/database/dictionary/ | sha256sum`.
Untracked 199 SHA-256
`9eaa15f53e4509f974a659cb3e9d2395349c0395f7bc2e455518923f6e41b97b`.
The previous untracked migration, logout notification and generated
model retain their earlier digests. Commands from the repository root:

```sh
(cd apps/backend && uv run --locked pytest --no-cov -q --tb=short tests/integration/database/test_migrations.py tests/integration/database/test_absolute_window_catalog.py tests/integration/database/test_current_catalog.py tests/integration/database/test_database_current_catalog.py tests/integration/database/test_recurrence_reminder_catalog.py tests/integration/database/test_session_catalog.py tests/integration/database/test_temporal_constraint_catalog.py)
pnpm --filter @dante/web exec vitest run src/features/access/ src/features/home/ src/features/temporal/ src/features/temporal-create/ --maxWorkers=4
pnpm --filter @dante/web exec playwright test --config playwright.auth.config.ts --workers 1 --retries 0 --output ../../temp/series-inventory-priority --grep "Lost series confirmation|recurring Activity: instance-only|recurring Event: instance-only|V2-OBJ-08 |^chromium .*(V2-OBJ-12 |Live main on a past plan|Two tabs cannot overwrite|V2-RT-02 |Switching Inspector)"
(cd apps/backend && uv run --locked pytest --no-cov -q --tb=short tests/integration/temporal/test_recurring_profile_scoped_edit.py tests/integration/temporal/test_recurring_profile_edit_inventory.py tests/integration/temporal/test_recurring_series_bounded_event_acceptance.py tests/integration/temporal/test_recurring_series_life_area.py tests/integration/temporal/test_recurring_instance_edit_scope_boundary.py)
(cd apps/backend && uv run --locked pytest --no-cov -q --tb=short tests/integration/temporal/test_activity_session_execution_policy.py tests/integration/temporal/test_session_workflow.py tests/integration/temporal/test_planned_session_execution_link.py tests/integration/temporal/test_session_panel.py tests/integration/temporal/test_session_recording_editor.py tests/integration/temporal/test_session_runtime.py tests/integration/temporal/test_session_minimum_duration.py tests/integration/temporal/test_session_pause_resume.py tests/integration/temporal/test_session_hierarchy.py tests/integration/temporal/test_retrospective_session_entry.py tests/integration/temporal/test_session_actual_outcome_confirmation_reconciliation_journey.py tests/integration/temporal/test_recurring_untimed_planned_session.py tests/integration/temporal/test_life_area_and_planned_session_edit.py)
(cd apps/backend && uv run --locked pytest --no-cov -q --tb=short tests/test_database_dictionary_scope.py)
pnpm --filter @dante/web exec playwright test --config playwright.auth.config.ts --workers 1 --retries 0 --output ../../temp/series-history-controls --grep "V2-OBJ-08 |Live main on a past plan|^chromium .*(Inspector distributes one child|V2-OBJ-12 |Two tabs cannot overwrite|V2-RT-02 |Switching Inspector)"
```

## Edit and Session lists

**2026-12-16. Second performance pass on feature/timeline-temporal-operational,
base `104bbfcb92e1e8b2c11f0b4408753a78b191b2f6`.** Local candidate on
top of the work below. No new UI, write contract, migration or cache.

- [Scope choice](../../apps/web/src/features/temporal/remote-recurring-profile-edit.ts)
  starts the two read-only state and preview requests together after
  identifying the Occurrence. The Activity profile loads independently.
  Require matching source, edit revision and recurrence state. Retain the
  selected Activity origin, Event source check, protection, fingerprint,
  independent editor reads and existing admission checks for Save.
  A known [Event occurrence](../../apps/web/src/features/home/ui/timeline/event-inspector-actions.tsx)
  can perform those requests alongside the Event recurrence GET. Still
  require its source to match. A standalone physical Event retains its
  original separate first-occurrence check.
- [Activity Edit](../../apps/web/src/features/home/ui/timeline/activity-edit-panel.tsx)
  ignores named notifications for other subjects. Named updates for this
  Activity and general invalidation supersede the prior read. Ignore
  replies even if the transport ignores cancellation. The regression
  enters a title while waiting, observes a current failure, releases
  the obsolete success and then recovers via full refresh.
- [Timed and all-day projections](../../apps/web/src/features/home/ui/timeline/use-timeline-session-lists.ts)
  send at most 24 subject references per GET. This keeps UUID queries
  short and limits the scope of a missing subject. A single target keeps
  its original GET. One notification can retire a subject while the rest
  of the group is in flight. A 404 triggers individual reads for current
  members. Revocation and retirement do not. Keep failures unavailable,
  distinct from successful empty arrays.
  Refresh on each new window snapshot. Inspector mounts and edit forms
  still issue their own requests.
- The [GET](../../apps/backend/src/dante/modules/temporal/session_api.py)
  `/api/v1/temporal/subject-session-lists` accepts repeated `subject_ref`
  parameters, requires authenticated context and responds with no-store.
  [Session runtime](../../apps/backend/src/dante/modules/temporal/session_runtime.py)
  deduplicates before querying each subject with the existing PostgreSQL
  capability in one statement. Preserve subject order, then start time
  and Session ID, planned links and duration rules. List reads evaluate
  all returned attempts with one ordered metrics statement, binding the
  original Session, timing revision and subject together. Preserve multiple constraint rows
  per attempt and fail if any attempt lacks metrics. Single reads and
  command responses use the same decoder.
  Empty subjects contribute no rows. A foreign subject rejects the
  group. OpenAPI now has 212 Temporal operations. The B15.4 inventory
  below describes the earlier revision.

### Paired runs after separating the Edit phases

From the root run `python3 tooling/testing/run_timeline_baseline.py`.
Read `temp/timeline-baseline.<id>/TIMELINE_BASELINE.json`.
- Control — `rs32mo46`, localDelta `6fc3af35b6f098646651d7cb69fe927fe83a6b3bc85c805f0929a69a8b1492dc`.
- First — `hglmzhui`, localDelta `236b0c8ac9689a101a63a9d1f02099f968e8424c2428162346d5e78f8780e13f`.
- Repeat — `j2094y0j`, localDelta `236b0c8ac9689a101a63a9d1f02099f968e8424c2428162346d5e78f8780e13f`.

All three runs used the same markers, each with a stable
before/after fingerprint and six completed Chromium journeys.
The wrapper returned nonzero with `Mixed or modified sources` on each
local worktree. No retries. These are measurements before qualification.

The first step ends when the scope prompt or direct editor appears.
For the recurring personas it measures time to scope. Title measures
from choosing scope to a visible enabled title input. The original Edit
marker includes scripted choice time and stops at the editor container.
It does not establish that Save is ready. Times in ms, count · median /
maximum except nearest-rank Home p95.

| Timing | Control | First | Repeat |
| --- | ---: | ---: | ---: |
| P2-A01 edit | 5 · 316.2 / 381.8 | 5 · 204.8 / 318.3 | 5 · 261.2 / 387.1 |
| P2-A01 edit-first-step | 5 · 206.0 / 243.0 | 5 · 122.1 / 194.2 | 5 · 130.5 / 213.0 |
| P2-A01 edit-title-instance | 2 · 12.0 / 12.8 | 2 · 12.8 / 13.7 | 2 · 14.9 / 16.7 |
| P2-A01 edit-title-series | 3 · 72.2 / 75.4 | 3 · 63.1 / 67.5 | 3 · 73.6 / 90.6 |
| P2-A01 timeline-ready | 30 · 212.7 / 458.0 | 30 · 211.7 / 411.4 | 30 · 214.5 / 356.2 |
| P2-A01 series-edit HTTP | 3 · 750.2 / 787.9 | 3 · 742.4 / 764.1 | 3 · 743.2 / 762.9 |
| P2-E01 edit | 5 · 150.9 / 191.3 | 5 · 102.9 / 182.3 | 5 · 135.2 / 157.1 |
| P2-E01 edit-first-step | 5 · 58.2 / 97.4 | 5 · 43.2 / 51.7 | 5 · 44.1 / 91.4 |
| P2-E01 edit-title-instance | 2 · 66.2 / 67.3 | 2 · 66.0 / 66.5 | 2 · 62.9 / 67.5 |
| P2-E01 edit-title-series | 3 · 44.3 / 50.5 | 3 · 57.7 / 61.0 | 3 · 41.6 / 51.5 |
| P2-E01 timeline-ready | 30 · 176.6 / 316.0 | 30 · 188.8 / 288.7 | 30 · 189.9 / 335.9 |
| P2-E01 series-edit HTTP | 3 · 786.3 / 880.3 | 3 · 762.9 / 781.6 | 3 · 773.8 / 775.8 |
| timeline-ready | 83 · 194.5 / 662.2 | 83 · 199.8 / 517.7 | 83 · 199.4 / 555.2 |
| Home p95 | 321.5 | 332 | 332.6 |
| edit | 10 · 242.2 / 381.8 | 10 · 162.0 / 318.3 | 10 · 154.8 / 387.1 |
| edit-first-step | 10 · 134.1 / 243.0 | 10 · 59.8 / 194.2 | 10 · 69.7 / 213.0 |
| edit-title-instance | 4 · 38.9 / 67.3 | 4 · 39.6 / 66.5 | 4 · 37.5 / 67.5 |
| edit-title-series | 6 · 55.0 / 75.4 | 6 · 59.3 / 67.5 | 6 · 54.9 / 90.6 |
| create-close | 17 · 99.8 / 452.9 | 17 · 103.1 / 441.1 | 17 · 101.5 / 437.6 |
| inspector | 17 · 23.3 / 30.6 | 17 · 23.5 / 28.4 | 17 · 24.3 / 30.5 |
| objective | 6 · 106.7 / 130.6 | 6 · 112.7 / 143.7 | 6 · 114.3 / 147.9 |
| move | 1 · 413.4 / 413.4 | 1 · 251.6 / 251.6 | 1 · 242.7 / 242.7 |
| session-Avvia | 1 · 65.9 / 65.9 | 1 · 61.5 / 61.5 | 1 · 66.3 / 66.3 |
| session-Pausa | 1 · 94.2 / 94.2 | 1 · 95.7 / 95.7 | 1 · 100.2 / 100.2 |
| session-Riprendi | 1 · 97.1 / 97.1 | 1 · 157.3 / 157.3 | 1 · 108.5 / 108.5 |

| Traffic | Control | First | Repeat |
| --- | ---: | ---: | ---: |
| move Session list GETs | 5 | 5 | 5 |
| OBJ-08 Session list GETs | 32 | 34 | 34 |
| OBJ-12 Session list GETs | 26 | 26 | 26 |
| sessions-100 Session list GETs | 249 | 45 | 43 |
| P2-A01 Session list GETs | 563 | 60 | 61 |
| P2-A01 scope GETs | 18 | 18 | 18 |
| P2-E01 Session list GETs | 0 | 0 | 0 |
| P2-E01 scope GETs | 12 | 12 | 12 |
| Session list GETs | 875 | 170 | 169 |
| Session missing durations | 169 | 21 | 23 |
| Grouped starts / 200 / errors / missing | 0 / 0 / 0 / 0 | 70 / 58 / 0 / 12 | 71 / 57 / 0 / 14 |
| Temporal starts / missing durations | 6081 / 1079 | 5412 / 925 | 5420 / 980 |
| SQL cumulative seconds | 49.65 | 48.34 | 47.8 |

Session list GETs count request starts for individual Activity lists and grouped reads.
Scope GETs include profile-edit-state and profile-edit-preview across
the entire journey. SQL time sums byQueryId counters and includes
overlapping work. Do not equate it with user-visible latency.

### What remains before qualification

The final runs started 80.6% and 80.7% fewer Session list requests,
mostly in sessions-100 and P2-A01. OBJ-08 started two more. The scope
prompt arrived sooner in both recurring journeys with unchanged scope
request counts. Time to editor varied more, including a slower Activity
maximum on repeat. There is no consistent improvement in title readiness
after scope choice. Series writes still took around 0.75 seconds.

Recheck Home (median up about 5 ms, p95 up 11 ms), especially P2-E01,
plus Objective, Pause and Resume on a clean candidate with more samples.
Resume increased from 97.1 to 157.3 and 108.5 ms. These individual
observations cannot establish a change in command latency. Repeat with
occupied windows and longer Session histories before generalizing.

### Early failures and limitations

Intermediate diagnostic `olnhccgt` completed 5/6. OBJ-12 timed out
waiting for the next numeric confirmation after a boolean correction.
The request log showed a draft PUT, no confirmation POST and no
grouped Session request in this journey. The correction control alone
could reappear before the corrected value. The [journey](../../apps/web/e2e/auth/temporal-objective-recording.spec.ts)
now verifies the displayed No before entering the next value. The same
timeout, explicit click, accepted response and final count checks remain.
No Objective application change. The precise cause of the missed click
is unproven. Exclude that partial run. The control predates this extra
assertion, so the Objective timings are contextual only.

Before the focus fix, `b0yans6p` passed 6/6 but the repeat
`azfyms86` completed 5/6. OBJ-12 lost the minute field during duration
entry. A component reproducer confirmed that refreshing an open dialog
with a new close handler moved focus back to Close, which can trigger a
draft on blur. The [Inspector](../../apps/web/src/features/home/ui/timeline/timeline-overlays.tsx)
now separates initial focus from key listener updates. The regression
first received Close instead of the active Session control. It now
requires no blur on refresh, Escape with the latest handler and initial
focus when changing subjects. Neither intermediate run counts as a final
repeat. No timeout increases or bypassed assertions.

With the focus fix in place, two intermediate runs (`jo_weg0o`,
`73_6invs`, both localDelta
`3cc59a47df1b38b95fc6c35b3df384d97e7f8a575a8c1ad339a7d0a64ca3c9b8`)
completed 6/6 each, with the same modified-source restriction. Activity
Edit medians were 214.2 and 211.5 ms. Session list GETs fell to 171 and
169. Event scope medians rose to 66.9 and 72.0 ms versus 58.2 ms.
The requests for a known instance were still waiting for the Event
recurrence read. The new delayed-recurrence test first failed on that
dependency. The adjusted version checks the supplied Occurrence in
parallel, with a rejection test for a mismatched source.

For each run, 2/32 P2-E01 visits lack a Home DOM measurement.
Only 2/13 Create closes in sessions-100 produced frame measurements.
Small per-scope samples, cancelled requests, checkpoints in flight
and one action each for Start, Pause and Resume limit comparisons.

### Regression evidence

Run from the root, using WSL and disposable PostgreSQL 18.6. Local test
results describe the indicated boundaries as the work progressed.

- Four initial web checks failed without grouped reads. The missing
  endpoint returned 404 in the owner case. The new mixed-subject case
  requires 404 even when the first subject is owned. The published path
  inventory initially rejected the extra route and now checks its method,
  ID and limit. Generated artifacts came from `pnpm api:generate`.
- Two linked attempts originally caused two metrics statements. The
  [linked Session test](../../apps/backend/tests/integration/temporal/test_planned_session_execution_link.py)
  now sees one evaluation instant, matching identities, order and links.
  A direct diagnostic (`temp/sessionFinal.py`, local only) compared 24
  individual reads in series with one group, alternating ABBA four times,
  discarding warmup block one. Six observations per variant. With 0, 6
  and 24 stopped attempts after a pause and a soft minimum duration rule,
  medians went from 24.32, 35.25, 61.11 ms to 1.47, 3.68, 4.95 ms.
  Compared every field except evaluation time. Excludes HTTP and browser
  parallelism. At 24 attempts a separate prototype comparing grouped
  lists with and without grouped metrics measured 5.08 vs 34.02 ms.
- The initial parallel choice test lacked the new read. The new Activity
  Edit regression got two requests instead of one before the guard.
  Web Vitest passed 1,279 cases across 161 files. Backend integration
  38/38 and contract 11/11. API client 11/11. Generated check passed
  across 604 files. API and web typecheck, scoped ESLint and Ruff,
  mypy (524 files), architecture, formatting, registry (552/552,
  486 UNREVIEWED) and names (550) passed. Before the final Event adjustment,
  authenticated Playwright passed 24/24. OBJ-12, Inspector switching with delayed
  responses, lost review response and explicit logout ran on Chromium,
  Firefox and WebKit. Other selected
  cases ran on Chromium. After the Event adjustment, 6/6 selected
  cases passed including recurring Event Edit on all three engines.

```sh
pnpm --filter @dante/web exec vitest run src/features/access/ src/features/home/ src/features/temporal/ src/features/temporal-create/ --maxWorkers=4
(cd apps/backend && uv run --locked pytest --no-cov -q --tb=short tests/integration/temporal/test_activity_session_execution_policy.py tests/integration/temporal/test_session_workflow.py tests/integration/temporal/test_planned_session_execution_link.py tests/integration/temporal/test_session_panel.py tests/integration/temporal/test_session_recording_editor.py tests/integration/temporal/test_session_runtime.py tests/integration/temporal/test_session_minimum_duration.py tests/integration/temporal/test_session_pause_resume.py tests/integration/temporal/test_session_hierarchy.py tests/integration/temporal/test_retrospective_session_entry.py tests/integration/temporal/test_session_actual_outcome_confirmation_reconciliation_journey.py tests/integration/temporal/test_recurring_untimed_planned_session.py tests/integration/temporal/test_life_area_and_planned_session_edit.py)
(cd apps/backend && uv run --locked pytest --no-cov -q --tb=short tests/test_temporal_openapi_inventory.py tests/test_session_authority_freeze.py)
pnpm generated:check && pnpm --filter @dante/api-client typecheck && pnpm --filter @dante/api-client test
pnpm --filter @dante/web exec playwright test --config playwright.auth.config.ts --workers 1 --retries 0 --output ../../temp/edit-session-focus --grep "Logout in another tab|Lost series confirmation|Switching Inspector|V2-OBJ-12 |^chromium .*(standalone Activity and Event: Edit|temporal-home-read-consistency|Invalid recording never writes|Two tabs cannot overwrite|recurring Activity: instance-only|recurring Event: instance-only|Main recording survives correction|Cancelling Activity hard deletion|V2-OBJ-19 |signs in through real HTTPS)"
pnpm --filter @dante/web exec playwright test --config playwright.auth.config.ts --workers 1 --retries 0 --output ../../temp/edit-session-event --grep "recurring Event: instance-only|^chromium .*(standalone Activity and Event: Edit|V2-OBJ-19 |V2-OBJ-12 )"
```

Source diff from
`git diff -- apps/ infra/ tooling/ packages/ docs/development/test-case-registry.json docs/database/dictionary/ | sha256sum`
is `33d6ae0c70f14354295f965c88ae4c6671ede3c9e6c3c672a3a70fc5dce43577`.
Untracked generated query parameters SHA-256
`e6adb1615284b522b14e25887ab3f1b7599948a7e804b2e5f7b8090e63945f2b`.
Untracked migration and logout notification retain the hashes below.
Full qualification, hosted CI and protected-main integration remain open.

## Second performance pass

**2026-12-16 on feature/timeline-temporal-operational.** Local changes on
`104bbfcb92e1e8b2c11f0b4408753a78b191b2f6` including the B15.4 work below.
The [owner's plan](timeline-temporal-operational-roadmap.md#second-performance-pass-before-b155)
uses the [research supplement](../architecture/engineering-research/timeline-supplement-2026-12-16.md).
This is a worktree comparison before qualification. No hosted CI or deploy.

### Changes and isolated measurements

- [Occurrence checkpoints](../../apps/backend/src/dante/modules/temporal/occurrence.py)
  send at most 64 ordered candidate calls per driver execution, in the
  same transaction with the same final receipt read. The new 129-candidate
  Event test saw 258 single calls over rollback and fresh acceptance before
  the fix. It now sees 64, 64, 1 twice and none on replay. This reduces
  driver round trips. It retains one database capability call per candidate.
- On disposable PostgreSQL 18.6 at 197, compare an adapter executing each
  parameter separately with the grouped driver. Daily Routine at 10:00 in
  Rome, alternate ABBA four times, discard the first block, roll back each
  attempt. Six samples per variant. Median ms inside the checkpoint for
  1/7/31/62 new dates went from 8.48/11.87/27.61/47.52 to
  8.14/9.32/15.14/22.93. Existing dates went from
  7.91/11.50/23.10/41.02 to 7.91/8.93/11.75/17.87. Excludes HTTP,
  commit and additional policy writes.
- On 40 daily Activity instances with an untimed planned part, a scoped
  title change triggered 234 coordinate calls in three Session reads.
  The [198 change](../database/timeline-temporal-operational.md#2026-12-16--candidate-198-recurring-profile-reads)
  reuses already resolved instants. For the SQL prototype at 197, alternate
  original and replacement bodies ABBA, three reads per block, JIT off,
  before and after the edit. Compare every row. Edited median ms for
  Session inputs fell from 316.4 to 3.85 and unstarted review inputs from
  315.05 to 4.2. Unedited reads stayed around 5 ms. These are isolated
  SQL measurements. Session and review still use independent policies.
- [Activity Inspector](../../apps/web/src/features/home/ui/timeline/activity-inspector-actions.tsx)
  checks only origin for Draft visibility. Reject inconsistent identity
  and malformed origin. Fetch fresh context when needed by an action.
  No new cache. [Session impact](../../apps/backend/src/dante/modules/temporal/activity_inspector_api.py)
  uses the existing transaction-local read policy. On a planned Activity
  with no attempts, EXPLAIN measured 20.2 and 20.7 ms compilation for
  the row query. Warm executions could also be sub-ms with JIT enabled.
  No fixed saving per click is assumed. The connection test failed with
  JIT on, then verified off during the read, foreign 404 and restoration.

### Six-journey comparison

Run `python3 tooling/testing/run_timeline_baseline.py` from the root.
Local reports in `temp/timeline-baseline.<id>/TIMELINE_BASELINE.json`.
IDs and localDelta in execution order follow.

- Control — `zzyqb8gg`, `66d810da2e21e43dd397f7dbde3ac3facd8a0d4e18da5924664f37afc0b39b73`.
- First — `o_7whvv5`, `a250dfc77f65679c77d08c79ccd550a1cb15f4ad882b5bb893d98da3e9e6fe7f`.
- Repeat — `playcwtd`, `e345a9f08e5f08fb1c50b3c469044d76a70cd6c355a67c03b96b2cb56f1b175b`.
- Final — `qn850c0o`, `e345a9f08e5f08fb1c50b3c469044d76a70cd6c355a67c03b96b2cb56f1b175b`.

Each Chromium run completed 6/6 journeys with matching before and after
fingerprints. Each wrapper returned nonzero with only
`Mixed or modified sources` because the branch had local edits. These
are diagnostics. The control includes local B15.4 work and sampling.
The first candidate preceded the Session impact setting and overlapped
other checks. The last two ran in series with no concurrent test suite.

DOM observations in ms, count · median / maximum. Home p95 uses the
nearest rank. Edit stops at the visible editor container and includes
the scripted scope choice. It does not measure readiness to type.

| Action | Control | First | Repeat | Final |
| --- | ---: | ---: | ---: | ---: |
| timeline-ready | 83 · 231.7 / 1102.5 | 83 · 200.5 / 638.1 | 83 · 198.8 / 526.9 | 83 · 199.6 / 504.5 |
| Home p95 | 827.3 | 403.2 | 324.4 | 330.6 |
| timeline-ready-frame | 81 · 248.0 / 1129.9 | 80 · 222.2 / 646.6 | 81 · 214.6 / 535.0 | 81 · 217.0 / 527.2 |
| inspector | 17 · 24.3 / 33.6 | 17 · 23.1 / 32.0 | 17 · 23.0 / 27.7 | 17 · 22.7 / 27.4 |
| inspector-rail | 3 · 41.9 / 43.7 | 3 · 41.8 / 43.9 | 3 · 42.4 / 52.3 | 3 · 41.7 / 52.1 |
| create-close | 17 · 103.9 / 579.6 | 17 · 100.6 / 594.0 | 17 · 103.3 / 430.3 | 17 · 101.5 / 388.0 |
| edit | 10 · 204.3 / 887.3 | 10 · 281.8 / 410.5 | 10 · 242.0 / 866.1 | 10 · 262.6 / 886.1 |
| move | 1 · 473.7 / 473.7 | 1 · 285.8 / 285.8 | 1 · 288.8 / 288.8 | 1 · 277.1 / 277.1 |
| objective | 6 · 137.0 / 200.7 | 6 · 124.5 / 159.2 | 6 · 122.5 / 151.7 | 6 · 118.8 / 143.5 |
| objective-correction | 1 · 58.2 / 58.2 | 1 · 63.5 / 63.5 | 1 · 56.5 / 56.5 | 1 · 55.1 / 55.1 |
| recordings | 1 · 10.9 / 10.9 | 1 · 10.8 / 10.8 | 1 · 11.1 / 11.1 | 1 · 11.1 / 11.1 |
| session-Avvia | 1 · 68.5 / 68.5 | 1 · 69.5 / 69.5 | 1 · 67.1 / 67.1 | 1 · 60.9 / 60.9 |
| session-Pausa | 1 · 102.4 / 102.4 | 1 · 109.8 / 109.8 | 1 · 101.2 / 101.2 | 1 · 101.5 / 101.5 |
| session-Riprendi | 1 · 122.8 / 122.8 | 1 · 106.3 / 106.3 | 1 · 96.0 / 96.0 | 1 · 104.6 / 104.6 |
| tab-select | 2 · 2.7 / 3.5 | 2 · 2.8 / 3.8 | 2 · 2.7 / 3.2 | 2 · 2.8 / 3.7 |
| day-select | 4 · 23.7 / 27.9 | 4 · 25.6 / 26.4 | 4 · 24.1 / 28.6 | 4 · 24.2 / 28.7 |
| P2-A01 Edit | 5 · 392.4 / 887.3 | 5 · 288.5 / 394.7 | 5 · 379.8 / 866.1 | 5 · 373.6 / 886.1 |
| P2-E01 Edit | 5 · 132.8 / 207.1 | 5 · 164.7 / 410.5 | 5 · 180.4 / 220.0 | 5 · 137.6 / 252.1 |

HTTP observations by recurring persona, starts / timed successful
200 responses · median / maximum in ms.

| Route | Control | First | Repeat | Final |
| --- | ---: | ---: | ---: | ---: |
| P2-A01 series-edit | 3 / 3 · 790.2 / 844.7 | 3 / 3 · 759.7 / 761.0 | 3 / 3 · 767.5 / 770.0 | 3 / 3 · 776.1 / 779.3 |
| P2-A01 profile-edit-state | 20 / 20 · 19.9 / 33.1 | 13 / 13 · 13.0 / 59.0 | 13 / 13 · 15.7 / 80.4 | 13 / 13 · 15.2 / 19.5 |
| P2-A01 recurrence-origin | 20 / 20 · 22.4 / 213.3 | 20 / 20 · 17.8 / 168.7 | 20 / 20 · 18.8 / 262.2 | 20 / 20 · 14.9 / 231.4 |
| P2-A01 session-panel | 38 / 22 · 70.7 / 1884.8 | 38 / 34 · 80.6 / 302.7 | 38 / 33 · 79.3 / 245.8 | 38 / 34 · 77.8 / 259.9 |
| P2-A01 resolution-queue | 45 / 21 · 85.2 / 1885.3 | 45 / 33 · 97.6 / 309.1 | 45 / 33 · 91.1 / 263.6 | 45 / 33 · 92.3 / 275.2 |
| P2-A01 checkpoint | 47 / 23 · 170.5 / 1768.9 | 44 / 23 · 70.8 / 1712.1 | 44 / 23 · 82.6 / 1601.0 | 44 / 22 · 91.5 / 1725.7 |
| P2-E01 series-edit | 3 / 3 · 815.8 / 987.1 | 3 / 3 · 749.3 / 784.3 | 3 / 3 · 778.0 / 863.4 | 3 / 3 · 777.5 / 892.2 |
| P2-E01 profile-edit-state | 7 / 7 · 17.0 / 21.7 | 7 / 7 · 13.6 / 24.0 | 7 / 7 · 14.0 / 18.5 | 7 / 7 · 15.5 / 18.8 |
| P2-E01 session-panel | 40 / 36 · 65.0 / 114.5 | 39 / 36 · 60.3 / 109.7 | 40 / 36 · 62.0 / 145.7 | 40 / 36 · 64.6 / 115.9 |
| P2-E01 resolution-queue | 40 / 36 · 74.1 / 128.1 | 39 / 36 · 73.7 / 118.4 | 40 / 35 · 73.6 / 150.8 | 40 / 36 · 74.1 / 135.8 |
| P2-E01 checkpoint | 49 / 31 · 161.1 / 861.4 | 45 / 28 · 169.4 / 914.8 | 45 / 31 · 169.1 / 801.4 | 45 / 29 · 171.6 / 807.2 |

| HTTP coverage | Control | First | Repeat | Final |
| --- | ---: | ---: | ---: | ---: |
| HTTP total / no duration | 6158 / 1131 | 6044 / 1077 | 6157 / 1080 | 6126 / 1067 |
| Activity DELETE instance / series ms | 145 / 2333 | 111 / 909 | 114 / 892 | 126 / 888 |
| Event DELETE instance / series ms | 57 / 232 | 48 / 208 | 50 / 246 | 50 / 246 |

PostgreSQL byQueryId, calls / cumulative execution seconds across cases.
The lock row follows local query ID 5293927807625851446 from the
supplement. Counters can overlap and include waits. Never add these
seconds to client timings or treat them as one user's latency.

| SQL family | Control | First | Repeat | Final |
| --- | ---: | ---: | ---: | ---: |
| all | 106634 / 125.57 | 103585 / 51.36 | 104763 / 51.01 | 104487 / 51.05 |
| lock | 96 / 24.77 | 88 / 13.66 | 89 / 14.66 | 89 / 14.65 |
| window-scheduled | 238 / 16.6 | 235 / 1.92 | 239 / 2.04 | 236 / 1.99 |
| session-inputs | 159 / 19.91 | 158 / 0.95 | 159 / 0.99 | 162 / 0.97 |
| queue-unstarted | 159 / 20.56 | 158 / 0.98 | 161 / 1.02 | 159 / 0.99 |

### Findings and next checks

Across the two isolated repeats Home was faster, especially at the slow
end. The Activity panel and review HTTP maxima fell while their medians
rose slightly. More requests finished. Keep the changed denominators.
For Home, two P2-E01 visits lack DOM timing in each run. Only 6/17 Create
closes have a frame. Avoid extrapolating from one Move or Session action.

Server logs for whole Activity series deletion show ms / deleted rows
of 2325/8693, 901/8576, 885/8613 and 879/8516. Event equivalents were
223/2670, 201/2504, 237/2506 and 237/2512. These are different row
counts. The writer was unchanged during this pass. Repeat with frozen
inputs before attributing the difference to any specific optimization.

Keep Edit open. The combined median worsened in all three trials.
Each persona has just five samples. The slowest Activity edit was still
886 ms. In the first isolated repeat, its 866 ms outlier included a
284 ms profile read and a gap of about 464 ms from preview completion
to the next origin request. The script includes choosing scope.
Separate time until scope, first editable field, ready Session inputs
and valid submission. Control for outstanding checkpoint work. Check
that early typing survives late reads and revalidate after choosing scope.

The two isolated P2-A01 runs made 585 and 569 Activity Session GETs
for 421 and 412 distinct document/resource pairs. In sessions-100 both
had 249 for 94 pairs. These counts include refreshes. Trace initiators
and intervening writes before considering shared work. Keep owner and
document boundaries, freshness and the single final read. Attribute lock
waits with one and two tabs before changing transaction lifetimes.

### Local verification

From apps/backend use `uv run --locked pytest --no-cov -q --tb=short`.
Use the following file groups separately, with the test_ prefix and .py
extension. The first combined invocation passed 60 cases but pytest
could not find migrated_database for the remaining 41 after the two
top-level suites. The integration-only rerun passed 41/41.

- tests/integration/temporal — occurrence_checkpoint,
  existing_activity_recurrence, recurring_event_create,
  recurring_untimed_planned_session, recurring_series_life_area,
  recurring_profile_scoped_edit, temporal_hard_deletion,
  recurring_instance_edit_scope_boundary,
  recurring_series_bounded_event_acceptance, objective_verification_recurring
  and objective_recurring_instance_scope. Then tests/occurrence_schedule_api
  and tests/routine_occurrence_untimed_template with the same naming rule.
- tests/integration/temporal — home_read_transactions, home_resolution_queue,
  session_panel, activity_inspector, session_recording_editor,
  recurring_profile_edit_inventory, occurrence_schedule,
  recurring_admission_guard, atomic_recurring_source_authoring and
  single_activity_profile_edit_guard.
- tests/integration/database — current_catalog, database_current_catalog,
  temporal_constraint_catalog, recurrence_reminder_catalog,
  absolute_window_catalog, session_catalog and migrations passed 36/36.
  Corrected the expected new head refusal and retained a check at 197.

Web Vitest 1,273/1,273 in 161 files. Authenticated Playwright 18/18,
including lost-confirmation and logout on Chromium, Firefox and WebKit.
Other selected journeys ran on Chromium. Reproduce from the root.

```sh
pnpm --filter @dante/web exec vitest run src/features/access/ src/features/home/ src/features/temporal/ src/features/temporal-create/ --maxWorkers=4
pnpm --filter @dante/web exec playwright test --config playwright.auth.config.ts --workers 1 --retries 0 --output ../../temp/b154-auth-cycle2 --grep "Logout in another tab|Lost series confirmation|^chromium .*(temporal-home-read-consistency|Invalid recording never writes|Two tabs cannot overwrite|recurring Activity: instance-only|recurring Event: instance-only|Main recording survives correction|Cancelling Activity hard deletion|V2-OBJ-19 |signs in through real HTTPS)"
```

Local checks included web typecheck and scoped ESLint, architecture,
formatting, Ruff lint and format for 13 Python files, mypy for 524 source
files, registry 552/552 with 486 still UNREVIEWED and 550 filenames.
The test groups ran as changes progressed. Full B15.5 evidence remains
NOT_RUN. Final local source and Dictionary diff SHA-256 from
`git diff -- apps/ infra/ tooling/ docs/development/test-case-registry.json docs/database/dictionary/ | sha256sum`
is `38f8f93078238d1d8f531e5efb892d536d32ad305fbb70574c3e335cb260be01`.
Additional untracked migration 198 SHA-256
`7a7f8f1ae81dc36919670cc82e85a08c551d8611ce7a03486aa06a3993d93059`.
Logout notification hash remains as below.

## B15.4 Timeline reliability

**2026-12-16. Local work on `feature/timeline-temporal-operational` from
`104bbfcb92e1e8b2c11f0b4408753a78b191b2f6`.** The owner chose Timeline
first, including manual recovery in the open series review. Broader Access
and profile work follows separately. No migration or generated API change.
Source and registry SHA-256 from
`git diff -- apps/ infra/ tooling/ docs/development/test-case-registry.json | sha256sum`
is `d99479d7d49a048afa8f92533f65e87ef3c5e2ee0f47cd8a7890885ea80ace7f`.
Additional [logout notification](../../apps/web/src/platform/auth/logout-notice.ts)
SHA-256 `0e752daaed8714ab5794853b81762b20af9b0020343ca947ecea56344a8a86ad`.
Results cover the indicated files as work progressed. B15.5 full qualification
on one committed candidate remains NOT_RUN.

### Findings and evidence

- **A08, high reliability risk.** A POST committed, then delivery failed.
  The editor discarded review. A new command against the replaced instance
  could return 500. The [editor](../../apps/web/src/features/home/ui/timeline/recurring-series-editor.tsx)
  now holds the reviewed intent and inventory lease on transport failure,
  unreadable success or server error. The owner can retry manually. A new
  preview gets a new operation ID. A missing current inventory during
  [preparation](../../apps/backend/src/dante/modules/temporal/recurring_series_edit.py)
  now gives the existing stale conflict. Receipt lookup still comes first.
  No automatic resend or persisted draft recovery after dismissal or reload.
- **A08 / A29, PASS locally.** In [Home browser coverage](../../apps/web/e2e/auth/temporal-home-read-consistency.spec.ts)
  open independent reviews on the same four-day Activity series. Check
  Tab, Shift+Tab, Escape and focus return. Lose delivery after a real 200.
  The warning and explicit retry return an identical request body and the
  original receipt marked replayed. A changed payload reusing the ID and
  the other tab's confirmation both return 409. Reload and read the server
  window independently. One revised card per day and four distinct Schedule
  refs remain. Chromium, Firefox and WebKit. PostgreSQL covers earlier and
  later Event replacement, owner-only replay and stale preview rejection.
- **A07 / A06, PASS in targeted Chromium.** Invalid Session clocks send no
  write. Interrupt a real 201, read the single committed fact, retry with
  the same payload and check the pending sibling. A second tab cannot
  overwrite a newer correction. Retain Inspector switching, delayed Pause,
  checkpoint, Area, correction, cancellation, deletion, stale Objective and
  recurring Activity and Event lifecycle cases.
- **A15, high privacy risk.** Before correction, logging out in another tab
  yielded 401 while the old Home and Inspector still showed personal data.
  After successful logout a same-origin channel publishes only a fixed
  signal. The mounted shell leaves for Access. PASS on all three engines.
  Missed signals, browser support, account replacement, session expiry and
  late replies during identity changes need separate Access work.
- **A29, medium.** At 390 × 844 the top bar intercepted the Draft close
  control. Anchor the mobile tray to actual bar height and constrain its
  viewport. Check a real click. Reconcile stale shared typography, color
  and unsupported Create assertions against existing controls. Preserve
  the entered name. No product typography or validation copy change.

### Operational checks

[CI on the base](https://github.com/MattiaRubino/dante/actions/runs/49799352306)
failed PostgreSQL startup, formatting and five fixture cases. High impact on
qualification. Pin the PostGIS script package to the same 3.6.4 build as
the binary instead of resolving 3.7.0 scripts. Verify the install file in
the [Dockerfile](../../infra/local/postgres/Dockerfile). Fresh isolated
`dante-postgres-local:b154-104bbfcb9` build, migration, stop and restart
PASS at `20261216_197`, PostGIS 3.6.4 and vector 0.8.6. Removed its
disposable database and volume. Reformat the recording editor. Local
checks below cover the earlier failures. Fresh hosted CI remains NOT_RUN.

- **A14.** Inspect dependency trees for 211 Temporal method/path pairs.
  83 GET and three read-only POSTs (replan preview, step assessment and
  constraint evaluation) use read context. The other 125 use mutating
  context. This inventory supplements targeted owner and CSRF tests.
  It cannot certify every ACL. Review wider access paths separately.
- **A23.** Six conflict log events retained request, trace, span and error
  type without payloads or titles. Observability validation, seven tooling
  cases and 61 context, lifecycle, recovery and observability unit cases
  PASS. 23 bootstrap cases PASS separately. No live alert delivery drill,
  complete secret scan or data-bearing restore. Leave external configuration
  and recovery exercises for separate review.
- **Dependencies, high priority.** [Default-branch alerts](https://github.com/MattiaRubino/dante/security/dependabot)
  at review time numbered 120 open, including two critical, 57 high,
  46 medium and 15 low. The candidate locks also contain `certifi`
  2026.7.22 and `shell-quote` 1.10.0 from the critical reports. Check
  applicability and upgrade paths separately. No dependency change or
  claim of exploitability. Backend lock consistency PASS.
- **Cleanup, medium.** One first-run disposable stack remained after test
  exit. Removed only that run's database. Older exited containers left
  untouched. Playwright allowed 10 s for a shutdown sequence with up to
  22 s of explicit waits before database removal. Allow 30 s. The exact
  cause of the earlier leftover remains unproven. Keep fixture and
  authenticated builds serial because both write `apps/web/dist`.
  Discarded an overlapping run and repeated the suites separately.

### Local validation

- PASS 18/18 authenticated Playwright cases, one worker, zero retries,
  including the new cross-engine checks and Chromium cases above.
  Separate overlapping run PASS 10/10 after increasing the shutdown
  allowance. Both lost-response cases passed on all three engines.
  Chromium also exercised 100 configured parts, recurring Session
  correction, replan and recorded series deletion. After exit, Docker
  listed zero containers for that run's unique control label.
  PASS 25/25 browser fixture cases across `draft-vault-new-stress`,
  `temporal-create-unified-ui` and `temporal-create`. The fixture server
  logs refused requests to the absent backend. Real writes are covered
  separately by the authenticated suite.
- PASS 32/32 PostgreSQL tests in recurring Event Create, series Life Area,
  scoped profile edits, existing Activity recurrence, Session runtime
  and Event profile editing. Earlier auth lifecycle, account context and
  recurring Event / Area integration run PASS 23/23 with overlapping tests.
- PASS 1271/1271 Vitest cases in Access, Home, Temporal and Temporal Create.
  Scoped Ruff, mypy (524 files), scoped ESLint, web typecheck, formatting,
  architecture, test naming and registry integrity PASS. 552 registered
  and discovered files, 486 still UNREVIEWED. These are structural checks.

### B15.3 bounded closure

The owner moved on after the clean repeat at `104bbfcb9`. Six journeys
PASS. Home readiness median 231.5 ms, p95 799 ms over 83/85 visits.
Two Event visits remain unmeasured. Whole Activity series DELETE HTTP
2399 ms. Preserve the observed limits. Revisit Activity Edit (359.4 ms
median, five observations, three recurrence-origin calls per edit),
Move (453 ms including 243 ms Session impact), complex series, dense
calendars and longer runs when reviewing further techniques.

## B15.3.3 Activity series deletion

**2026-12-16, A16 / F04. Keep the bounded change for review.** On
`feature/timeline-temporal-operational` the whole Activity series DELETE
fell from 12625 to 2241 ms in Chromium. This measures the request,
excluding preview and subsequent reload. Review residual risks with
the owner before closing B15.3.

[Revision 197](../../apps/backend/migrations/versions/20261216_197_activity_series_deletion.py)
amortizes FK discovery, address promotion, temporary tables and deletion
ordering across independent leaf Activities in the same transaction.
There is no persistent metadata cache. Existing ownership, source lock,
freshness check, serializable retry and Routine removal still surround
the operation. Root selection includes creation receipts and bindings.
A single execution subject or decomposition edge keeps the entire series
on ordered tree deletion, including depth and shared-child checks. Keep
that cost for complex cases. No UX, contract, new privilege or Event change.
If equivalence fails, restore the previous function bodies by forward
migration. Never edit an applied revision.

### Identical populated graphs

Disposable PostgreSQL 18.6, one owner per size, no competing writer.
First prototype at 196 with temporary function replacements in a scratch DB
only, 10 and 100 roots. Compare counts and retained row digests after
each rolled-back deletion. At 100, 5968 → 462 ms with 2921 rows removed.
Then run the actual upgrade at `4cb74dbeb` on separate fresh databases.
Use the [daily Rome fixture](../../apps/backend/tests/integration/temporal/test_temporal_hard_deletion.py)
from 6 October 2026, 45 minutes and one untimed planned part. Checkpoint
50 dates at a time. Preview once. Run the runtime command at serializable
isolation, count calls with transaction-local statistics, read the remaining
rows, roll back and verify the same preview. Upgrade from 196 to 197
and repeat on the same IDs. Final column times a separate committing API
call with independent Occurrence readback.

| Activities | DELETE ms 196 → 197 | Lifecycle calls | Lifecycle ms | Fingerprint ms | Rows removed both | Committed ms 197 |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 100 | 6077 → 473 | 100 → 1 | 5648 → 170 | 271 → 258 | 2921 | 502 |
| 200 | 12119 → 851 | 200 → 1 | 11331 → 280 | 516 → 522 | 5823 | 862 |

All 249 application tables matched per size by count and sorted row
digests, excluding Alembic bookkeeping. One pair per size, 196 first.
The impact check now accounts for much of the remaining cost. Preserve it.
The permanent upgrade regression also compares full rows across three
series, two owners, the Rome clock change, Objective, Reality policy
and an optional independent child. It checks refusal after a stale
preview, foreign access, replay, checkpoint and persistence. The open
Session case confirms both scopes, including confirmation on another sibling.

### Browser comparison on clean commits

Run `python3 tooling/testing/run_timeline_baseline.py` in WSL with Docker,
PostgreSQL 18.6, Chromium production build, one worker, Europe/Rome,
1280×720. Both measured runs **PASS 6/6**, clean unchanged Git fingerprints.
Local reports under `temp/timeline-baseline.<id>/TIMELINE_BASELINE.json`.

| Run | Commit / tree | Report id / SHA-256 |
| --- | --- | --- |
| Control | `bc3af0b3e32e4ecb650b043841da2a95128784c2` / `a29347ee67c5f0dea6a34eb7e24329697435ce7e` | `5wp2uut2` / `731657acf8fb6021d3049b176d72dca29190d45175381dbaf354af59d6135a51` |
| Candidate | `4cb74dbebe0819810ed215630bab4b546245bfe0` / `389ac284f2cdf127880b60e85f6abe6630775e0e` | `8z1xg4sh` / `4cdfa6a71df4166fa39e6a0e8177d3633bc8dc1ad22c96bb118bf7681cd23d9a` |

Earlier control `5nypa3qq` **FAIL** on OBJ-12. Studio seconds stayed
empty instead of 34. A clean rerun on unchanged code succeeded. Keep
that intermittent failure visible. No assertion, timeout or retry changed.

| Home ready DOM, measured / visits | Control median / p95 ms | Candidate median / p95 ms |
| --- | ---: | ---: |
| Move 3/3 | 179 / 493 | 199 / 504 |
| OBJ-08 3/3 | 194 / 231 | 194 / 221 |
| OBJ-12 2/2 | 216 / 253 | 200 / 220 |
| 100 parts 15/15 | 207 / 275 | 217 / 292 |
| P2-A01 30/30 | 281 / 874 | 264 / 937 |
| P2-E01 30/32 | 265 / 853 | 228 / 793 |
| Combined 83/85 | 234 / 853 | 224 / 793 |

| Other observations, ms | Control | Candidate |
| --- | ---: | ---: |
| First (6) / subsequent (77) ready medians | 253 / 232 | 238 / 223 |
| Day header (4), direct (17) and rail (3) Inspector medians | 25 / 24 / 43 | 28 / 24 / 37 |
| Create close (17) median / p95 | 104 / 461 | 106 / 419 |
| Activity Edit (5) median / max | 389 / 896 | 352 / 1002 |
| Event Edit (5) median / max | 184 / 213 | 154 / 202 |
| Move, Start, Pause, Resume (1 each) | 311 / 67 / 96 / 116 | 373 / 61 / 106 / 102 |
| Objective confirmation DOM (6) median | 96 | 114 |
| Series acceptance HTTP (6) median / p95 | 762 / 825 | 776 / 840 |
| Activity instance / series DELETE HTTP (1 each) | 164 / 12625 | 132 / 2241 |
| Event instance / series DELETE HTTP (1 each) | 59 / 225 | 57 / 213 |

The journeys check visible content and reload separately from header
timing. Both miss two Event Home samples. Activity Edit maximum, Move,
Pause and Objective observations increased. Single observations cannot
establish a trend. Checkpoint/window attempts varied from 179/215 to
174/211. Server series duration and rows from `local-console.log`
were 12616 ms / 8695 rows then 2233 ms / 8691 rows for Activity,
215 ms / 2824 rows then 205 ms / 2666 rows for Event. Use the fixed
graphs above for equivalence. No general load or lock-wait claim.

### Focused acceptance on 4cb74dbeb

- **PASS** naming (550), registry integrity (552/552), Ruff check and
  format check on nine changed Python files. `uv run --locked mypy src tests tooling migrations/versions/20261216_197_activity_series_deletion.py`
  passed on 525 files in `apps/backend`. An earlier path-only invocation
  missed the source package and reported untyped imports.
- **PASS** disposable refusal probes at both 196 and 197. Introduce a
  synthetic pair of cyclic child tables referencing the last sorted Activity
  in an otherwise independent series of three. Separately detach a child
  of that last Activity and attach it elsewhere, retaining the old relation.
  SQLSTATE 23514, respectively `activity_lifecycle_unsupported_cycle`
  and `activity_lifecycle_external_child`, HTTP handler 409 both times.
  Identical full table digests and preview after rollback, including
  earlier siblings. Local scripts under `temp/series_197_{confirm,guards}.py`.
- **PASS 81/81** in 215.61 s, real PostgreSQL. From `apps/backend`
  run `uv run --locked pytest --no-cov -q --tb=short` with the seven
  changed migration and catalog modules and the four Temporal modules
  `test_temporal_hard_deletion.py`, `test_activity_inspector.py`,
  `test_activity_replan.py`, `test_activity_child_relation_and_schedule_containment.py`.
- **PASS 8/8** authenticated Playwright, one worker, zero retries,
  `--config playwright.auth.config.ts`, output `temp/series-deletion-197`.
  Recorded recurrence and live neighbor on Chromium, Firefox and WebKit.
  Chromium also covered cancelling then confirming hard deletion,
  V2-OBJ-18/19 and both recurring instance-only Edit and delete journeys.
- **NOT_RUN** full 27-group qualification on one candidate (B15.5),
  production upgrade, long-duration and large mixed calendars. Retain the
  [previous read limits](#b1533-postgresql-read-comparison) and operational
  follow-up in B15.4. No protected-main integration.

## B15.3.3 PostgreSQL read comparison

2026-12-16 on `feature/timeline-temporal-operational`. Keep the
[transaction-local read policy](../../apps/backend/src/dante/modules/temporal/home_read_plan.py).
The report below covers A02, A03, A16 and A23. Review the remaining
series deletion cost and workload limits before closing B15.3.

### Attribution and decision

The scheduled projection can spend most of a request compiling a plan.
An intermediate `pg_stat_statements` sample on the control showed 174.1 s
of JIT phase counters across 244 calls with 194.3 s of execution. This is
a diagnostic signal. Phase counters need not be additive and outer
function scans can hide nested work. In a separate empty-calendar
`EXPLAIN (ANALYZE, BUFFERS, WAL, FORMAT JSON)`, a one-day scheduled
window estimated 429 rows and returned zero. Planning took 1.5 ms.
Execution took 582.8 ms including 582.3 ms of JIT. With JIT off it took
0.4 ms after 1.8 ms of planning, with 12 shared hits in both plans.

**Research F03 DB-01/05/06/07 and F08 DB-12.** Apply `SET LOCAL jit = off`
only inside the existing read transactions for the Timeline window,
Session panel, resolution queue and Activity edit snapshot. This costs
one additional command per transaction. Keep the two window projections,
role checks, Session provenance, retirement, placement locks, revision
and permission rules intact. The query text, write paths, schema, API,
pool and server defaults are unchanged. Retain the panel timeout.
A planner change or much larger result sets can change the trade-off.
Recheck on upgrades. To reverse, remove the four calls and helper,
re-evaluate their regression and rerun the comparison. No migration needed.

**Controlled SQL.** On disposable PostgreSQL 18.6 at `20261213_196`,
use the application runtime role and the four actual SQL expressions.
Create 1, 100, then 1,000 self-owned Activities, each with a one-hour
absolute placement starting at 09:00 UTC, one untimed planned
Session named Ripasso and live capture. Distribute start dates by index
modulo 62 days back from 2026-10-25 in Europe/Rome. Use the same actor
and rows for each pair. Alternate on/off/off/on/on/off across separate
pools, compare complete sorted result rows in each pair and inspect
the first plan per mode. All compared rows matched. Times below are
medians of three executions per setting in ms, excluding the setting
command and EXPLAIN. The browser comparison includes that overhead.

| Projection | 100 Activities, on → off | 1,000 Activities, on → off | Rows at 1,000 |
| --- | ---: | ---: | ---: |
| Scheduled, one day | 574.4 → 10.4 | 868.9 → 267.1 | 17 |
| Scheduled, 62 days | 590.8 → 10.7 | 862.5 → 265.8 | 1,000 |
| Panel inputs | 417.2 → 5.6 | 483.3 → 127.3 | 1,000 |
| Unstarted inputs | 375.0 → 6.7 | 496.8 → 140.1 | 1,000 |
| One Activity snapshot | 34.1 → 2.4 | 37.0 → 3.3 | 1 |

At 1,000, both schedule ranges reached 1,000 loops and 126,688 shared
hits. Both returned the correct distinct sets. The narrower rail lookup
avoids unrelated results, but most underlying work remains. Panel and
unstarted reads used 47,936 and 51,936 shared hits respectively.
No temporary writes or WAL bytes in these plans. Before adding indexes,
isolate early date filtering and batched role resolution against equivalent
owner, DST, override and multi-interval data. No new read model or cache.

### Pool pressure and cancellation

**F06 NET-06 and F07 OBS-01.** Local diagnostic outside the browser runs.
Use the control backend exported from Git and the candidate checkout,
a fresh migrated database per run, two runtime connections with no
overflow, two owners with 100 Activities each and a 62-day request.
Call `get_timeline_window` with prebuilt owner context, verify exact
Activity IDs and no-store, then serialize via `model_dump_json`. Warm
with two simultaneous calls, run four serial requests, three bursts of
eight, then two serial calls. All returned the expected 100 items and
44,211 characters with no cross-owner rows.

| Measurement | Control | Candidate |
| --- | ---: | ---: |
| Serial total median, before / after bursts, ms | 572.0 / 600.6 | 16.9 / 16.8 |
| Burst total median / p95, ms (24) | 1586.3 / 2546.5 | 45.5 / 73.1 |
| Entry to pool checkout median / p95, ms | 915.4 / 1960.7 | 27.8 / 54.2 |
| Cursor time median / p95, ms | 596.4 / 735.1 | 14.7 / 17.1 |
| Remaining application and transaction median, ms | 2.1 | 2.2 |
| JSON median, ms | 0.18 | 0.17 |
| Burst requests per second | 3.3 | 106.8 |

Checkout includes scheduling and pre-ping. Cursor time includes driver
and local transport. Residual time includes mapping and commit. These
are separate medians. HTTP, authentication and network shaping were
outside this probe. With both connections deliberately held, cancelling a
queued caller after 75 ms left no checkout leak. The next request returned
correctly in 597.7 / 17.3 ms. Zero checked-out connections after each
group. Short process peak RSS changed from 186,368 to 186,528 KiB and
181,896 to 182,216 KiB respectively. These short bursts cannot predict
long-term production capacity.

### Matched browser runs

Control `1e3fb75cec0b40d2bf92e421b5fdfe0ef7ec4d64`, tree
`6838b97832733b429e5c4ea771f0e5a18ce11e64`. Both candidates
`4df4af835430f75d3d2b032f118688ad6086d45e`, tree
`0ffaae0ede41fd645ef80c32c706398c1b3e1644`. All clean before and
after, empty local delta. Ran `python3 tooling/testing/run_timeline_baseline.py`
from the root on WSL2. Same [six journeys](timeline-temporal-operational-roadmap.md#reproduce-the-timeline-measurements),
schema 2, production Vite, Chromium 1280 × 720, Europe/Rome, one worker
without retries, disposable PG 18.6 and [frontend comparison environment](#b1532-browser-work-and-confirmed-placement).
All passed 6/6. Local ignored reports under
`temp/timeline-baseline.<id>/TIMELINE_BASELINE.json`.

| ID | Elapsed | SHA-256 |
| --- | ---: | --- |
| `fesby_87` | 219.28 s | `f7577151caaa044549037d870c78c6deaeb6bf4ddb099d2a167c8e7afc66ff4b` |
| `d_c50c5g` | 124.41 s | `19867dba78f52c2bddb7c47047c238a7cfefbde3920aae37836ca0b4182d809c` |
| `kfs9315b` | 127.05 s | `cf1574608a40d429db3df9fa3f5beab7e3551002d7612565b179c24c069ea2a6` |

Home ready in ms, **median / nearest-rank p95** per journey. Small
samples describe those visits only. The previous historical baseline
`bd3515e9f` had 82/85 observations and 1678 / 2491 ms. The immediate
control is the comparison for this intervention.

| Journey (ready / documents) | Control | Candidate | Repeat |
| --- | ---: | ---: | ---: |
| Move (3/3) | 756 / 1396 | 176 / 525 | 161 / 509 |
| OBJ-08 (3/3) | 812 / 815 | 197 / 223 | 191 / 267 |
| OBJ-12 (2/2) | 807 / 831 | 216 / 242 | 202 / 229 |
| 100 parts (15/15) | 936 / 1096 | 210 / 302 | 210 / 246 |
| P2-A01 (30/30) | 1190 / 1762 | 262 / 937 | 246 / 877 |
| P2-E01 (30/32) | 1058 / 1541 | 230 / 789 | 241 / 810 |
| All (83/85) | 1045.3 / 1616.1 | 225.4 / 789.4 | 227.6 / 810.4 |

Other markers in ms. First means first visit per case. Subsequent visits
include reloads. A day header alone does not establish day content. Keep
the separate persistence and reload assertions. Frame markers are estimates.

| Measurement | Control | Candidate | Repeat |
| --- | ---: | ---: | ---: |
| First (6) / subsequent (77) ready medians | 874.8 / 1061.7 | 241.9 / 221.2 | 237.6 / 226.3 |
| Ready frame count, median / p95 | 82, 1064.9 / 1639.6 | 81, 244.2 / 806.1 | 82, 245.5 / 822.9 |
| Day header (4) / direct Inspector (17), medians | 28.4 / 25.3 | 26.9 / 23.9 | 24.9 / 23.7 |
| Rail Inspector DOM / frame (3), medians | 655.8 / 663.7 | 41.1 / 52.1 | 40.6 / 50.6 |
| Create close (17) median / p95 | 116 / 361.7 | 102.8 / 425 | 101.3 / 422.5 |
| Activity Edit (5) median / max | 389.3 / 404.1 | 337.5 / 1033.7 | 363.9 / 886.1 |
| Event Edit (5) median / max | 156 / 199.2 | 187.5 / 231.4 | 182.7 / 238 |
| Move (1), PUT complete / fresh window / DOM / frame | 183.6 / 841.5 / 853.7 / 860 | 231.2 / 325.3 / 356.4 / 361.2 | 200.3 / 269.4 / 289.8 / 301.3 |
| Start / Pause / Resume DOM (1 each) | 70.1 / 88.3 / 83.6 | 63.3 / 99.1 / 103.5 | 66 / 101.2 / 102.5 |
| Confirm Objective (6) HTTP duration / DOM median | 27.9 / 138.2 | 21.8 / 120.2 | 20.2 / 115.2 |
| Series acceptance HTTP median / p95 (6) | 794.5 / 913 | 764.3 / 832.3 | 777.5 / 786.8 |
| Whole Activity / Event series DELETE HTTP (1 each) | 13404 / 266 | 13103 / 220 | 12524 / 224 |

Create close has only six frame markers per run. Each run missed two
P2-E01 ready markers. Edit tails, Event Edit median, Pause and Resume
and the Create tail warrant follow-up. Do not claim a uniform speedup.
The fresh window after movement arrived sooner despite a slower PUT.
The same browser steps started 200 / 173 / 173 checkpoints and 248 /
212 / 211 windows. Timing changes which requests finish before navigation.
Deleted row counts differed (Activity 9201 / 8691 / 8695, Event 3156 /
2706 / 2780). The tests checked the selected instances, neighbors, series
and no resurrection. Use the separate
fixed-graph comparison below to assess deletion.

| Resource | Control | Candidate | Repeat |
| --- | ---: | ---: | ---: |
| Temporal attempts / failed or unfinished / explicitly failed | 6102 / 1373 / 117 | 6172 / 1142 / 59 | 6156 / 1125 / 45 |
| Observed bytes | 8742961 | 8731779 | 8762019 |
| Window GET 200, n and median / p95 ms | 117, 852 / 1489 | 161, 65 / 397 | 156, 65 / 433 |
| Panel GET 200, n and median / p95 ms | 96, 456 / 1171 | 115, 59 / 494 | 115, 61 / 453 |
| Queue GET 200, n and median / p95 ms | 97, 497 / 1396 | 107, 75 / 493 | 105, 75 / 425 |
| Snapshot GET 200, n and median / p95 ms | 200, 228 / 354 | 202, 165 / 303 | 197, 167 / 273 |
| Scheduled window calls / SQL seconds | 259 / 210.48 | 237 / 16.30 | 237 / 17.68 |
| Unstarted calls / SQL seconds | 149 / 69.61 | 159 / 20.22 | 160 / 19.56 |
| Panel inputs calls / SQL seconds | 137 / 65.72 | 158 / 18.74 | 158 / 19.01 |
| Expected window calls / SQL seconds | 259 / 1.61 | 237 / 2.61 | 237 / 2.80 |
| Total SQL calls / seconds | 110828 / 427.9 | 107302 / 131.4 | 107614 / 135.8 |

SQL counters include concurrent execution, setup and verification.
Their totals cannot be equated to page wait. Expected-window time rose.
Some read families ran more often. Each run recorded 24 HTTP 404s.
Failed or unfinished includes explicit failures. Transport interruptions
are not necessarily server refusals. The control tail overlapped the
start of an isolated diagnostic. Use the fixed-data probes for attribution.

### Whole-series cost and safety

**A16, F04 DB-02/03.** Separate disposable database and runtime role.
Enable function statistics on this fixture only. Create the daily Rome
Routine from the existing hard-deletion test, 45 minutes per occurrence,
one untimed part. A single 100-day checkpoint was rejected by the
62-date bound. Use two consecutive 50-day checkpoints for 100 instances.
Preview one owned series. Run the same serialized delete under EXPLAIN
with JIT on and off, rolling back after each and verifying the original
occurrence count and fingerprint. Finally issue the real command and
confirm removal by independent readback.

| Instances | JIT on / off, ms | Lifecycle graph calls and total, JIT on | Shared hits / WAL bytes, JIT on | Committed ms / rows |
| --- | ---: | ---: | ---: | ---: |
| 10 | 672.0 / 613.2 | 10 · 577 ms | 246,673 / 348,450 | 653 / 310 |
| 100 | 6181.6 / 6178.9 | 100 · 5735 ms | 2,401,455 / 3,245,719 | 6159 / 2,921 |

No competing writer was needed to reproduce the cost. The 100-instance
fingerprint took 272 ms with JIT and 9 ms without it, but total deletion
time barely changed. Keep the write path unchanged. Repeated traversal of
foreign keys, address promotion and deletion ordering inside
`delete_self_activity_lifecycle_graph` dominates. The aggregate counters
cannot establish individual lock waits. Do not remove the source lock,
fresh fingerprint, shared-child and depth guards or serializable boundary.

For a separate forward revision, first compare a prototype that reuses
dependency metadata inside one transaction with the current per-root
algorithm. Require the exact same deleted and retained graph, including
cross-owner rejection, cycles, shared children, first Event binding,
stale confirmations, rollback, concurrent checkpoints and no resurrection.
Batching destructive operations without this proof is out of this read change.

### Regression evidence and limits

The [PostgreSQL regression](../../apps/backend/tests/integration/temporal/test_home_read_transactions.py)
observed JIT on during both control window queries and failed as intended.
On the changed code all four paths used the local setting. A subsequent
transaction on the same backend saw the original value after normal
completion, foreign-owner refusal and a real SQL error with rollback.
The other owner saw no placement and received 404 for the snapshot.
The focused backend selection passed 87/87, including recurrence, DST,
Session provenance, idempotency, Undo, shared state and concurrent deletion.
Scoped Ruff, formatting and mypy passed on six Python files.

The first additional authenticated selection at `4df4af835` passed
10/13. Two tests queried for a physical Activity after early readiness
while the priority checkpoint was outstanding. In the third, a second
tab could refresh its Area order before submitting a stale change.
Test-only revision `7224278016bb16139372426de4a3cb95deb45b98` waits for the
new document's real priority response before the independent one-day
read and holds the outgoing second-tab PUT until the first is accepted.
Still require exactly one physical interval, an actual 409 and canonical
readback. No synthetic replies, retries or product delay. The three
focused cases passed 3/3 in Chromium. Web typecheck, scoped ESLint and
Prettier, naming (550) and registry (552/552, 486 UNREVIEWED) passed.
The expanded authenticated selection passed 21/21 in 2.5 minutes,
including both checkpoint and color/reorder journeys in Chromium,
Firefox and WebKit. It also covers delayed delivery, real lost-response
retry, stale corrections, homonymous owners, multiple intervals, the
repeated hour, recurring facts and deletion in Chromium.

Reproduce from the root with Docker available.

```sh
(cd apps/backend && uv run --locked pytest -q --no-cov --tb=short tests/test_temporal_timeline.py tests/test_session_panel.py tests/integration/temporal/test_home_read_transactions.py tests/integration/temporal/test_session_panel.py tests/integration/temporal/test_home_resolution_queue.py tests/integration/temporal/test_activity_edit_snapshot.py tests/integration/temporal/test_schedule_create.py tests/integration/temporal/test_schedule_forms_precision_dst.py tests/integration/temporal/test_schedule_revision.py tests/integration/temporal/test_schedule_unschedule_undo.py tests/integration/temporal/test_occurrence_schedule.py tests/integration/temporal/test_recurring_event_create.py tests/integration/temporal/test_recurring_series_life_area.py tests/integration/temporal/test_recurring_profile_scoped_edit.py tests/integration/temporal/test_temporal_hard_deletion.py)
pnpm --filter @dante/web exec playwright test --config playwright.auth.config.ts --workers 1 --retries 0 --output ../../temp/backend-home-final --grep "Home reuses the early window|Activity Edit keeps Timeline|^chromium .*(temporal-home-read-consistency|V2-OBJ-06 |V2-OBJ-15 |Activity Edit replans concluded|Deleting a recorded recurrence occurrence|V2-OBJ-09 |V2-OBJ-13 |All-day independent recordings|Invalid recording never writes|Live main on a past plan|Two tabs cannot overwrite|Recurring instance recording|unschedule → Undo|Live main keeps Review empty)"
```

**Review boundary.** Keep the scoped read change and the tests. The
10,000-item step, multiple 730-occurrence sources, long soaks, shaped
WAN traffic, independent lock-wait attribution and a combined stress
matrix remain unverified. Local diagnostic scripts and raw reports stay
under ignored `temp/`. Review the next A16 experiment and residual
latency with the owner before closing B15.3. Keep mounted Auth changes
and unknown-commit recovery in B15.4, full 27-group qualification and API
regeneration in B15.5, and protected-main integration in B15.6.

## B15.3.2 browser work and confirmed placement

2026-12-16 on `feature/timeline-temporal-operational`. Clean control
`c45e2efe5458f08eddb19825b8131e9bdc82e4cd` (tree
`fad7944785f711bbadfde303785e1f5e60d9204c`), card and Inspector reads
`b338b710d21055074c1ba0100231dce684e2a00d` (tree
`66815f3f41840a8c1aa88661e9bf0e3264a5f3a8`), then layout and offsets
`21aa0b1715a8a344a75c1acf4b5d8f19ccfc8b52` (tree
`461001c14d1027b21cfb2dbfc94b7429ca8f04a7`). Same clean tree before
and after each run. Ran `python3 tooling/testing/run_timeline_baseline.py`
from the root for each revision. Same [six journeys and fixtures](timeline-temporal-operational-roadmap.md#reproduce-the-timeline-measurements)
and schema 2 observer as the [previous verification](#b1531-verification-after-the-start-change).
WSL2, Docker 29.8.2, disposable PostgreSQL 18.6, production Vite, Node
24.19.0, pnpm 11.22.0, Playwright 1.62.1, Chromium, Europe/Rome, one
worker, no retries. Each run passed 6/6. Local reports are ignored under
`temp/timeline-baseline.<id>/TIMELINE_BASELINE.json`.

| Run | ID | Seconds | Report SHA-256 |
| --- | --- | ---: | --- |
| Control | `4lpkojrl` | 216.81 | `6364ef2140ab4468c7ade476b15bae922bcf70cc6286ce1fc17fad0e03abc7da` |
| Reads | `x0f9q7s0` | 212.54 | `c5e7a2526faebf73761ef374cc27a5f2f17bb28d6148342f831e4e1234a5010a` |
| Reads + layout | `ad_ummdz` | 213.30 | `ee676b396c32df409bfdc5f8180fed677b4b8cc40c52c191dcb4e382dbcddffd` |

### Work and user-visible waits

Milliseconds from input to the existing DOM marker and subsequent frame
estimate, medians unless indicated. Home covers 85 documents, including
two without a ready marker. First and subsequent visits are per case.
A header selection alone cannot certify complete day content.

| Observation | Control | Reads | Reads + layout |
| --- | ---: | ---: | ---: |
| First contentful paint median / p95 (83) | 152 / 228 | 156 / 220 | 160 / 220 |
| Home ready median / p95 (83) | 1049.2 / 1563.8 | 1056.1 / 1571.1 | 1051.7 / 1623.9 |
| First (6) / subsequent (77) ready | 872.1 / 1063.5 | 854.9 / 1062.8 | 872.7 / 1067.8 |
| Home frame count, median / p95 | 80, 1050.8 / 1580.4 | 82, 1076.2 / 1597.3 | 81, 1065 / 1647 |
| Day header (4), DOM / frame | 27.5 / 46.5 | 28.6 / 46 | 30.1 / 46.4 |
| Direct Inspector (17), DOM / frame | 23.9 / 31.5 | 24 / 31.9 | 23.6 / 30.5 |
| Objectives Inspector (3), DOM / frame | 690.5 / 695.3 | 670 / 682.1 | 692.2 / 698.3 |
| Activity Edit (5), DOM / frame | 844.1 / 863.3 | 373.2 / 404.4 | 383.5 / 413 |
| Event Edit (5), DOM / frame | 144.5 / 167.7 | 135.8 / 155.1 | 154.3 / 181 |
| Confirm Objective (6), HTTP 200 / DOM / frame | 73 / 120.9 / 147.4 | 71.4 / 110.5 / 137.4 | 73.3 / 115.4 / 139.2 |
| Start (1), HTTP 201 / DOM | 43.4 / 73.8 | 44.8 / 68 | 40.7 / 66.3 |
| Pause / Resume (1 each), DOM | 90 / 87.3 | 93.9 / 83.7 | 95.5 / 84 |
| Move (1), HTTP 200 / window complete / DOM / frame | 221.4 / 960.1 / 972.9 / 990.6 | 192.6 / 874.2 / 886.6 / 905.9 | 201.5 / 904.3 / 916.9 / 934 |
| Activity / Event series DELETE (1 each), HTTP | 12792 / 241 | 12571 / 248 | 13262 / 256 |
| Long tasks, count / p95 ms | 22 / 126 | 19 / 87 | 22 / 83 |
| Temporal attempts / failed or unfinished / explicitly failed | 6493 / 1523 / 109 | 6097 / 1371 / 115 | 6143 / 1376 / 119 |
| Observed bytes / measured responses | 9270052 / 4969 | 8735188 / 4726 | 8800187 / 4767 |
| P2-A01 attempts / Session list starts | 2911 / 973 | 2491 / 973 | 2491 / 972 |
| P2-A01 snapshots / children / absence / profile starts | 302 / 314 / 243 / 21 | 154 / 166 / 126 / 14 | 154 / 166 / 126 / 14 |
| Move queue / Objective work starts | 5 / 5 | 4 / 4 | 4 / 4 |
| PostgreSQL calls / cumulative execution seconds | 113188 / 414.5 | 110709 / 413.5 | 111446 / 415.3 |

The two missed ready observations were in P2-E01 each time. Create-close
had 17 DOM observations per run and only 5, 6 and 5 frames respectively.
Interrupted samples remain missing. Failed or unfinished includes explicit
failures. Each run recorded 24 HTTP 404 responses. Window failures were
76, 76 and 74. Do not equate transport interruptions with HTTP refusals
or assume successful completion. SQL seconds include concurrent work,
setup and verification. The final P2-E01 document showed more nodes
(14,008 → 23,916) and sampled JS heap (61.2 → 87.2 MB) than control.
These end snapshots lack a common garbage collection point. Recheck
retention across repeated visits before drawing conclusions about leaks.

The Activity Edit marker fell on both candidates, with 364.8, 389.6,
383.5, 346.5 and 388.8 ms on the last run. One intermediate open still
took 844.1 ms. The final five fresh profiles took 213–249 ms and
occurrence previews took 16–20 ms. No long task started inside the
measured Edit intervals. A DOM marker cannot certify every secondary
field has loaded. Event Edit varied in the other direction. Home and
rail show no consistent latency gain. In the last run the rail window
alone took 611–754 ms. The first successful window request per document
had a median duration of 784.9, 800.7 and 802.4 ms (83 each), excluding
time before the request. The series deletion remains expensive.

### Which work changed

- **A03, A04, F02 NET-03.** In P2-A01 two interval cards for one
  recurring Activity started the same reads together. On control, 150
  snapshot, 157 child, 117 absence and 7 profile GETs followed the same
  resource in the same document within 30 ms. Both later runs
  recorded 2, 9, 0 and 0. This threshold diagnoses overlap only. The
  [card reader](../../apps/web/src/features/temporal/activity-card-reads.ts)
  shares only a resource, Activity and generation within one stream until
  the next microtask. Loss of the last reader aborts the request. Each
  subsequent invalidation can read again. Keep separate editor revisions,
  occurrence previews, policies, Session lists and checkpoints. Avoid a
  longer-lived cache or background prefetch (NET-07/08) with A15 open.
  A summary endpoint needs API and authorization evidence in B15.3.3.
- **Inspector, F02 NET-04.** The action toolbar supplies the display
  profile. Read-only entry keeps its own read and Edit rereads current
  values. A direct click already has its card. The Objectives rail uses
  the final occupied view date to read one day first, checking Schedule,
  subject kind and reference. A miss can still use the original 62-day
  range, at the cost of a second lookup. Abort and detached-opener checks
  guard both reads. Each successful OBJ-12 window returned 797 observed
  bytes even on control. The smaller requested range bounds unrelated
  dates on a hit. It does not establish a smaller payload or faster query
  on this single-item fixture. Keep fresh authorization and lookup.
- **Move, F02 NET-02.** Accepted replan already invalidates the rail.
  Removing the second notification reduced refreshes for move plus Undo
  from four to two in the regression. Both checkpoints and the canonical
  window remain. Keep confirmation and refusal semantics. No optimistic
  placement, new retry identity or visual change. The wait after the PUT
  tracks window completion much more closely than paint work. Separate
  server execution, queueing and transport in B15.3.3.
- **Live updates, F05 FE-05.** The running Inspector summary ticks
  locally each second and stops on pause. Session Objective time has
  a separate live-attempt subscriber. The surface updates its reality
  clock every 15 s with open visuals and 60 s otherwise. Commands refresh
  the Session list and dependent controls, and confirming an Objective
  triggers draft, confirm and reconciliation reads. Those paths have
  different ownership. No evidence here supports merging timers, moving
  work to a worker, changing CSS containment or widening virtualization.
  The observer has no per-React-commit timings or precise paint timestamp.

### Dense layout and date labels

Compared the exported functions in headless Playwright Chromium on
`b338b710d` and the working sources committed as `21aa0b171`. Loaded the
same TypeScript functions with types stripped in an isolated page.
These are synthetic function timings, separate from authenticated visits.

- **A12, F05 FE-01.** Pre-index first group ranks and stamp occupied
  lanes during the scan for the group boundary. This removes a scan per
  attempted lane. One dense cluster still takes quadratic work. With
  string IDs 0–299, one group and intervals [30, 90), the median of 11
  calls after two warmups fell from 13.3 to 0.3 ms. With eight groups
  (index modulo 8), starts at twice the index modulo 100 and duration
  60, it fell from 4.0 to 0.4 ms. Disjoint two-minute cards three minutes
  apart were below timer resolution. Ordered maps matched on 500 additional
  seeded cases (23,992 cards, seed 1532), including ties, missing groups
  and duplicate group ranks. The committed test guards a 150-card cluster,
  a bridging card, endpoint reuse, order reversal and a new cluster.
- **A11, F05 FE-10.** Walk all 420 browser zones for each date from
  2026-03-01 through 03-16. Retained labels fell from 6,720 to 840 with
  identical output (SHA-256 of pipe-joined labels
  `3f5e12c6453ef0b40d5a8b961d68b69e1000854ace448926e899056d5b1c561f`).
  Retain two dates in insertion order, each capped at the menu length.
  A third date can require recomputation. Avoid retaining one formatter
  per zone. This bounds entries, without claiming a heap or CPU gain.
  Noon-UTC display labels preserve fractional offsets and both Rome
  transitions. The [time contract](../product/temporal/timezone-and-time-editing.md)
  still distinguishes instants from labels. Spring gaps and autumn folds
  have editor coverage. Exact 23/25-hour ruler geometry and separate
  repeated-hour lanes remain open.

### B15.3.2 regression evidence

On the measured sources, Web typecheck, scoped ESLint and Prettier,
architecture (1,390 modules, 4,168 dependencies), filename check (549)
and registry integrity (551/551, 486 still UNREVIEWED) passed. The
first timezone test wrapped the native constructor and triggered its
fallback. Observing `formatToParts` instead preserved real offsets.
The rerun of Home, Temporal and Temporal Create passed 1,214 tests in
148 files. Coverage includes failure, unmount, new invalidation, stale
subject rejection, independent Edit revision and move/Undo notification
counts. Registry purpose and invariant updates keep existing statuses.

On `21aa0b171` the Chromium production build passed 19/19 selected
authenticated regressions with disposable PostgreSQL in 4.9 minutes.
These include delayed reads, stale concurrent corrections, lost-response
retry, same-title Activity and Event, Objective confirmation and deletion,
100 parts, running and paused clocks, repeated Rome hour, staged removal,
recurring edits, replan and reload. Keep these separate from timed runs.

**A28/A30, mobile header.** Initially the Timeline fixture passed 33/34.
The original header case also failed on an isolated Web export of
`c45e2efe5`. At 390 × 900 the header was below the fold. After scrolling
to the row the primary track had zero width. The current-time and view
buttons failed center hit testing and the planning control extended to
x=420. The strengthened test failed on those three controls before CSS
changes. It now scrolls vertically to the entire header, verifies complete
visibility of both 44 px targets with 21 px icons, and checks horizontal
bounds and center hits without panning to individual actions.

At `a629131bdc66fac9c6a7bb424802f156d67f7890` the existing mobile rule lets
the same control groups wrap at their intrinsic widths. The week stays
below them. Chromium passed 34/34 Timeline fixtures including the bundle
check, drag, Undo, keyboard, focus, group alignment, scrolling, multi-zone
ruler and Inspector overflow. The Session panel passed 4/4 at 390 and
1440 px. The strengthened header case separately passed in Chromium,
Firefox and WebKit at both widths. The standalone Timeline fixture logged refused local API proxy
connections on port 8000. Use the authenticated run for persistence.
Typecheck, scoped lint, formatting, naming and integrity passed again.
The header correction is separate from the timed and authenticated runs
at 1280 px, outside the mobile rule. No claim of full resize, browser
or breakpoint coverage. Revert the isolated CSS if needed while retaining
the hit-test regression.

To reproduce from the repository root in WSL with Docker, run one
Playwright command at a time. The Timeline fixture also checks the test
bundle. The panel fixture uses its own development server.

```sh
pnpm --filter @dante/web exec vitest run src/features/home/ src/features/temporal/ src/features/temporal-create/ --maxWorkers=4
pnpm --filter @dante/web exec playwright test --config playwright.auth.config.ts --project chromium --workers 1 --retries 0 --output ../../temp/frontend-auth --grep "temporal-home-read-consistency|V2-OBJ-09 |V2-OBJ-12 |V2-OBJ-13 |Activity card move uses coordinated replan|All-day independent recordings|One hundred real configured parts|Invalid recording never writes|Main recording survives correction|Live main on a past plan|Two tabs cannot overwrite|Recurring instance recording|recurring Event: instance-only|recurring Activity: instance-only|unschedule → Undo|Live main keeps Review empty"
pnpm --filter @dante/web exec playwright test --config playwright.config.ts --workers 1 --retries 0 --output ../../temp/frontend-layout-reflow timeline-controls.spec.ts timeline-hardening.spec.ts timeline-interactions.spec.ts
pnpm --filter @dante/web exec playwright test --config playwright.session-panel.config.ts --output ../../temp/frontend-panel-reflow
pnpm --filter @dante/web exec playwright test --config playwright.config.ts --workers 1 --retries 0 --output ../../temp/frontend-header-browsers --browser all timeline-controls.spec.ts:195
```

**Decision and reversal.** Keep the demonstrated reductions in card
requests, lane scans and retained labels. Keep the typed rail guard.
Revisit the narrow lookup on dense calendars and moved work in B15.3.3.
If misses outweigh avoided reads, restore the single wider request
while retaining the typed guard. The independent layout and read commits
can be reversed separately with their registry changes, then retest
the same journeys. No migration, API change or new dependency is involved.

**Next.** B15.3.2 closes for these measured paths. Attribute the
remaining scheduled-window, Session and deletion costs in
[B15.3.3](timeline-temporal-operational-roadmap.md#b1533--backend-postgresql-and-end-to-end-performance).
Keep A15 and unknown-commit recovery in B15.4. The full 27-group gate,
broader browser matrix and same-candidate qualification remain in B15.5.
No protected-main integration or release claim.

## B15.3.1 verification after the Start change

2026-12-16 · `feature/timeline-temporal-operational`. Two independent WSL2
runs of `python3 tooling/testing/run_timeline_baseline.py` started and
finished clean at `922af95a19eae391979a9e95572fbedfa127117d`, tree
`08ce01535c87f1a08f99649cc3297e4d5e1fcc2e`. Both include `da323ec92`
and precede the new browser tests and additional synthetic accounts.
Same six schema 2 journeys, production Vite, Node 24.19.0, pnpm 11.22.0,
Playwright 1.62.1, Chromium, one worker, Europe/Rome, Docker 29.8.2 and
disposable PostgreSQL 18.6. Both passed 6/6 without retries. The local
reports under `temp/` are ignored. Retain the following identifiers for
comparison with the [earlier runs](#b1531-repeatability-and-session-verification).

| Report directory | Elapsed | SHA-256 of TIMELINE_BASELINE.json |
| --- | ---: | --- |
| `timeline-baseline.udgacmm6` | 228.92 s | `d191509a3f7c1e5b942343759b72b4e91a2fa4351f6b11fab2c2f794f3656dfe` |
| `timeline-baseline.atuoj82_` | 230.68 s | `7d3ca09ef51932bad34fbda7f89fc282531fda2d6402d87b5cb2efb34f4f4b91` |

### Start, list delivery and confirmation

In OBJ-08 each column is **one** observation in ms from the Avvia input.
The command completed with HTTP 201. The next frame is an estimate,
and list completion is measured on the network timeline.

| Marker | First | Repeat |
| --- | ---: | ---: |
| Accepted Start response complete | 40.7 | 43.2 |
| Pausa in DOM | 70.1 | 68.1 |
| First subsequent Session list complete | 71.7 | 87.8 |
| Pausa frame marker | 79.2 | 77.1 |
| Pause to Resume control, from Pause input | 96.3 | 104.0 |
| Resume to Pause control, from Resume input | 88.6 | 89.8 |

Pausa appeared after acceptance and before the first list completed in
both runs. The first margin was only 1.6 ms. The two pre-fix samples at
`be1e93196` were 191.9 and 170.9 ms. Use the delayed-delivery regression
below to establish ordering. These observations cannot establish a typical
latency or guarantee that a frame was painted before the first response.

### Work and remaining waits

Use the [original marker definitions](#what-became-visible). Times are
in ms unless marked otherwise. Percentiles use nearest rank.

| Measurement | First | Repeat |
| --- | ---: | ---: |
| Ready observations / documents | 83 / 85 | 83 / 85 |
| Ready median / p95 | 1,055.8 / 1,714.6 | 1,102.1 / 1,845.0 |
| First (6) / repeat (77) visit medians | 856.0 / 1,083.7 | 916.65 / 1,116.2 |
| Ready frame count and median / p95 | 81 · 1,079.8 / 1,739.6 | 82 · 1,121.35 / 1,874.1 |
| First successful window median / p95 | 1,045.38 / 1,675.09 | 1,072.26 / 1,794.13 |
| Documents starting all six organization GETs once within 25 ms / documents with organization traffic | 83 / 83 | 83 / 83 |
| Temporal attempts | 6,488 | 6,539 |
| Failed or unfinished / explicitly failed | 1,543 / 111 | 1,570 / 115 |
| Observed bytes / requests with byte counts | 9,250,830 / 4,944 | 9,367,600 / 4,969 |
| Window starts / explicitly failed / checkpoint starts | 249 / 78 / 201 | 246 / 76 / 200 |
| Activity Session list starts | 1,189 | 1,207 |
| P2-A01 / sessions-100 | 971 / 176 | 973 / 192 |
| Move / OBJ-08 / OBJ-12 / P2-E01 | 4 / 28 / 10 / 0 | 4 / 28 / 10 / 0 |
| Adjacent overlaps / with an intervening checkpoint start | 36 / 7 | 36 / 7 |
| Direct Inspector (17) / rail Inspector (3) medians | 26.1 / 719.3 | 24.7 / 703.5 |
| Keyboard move (1) / frame | 935.5 / 942.5 | 1,018.1 / 1,028.7 |
| PostgreSQL calls / cumulative execution, s | 113,290 / 441.57 | 114,434 / 454.74 |
| Scheduled window / unstarted queue / Session inputs, cumulative s | 215.88 / 71.33 / 66.49 | 219.03 / 75.77 / 68.47 |
| Whole Activity series DELETE, one request | 13,323.9 | 15,285.2 |

Both runs lack a measured first successful window on P2-E01 documents
24 and 29. sessions-100 has 13 create-close markers and only two frames
in each run. OBJ-12 also lacks its create-close frame on the repeat.
Each run includes 24 HTTP 404 responses (22 reminder and two reality-policy).
Missing byte counts are unknown. A failed or interrupted browser request
can still incur server work. Concurrent SQL times can exceed wall time.

The two runs total 2,396 Session list starts against 5,551 at `e9a269a20`
(56.8% fewer). The reader changes already accounted for most of this
difference before the Start change. Keep the accepted receipt, scoped
projection refresh and grouped Inspector reads. Preserve complete reads
after checkpoints and on unknown subjects. Overlap alone cannot prove
two reads share a revision, coverage and owner. Keep editor attempts,
occurrence overrides and dated panel inputs independent.

- Activity Edit samples were 390.3, 445.4, 889.3, 876.2, 888.1 (median
  876.2) and 866.4, 894.0, 887.4, 862.2, 881.4 (median 881.4).
- Event Edit samples were 191.4, 125.2, 124.2, 203.1, 145.5 (median
  145.5) and 185.8, 129.2, 326.3, 202.4, 217.5 (median 202.4).

The keyboard replan PUT finished with 200 at +205.7 and +196.8 ms
from input (104.5 and 110.9 ms request duration). The placement marker
followed 729.8 and 821.3 ms later. Both checkpoint requests started
within each gap. Isolate that work from rendering before changing
feedback or invalidation.

Home readiness has no clear additional gain over the reader candidate.
Profile Activity Edit, rail entry and confirmed movement in B15.3.2.
Separate SQL, locks, pool waits and transport in B15.3.3, including
the long series deletion. Preserve the same six journeys and keep any
new instrumentation matched on both sides.

### Home regression evidence

The [new T06 browser file](../../apps/web/e2e/auth/temporal-home-read-consistency.spec.ts)
uses four separate accounts per browser (531–542) on the authenticated
production build and disposable database. Test and harness revision
`e6b99b72aacc40b9b07c339d9e19186354cbf9fc` includes the spec, shared
setup helper, registry and seed count. Selected
regressions exercise these boundaries outside the benchmark.

- **A01.** Timeline and Cronologia share the Home organization generation.
  Cancel kept the original color. Save changed both, a stale second tab
  received 409 and reload retained the accepted color. The test removes
  the assignment, assigns a new Area, reorders, checks a stale reorder
  refusal and reloads. Existing series tests cover new recurring Area
  assignment and a local Event override with a distinct sibling.
- **A02.** In two uninterrupted visits with one visible card, the five-day
  checkpoint returned zero occurrences and zero replays. With no source,
  the early and final 43-day window GETs sufficed. With one source
  outside the priority dates, a priority GET also ran. The full checkpoint
  returned zero and four occurrences respectively. Both visits showed the
  card before the full checkpoint was released and included it in the final
  response. The recurring date was checked on reload. These counts come
  from actual checkpoint bodies and matching ranges. Leave ambiguous
  attempts in the timing reports unclassified.
- **A03/A04.** The test delays delivery of actual running lists after JSON
  parsing. Pause uses the accepted timing token before release. Late running
  data cannot displace Riprendi. Stop and reload preserve the linked
  Objective and pending sibling in Da registrare. Adjacent cases cover
  manual results, concurrent corrections, recording an occurrence without
  rewriting neighbors, live planning locks and move through Undo and reload.
  The P2-A01 benchmark covers a recurring Activity with two intervals
  and two planned Sessions.
- **A06.** The timed and all-day cards stay distinct. A → B → A → B
  closes and remounts the Inspector with B's policy pending and a late
  A list. Only B records the all-day Session. Reload leaves A eligible.
  Keep same-mounted identity reuse in component coverage. Changing the
  authenticated owner in place remains A15 in B15.4.

Run from the repository root in WSL with Docker running.

```bash
pnpm --filter @dante/web exec vitest run src/features/home/ src/features/temporal/ src/features/temporal-create/ --maxWorkers=4
pnpm --filter @dante/web exec playwright test --config playwright.auth.config.ts --workers 1 --retries 0 --output ../../temp/home-read-check-6 --grep "temporal-home-read-consistency|^chromium .*(V2-OBJ-09 |Two tabs cannot overwrite|Recurring instance recording|recurring Event: instance-only|recurring Activity: instance-only|unschedule → Undo|Live main keeps Review empty)"
pnpm --filter @dante/web typecheck
pnpm --filter @dante/web exec eslint e2e/auth/temporal-home-read-consistency.spec.ts e2e/auth/temporal-session-recording-support.ts
pnpm exec prettier --check apps/web/e2e/auth/temporal-home-read-consistency.spec.ts apps/web/e2e/auth/temporal-session-recording-support.ts
python3 tooling/check-test-file-names.py
python3 tooling/testing/verify_test_integrity.py
uv run --directory apps/backend --locked ruff check --config pyproject.toml ../../tooling/run-access-auth-stack.py
uv run --directory apps/backend --locked ruff format --check --config pyproject.toml ../../tooling/run-access-auth-stack.py
```

Vitest passed 1,206 tests in 148 files on the unchanged Web sources
during test development. The first Chromium selection passed 4/4.
In the first expanded run 10/11 passed. A held Playwright route could
already be handled when released (`temp/home-read-check-2`). The revised
probe restores the original JSON reader after the check and verifies
delivery of every held list. The expanded Chromium run then passed 11/11
(`temp/home-read-check-3`). On the first three-browser run, 9/12 passed.
WebKit could not click the nested Sessione input during setup in three
cases (`temp/home-read-check-4`). The visible label activates that same
control. The [shared helper](../../apps/web/e2e/auth/temporal-session-recording-support.ts)
now clicks it only when needed and asserts the resulting checked state
before setting linked goals. A local probe using the label passed 12/12
across the three browsers (`temp/home-read-check-5`).

The final selection passed 19/19 in 4.8 minutes without retries
(`temp/home-read-check-6`). It ran the four new tests in Chromium,
Firefox and WebKit and seven existing Chromium journeys. The run used
the test files and harness committed as `e6b99b72a`. Documentation was
being updated separately. The production sources were unchanged.
The Web typecheck, scoped ESLint and Prettier, 549 filename checks,
registry (551/551, 486 UNREVIEWED) and Ruff using the backend project
settings passed. Running Ruff from the root initially used different
source paths and formatting defaults.

An additional check outside the normal backend mypy targets remains red.
With `MYPYPATH` set to the absolute backend `src` directory,
`uv run --directory apps/backend --locked mypy ../../tooling/run-access-auth-stack.py`
reports five `attr-defined` errors on dynamically installed hooks. A
`--shadow-file` comparison against the same file at `922af95a1` reproduced
all five. Without that source path mypy also treats two local imports
as untyped. The seed change leaves those hooks untouched. Full
same-candidate qualification and API regeneration remain B15.5.

## B15.3.1 repeatability and Session verification

2026-12-16 · `feature/timeline-temporal-operational`. The two independent
owner reports numbered (2) and (3) both identify a clean `e9a269a20`
before and after the six journeys. Both reports predate the Session reader changes. The SHA-256 of
`TIMELINE_BASELINE(3).json` is
`cd2dc6327e1b7640828769a7ce9247ea72642e2422b0d73a4b1ef84499aca499`.

### Same code, two observations

Use the [same definitions](#b1531-owner-comparison). Preserve both reports,
including incomplete frames. Do not select only the faster run.

| Observation | First control | Repeat control |
| --- | ---: | ---: |
| Ready observations / documents | 83 / 85 | 83 / 85 |
| Ready median / p95, ms | 1,076.1 / 1,759.7 | 1,026.3 / 1,620.2 |
| Next frame count | 83 | 80 |
| First window success median / p95, ms | 1,022 / 1,688 | 1,002 / 1,557 |
| Initial six organization paths once, documents with traffic | 83 / 83 | 84 / 84 |
| Temporal HTTP attempts | 8,077 | 8,129 |
| Failed or unfinished | 2,084 | 2,094 |
| Window starts | 249 | 249 |
| Activity Session list starts | 2,771 | 2,780 |
| Overlapping adjacent list starts | 158 | 165 |
| With a checkpoint start between them | 29 | 20 |
| P2-A01 list starts | 2,238 | 2,234 |
| sessions-100 list starts | 458 | 469 |
| Activity Edit median, five samples, ms | 887 | 885 |
| Event Edit median, five samples, ms | 165 | 139 |
| Activity keyboard move, one sample, ms | 985 | 900 |
| PostgreSQL calls | 125,713 | 126,284 |
| Cumulative statement execution, s | 440.08 | 424.21 |

Both controls recorded 24 timed HTTP 404 responses. The repeat also had
two untimed children GETs with HTTP 404. Repeated Activity Edit opens
remained slow. On the repeat the last two took 887 and 885 ms. The
scheduled window, unstarted queue and Session input families accounted
for about 208, 70 and 63 cumulative seconds. Pool checkout events in
[database instrumentation](../../apps/backend/src/dante/platform/observability/database.py)
and idle/used counters in [metrics](../../apps/backend/src/dante/platform/observability/metrics.py)
do not establish time queued before acquisition. Measure this separately
from execution and transaction time before changing pool size.

### Web verification scope

The Session code is at `be1e93196`. The following commit `f5fab2bb8`
changed only documentation. At the reader
revision, the Web typecheck, ESLint on changed sources,
registry and filename checks, architecture check (2,006 modules and 5,375
dependencies), production build and bundle check passed. The bundle
check measured 294,103 bytes for entry and 203,818 for lazy Faro. Vite
still flags a large Home chunk (929.21 kB before gzip). Keep that
investigation in B15.3.2.

The owner's clean WSL checkout at `be1e93196` passed 1,204 tests in
148 files across Home, Temporal and Temporal Create (19.66 s). Two earlier
broad runs here had timeouts and sequencing failures. A serial retry
passed 197/198. One test could click a rendered but still disabled control.
The card tests now distinguish the initial read from authorization to
click, including A → B → A. Keep the same timeouts and real assertions.

### Session readers on the real stack

`TIMELINE_BASELINE(4).json` has SHA-256
`bf8ba0101a6a3f881c8962f97b1a54724c5501d24e821cfc40198a75f3e39666`.
The same six schema 2 journeys passed in 225.93 s, without retries,
on clean `be1e93196f305c521642be9de0c0a7c8bfe33772` before and after.
Use the paired controls above for this change and `bd3515e9f` for the
overall comparison. The following measurements precede the Start fix.

| Activity Session list starts | First control | Repeat control | With both readers |
| --- | ---: | ---: | ---: |
| P2-A01 | 2,238 | 2,234 | 971 |
| sessions-100 | 458 | 469 | 184 |
| Move | 10 | 10 | 4 |
| OBJ08 | 35 | 35 | 28 |
| OBJ12 | 30 | 32 | 11 |
| P2-E01 | 0 | 0 | 0 |
| Total | 2,771 | 2,780 | 1,198 |

The reduction is 56.8–56.9%. Adjacent overlapping starts fell to 35.
Seven had an intervening checkpoint start. The other 28 still need proof
of equivalent coverage and revision before reuse. The grouped Inspector
test measures one list instead of 101 for 100 independent planned rows.
The real sessions-100 journey exercises a different mixture of readers.

- Temporal attempts fell to 6,527, about 19% fewer. Of those, 1,548
  failed or were unfinished, including 113 explicit failures. Count
  HTTP statuses separately. There were 23 timed 404s and one untimed
  404 (22 reminder and two policy responses in total). A passing
  journey does not establish that all requests succeeded.
- All 84 documents with organization traffic issued the six initial
  paths once. Organization GETs totaled 1,820. Ready markers covered
  83/85 visits (P2-E01 30/32), with 82 next frames (P2-A01 29/30).
  Ready median/p95 was 1,050.4/1,691.4 ms. First successful window was
  1,035/1,638 ms. These observations show no reliable opening speedup.
- Activity Edit took 355, 907, 899, 445 and 905 ms rounded, median
  899.3 ms. Concurrent list starts in those intervals fell from
  39/39/38/41/38 and 39/39/38/40/40 to 1/0/0/1/0. Those reads alone
  cannot explain the remaining delay. Event Edit median was 142.7 ms.
  The combined 277.4 ms median across ten opens hides this difference.
- One keyboard move took 930.4 ms. Direct Inspector opens had a median
  of 26.2 ms (17), compared with 671 ms from the rail (3). In B15.3.2
  separate event handling, server acknowledgement, subsequent reads
  and first visible feedback. Verify placement after Undo and reload.
- PostgreSQL executed 113,696 calls. Subject Session queries fell from
  2,505/2,551 to 1,207 and their cumulative execution to 1.10 s. Total
  cumulative execution was still 443.12 s. Scheduled window reads
  (213.57 s / 259), queue (73.21 s / 150) and Session inputs (67.07 s /
  138) remain B15.3.3 priorities. Cumulative SQL time can exceed wall
  time. Investigate the 12,919 ms whole-series Activity deletion there.

### Repeat on the same Session readers

The owner's `TIMELINE_BASELINE(5).json` (2026-12-16, SHA-256
`77b4c2187f63886c6608176adf19eb0d63dd90b58617df89cef21c48d083458f`)
repeated all six journeys in 217.87 s with exit code zero. Both source
snapshots identify a clean `be1e93196`. The tree and reported environment
match report (4). Both runs precede the change to Start at `da323ec92`.

| Measurement | First run (4) | Repeat (5) |
| --- | ---: | ---: |
| Activity Session list starts | 1,198 | 1,281 |
| P2-A01 / sessions-100 | 971 / 184 | 1,045 / 194 |
| Adjacent overlaps / with an intervening checkpoint start | 35 / 7 | 34 / 7 |
| Temporal HTTP attempts | 6,527 | 6,631 |
| Failed or unfinished / explicitly failed | 1,548 / 113 | 1,589 / 112 |
| Timeline ready median / p95, ms | 1,050.4 / 1,691.4 | 1,017.1 / 1,553.3 |
| Activity Edit median, ms | 899.3 | 891.9 |
| Event Edit median, ms | 142.7 | 156.4 |
| Direct Inspector / rail Inspector medians, ms | 26.2 / 671.0 | 26.3 / 648.1 |
| Move, one sample per run, ms | 930.4 | 930.0 |
| PostgreSQL calls / cumulative execution, s | 113,696 / 443.12 | 114,671 / 419.06 |

Pooling equal numbers of complete journeys gives 2,479 Session list
starts against 5,551 in the two controls (55.3% fewer) and 13,158 total
Temporal attempts against 16,206 (18.8% fewer). Both ready medians remain
close to one second. On the repeat all 83 documents with organization
traffic started each of the six initial paths once within 25 ms.
Ready markers again covered 83/85 visits and 82 frames. P2-E01 visits
24 and 29 still lack a measured first successful window response.

In the repeat's single Start sample the POST completed at +58.2 ms.
Four list reads started at +60.1 to +60.7 ms and the fourth completed
at +169.6 ms. Pause appeared at +170.9 ms. Use both observations as
pre-fix evidence. Check the recorded source SHA before attributing
any real-stack change to the fix.

### Start feedback and verification boundary

Start to Pause took 71.5/100.8 ms in the controls and 191.9 ms in the
candidate, one sample each. The server acknowledged Start after 53 ms.
Pause and Resume on the candidate took 87.4 and 89 ms. The delayed-list
regression test reproduced the Start dependency independently of network
timing. It failed before the change because Pause was absent.

The initiating control now shows a fresh, open, matching Start receipt
with its server timing token while the existing list read continues.
It never predicts acceptance. A replay, duplicate attempt or intervening
observation cannot replace newer state. A replay keeps Start unavailable
until the canonical answer arrives. A later Pause supersedes a slow
Start read. The tests verify command counts and token use. If ordering
regresses, revert immediate receipt display, retain the shared readback
and rerun the delayed-response tests before expanding reuse.

After the fix, the five focused files passed all 66 tests. Test names,
registry integrity, scoped ESLint, Web typecheck, production build and
bundle check passed. Vite still warns about large chunks. The owner's
broad run and timings predate this change.
Use the next matched browser run for those measurements. Do not repeat
either earlier revision solely to replenish missing samples.

## B15.3.1 owner comparison

2026-12-15 · WSL schema 2 comparison on `feature/timeline-temporal-operational`.
The control is `bd3515e9f`. The first measured Web candidate is
`e9a269a20b5ee97a87c425305a0216b60b8dd382`, before the Session reader changes.
The owner's `TIMELINE_BASELINE(2).json` has SHA-256
`2c526d8b71c6981cf2cfd77d49f08050521cf8a0244f935e77c7f0209bcede51`.
The runner, six scenarios, observer and backend source stayed unchanged
through `be1e93196`. The runs used the same PostgreSQL image, one Chromium
worker, Europe/Rome, production build, Node 24.19.0, pnpm 11.22.0 and
Playwright 1.62.1. Both started and finished with the same clean checkout
within each run. Each completed six journeys with exit code zero.

### What became visible

Pool individual samples by marker, use the median and nearest-rank p95.
The [observer](../../apps/web/e2e/auth/temporal-baseline.ts) recognizes a
Timeline layout box under the ready boundary. It can see a preview. Final
recurrence coverage, controls, useful cards and durable placement require
their own assertions. The two repeated-series scenarios dominate this mix.

| Observation | Control | First candidate |
| --- | ---: | ---: |
| Ready observations / documents | 82 / 85 | 83 / 85 |
| Ready median / p95, ms | 1,677.65 / 2,490.70 | 1,076.10 / 1,759.70 |
| Next frame median / p95, ms | 1,689.90 / 2,499.60 | 1,092.60 / 1,776.80 |
| First visit median, ms | 1,612.70 (5) | 935.55 (6) |
| Repeat median, ms | 1,695.90 (77) | 1,080.00 (77) |
| First contentful paint median, ms | 156 (83) | 156 (83) |
| All Temporal HTTP starts | 8,894 | 8,077 |
| Observed body bytes | 12,435,982 | 9,446,539 |
| Timed successful responses | 6,904 | 5,969 |
| Unfinished or failed, including explicit failures | 1,966 (50) | 2,084 (110) |
| Total runner time, seconds | 288.12 | 252.56 |

Two P2-E01 documents, 24 and 29, have no recorded successful window
response or ready sample in either run. The missing initial Move observation
in the control is present in the candidate. sessions-100 recorded 13 create
closures but only two and three corresponding frames, respectively. Neither
missing samples nor unavailable byte sizes enter a distribution as zeros.
Both reports contain 22 reminder and two reality-policy HTTP 404 responses.
The runner's empty gap list on the candidate does not prove complete coverage.

### Request ordering

* Group by journey and document. Within 25 ms of the first of the six
  organization GETs, every path started twice on the 83 control navigations
  with traffic and once on all 83 measured candidate navigations. Total
  organization attempts, including later readers, fell from 2,468 to 1,802.
* Window starts went from 287 to 249. Timed HTTP 200 counts fell from
  195 to 116, explicit failures rose from 35 to 78, and 57 versus 55
  further starts lack a completion. Checkpoint starts rose from 190 to
  202. The observer cannot identify an abort reason or prove that a
  particular checkpoint was free of recurrence sources.
* Pair a ready marker with the nearest document start within its scenario
  (offset below 74 ms here). In the control, 78 of 82 markers followed
  two successful window responses. On the candidate, 77 of 83 had two
  starts but only one completed success before the marker. The remainder
  had one start and one success. Median delay between the earliest
  successful window completion and ready fell from 730 to 30 ms. The
  first successful window itself took **longer** from navigation, median
  961 to 1,022 ms and p95 1,291 to 1,688 ms over 83 documents each.
  An earlier display can coexist with slow reads and ongoing server work.
* The [same-resource overlap method](#session-read-investigation-for-a03a04)
  gives 512 → 158 adjacent overlapping Session requests. Of those,
  295 → 29 had a checkpoint start between them. The 129 remaining
  candidate pairs still need independent subject and write checks.

| Journey | Ready median, ms | Session list starts | Total HTTP starts |
| --- | ---: | ---: | ---: |
| Move | 1,438 → 791 | 8 → 10 | 141 → 129 |
| OBJ-08 | 1,543 → 848 | 33 → 35 | 284 → 257 |
| OBJ-12 | 1,629 → 875 | 26 → 30 | 393 → 347 |
| sessions-100 | 1,582 → 949 | 387 → 458 | 1,961 → 1,915 |
| P2-A01 | 1,870 → 1,287 | 2,435 → 2,238 | 4,626 → 4,184 |
| P2-E01 | 1,685 → 1,078 | 0 → 0 | 1,489 → 1,245 |

### Where the user still waits

The combined Edit median rose from 231 to 538 ms over ten actions. The
five Activity medians were 894 and 887 ms across the two runs. The fourth
and fifth Activity opens rose from 363 and 273 ms to 853 and 895 ms.
During those input-to-editor intervals, Session GET starts rose from
3 and 2 to 41 and 38. These include concurrent background work. The five
Event opens had medians of 133 and 165 ms. Track both distributions and
the last two Activity opens after narrowing the projection reads.

A single move took 1,533 → 985 ms. Its PUT took 96 → 111 ms. On the
candidate the write finished about 209 ms after input, leaving about
776 ms to the observed placement. Direct Inspector median was 26 ms on
both runs (17 opens). The rail path still needed 685 → 669 ms (three
opens). Day header selection rose from 27 to 37 ms (four samples).
Start, Pause and Resume were observed once each, 72 / 72 / 75 ms versus
72 / 103 / 101 ms. Treat these small samples as leads for B15.3.2.

### Server work and decisions

PostgreSQL calls fell from 134,255 to 125,713. The cumulative statement
time moved only from 443.12 to 440.08 seconds. The following three
families still account for about 80% of that execution total. Concurrent
execution, setup and verification are included.

| Family | Calls | Accumulated seconds |
| --- | ---: | ---: |
| Scheduled window | 295 → 257 | 228.56 → 212.38 |
| Unstarted queue | 150 → 150 | 67.89 → 72.40 |
| Session inputs | 135 → 137 | 62.64 → 67.05 |
| Subject Sessions | 2,549 → 2,505 | 1.74 → 1.84 |

The [window read](../../apps/backend/src/dante/modules/temporal/application.py)
joins placement, lock, role and recurrence data. Inspect lateral role
lookup and envelope exclusion separately. The
[unstarted queue](../../apps/backend/src/dante/modules/temporal/resolution_queue_api.py)
and [live panel](../../apps/backend/src/dante/modules/temporal/session_panel_api.py)
both read owner-scoped panel inputs. The former also reads per-subject
attempts. Different eligibility, date bounds and live deadlines make
blind response sharing unsafe. Whole Activity series deletion remained
slow at 12.60 → 12.90 s, compared with 286 → 270 ms for the Event series.

Retain the scoped Web changes. Recheck Edit and dense workloads after
the Session changes. Profile the scheduled statement and panel inputs
on disposable data before selecting a SQL rewrite. Correlate pool
checkout, lock waits, plan rows, buffers and transaction duration in
B15.3.3. The current report has no pool-wait or lock-wait breakdown.
A high HTTP count alone would have selected a much cheaper SQL family.
Leave owner isolation, role checks and deletion contracts intact.

## B15.3.1 Inspector and live controls

2026-12-15 · implementation parent `422e69e19` on
`feature/timeline-temporal-operational`. This builds on the
[projection change](#b1531-session-projection-ownership).

### Ownership and readback

The [planned detail](../../apps/web/src/features/temporal/activity-planned-sessions-card-detail.tsx)
needs the main attempt to decide whether a secondary can run. Its
`GET activities/{ref}/sessions` already includes the attempts for all the
rows. Previously each child called that endpoint again and subscribed
separately. The [mounted list](../../apps/web/src/features/temporal/use-subject-session-list.ts)
now groups one validated response by planned Schedule reference, keeping
the main bucket separate and preserving attempt order. Each row still
owns its buttons, timing state references, clock, command and feedback.
Structure and explicit non-performance remain on the children read.
The count-only indicator skips the Session list.

[Standalone controls](../../apps/web/src/features/temporal/session-subject-controls.tsx)
retain their own reader keyed by subject kind, ref and planned row. Each
card filters its own visible attempt refs, including a locally started
attempt. An Occurrence never borrows an Activity list. A different Activity,
hidden detail, switch to indicator or unmount retires the old owner. A
superseded response is discarded by generation even on rejection. No
additional cache survives the component. A pending initial list or failed
read cannot enable live Play. The existing independent manual form still
opens during initial loading.

The accepted command dispatches the same Session change notification.
The initiating control waits for the read started by the synchronous
listener. A failed readback after Pause, Resume, Stop or manual recording
can retry the GET once. A refused write reloads the current timing state
and preserves the error. No command is retried automatically. The live
panel keeps its deadline, independent invalidations and queued refresh.
The recording editor retains its canonical attempt and outcome readback.
A staged deletion still waits for Save.

### Measured component comparisons

Added regressions first, then ran them on the previous reader with mocked
transport. Both failed on the expected request counts.

| Scope | Previous | Current |
| --- | ---: | ---: |
| [100 independent named rows](../../apps/web/src/features/temporal/activity-planned-sessions-card-detail.test.tsx) on open, list GETs only | 101 | 1 |
| [Initiating control](../../apps/web/src/features/temporal/session-subject-controls-card.test.tsx), initial list plus Pause | 3 | 2 |

A matching change now adds one read for 100 rows. A different Activity
adds zero. Tests also cover hidden detail, failure and recovery, refused
Stop followed by a fresh timing token, and a failed GET after an accepted
Pause. An initial live guard also blocked the independent manual workflow.
The existing manual test caught it. The corrected focused run passed 64
cases in five files, including Activity switches, independent intervals,
parent Pause and child Stop. These are isolated reader counts. The six
WSL journeys at `e9a269a20` predate both Session changes.

## B15.3.1 Session projection ownership

2026-12-15 · implementation parent `e9a269a20` on
`feature/timeline-temporal-operational`. Matched WSL timing is open.

The [surface](../../apps/web/src/features/home/ui/timeline/timeline-surface.tsx)
needs the started instants of both timed and all-day Activities, including
sources outside the rendered day. It already deduplicates their references.
The effect also depended on array identity. Rebuilding the same projection
for an Area or group change, or notifying one live Session, started one GET
for every subject. The [projection owner](../../apps/web/src/features/home/ui/timeline/use-timeline-session-lists.ts)
now compares the ordered set within one mounted surface and one published
window. A new accepted window (including a checkpoint or zone projection)
still reads the complete set. There is no cross-Home store or time-based
reuse. Layout reconciliation precedes the initial read. Empty coverage
detaches old observations. Returning to the same references starts fresh.

An explicit Activity reference refreshes that Activity. The list includes
all planned rows, pauses and attempts for the subject. An unrelated ref
does no projection work. A notification without a subject still refreshes
all subjects, including deletion and Vault flows. Each replacement aborts
the old GET for that ref. A response must still own its slot after the
batch settles, even if the transport ignores cancellation. A single
failure removes only that subject's overlay. Successful siblings survive.
A newer targeted update can publish while the rest of the window is slow.
Panel, outcomes, command eligibility and editor readback remain independent.

[Regression](../../apps/web/src/features/home/ui/timeline/timeline-session-reality.test.ts)
with 100 refs and mocked HTTP, counts per trigger for this reader only.
The old column follows the previous unconditional map over 100 refs.

| Trigger | Previous starts | Observed starts |
| --- | ---: | ---: |
| Initial window | 100 | 100 |
| Same refs rebuilt for presentation | 100 | 0 |
| Change outside the set | 100 | 0 |
| One named subject | 100 | 1 |
| Unscoped notification | 100 | 100 |
| New accepted window, same refs | 100 | 100 |

The focused run covered the projection, transport, hydration and runtime
boundaries (78 tests). These counts establish browser work at the reader.
They cannot identify the callers behind all 2,889 historical GETs or
measure PostgreSQL execution and input-to-paint latency.

## B15.3.1 window reads

2026-12-15 · implementation parent `f0d135dd9b544bb43959000507211586904eaf7e`
on `feature/timeline-temporal-operational`. A02 follows the
[Home comparison](#b1531-first-web-results). B15.3.1 remains in progress.

### Why the first window can be discarded

In the schema 2 WSL report at `bd3515e9f`, 81 of 85 visits had a timed
HTTP 200 for both the first Timeline window and first occurrence checkpoint.
The checkpoint finished first on 78 visits and the GET finished first on
three. Four visits lacked a comparable pair. This grouping uses HTTP
completion times. The [82 DOM observations](#priorities-for-b153) have
a different denominator. No response payloads were recorded. The report
cannot establish how many of the 78 are eligible for this optimization.

The [runtime](../../apps/web/src/features/temporal/timeline-runtime-boundary.tsx)
previously discarded every early response arriving after priority completion.
The [window handler](../../apps/backend/src/dante/modules/temporal/api.py)
returns a no-store projection from [accepted schedules and occurrences](../../apps/backend/src/dante/modules/temporal/application.py).
The [checkpoint service](../../apps/backend/src/dante/modules/temporal/occurrence.py)
enumerates current recurring sources before entering its per-source loop.
Only a source-free priority result establishes that this loop did no work.
A source with zero matching dates, or replay of an existing operation,
still takes the normal priority read path. No URL cache or cross-attempt
reuse was introduced.

### Controlled before and after

An isolated jsdom probe exercised the runtime and Web transport with
controlled HTTP replies on the parent and candidate. For 4 September 2026
in Europe/Rome, keep the first GET pending, return the priority checkpoint
for [3 Sep, 8 Sep), then supply GET replies in request order. The full
checkpoint covers [28 Aug, 10 Oct). Each GET carried a distinguishable
scheduled Activity title. The stub deliberately returned even canceled
responses so the publication guard was exercised.

| Controlled outcome | GET starts before → after | First GET released | Last displayed state |
| --- | --- | --- | --- |
| Both checkpoints have no sources | 3 → 2 | Previously still loading. Now shows the accepted first answer while final readback is pending. | Full read on both |
| One source, one occurrence | 3 → 3 | Previously ignored. Now its signal is aborted and a delivered late answer is ignored. | Priority then full on both |

Both paths completed two authenticated checkpoints with distinct operation
IDs. The source-free path can start the full checkpoint before the first
GET completes. The first GET is never a prerequisite for the final one.
A series appearing between checkpoints retires a pending preview. The final
GET is always required on successful completion. A failed authoritative
read shows an error. Replacing or unmounting a view prevents a late
checkpoint from launching another GET. The existing inventory fence, open
series allowance and view-only zone behavior remain unchanged.

### Evidence and next decision

The first added ordering cases produced 13 failures and 17 passes on the
old runtime, including follow-up requests after unmount. The final
[runtime suite](../../apps/web/src/features/temporal/timeline-runtime-boundary.test.tsx)
passed 33/33, including 17 new cases. These cover both completion orders,
an active source without occurrences, materialization, replay, changing
sources, invalidation, retry paths, failure, unmount and a stored Tokyo
view over the Rome device zone through the Web adapter.

Local candidate checks in a source copy verified against the parent,
Node 24.24.0 and Vitest 4.1.11:

- Web workspace `vitest run src/features/{home,temporal,temporal-create}/ --maxWorkers=4`
  PASS 148/148 files and 1,197/1,197 cases in 82.16 s. jsdom reports
  getContext unavailable. No visual acceptance is claimed.
- TypeScript Web no-emit, ESLint and Prettier on the two TSX files,
  dependency cruiser (2,004 modules and 5,367 dependencies), filenames
  (548) and registry (550/550) PASS.
- Production Vite build and Web bundle check PASS. The Home chunk is
  about 928 kB before compression and Vite still warns about large chunks.
- Real Chromium, PostgreSQL, six-case comparison and complete gate NOT_RUN.
  Use the [existing owner procedure](timeline-temporal-operational-roadmap.md#reproduce-the-timeline-measurements).
  Compare first useful content, final placement and SQL separately.
  Canceling a request does not prove that the server stopped work.
  If measured correctness or readiness regresses, restore the priority
  GET for that path and retain the independent cancellation guards.

### Session read investigation for A03/A04

Recounting the original schema 2 samples by scenario, document and resource
ordinal reproduces 512 overlaps among 2,889 Activity Session GET attempts.
Sort by start within each group. A pair overlaps when the immediately
preceding GET has a duration and ends after the next starts. Include a
second request even when its end is missing.

| Journey | Attempts | Overlaps | Checkpoint POST started between the two starts |
| --- | ---: | ---: | ---: |
| Move | 8 | 0 | 0 |
| OBJ-08 | 33 | 18 | 1 |
| OBJ-12 | 26 | 3 | 0 |
| sessions-100 | 387 | 33 | 15 |
| P2-A01 | 2,435 | 458 | 279 |
| P2-E01 | 0 | 0 | 0 |

All 295 overlaps with an intervening recorded Temporal non-GET included
only checkpoint POSTs in that interval. The remaining 217 pairs do not
prove safe reuse. Earlier writes could still complete during either GET.
Start with date-lane and card lifetimes in P2-A01 and sessions-100.
Recount on the new candidate before estimating any further savings.

## B15.3.1 first Web results

2026-12-15 · implementation parent `9873a0951be29d865c6249898bcf7c62aad6fa68`
on `feature/timeline-temporal-operational`. First intervention in the
[agreed sequence](timeline-temporal-operational-roadmap.md#b1531--architecture-data-and-communication).
The owner wants changes visible without manually refreshing the page.

### Session action on rapid return (A06)

The same mounted control could accept the old permission for A after A →
B → A because the Activity reference and source matched again. The new
tests first failed in all three cases on the original control (15 other
cases passed). Matching the current read identity now keeps Avvia absent
while the replacement is pending. A late live result from B cannot enable
A. A disabled replacement stays disabled until a fresh live policy arrives.
Two readers can share the new A while the obsolete B rejects. All 18 cases
then passed across the two suites. Last-reader release and policy-change
invalidation still apply. No server policy or authorization rule changed.

### Home reads and saved color (A01)

The [Home shell](../../apps/web/src/features/home/ui/home-shell.tsx) supplies
one mounted catalog to Timeline and Context Rail. Sharing only simultaneous
requests would still allow a later Timeline refresh to leave History stale.
The existing application QueryClient outlives Home. Using it here would
require defining a broader owner identity, eviction and refetch policy.
A Home provider keeps the existing mount lifetime, one invalidation listener
and explicit refresh points. No global organization cache, new dependency,
API or schema change. Standalone surfaces retain local loading. Removed the
null inline editor, its unused selection work and its unreferenced CSS.

Ran a controlled two-reader React probe with the Web fetch adapter,
six JSON array responses and the same three sequential triggers.
Each row counts requests started during that step, after the previous
step settled. No retries, real network, browser paint or PostgreSQL.

| Trigger | Independent readers | Shared Home | Consumers with a new result |
| --- | ---: | ---: | --- |
| Initial mount | 12 | 6 | Both before and after |
| One Timeline invalidation | 12 | 6 | Both before and after |
| Explicit refresh from Timeline | 6 | 6 | Timeline alone before, both after |
| Total attempts | 30 | 18 | Three shared catalog publications after the change |

The permanent [Home test](../../apps/web/src/features/home/ui/home-page.test.tsx)
mounts both actual consumers with production paths enabled in jsdom and
holds the first window request. Its initial Areas assertion failed with
two requests at the parent and passes with one. The
[organization suite](../../apps/web/src/features/home/ui/timeline/timeline-organization.test.tsx)
checks the exact six paths per step, shared object identity, late success
and failure even when transport ignores abort, retry, access denial,
disabled readers, removal and independent Home lifetimes. Unmount and
invalidation abort the old generation. Keep the last accepted catalog
during a transient failure. A 401/403 rejection clears the provider.
A checkpoint can change recurring assignments. Reorder and post-window
refreshes therefore remain explicit.

After an accepted Activity edit on the existing Area, the previous identity,
revision and color must match before publishing the chosen color. No local
revision or reassignment is invented. The next complete read replaces it.
A refused command cannot publish. New Areas and reassignment wait for
canonical data. The [Inspector test](../../apps/web/src/features/home/ui/timeline/activity-inspector-actions.test.tsx)
holds back readback and verifies two readers before and after Save.
An intermediate run had one failure because the mock editor started with
a null color while the mock catalog supplied a different one. Both now
use the same source fixture. A separate case verifies rejection of
mismatched and outdated colors and subsequent reconciliation.

### Verification and remaining evidence

In an isolated source copy with the changed inputs checked against the
parent tree, Node 24 and Vitest 4.1.11, ran the Web workspace equivalent of
`vitest run src/features/{home,temporal,temporal-create}/ --maxWorkers=4`.
Final result 148/148 files and 1,180/1,180 tests passed in 102.36 s.
jsdom reports canvas getContext unavailable. No visual result is inferred.
Web typecheck, ESLint and Prettier on the 11 changed TS/TSX files, dependency
cruiser (2,004 modules, 5,365 dependencies), 548 test filenames and 550/550
registry discovery passed. Registry status remains unchanged.

The browser and database comparison is pending on the owner's WSL stack.
Use the [existing baseline](timeline-temporal-operational-roadmap.md#reproduce-the-timeline-measurements)
and [validation evidence](timeline-temporal-operational-validation.md) to compare the
initial burst, post-checkpoint traffic, Home times and server work.
Check actual subject reuse, reassignment, reorder, overrides and color
persistence. Two mounted Homes do not prove isolation during a live
account switch (A15). Continue A02 tracing without suppressing a read
based on URL equality alone. B15.3.1 remains open.

## 2026-12-15 — B15.3 three-package performance plan agreed

Planning base `ce7993ea5c6966c09574b8fa1c54f9f02e904ec1`.
The owner consolidated the proposed work into three packages. The
[general sequence](../ROADMAP.md#current-sequence--timeline-consolidation-and-closure)
and [operational plan](timeline-temporal-operational-roadmap.md#b153--improve-and-verify-performance)
now govern the work. Preparation and measurement design are included in
B15.3.1. Start cross-layer profiling there. B15.3.2 addresses frontend
journeys. B15.3.3 includes backend, PostgreSQL, load and the final comparison.
Numerical budgets remain proposals. No new dependency or infrastructure,
new product behavior, release qualification or merge was approved.

### Independent review of the planning base

- Matched the two original report hashes to the [owner records](#2026-12-15--b150-closed-with-sampling-limits).
  Recalculation from schema 2 confirmed 82 Home readiness samples,
  1,678 ms median and 2,491 ms p95. On 78 visits two identical window
  targets preceded readiness. The delay from first response to readiness
  was 739 ms median in that subset. Six organization resources each
  started twice within 25 ms in all 83 visits carrying that traffic.
  The three leading statement IDs contributed about 81% of cumulative
  SQL execution. These are historical observations, not a new speed test.
- Checked all 30 audit dispositions and the 26 deferred topics. Research
  v0.7 contains 102 distinct IDs, including 18 gap entries. Seven isolated
  models ran in scratch. Environment, memory and elapsed-time differences
  are expected. The models do not establish application performance.
- In an isolated copy with Web source checked against the planning base,
  the initial Vitest collection failed because the scratch copy lacked
  `tsconfig.base.json`. Restored the repository configuration and fixture
  paths. On Node 24.24.0 and Vitest 4.1.11, from `apps/web`,
  `vitest run src/features/{home,temporal,temporal-create}/ --maxWorkers=4`
  passed 1,169 tests in 148 files. `tsc --noEmit -p apps/web/tsconfig.json`
  from the root passed. jsdom canvas warnings remain. The registry matched
  550 discovered paths, 486 still UNREVIEWED. These checks are independent
  of the earlier WSL runs.

### Open A06 regression before expanded reuse

A separate temporary probe reused a mounted `ActivitySessionCardControls`
with the real `SessionSubjectControls` child and controlled policy responses.
A was live, B stayed pending and the same consumer returned to A while the
new A policy remained pending. The assertion that Avvia was unavailable
failed in both card and Inspector variants. The button disappeared when
the new answer was disabled. The probe was outside the passing inventory.
This establishes component behavior only. Actual navigation reachability
and the server response to a command were not tested. A15 remains separate.

Next, persist the regression and resolve it in B15.3.1, then measure A01.
The planning update changes documentation only. No new real-stack, browser,
PostgreSQL, load or release gate run. Earlier evidence follows.

## 2026-12-15 — B15.2 owner review and bounded reconciliation closure

Source candidate `8f97041a44cfccedf4834d004c95491fbf29f915`.
Reviewed the original seven-area list and D01–D23 recovery; owner confirmed
Timer/Sveglia, Session attention, reminders/notifications, confirmation
review, Località and Persone, then authorized bounded consolidation of the
other preserved topics without approving their implementation. Added D24
structured location/travel context and possible alerts, D25 Person/contact
management and invitation/attendance questions, and D26 additional
Activity/Event contextual-field alternatives. Current Create location is
text metadata; B14-U2 records optional Activity/Event canonical location.
Event participant component already lists/creates referents and stages
expected required/optional membership; B09-D distinguishes Responsibility,
Person, Account, invitations and actual attendance. Current series accepts
expected participants; per-field projection and protection proof remains
open. Cross-checked B03/B05/B09/B10/B11/B14 closure records, active Session,
Draft, timezone contracts and Calendar/Today/Work product references.
Retained availability/visibility, conferencing, buffers, resources and
attachments as undecided contextual design, not new requirements. Tags
outside Quick Create are a historical UI boundary, not an absent kernel.

The [single durable roadmap](../ROADMAP.md#deferred-work) now classifies all
26 topics into Timeline deferrals, broader DANTE evolution and open design
questions, with mandatory technical repair/proof kept separately. A01–A30
and the known documented DST 23/25-hour geometry limitation retain their
B15 intervention/verification owners. Remaining full per-field
Create/Edit/series/duplicate/Move materialization and readback
qualification belongs to B15.5, with confirmed defects handled before
integration. No old OPEN note alone proves a missing current capability.

B15.2 closed in the owner-approved bounded inventory/documentation scope.
This is not an exhaustive census of historical commits/docs/conversations,
a complete source audit or a release gate. No application, test, database,
migration, generated artifact or main change; runtime tests NOT_RUN.
Next B15.3: review intervention scope, preserve both baseline evidence
anchors and sampling gaps, measure causes and compare matching workloads
before selecting fixes. New functionality remains frozen.

## 2026-12-15 — B15.2 recovery pass 2: concrete deferred UI and advanced Routine design

Reviewed source at `c1637908255ded0c7ce76a113de88bb9503c6f73` (documentation-only successor to
`40c818c3`). Added D21 Today/full-page temporal workspace, D22
AppShell Global Create/Task entry, D23 Work/Meeting lifecycle and
conditional future timed Agenda design to [the permanent list](../ROADMAP.md#deferred-work).
Verified actual disabled Timer/Sveglia Prossimamente tiles,
Global Create event/task/capture deferred registry, Today placeholder,
Worlds root placeholder outside World Focus child, SignalStage
illustrative translation-based metrics, Capture controls and compact
Home rail design. Recovered October quota/period, elapsed, cyclic,
completion-relative, anchor-stream and multiple wall-time advanced
Routine authoring decisions; ordinary calendar Create/series remains
bounded. Retained B04-E TC-009/010/011 anchor/reference design without
asserting old runtime gaps remain universally absent. Rechecked
current series editor expected_participants and backend validation:
the historical following-series participation gap cannot be listed
as wholly unimplemented; end-to-end projection/protected membership
proof remains separate. Updated permanent source links and current
dispositions; 23 topics, no new product approval. B15.2 remains in
progress pending final historic and per-field reconciliation. No
application/test/migration changes or new execution evidence.

## 2026-12-15 — B15.2 permanent deferred-work recovery, pass 1

Source `40c818c3625a3edc97b8090aff01a23d364ae611`. Recovered the original seven roadmap
areas and expanded them to 20 durable topics (D01–D20) in
[the single deferred list](../ROADMAP.md#deferred-work). Read selected
historic B02–B14 scopes/closures, current product/domain/frontend and
architecture contracts, and relevant source. Retained concrete details
and resume criteria for Timer/Alarm, configurable Session lead,
Reminder delivery and confirmation review, Sub-Activity authoring,
unplaced planning, advanced recurrence/automation, multi-interval
solver, Plan/Session split-merge lineage, Draft fidelity, Worlds/Goals,
grouped views, providers, offline, mobile, collaboration, analytics,
Capture, Search/AI and design discussions. Current source confirms
five-minute lead, Activity/Event-only Create registry, excluded
Sub-Activity Create and non-operational Quick Capture. Historical
read-only queue, Event copy-only and disabled Suddivisa statements
are superseded by later contracts; metadata-only series restriction is
not a current blanket description. Per-field parity and remaining
historic source scan are open. Do not treat proof gaps or prior
rejected alternatives as new product features. No product behavior,
test, migration, source or main change. B15.2 remains in progress.
The durable roadmap, not a temporary handoff, owns the recovered work.

## 2026-12-15 — B15.1 bounded audit closure

Owner WSL verified the cleanup candidate `2cb793fb630a2a3b89eb49bf074f8a8ba3d3a70b`:
guarded fast-forward, diff check, 548 filename checks, registry 550/550
(486 UNREVIEWED), Web typecheck and architecture PASS (1,387 modules,
4,138 dependencies), 4/4 all-day Vitest files and 28/28 cases in 6.20 s.
The earlier 148/148 files and 1169/1169 cases remain anchored to
`9ce740743`. Do not combine as one full gate.

Final residual review: 71 CSS files / 581,426 source bytes in the scoped
three feature trees, 12 principal stylesheet owners read, import/cascade
and shared authoring boundaries examined; five confirmation components
compared, with nested portal/focus/keyboard risk and existing test
owners documented (A28–A30). 3,951 tracked blobs scanned for common
temporary-path patterns, no matching residue; no claim about ignored
files or all possible names. No CSS, component, test or runtime changes
in this closure. All 30 audit findings have an explicit disposition in
[register §8](timeline-temporal-operational-b15-audit-register.md#8-final-disposition-and-handoff-to-intervention-phases).
15 obsolete paths retired and verified. B15.1 closed in the agreed
bounded scope. Next B15.2: reconcile deferred list and triage required
supported-behavior repairs using the audit and B15.0 evidence, then
assign scoped interventions. Performance, security and full release
qualification remain open; keep feature freeze and protected main.

## 2026-12-15 — B15.1 verified-reference cleanup

Owner WSL `B15.1-REFERENCE-AUDIT.txt` at `8f8e8e7f7c8ab3c8c6bec0f2f2a17a40a4c3cc89`:
one non-doc hit (the obsolete all-day hook's own export), no runner
caller, 12 document references and no relevant dynamic import or glob.
Rechecked Vite/current gate, compact all-day contract and its regression.
All 64 distinct explicit old runner test targets remain registered.
Retire exactly one unused module and 14 obsolete scripts, including three
conditional Git publishers. No test, migration, active runner, generated
file, CSS or product rule is removed or changed. Exact old bytes are
preserved at the predecessor SHA. Historical instructions are labelled
superseded; original dated results remain unchanged. See [A13/A22.2](timeline-temporal-operational-b15-audit-register.md)
for full path/blob inventory. Post-cleanup focused verification NOT_RUN.
B15.1 remains open pending focused validation, bounded style and coverage
review and final disposition. No broad implementation work.

## 2026-12-15 — B15.1 runner, coverage and navigation audit supplement

Source reviewed `b2f95a5a23b28f5748069ab63913bcb151ee749d`.
Compared with owner-tested `9ce740743`: one commit, 13 documentation
files only. Protected main `981f6cf9ad985d0b811bc4172c12a7529fbc9b15`,
candidate 4773 ahead / 0 behind at that checkpoint. The latest owner
execution remains 1169/1169 Web cases at `9ce740743`.

Extended the [audit register](timeline-temporal-operational-b15-audit-register.md)
A20–A27: exactly reconcile filename discovery (548) and registry (550)
by the two prototype contract scripts; 64 QUALIFIED / 486 UNREVIEWED.
Read all 14 historical local runner bodies, identifying three conditional
Git publishers, API generation side effects and existing test-path
targets. Do not run these old publishers for audit. Canonical full gate
has 27 groups; non-browser option has 24. Inspected real-stack planning,
JUnit and serial fallback: final report equality currently relies on
counts and a global skip threshold, not case-identity equality; retained
as B15.5 verification gap, no actual lost case alleged. Reviewed existing
real recording lost-response and two-tab stale Save assertions, all-day
renewal interception versus PG ownership, series lease, draft capacity
rollback and Objective veto. Ten active documents: 110 relative links
and 14 heading anchors resolved at the reviewed SHA.

This checkpoint is documentation-only. No application, runner, registry
status, migration or test changes, no extra test run, no deletion. B15.1
still requires branch-wide references for the old all-day hook and 14
runners, dynamic discovery review, safe retirement disposition and
remaining bounded coverage review. No B15.3 or B15.4 implementation.

## 2026-12-15 — B15.1 owner Web evidence and audit/documentation reconciliation

Owner supplied `Markdown incollato(20261215-155121).md`. The guarded WSL
shell checked the active branch and clean worktree, fast-forwarded from
`bd3515e9f` to `9ce740743`, and completed:
- filename guard: 548 files PASS; registry 550 registered / 550 discovered,
  486 UNREVIEWED; integrity PASS;
- Web TypeScript PASS (`tsc --noEmit -p tsconfig.json`);
- `pnpm --filter @dante/web exec vitest run src/features/home/ src/features/temporal/ src/features/temporal-create/ --maxWorkers=4`:
  **148/148 files, 1169/1169 tests, 36.53 s** (Vitest 4.1.11).
  Recording editor 66/66, Activity Session card controls 9/9, including all
  five newly added regressions. The prior 1164 result belongs to an earlier
  source. Missing i18next instance and jsdom Canvas warnings are recorded
  environment observations, not failed tests or proof of browser behavior.

This is focused user-local Web evidence on `9ce740743`. No new PostgreSQL,
browser, formatting, ESLint, full release or performance comparison PASS
is claimed. No executable source changed in this documentation checkpoint.

The owner clarified that broad fix/refactor, performance and security work
comes after B15.1. The [audit register](timeline-temporal-operational-b15-audit-register.md)
now holds the disposition of the findings, crosswalk to B15.0 and research,
and remaining reference/coverage verification. Navigation checkpoints in
DB, Logical, Physical, Home/Frontend and Product now route to the current
plan and evidence, not obsolete October/September frontiers. The old
all-day metadata prose is reconciled with the owner-approved November
compact bar and existing regression. Existing historical evidence and
semantic contracts remain preserved. Static tree checks: 4189 tree entries,
198 migration Python files, 534 standalone Dictionary objects
(249/5/280), 599 generated client files; no backend, Dictionary, migration
or generated client delta from `bd3515e9f` to `9ce740743`. Fourteen current
entry-point documents had 98 ordinary relative Markdown links with existing
path targets (anchor/inline-code/full-repository verification still separate).

B15.1 remains open: verify branch-wide references for candidate dead code
and old runners, finish scope-based cleanup/coverage and final audit review.
Do not start B15.3/B15.4 implementation from the research list yet.

## 2026-12-15 — B15.1 recording Save and series command audit

Base `df5bb15c3610a73fba56bf0241ff3d0ec2f81027`.

### Recording Save and changed-intent retry

Followed `ActivitySessionRecordingEditor.commitAll` through
`saveEditorGroup`, the authenticated batch HTTP endpoint in
`session_api.py`, and `SessionApplication.write_editor_batch` in
`session_runtime.py`. The client validates the local draft and retains it
on failure; the backend validates the target set, expected timing state,
pauses and operation fingerprints, applies outcomes and timing in a
SERIALIZABLE transaction (main before children), and verifies final
deletion outcomes. A Save carrying staged deletions uses its complete
receipt. The client verifies canonical attempts/outcomes/removals before
clearing its draft. Hydration/readback can fail after commit: an error
response is not proof of rollback. Preserve identical-request replay.

Static defect: both draft-absence Cancel handlers (the main choice and
the named absences list) updated `notPerformed` without resetting the
operation ID. After a refused/ambiguous Save, removing an absence could
submit a different outcome set with the previous operation ID. The
backend fingerprints the whole outcome request and can reject operation
reuse. Do not remove that safeguard.

Bounded correction: associate the editor operation identity with the
actual serialized request before adding derived command IDs. The key
includes Activity, command refs/expected states/resolved instants/pauses,
all marks, reopen targets and staged deletion fingerprint/targets. The
same immediately retried payload keeps its operation identity; a
different payload gets a fresh identity. Clear only after confirmed
readback instead of maintaining scattered per-handler resets. This is
not an automatic reconciliation of unknown commits or a new operation
semantics. The existing atomic Edit endpoint already fingerprints a
deletion-bearing request and retries a fully rolled-back SQLSTATE 40001
transaction. No SQL, API, persisted state, layout or feature is changed.

Two regressions added to the existing recording-editor suite: refuse
and retry an unchanged named-absence batch, cancel one named absence
and submit the changed payload; refuse a staged main deletion plus new
main absence, cancel the draft absence while retaining deletion, and
submit with a new ID. Existing readback and deletion replay tests are
retained. Component execution, formatting and workspace checks NOT_RUN
on this candidate; no fresh PostgreSQL/browser PASS claimed.

### Series edit path reviewed (no behavioral edit)

The editor captures reviewed intent and reserves a same-tab occurrence
inventory lease from preview through human review and accept. Epoch
checks release a late preview; cancellation, failure, unmount and
acceptance release the lease. The remote adapter validates preview
identity/fingerprint and accepted counts, including the selected
converted first Event. The backend looks up the owner-scoped operation
receipt, re-prepares the full source and inventory, checks the expected
fingerprint, applies area/profile/recurrence/clean supersession/protected
coordinate exclusions/structure within SERIALIZABLE, and retries only
serialization aborts with the original CAS. Preserved first Event is
handled explicitly. No checkpoint reordering or blanket retry proposed.

Open follow-up: an accept that commits but loses its response may make
the subsequent preview stale; the UI discards the review on error.
Backend replay exists, but an explicit outcome-unknown recovery policy
and full browser evidence must precede any change to user-facing retry
behavior. Keep scope protections intact. Review the shared clock and
recurrence controls, branch-wide dead-reference checks, mounted Auth
boundary and documentation drift before closing B15.1.

## 2026-12-15 — B15.1 Activity capability cache lifecycle

Base `0007e24a3423ff5be48c7a443fd3410df76b2e7d`. The engineering research
v0.7 is now retained under
[architecture/engineering-research](../architecture/engineering-research/README.md)
as non-authoritative evidence. It does not change B15 ordering or accepted
product rules.

### Findings and bounded correction

- `activity-session-capability-cache.ts`: the old catch deleted a key
  unconditionally. If an accepted policy change invalidated a pending read
  and a replacement read was installed, the old rejection removed the new
  Promise. A subsequent consumer made another request. The successful cache
  entry also previously survived the last mounted consumer.
- `ActivitySessionCardControls`: the targeted capability-change event now
  invalidates the displayed permission immediately and starts an ordered
  read. Generation checks reject superseded successes and failures; source
  and Activity identity bind the displayed capability. The cache's mounted
  consumer count preserves sharing until the last release, then removes the
  entry. A current failure permits a retry; an old failure cannot evict a
  newer entry. Calls outside a mounted lifetime do not populate the cache.
- Both accepted single-Activity capture-policy write paths in
  `remote-activity-edit-settings.ts` already invalidate the matching ref
  before dispatching the event; keep them. The backend remains the
  authority for every live command. No capture-mode semantics, visual
  layout, endpoint, transaction, schema, checkpoint or notification
  fan-out optimization is changed. Mounted cross-tab account switching
  remains a separate Auth-boundary investigation; this is not proof of
  owner-wide cache isolation.
- The all-day details hook `timeline-date-lane-details.ts` contains the
  same obsolete-promise deletion pattern, but its original consumer
  `timeline-all-day-layer.tsx` removed the import and call in
  `879e2eedbb7964008e8c1213d748f92282c93034`, together with the regression
  requiring no Area/Objective metadata on the bar. The current checked
  Timeline paths do not call it. Do not repair or delete it on that
  partial inventory alone: run branch-wide `git grep` for the module
  and exported hook, check the later presentation authority, then remove
  if unreferenced. No return to the old metadata behavior is proposed.

### Focused evidence

The exact old cache blob `e6099807f214a837ff8a86d4cd3c1a9179c9e95e` and
the corrected cache blob `f5e9c23f341321609e0b30892d06ba0c8c11e4c8` were
compiled in an isolated scratch directory using TypeScript 5.8.3 and
Node 22.16.0 with a stub only for the remote capability reader. The old
version FAILS the superseded-rejection check (three remote calls instead
of two); the new version passes four assertions covering replacement
retention, overlapping consumers/last release/idempotent release,
current-failure retry and no persistent unretained read. This is not a
workspace typecheck, React integration proof or DANTE latency benchmark.
Three new regressions in the existing Activity Session card test file:
mounted sharing/remount, superseded rejection and fail-closed pending
policy refresh. Vitest, workspace typecheck/lint/format, registry scripts
and real browser are NOT_RUN on this candidate. The earlier 1,164-test
result belongs to the preceding implementation.

### Continue

Complete the branch-wide all-day hook reference check and Auth boundary
assessment; follow recording Save and recurring series edit through API,
transaction, retry and readback. Review the shared time/recurrence
controls and reference drift. Keep request-volume/cache architecture,
batching, SQL and performance comparison for B15.3. B15.1 remains open.

## 2026-12-15 — B15.1 invalidation and out-of-order response audit

Base `39f8ab206`. The branch-local audit traced refresh paths after accepted
edits. The counts below are direct call sites under Web features, excluding
tests and declarations. A single subscription can serve many mounted cards.

| Signal | Writers and readers | Disposition |
| --- | --- | --- |
| Timeline | 48 calls across 23 files. The runtime, organization, day lanes, card details, Inspector, Session facts, live panel and context rail refresh. | Preserve the priority and full-window checkpoints. Only the latest Inspector read may publish a result or error for its subject. |
| Planning | 28 calls across 12 files. Day lanes, planned Session detail, drafts and renewals subscribe. | Guard both lists against superseded responses and pre-write reads. Follow day-lane cache lifetime separately. |
| Review and Session events | Six Review dispatches in the Timeline surface. Session changes also reach cards, Inspector, panel and the rail. | The rail already checks request generations for queue and Objective work. The panel now rejects superseded success and failure while keeping its queued refresh. |

Reproduced late responses overwriting newer Objectives, reality mode,
participants, Event agenda, paused Session, non-performance, panel state,
draft deletion and renewal count. Shared subject-scoped Inspector reads now
isolate data and errors. The Event agenda and main non-performance reads
cancel their predecessors. Session controls reset on a change of identity.
No new endpoints, persistence rules, confirmation behavior or layout changes.
See the [Inspector](../product/temporal/inspector-presentation.md),
[Session panel](../frontend/home/timeline-session-panel.md) and
[side panels](../frontend/home/timeline-context-rail.md).

Keep the performance workload open for B15.3. In particular a local
Session command may both dispatch a change and reload, and the same
Activity edit can trigger Timeline, planning and Review readers. Removing
one notification requires proving coverage of every subscriber.

### Focused evidence

On the candidate changes over `39f8ab206`, 11 new ordering regressions
failed before the corresponding fixes. Added two further checks for a
subject change and recovery from a current policy failure. The first
expanded run could not collect four suites in an incomplete scratch copy.
Restored the original assets and E2E fixture imports before verification.

Final local Web check on Node 24.24.0 and Vitest 4.1.11 from `apps/web`:
`vitest run src/features/{home,temporal,temporal-create}/ --maxWorkers=4`
PASS, 1,164 tests in 148 files. Compared the 451 files in these feature
directories with the candidate by Git blob hash. Web TypeScript, scoped
ESLint and Prettier, test filename and registry integrity checks PASS.
The jsdom run logs unavailable canvas operations. It does not validate
canvas rendering. Real-browser checks, PostgreSQL and full release gate
NOT_RUN for this change. Local logs are temporary in the audit workspace.

## 2026-12-15 — B15.1 initial audit

The documentation index still directed readers to B08 and revision 57.
It now links to the active handoff, roadmap, database reference and
Dictionary. The branch migration head is `20261213_196`. The roadmap's
earlier snapshots remain dated historical evidence.

Traced the keyboard Activity move from `TimelineSurface` through
`remote-activity-edit-settings.ts`. After a successful replan the client
parses the returned snapshot, invalidates Timeline and planning reads,
and signals Review from the surface. The runtime starts a window read
alongside the visible-day checkpoint. Once that checkpoint settles, the
early response can no longer publish. The runtime reads again, reconciles
the whole window and reads the resulting state. The API's `get_timeline_window`
uses the owner and view context and calls `application.read_window`, which
reads scheduled rows and expected occurrences in a database transaction.
Preserve this distinction and the no-store contract. An identical URL
across a checkpoint can represent a different state.

`TimelineSurface` and `ContextRail` each subscribe to Timeline invalidation
through `useTimelineOrganization`. Each holds its own snapshot and sends
six reads. Cleanup suppresses late state writes but does not cancel those
requests. Follow consumers and failure paths before consolidating anything.
Next trace the overlapping invalidations and Session reads through mounted
cards, Inspector and panels. No runtime, schema or test changes in this review.

## 2026-12-15 — B15.0 closed with sampling limits

Reference `TIMELINE_BASELINE(1).json`, schema 2, SHA-256
`ca0a9901fb8d3312d3a62c58c7295c6e8668097e3973a3673a07e8f5428e2c4d`.
Started 13:59:11 UTC. Clean `bd3515e9ff50e20d9e73feb0f40324f745f7f047`
before and after. Same WSL, production build mode, browser, viewports,
timezone, PostgreSQL image and worker count as the first run below.
All six Playwright journeys passed (exit 0). Stack ready in 14.79 s,
total 288.12 s. The product was unchanged. Do not interpret setup or
journey duration differences as an optimization.

Recomputed the coverage, UI distributions, visits and HTTP summaries from
raw samples and checked PostgreSQL totals against per-query deltas for
every case. Use the [measurement procedure](timeline-temporal-operational-roadmap.md#reproduce-the-timeline-measurements)
for future comparisons. Times below are milliseconds from navigation or
input to the observed DOM change. The second animation frame estimates
rendering. The pooled sample favors the two series journeys.

| Observation | Completed DOM samples | Median DOM | p95 DOM | Median second frame |
| --- | ---: | ---: | ---: | ---: |
| Home, all visits | 82 / 85 | 1,678 | 2,491 | 1,690 |
| Home, first visit per case | 5 / 6 | 1,613 | 1,720 | 1,634 |
| Home, subsequent visits | 77 / 79 | 1,696 | 2,529 | 1,712 |
| Day header selection | 4 / 4 | 27 | 27 | 46 |
| Inspector from Timeline | 17 / 17 | 26 | 40 | 34 |
| Inspector from Objective rail | 3 / 3 | 685 | 715 | 701 |
| Edit | 10 / 10 | 231 | 928 | 262 |
| Objective confirmation | 6 / 6 | 136 | 161 | 163 |
| Objective correction | 1 / 1 | 66 | 66 | 69 |
| Keyboard Activity move | 1 / 1 | 1,533 | 1,533 | 1,541 |

Start, pause and resume each took 71.5–75.1 ms to DOM and 82–97 ms to second
frame. Single observations and small-sample p95s are descriptive.
First contentful paint was 156 ms median across 83 visits. The 48 observed
long tasks peaked at 91 ms. Final JS heap ranged from 14.4 to 72.5 MiB.
Host CPU saturation and peak memory remain unmeasured.

### Coverage exceptions

The collector reports `move missing first Home measurement` and maps that
gap to exit 2. The setup document received a successful window read, created
the Activity and reloaded at 1,335 ms while the next read was unfinished.
Both later visits and the actual move have DOM and frame samples. E01
documents 24 and 29 were replaced within 95 and 65 ms without Temporal
requests or first paint. All 17 Create closures reached the DOM, but 11
in the 100-Session scenario lack the second frame before the next navigation.
Do not count missing samples as zero, replace a first visit with a later one
or use the six remaining frames as a representative Create distribution.
The primary interactions and repeated reads are sufficient to rank the
investigation. Release qualification remains separate.

### Priorities for B15.3

1. **Window refresh and feedback.** In 78 of 82 measured Home visits, two
   GETs targeted the same window before readiness. The priority checkpoint
   finished before the first GET. Median time from the first response to
   readiness was 739 ms in that subset. For the move, the PUT started at
   +94 ms and completed at +191 ms (96 ms HTTP). Window responses followed
   at +906 and +1,524 ms. The card changed at +1,533 ms. Investigate the
   1,342 ms after the write while retaining canonical recurrence and Undo.
   The rail also waited for a window GET (652–693 ms in three openings).
2. **Read volume.** Of 8,894 attempts, 2,889 were Activity Session GETs
   and 2,468 organization GETs (60.2% together). All 83 navigations with
   organization traffic requested each of six identical targets twice
   within 25 ms of the burst starting. A01 alone issued 2,435 Session
   reads for 147 distinct URLs. Across cases, 512 Session GETs began
   before the preceding timed GET for the same URL in the same document
   had finished. Check intervening writes and consumer lifetimes.
3. **SQL concentration.** The same three statement IDs as the first run
   accounted for 81.0% of 443.12 cumulative execution seconds across
   134,255 calls. Scheduled window reads took 228.56 s over 295 calls,
   unstarted Session queue work 67.89 s over 150 and Session inputs
   62.64 s over 135. Inspect query plans, overlap and locks. These families
   include independent reads and do not assign SQL time to individual clicks.
4. **Whole-series deletion.** Activity series DELETE took 12.60 s versus
   12.63 s previously. Single Activity deletion took 150 ms. Event series
   deletion took 286 ms and a single Event 69 ms. Keep Activity and Event
   workloads distinct when profiling database work.

Of the attempts, 6,904 timed 2xx responses and 24 HTTP 404 responses
(22 reminders, two reality policies) had timings. 1,966 lacked end timings,
including 50 explicit failures. Known body sizes total 12,435,982 bytes.
Window GETs had median 1,076 ms and p95 2,028 ms (195 timed successes
out of 287 attempts), versus 1,129 and 2,086 ms in the first run.

## 2026-12-15 — B15.0 first owner baseline reviewed, UI remeasurement pending

Source `TIMELINE_BASELINE.json` schema 1, SHA-256
`35427a1cbd0f73c8781a3ee858320f0617116e554c91a209a3dc26e067dcf312`.
Started 13:32:37 UTC. Clean `d49f057df85e01d78ae5c8f5beadb2df69185873`
before and after. Owner WSL2, 20 logical CPUs, Node 24.19.0, pnpm 11.22.0,
production Vite build, Playwright 1.62.1, Chromium 151.0.7922.34, one worker,
Europe/Rome, disposable PostgreSQL 18.6. Playwright exited 0 with all six
journeys complete. The collector reported six gaps. Stack ready at 37.31 s,
total 304 s including setup and automation. Release qualification remains open.

| Journey | Home navigations | Browser Temporal requests | Journey s | PostgreSQL execution s |
| --- | ---: | ---: | ---: | ---: |
| Keyboard move | 3 | 128 | 5.35 | 10.26 |
| OBJ-08 live Session | 3 | 283 | 10.85 | 15.60 |
| OBJ-12 Objective rail | 2 | 394 | 9.19 | 20.27 |
| 100 configured Sessions | 15 | 1,961 | 55.15 | 92.16 |
| P2-A01 Activity series | 30 | 4,443 | 103.20 | 206.59 |
| P2-E01 Event series | 32 | 1,496 | 78.60 | 94.09 |

### Findings for performance work

1. **Recurring waits on the Timeline read path.** Of 280 window GETs,
   191 completed 2xx measurements had median 1,129 ms and p95 2,086 ms.
   The first successful window response per visit took a median 935 ms
   from navigation on the six first visits and 926 ms on 77 subsequent
   visits. Two visits lack this sample. First contentful paint was much
   earlier (83 samples, median 156 ms, p95 232 ms). Neither marker measures
   when the Timeline becomes usable. Data and overlap vary across visits.
   The resolution queue and Session panel GETs also had long tails
   (102 and 100 timed successes, p95 1,953 and 1,918 ms).
2. **Repeated reads.** 2,723 Activity Sessions GETs (2,272 in A01) and
   2,462 organization GETs account for 59.6% of 8,705 attempts. On all 83
   navigations with organization traffic, each of the six routes started
   twice within the first 25 ms of that traffic. Inspect the two consumers
   identified below. Schema 1 cannot distinguish different IDs or query
   parameters on a normalized route. Measure identical targets and the
   reasons for refreshing before changing cache behavior.
3. **Objective entry point.** OBJ-12 rail click to Inspector DOM took
   623, 660 and 661 ms. Window GETs began 2–3 ms after the clicks and
   lasted 600, 638 and 638 ms. `ContextRail.openObjective` awaits
   `loadPastWorkPage`. The other 17 Inspector observations ranged from
   19 to 34 ms (median 25 ms). Six confirmation POSTs took 19–25 ms each.
   These exclude draft saves and subsequent UI updates.
4. **Largest isolated wait.** A01 Activity deletion took 122 ms for an
   instance and 12,633 ms for the series. E01 Event deletion took 57 and
   261 ms respectively. One observation each. Profile graph work and
   lock waits on comparable series before drawing a general conclusion.

Other feedback included four day header selections (median DOM 30 ms,
second frame 46 ms), start/pause/resume (one each, DOM 80/78/78 ms,
second frame 90/97/98 ms) and ten Edit openings (median 208 ms, max
879 ms). Observed 41 long tasks, max 105 ms. Final JS heap ranged from
14.3 to 73.4 MiB across cases. Endpoints of navigated journeys cannot
establish peak usage, a memory leak or host CPU saturation.

### Measurement limits and follow-up

Of the browser attempts, 6,704 timed 2xx responses and 24 HTTP 404s
(22 reminders, two reality policies) had timings. Check optional resource
semantics before classifying those statuses. Another 1,977 lacked end
timings, including 51 explicit request failures. Reload can interrupt
observation. Known response bodies total 12,105,789 bytes.

Non-admin PostgreSQL deltas include setup, independent reads and overlapping
work. 132,429 calls accumulated 438.97 execution seconds. Three query IDs
accounted for 80.45% of that sum. `-6524965068538048478` alone took 223.38 s
over 288 calls, followed by `-263775523665956512` (67.71 s over 151) and
`1352096317097865226` (62.04 s over 137). Use the next report's fixed SQL
families to guide tracing. These totals cannot be assigned to a specific
click or added to wall time.

The old observer checked the box of a `display: contents` boundary (0 Home
samples), retained replaced Objective rows (1 of 7 DOM samples) and lost the
keyboard move to reload. Schema 2 observes the Timeline inside the ready
boundary, locates updated nodes by stable references, separates rail openings
and lets the moved card render before reload during profiling. It also
reports coverage and per-journey target ordinals. No product behavior changed.
Replayed all six sets of HTTP samples with matching totals and timing
distributions. A simulated DOM with a boxless boundary and replacement rows
reproduced the losses and verified the corrected observations. Real Chromium
and PostgreSQL verification of the collector remains pending on the owner
[rerun](timeline-temporal-operational-roadmap.md#reproduce-the-timeline-measurements).

## 2026-12-15 — B15.0 investigation and collection

Starting feature revision `0f2a156be`. The [measurement procedure](timeline-temporal-operational-roadmap.md#reproduce-the-timeline-measurements)
is ready for owner WSL execution. The baseline stays open until the report
has been reviewed for completeness, workload and sources of delay.

### Earlier trace evidence

Recounted the three preserved Chromium network traces from
`objectives-regression.Ndtd2Apm.tar.gz` on `28e6908da`. The Event series
journeys stopped at an old assertion. Across 14 Home documents, 516 of 844
browser requests under `/api/v1/temporal/` were GETs to the six organization
paths. Counts include interrupted traffic and exclude Playwright API clients.
Each first document began with two sets of six requests within 2 ms.
The respective medians for completed HTTP 200 Timeline window reads were
730, 762 and 793 ms (18, 17 and 13 samples). Overlapping durations cannot be
added to obtain user wait time. Recheck on the measured candidate.

### Questions to resolve before optimization

| Check | Existing path and reason |
| --- | --- |
| Repeated organization reads | `TimelineSurface` and `ContextRail` each mount `useTimelineOrganization`. Each load requests areas, assignments, unassigned items, tags, tag assignments and routines. Each newly accepted window can trigger another refresh for recurring Activity colors. Count repeated bursts per document and preserve post-checkpoint colors. |
| Slow initial window | `timeline-runtime-boundary.tsx` can read immediately, after priority checkpoint and after full checkpoint. `application.py` loads scheduled and expected rows. `occurrence.py` awaits each current recurrence source in sequence. Compare initial readiness and follow-up work for single items and series. |
| Card and Inspector cost | `timeline-card-details.ts` loads Activity edit data or Event detail and Objectives per eligible mounted card. Invalidation can repeat these reads alongside open Inspector and side-panel reads. Compare traffic with the 13-Activity case and on result confirmation. |
| Session and Review latency | `use-session-panel.ts` coalesces overlapping refreshes and schedules further reads. `session_panel_api.py` can read separate ranges for the viewport and today. `resolution_queue_api.py` also reads unstarted Session inputs. Compare play, pause and panel traffic with PostgreSQL deltas before choosing changes. |

The measurement hooks are opt-in. The full qualification remains scheduled
for B15.5.

## 2026-12-15 — B15 plan approved

The owner paused new Timeline features and approved the [B15 execution plan](timeline-temporal-operational-roadmap.md#b15-execution-plan).
Resume with B15.0 on the next owner message. This records the decision only.
The focused runs below retain their original scope. Baseline measurements,
full qualification on one revision and integration remain pending.

## 2026-12-15 — Objective and recurring Event checks through `4e05ba874`

Owner WSL archive `series-retry.v8Qv3w6J.tar.gz` records **6/6 passed** in
6.9 minutes on `4e05ba874`. The [stateful journeys](../../apps/web/e2e/auth/temporal-stateful-personas.spec.ts)
ran with one Chromium worker against the authenticated disposable PostgreSQL
18.6 stack. The console and Playwright result agree. No tests were skipped.

| Cases | Verified in the rerun |
| --- | --- |
| P1 A01 and E01 | Edit, duplicate, delete the original and move the duplicate to Drafts. |
| P2 E01, E04 and E08 | Edit a single Event, revise following instances, preserve exceptions and delete individual instances and the series. All three passed beyond the original failure. |
| P3 E01 | Convert an Event to a series, edit the original and generated instances independently, then delete. |

The focused Chromium coverage spans two revisions. The 20 Objective journeys
and three P2 Activity cases passed on `28e6908da`. This rerun closes the three
Event failures below. It does not establish a full 27-group gate on one SHA.

### Initial run on `28e6908da`

Owner WSL archive `objectives-regression.Ndtd2Apm.tar.gz` records 26
authenticated Chromium journeys with one worker on disposable PostgreSQL.
Playwright reported 23 passes and 3 failures in 13.2 minutes.

| Scope | Result |
| --- | --- |
| [Objective journeys](../../apps/web/e2e/auth/temporal-objective-recording.spec.ts) | All 20 passed on the same revision. OBJ-15 intentionally rejected the exhausted series and verified unchanged history. OBJ-16 verified a local Event agenda and later series edit. |
| [Native recurring personas](../../apps/web/e2e/auth/temporal-stateful-personas.spec.ts) | P2 A01, A04 and A08 passed. P2 E01, E04 and E08 stopped at the local save assertion. |

The three traces show HTTP 200, exactly one target matching the requested
occurrence, a matching Event detail read and the revised card. The Inspector
was already closed. The initial run stopped before the later steps.

The shared P2/P3 check now verifies the write, target identity, Inspector
closure and effective Event title before reloading the day. P1 uses the same
closure behavior after atomic Event edits. Its Vault step now checks an atomic
move for either subject, one persisted draft and removal of the source.
The repair changed tests and documentation only. The prior
non-browser run on `d3af6b6f8` remains separate from this Chromium evidence.

---

## 2026-12-15 — Objective journeys and recurring edits on `d3af6b6f8`

The owner's stable non-browser run passed all 24 groups in 500.9 seconds.
The first authenticated Chromium run passed 18 of 20 Objective journeys.

* V2-OBJ-15 submitted a four-day Routine entirely in the past. The preview
  selected no future targets, yet the accepted recurrence began in the past.
  A checkpoint returned two Activity references for 11 December at 09:00.
  Preview and acceptance now apply the same calendar suffix under the
  [series policy](../domain/decisions/recurring-series-edit-exception-policy-v1.md).
  The journey checks the expired case and a mixed series, including preserved
  identifiers, the final day, unshared Session evidence and Home eligibility.
* V2-OBJ-16 saved a local Event with HTTP 200 and waited for text in a closed
  Inspector. It now checks the targeted write, reloads the same occurrence
  and verifies that the local agenda and prior result survive a future edit.

Ruff, mypy, Web TypeScript, scoped ESLint and Prettier, filename and registry
checks passed locally. Revised pytest and Chromium scenarios are NOT_RUN.
No previously materialized user records were deleted or merged.

---

## 2026-12-14 — Normal gate repair on `bf7da4528`

The owner's non-browser run on `3660008ad` passed 18 of 24 groups. All 819
non-PostgreSQL and 479 PostgreSQL tests passed. Web Vitest passed 1,613 cases
and timed out at five seconds in the Session cap and comparison ruler cases.
The other failures were backend formatting, Ruff, mypy, Prettier and ESLint.

The repair preserves applied migrations 187 and 189 byte for byte under
MIG-02. Only those two files join the formatter exclusion list. Ruff lint
still covers both. Typed fixtures now narrow calendar, placement and schedule
variants before inspecting variant-specific fields. The Web changes scope
Inspector and Vault state to the current subject and clear unavailable prompts.
Two new cases exercise Vault capacity during consent and disabling an open
reminder. The Session cap case clicks through 100, removes one and adds it
back. The comparison case scopes lookups to the active selector. Only those
two previously timed-out cases have a 15-second limit.

Ruff checks and formatting, backend mypy, Web TypeScript, ESLint, Prettier,
test filenames and registry integrity passed locally. The revised runtime
suites are NOT_RUN. The owner will rerun the complete non-browser gate before
starting the Objective browser journeys.

---

## 2026-12-14 — Objective recording browser coverage on `3660008ad`

The [Objective contract](../domain/decisions/confirmed-objective-edit-and-recurring-protection-v1.md)
and [Home rail](../frontend/home/timeline-context-rail.md) govern these cases.
The owner's focused run on the parent revision passed 31 backend tests and
221 Web tests. The complete normal gate is pending.

[Twenty authenticated journeys](../../apps/web/e2e/auth/temporal-objective-recording.spec.ts)
use the shared authoring and Session controls. Each scenario and browser has a
separate account in the disposable stack (471–530). UI actions write results.
Independent authenticated reads check persisted facts and outstanding work.

| Case | Expected behavior |
| --- | --- |
| V2-OBJ-01–04 | Manual Activity and Event results survive reload, including zero and explicit No. Edit, correction and removal preserve unrelated results, Session definitions, Life Area and agenda. A draft stays pending until confirmed. |
| V2-OBJ-05–07 | The real start instant opens input without Play. Only the last interval ending makes missing manual results due. All-day placements use the local day. Case 05 waits for a planned minute boundary on the same clock as the server. |
| V2-OBJ-08–11 | Six Session measures follow real timing, pauses, slot selection, non-performance, correction, cancelled and committed removal, reopening and replacement. Manual answers remain independent. |
| V2-OBJ-12–14 | Home updates missing-result counts, resolves identical titles, preserves search, loads the second page of 43 results and scrolls both the rail and Inspector. |
| V2-OBJ-15–16 | Routine and recurring Event edits protect prior results across single-instance and following scopes. A Session in one instance cannot supply another instance's measurement. |
| V2-OBJ-17–20 | Duplication copies definitions. Deletion clears owner facts. A stale tab cannot erase a correction. Activity Edit applies or discards title and result changes together. |

V2-RT-01 also checks the Home card after confirmation and committed removal.
DV-REAL-04 checks that moving a recorded Event to Drafts leaves no pending
work for the original subject. No prior scenario was retired.

Playwright discovery lists 20 new cases per browser and 22 affected cases
for Chromium including the two extended journeys. Browser execution is
**NOT_RUN** pending owner acceptance of the normal gate. Discovery alone
does not establish runtime behavior.

---

## 2026-12-14 — Objective unit and component coverage on `1cec3faa2`

[Objective recording rules](../domain/decisions/confirmed-objective-edit-and-recurring-protection-v1.md)
and [Home rail](../frontend/home/timeline-context-rail.md) govern these cases.
Timeline invalidation now refreshes pending Objectives as well as History and
Session review. Before this change the Inspector could invalidate the Timeline
while the pending Objective list kept its old rows until focus or polling.

- Backend unit tests exercise source availability in recurring definitions,
  reserved units and whole seconds, revisions and conflicts in mixed batches.
  The command tests make no claim about committed database writes.
- Web tests cover the opening instant at the Rome DST jump, failed confirmation
  retries with explicit answers, correction and deletion conflicts, all six
  Session measures and fractional pauses. Create/Edit verifies source identity
  and reserved units. Event Edit covers discard alongside atomic Save.
  The rail checks pagination, grouping and search through invalidations.
- The Inspector assertion on obsolete review text now checks the assessment
  itself. The Event correction case describes the request it observes.
  Historical policy round-trip tests remain relevant to compatibility. No
  browser cases were changed or retired.

Scratch checks on the candidate: Web TypeScript, targeted Prettier and ESLint,
Ruff check and formatting of the new Python file, filenames and registry
integrity passed. Owner execution pending for pytest and Vitest (**NOT_RUN**).
No PostgreSQL, browser or global gate result is claimed.

---

## 2026-12-14 — Inspector Objective rows on `e1b062e2f`

[Inspector presentation](../product/temporal/inspector-presentation.md) covers
the divider inside each Objective card, left-aligned values and fields, and
compact actions on the right. The controls wrap below the details on narrow
cards. Session measures remain read-only. Recording rules are unchanged.

Web typecheck, targeted ESLint, Vite test build, test filenames and registry
integrity passed. A standalone Chromium preview of the component with sample
results at 340, 480 and 590 px showed vertical scrolling without horizontal
overflow. Correction and cancellation were inspected at 480 px. Updated
Vitest and Playwright cases are **NOT_RUN**.

---

## 2026-12-14 — Objective recordings in Edit and Inspector on `cf5258af2`

[Objective recording rules](../domain/decisions/confirmed-objective-edit-and-recurring-protection-v1.md)
and [Inspector presentation](../product/temporal/inspector-presentation.md)
cover the two entry points. Activity and Event Edit now stage corrections and
confirmed removals on the corresponding rows. Save checks ownership and
evaluation revisions in the existing transaction. Discard preserves the
accepted results. Session measures continue to use their recording source.
The OpenAPI snapshot and client were regenerated. No schema migration.

Web and client typechecks, targeted ESLint, Ruff and mypy, test filenames,
registry integrity and Vite test build passed. A standalone Chromium layout
fixture with the built CSS and 30 example cards at 340, 480 and 590 px had
vertical scrolling, space beside the actions and no horizontal overflow.
This was a layout check only. Updated Vitest, PostgreSQL and Playwright
suites are **NOT_RUN**, including the authenticated Event discard and
Save journey V2-RT-01.

---

## 2026-12-14 — One input for clocks and Objective durations on `4f102e097`

The previous shared markup still let separate handlers display 99 seconds.
[The clock contract](../product/temporal/timezone-and-time-editing.md) now places
the actual inputs, limits, paste, selection, stepping and focus in `TimeSegments`.
Create, Edit, Session recording, planning constraints, quick placement and
Objective duration fields use it. Home no longer reprocesses digits through
document listeners. The placement form keeps its quarter-hour constraint.
A Session boundary still requires both segments before supplying a clock.

Local Chromium inspection of the Vite fixture covered refusal of 24 as a
clock hour, 60 and 99 in bounded segments, empty and filled targets, typing
two separate digits, immediate recovery, invalid and valid duration paste,
minute-to-second focus and both Session bounds. Stepping from 23:59 wrapped
to 00:00 and 26:59:59 advanced to 27:00:00. A 102-hour duration remained
representable. Web typecheck, ESLint, Prettier, filenames and registry integrity
passed. Updated Vitest and Playwright suites and authenticated acceptance are
**NOT_RUN**. This entry does not extend prior Session suite evidence.

---

## 2026-12-14 — Clock layout regression and Objective durations on `f218d61fe`

Chromium reproduced generic form input styles overriding clock digits in
Create (42px high, 11px horizontal padding and an inner border on a 20px
track). Modal button typography could also override the Edit arrows. A shared
segment now owns digits and arrows across [clock editors](../product/temporal/timezone-and-time-editing.md)
and [Objective duration fields](../domain/decisions/confirmed-objective-edit-and-recurring-protection-v1.md).
Scheduling keeps hour/minute semantics. Durations add seconds without wrapping
at midnight, including Session thresholds, bounds and manual corrections.

Local Chromium inspection of the Vite fixture build showed 20px digits with
zero padding and border, 8px arrows, Quick, Advanced Activity and Event,
additional interval, Session Target and Min/Max. The duration step from
26:30:59 to 26:31:00 retained the hours. Edit and Inspector geometry checked
with representative markup only. TypeScript, ESLint and Prettier passed.
Vitest and Playwright suites and authenticated acceptance are **NOT_RUN**.

---

## 2026-12-14 — Timeline Objectives, implementation candidate on `31bfcad5f`

The [Objective decision](../domain/decisions/confirmed-objective-edit-and-recurring-protection-v1.md)
owns authoring, evidence, protections, copies, recurrence and acceptance cases.
The previous verification handoff points there. Superseded per-Objective prompts,
automatic confirmation controls and their unused styles were removed. Historical
policy metadata remains readable. No schema migration or permission change.

- Create and Edit share manual criteria including Duration. The Inspector accepts
  manual results from the first scheduled start and supports correction and
  deletion. The API checks the opening boundary and rejects manual Session data.
- Activity Session criteria read one main or planned source in the current
  occurrence. Active time, elapsed time, pause count, paused time, longest active
  stretch and performance follow the recording. Explicit Non svolta fails every
  criterion. Atomic edits validate source availability after all changes, including
  enabling the main Session and linking a criterion in the same save.
- Da registrare lists Session work only. Obiettivi lists pending manual results
  after the last interval and opens the corresponding Inspector. The generated
  contract and test inventory follow the updated read model.

Static checks passed for the touched code (Ruff, mypy, TypeScript, ESLint,
Prettier), exported OpenAPI comparison and test integrity (546 filenames,
548 registered and discovered). Playwright listed 29 Chromium cases across
the three affected auth specs. Runtime pytest, Vitest and Playwright are
**NOT_RUN** for this candidate. The earlier Session evidence below predates it.

---

## 2026-12-14 — Session recording and Review, Chromium 20/20 PASS

Owner archive `E2E_DIAGNOSTICS.tar(20261214-081918).gz` (run 2026-12-13 UTC,
SHA-256 `14ffdc38232188d7b4518b4ae80a5c64d271d8aa11d98c2b6e97ea9f9ae88457`).
The [20 Session journeys](../frontend/home/timeline-session-recording-editor.md)
ran with `--workers 1 --project chromium --grep temporal-session-recording-editor`
on disposable PostgreSQL 18.6. Inventory, JUnit and progress agree on all 20
distinct names. **20 passed, 0 failed, 0 errors, 0 skipped, 0 Playwright retries**.
Exit 0 in 456.45s overall (453.86s for Chromium). Web bundle budgets passed.

All four previously interrupted journeys finished. Case 13 covered the repeated
Rome hour and viewing-zone changes. Case 17 verified the final main Non svolta
cascade after staged deletions and isolation of neighboring occurrences. Cases
19 and 20 verified cleanup for one Activity, one occurrence and the whole series.
Case 14 also retained 98 pending siblings after resolving two of 100 parts.

Names and source lines match `7ee5c3f57`. The archive contains no Git SHA or
worktree fingerprint. This result covers the selected Chromium suite only.
The archive provides no separate Vitest, Firefox, WebKit or full-gate result.

---

## 2026-12-13 — Diagnostic rerun: 16/20 PASS; final-outcome readback defect identified

Owner files `summary(20261213-175347).json` and
`E2E_DIAGNOSTICS.tar(20261213-175342).gz`: **20 discovered / 20 JUnit recorded,
16 PASS, 3 failures + 1 error, zero skipped**, 377.65s (6:18) overall / 375.17s
project. Explicit Chromium, one stack and one browser worker, filename grep;
full logs, four compact traces and error contexts are present. This follows the
**9e6142214** helper correction and the embedded source matches those changed
helpers. The runner archive does **not** contain a pinned Git SHA/worktree
fingerprint; do not pretend this is cryptographically source-pinned acceptance.
The complete summary is authoritative over `partial-summary.json`, which labels
itself incomplete observed progress. The browser run remains red.

### Trace diagnosis

1. **Real editor defect, recurrence journey 17.** POST batch 200 accepts timing
   deletions, deletion of the old named absence, and `not_performed:[null]` in
   one transaction. Readback correctly contains the new main absence and its
   named cascade. The UI then falsely reports «Eliminazione Non svolta non
   confermata» because it expects every individually deleted target to remain
   absent, ignoring the new main cascade. Validate the final requested outcome:
   main absence explicitly requested permits those named absences to reappear.
   Keep checks for missing main outcome, retained timing, stale revisions,
   receipts and deletion without replacement. Apply the same final-intent rule
   to reopened named outcomes followed by a new main absence.
2. **DST journey 13.** Trace ends with «Scegli prima/seconda ora» and no POST.
   Playwright `selectOption` changes a select without focusing it. The minute
   input remained focused; Save blurred it and recommitted the civil time,
   clearing the ambiguity choice afterwards. Focus the select first, as a real
   user does, then select and assert its choice. Keep 70/75-minute UTC duration,
   same identity on correction, queue and viewing-zone checks. No DST rule or
   clock-control product behavior changes.
3. **Hard-delete journeys 19–20.** DELETE succeeds; helper's subsequent direct
   GET `/profile` omits `X-Dante-Time-Zone`. Context resolution returns 400
   (`context.device_timezone_required`) before resource lookup. Add the same
   Rome context as `serverRead` to profile, Session and deleted child/objective
   reads. Keep 404 assertions and every empty-graph, sibling and no-resurrection
   check; accepting 400 would not prove cleanup.

The component owner adds **three fast regressions**: saved main absence after
staged absent-child deletion; the exact mixed case with recorded child plus
another absent child, then parent removal and new cascade; stale child-absence
readback **without** replacement still refuses closure. Fixture main cascade
now includes its optional second configured child. In that same fixture owner,
pre-existing lint debt is boundedly reconciled: require a string JSON request
body instead of generic object stringification, type the initial record array,
make focus/blur microtask flushes explicit, and type the existing asymmetric
matcher as unknown. Existing test assertions remain. No pytest/backend/schema,
generated client or applied migration changes. All 20 E2E cases remain active.

**Corrected Vitest and E2E execution: NOT_RUN**, reserved for the owner. Prior
16/20 does not exercise the downstream steps of the four interrupted journeys.
Run the focused component owner before all twenty browser journeys; preserve
the existing diagnostic wrapper and temporary PostgreSQL isolation:

```bash
(
  set -e
  cd ~/projects/dante
  git pull --ff-only origin feature/timeline-temporal-operational
  git rev-parse --short HEAD
  pnpm --filter @dante/web typecheck
  pnpm --filter @dante/web exec vitest run \
    src/features/home/ui/timeline/activity-session-recording-editor.test.tsx
  python3 tooling/testing/run_real_stack_playwright.py \
    --workers 1 --project chromium \
    --grep temporal-session-recording-editor
)
```

This focused regression and 20-case Chromium selection are not the complete
normal suite, cross-browser acceptance or the 27-group gate. Static preparation
results are recorded separately and do not replace owner execution.

Static preparation PASS: Web typecheck; ESLint and Prettier on the four changed
TypeScript owners; 546 valid filenames / 548 registry-discovery entries; filtered
Chromium discovery exactly 20 cases. These checks ran in the tool host, not the
owner’s pinned WSL acceptance environment. No Vitest or browser journey ran here.

## 2026-12-13 — First twenty-case owner run: 8 PASS / 12 FAIL; shared test helpers corrected

Owner evidence `Markdown incollato(20261213-173418).md`: successful ff-only pull
to **9d5641698**, Web typecheck PASS, actual Chromium **20 collected, 8 PASS /
12 FAIL in 6.8 minutes**. Disposable PostgreSQL 18.6, one worker; build 440ms and
bundle budgets PASS. This is a red browser run. The six original recording cases
and the new mixed-live/cascade and main-only repeated-cycle cases passed; grouped
Review and eleven other new journeys failed before completing their intended paths.
Do not treat their later assertions as exercised.

### Diagnosis and bounded correction

- **Nine failures:** `namedOf` and `unresolvedRow` passed a `has` locator already
  rooted at the outer editor dialog. Playwright evaluates `has` relative to the
  candidate article/listitem, so it required that outer dialog *inside* the row.
  Start the inner exact heading locator at Page, preserving outer Activity/editor
  scope, exact target identity, expected counts and action checks.
- **Two failures:** shared `openInspector` only selected `data-timeline-event`
  cards. Date-only bars use `data-timeline-all-day-item` and are themselves
  buttons. Support the actual date-lane owner for the viewed day; timed cards
  keep their title-button path. Retain one-physical-Schedule and Inspector-title
  assertions. Existing all-day persona journeys already use the bar-button path.
- **One failure:** case 8 demanded the later Schedule disappear from the raw
  `/timeline/window` response. That read is accepted planning, deliberately kept
  for Edit/history. `applyTimelineSessionReality` retires later rendered cards
  after main Stop. Verify the later card exists before Play, is absent from DOM
  after Stop, and remains in canonical window/children with unchanged plan.
  The extra Create interval and future Edit fixture also set start before end:
  changing a start preserves duration, so setting end first had unintentionally
  shifted the end another day. Reassert the exact next-day 09:00–09:30 bounds.

Only three E2E/support TypeScript owners plus official test documentation,
registry and this existing ledger change. No product, migration, API/generated
client or persisted database changes; no scenario, dependency check, refusal,
queue assertion or cleanup obligation is removed. Twenty cases remain active.
**Corrected E2E execution NOT_RUN**, reserved for the owner. Static source checks
and filtered discovery do not turn the red owner result green.

### Restore the existing diagnostic runner

The prior direct pnpm command ran all twenty cases but bypassed automatic
`temp` collection. Existing outputs remain in `apps/web/test-results/`. No rerun
was requested while that command was still active. For the corrected whole file,
use the existing runner with **explicit Chromium**, one worker and filename grep:

```bash
(
  set -e
  cd ~/projects/dante
  git pull --ff-only origin feature/timeline-temporal-operational
  git rev-parse --short HEAD
  pnpm --filter @dante/web typecheck
  python3 tooling/testing/run_real_stack_playwright.py \
    --workers 1 --project chromium \
    --grep temporal-session-recording-editor
)
```

Expected filtered inventory is **20 Chromium cases**. The project-specific
runner creates `temp/dante-realstack-…/`, original logs, JUnit, summary and
`E2E_DIAGNOSTICS.tar.gz`; no replacement runner or changed concurrency policy is
introduced. Filename grep selects exactly the existing executable owner; static
`--list` verifies it without starting the stack. Chromium-only, cross-browser
and whole-gate acceptance remain separate.

Static preparation of this correction: Web typecheck, scoped ESLint and
Prettier PASS; names 546 / registry-discovery 548/548 consistent. Filtered
Chromium discovery via the runner's filename grep returns exactly 20 cases.
No stack, pytest, Vitest or browser journey was executed here.

## 2026-12-13 — Normal reruns received; twenty real-stack Session journeys prepared

The owner supplied the normal-suite reruns before authorizing E2E expansion:

| Evidence / source revision | Observed result and boundary |
| --- | --- |
| `Markdown incollato(20261213-162615).md`, **0b1fc1444** | All **1267 backend tests PASS**, including PostgreSQL, 1193.25s (19:53). Web still had one neighboring fixture failure at that revision; do not label it globally green. |
| `Markdown incollato(20261213-163157).md`, **0be242739** | Web typecheck PASS; **253 files / 1577 Vitest tests PASS**, 23.00s, following the bounded all-day fixture correction. |

The earlier API/i18n/time 11/6/21, eval 22, observability 7 and prototype results
remain on **6f1969ad4** as recorded below. These are separate source revisions,
not a fabricated single-SHA 27-group gate. No production source changes are
introduced by the present test expansion.

### Implementation and audit boundary

The existing `e2e/auth/temporal-session-recording-editor.spec.ts` now contains
**20 journeys per browser: six original recording cases plus grouped Review,
all expanded, and thirteen new cases**. The official technical owner reference
[records the complete matrix and limitations](../frontend/home/timeline-session-recording-editor.md#matrice-e2e-dei-percorsi-di-registrazione-e-verifica).
No alternate E2E suite or separate product rule document is introduced.

Auth, UI creation/mutations and canonical readback exercise actual API/PostgreSQL.
The new support module factors date/clock input, real-HTTP actor setup, recording,
Review, Edit, hard delete and canonical assertions. The disposable auth runner
adds only isolated fixture accounts 432–470 (thirteen per browser); it neither
migrates a persistent database nor changes rate policy. The live cases use actual
server time; existing calendar checkpoint navigation is not presented as time
travel. One lost-response fault passes the POST to the real backend before
interrupting delivery; retry must preserve payload and persisted identity.

The review inspected the adjacent runtime, lifecycle, all-day/renewal and Home
geometry owners. Their accepted invariants remain current: retain compatibility
commands, independent Objective-result deletion, recurrence/plan lifecycles and
the two fixture geometry cases. No case is removed, skipped, xfailed or declared
deprecated. Existing recording assertions remain; expansions add independent
queue, identity, pause, persistence and sibling checks rather than weaken them.

### Verification frontier — current candidate

- **PASS (static preparation only):** Web TypeScript check, scoped ESLint and
  formatting; names **546** and registry/discovery **548/548** structurally
  consistent; auth runner AST parses. Playwright discovery lists exactly
  **20 cases per browser / 60 across Chromium, Firefox and WebKit**. Local
  tool host uses Node 24.24.0 / pnpm 11.25.0 instead of the repository's pinned
  24.19.0 / 11.22.0: the filtered pnpm command refuses that mismatch; direct
  installed `tsc`/`eslint`/Playwright binaries provide static checks only. The
  owner’s pinned WSL remains authoritative.
- **NOT_RUN:** all twenty updated real-stack journeys, their Firefox/WebKit
  variants, focused browser geometry rerun and the 27-group gate. Earlier
  **7/7 Chromium PASS on c13c35e0e** is historical proof, not acceptance of these
  expanded sources. No pytest, Vitest or real browser execution is performed
  here, as requested by the owner.

Owner execution after the published ff-only update (abort if pull is blocked;
do not test an older checkout by continuing past Git failure):

```bash
(
  set -e
  cd ~/projects/dante
  git pull --ff-only origin feature/timeline-temporal-operational
  git rev-parse --short HEAD
  pnpm --filter @dante/web typecheck
  python3 tooling/check-test-file-names.py
  python3 tooling/testing/verify_test_integrity.py
  pnpm --filter @dante/web exec playwright test \
    --config playwright.auth.config.ts \
    --project=chromium --workers=1 \
    e2e/auth/temporal-session-recording-editor.spec.ts
)
```

Expected discovery: **20 cases**, not seven. Report original failure context/
trace for any red case; do not loosen assertions to obtain a pass. Browser
acceptance and any product defect exposed by these journeys remain open until
that owner execution. No CI or full-stack server was started in preparation.

## 2026-12-13 — Entire Backend passes; one Web callback expectation remains

Owner **0b1fc1444**, `Markdown incollato(20261213-162615).md`: ff-only update
succeeded; 546 filename and 548/548 registry/integrity checks PASS. Entire
Backend, including real PostgreSQL, **1267/1267 PASS in 1193.25 s (19:53)**.
All 15 prior Backend failures are resolved: current head/catalog assertions,
historical M03/M04 shape projection, forward-only refusal and dated five-year
fixtures pass. This is now real execution evidence, not the previous candidate
diagnosis. Web typecheck also completes successfully.

Web: **1576 PASS / 1 FAIL**, 252/253 files PASS, **23.65 s**. Home Create and
coarse form rendering pass. The one remaining all-day form case reaches the
Inspector callback after expansion, then rejects the received three arguments
because its old assertion specifies only two. The actual contract is selected
item, opener element, and optional pointer coordinates; non-pointer activation
passes explicit undefined as the third value. This mismatch was missed in the
preceding assertion audit. The product handler is unchanged and correct.

Correct the existing assertion to the exact selected item and exact opener,
with undefined position for the initial synthetic/keyboard-like activation.
Also verify a pointer activation forwards its actual clientX/clientY, keeping
the same test's 150/192px expansion, Inspector identity and final collapse
checks. No test is removed/skipped, and no product, Backend or generated file
changes. Candidate execution remains **NOT_RUN**, reserved for owner.
Only Web needs rerunning; do not repeat the successful 20-minute Backend group
for this isolated Web-test change. Earlier API/i18n/time/tooling/prototype
successes retain their original SHA. Whole-normal acceptance and E2E expansion
remain pending the final Web result; no single-source full 27-group PASS is claimed.

## 2026-12-13 — Whole non-browser run: Session expansion passes; stale neighboring tests reconciled

Owner **6f1969ad4**, `Testo incollato(6).txt`, successful ff-only pull:

| Group | Observed result |
| --- | --- |
| Names / registry | 546 filenames PASS; 548 registered/discovered; integrity PASS. |
| Workspace typecheck | 6/6 tasks PASS. |
| Backend including PostgreSQL | **1252 PASS / 15 FAIL**, 1225.81 s (20:25). |
| API client / i18n / time | **11 / 6 / 21 PASS**, respectively. |
| Web Vitest | **1574 PASS / 3 FAIL**, 251/253 files PASS, 22.48 s. |
| Eval / observability tooling | **22 / 7 PASS**, respectively. |
| Frontend / World prototype contracts | PASS / PASS. |

All **32 new fast Session cases** pass within their existing owners. Web reports
editor **61/61**, rail **23/23**, timing rules **17/17**; backend model/projection
owners have no failures. The old Session HTTP inventory fix now passes. These
successes do not override the red overall normal suite or imply E2E acceptance.

### Diagnosed failures and bounded test corrections

- Ten failures across five current-head catalog/migration owners still pin
  **192**, whereas the candidate and both complete current catalog tests use
  **196**. Update only the explicit current revision constants. Historical
  stage heads, topology, old downgrade checkpoints and data-bearing row-survival
  assertions remain fixed. Current-head downgrade message is also bound to
  revision 196's actual forward-only refusal, preserving refusal/state checks.
- Two CP6-M03/M04 Dictionary comparisons use today's named-zone payload against
  a database intentionally migrated only through 03/04. Revision **187** added
  `end_zone_id text NULL` and its distinct-zone CHECK. Assert the exact present
  shape before projecting that one known later column out; M03 also explicitly
  projects its one later CHECK. Full historical set equality remains, including
  the existing M04 relative-anchor nullability projection. Current-head tests
  continue comparing the entire schema. Do not remove a current Dictionary
  field or alter an applied migration to make a historical stage match it.
- Three five-year materialization cases author an **open/Mai** daily source but
  never authorize past occurrence 730. Empty checkpoints are consistent with
  the accepted renewal policy, not proof of missing Objective/Session data.
  These cases test propagation/untimed all-day shape, not renewal. Author dated
  `until_boundary` fixtures ending after the unchanged five-year checkpoint.
  Keep every five-year identity/exception/deletion/all-day assertion. The
  separate open-series 730/renewal tests remain unchanged; no production limit
  is bypassed or widened.
- Home Create layout still expects two `section` children. The accepted rail
  has one result workspace section and one independent Create host `div`.
  Assert exactly two children and both specific direct owners, retaining
  sibling/isolation and Create open/close assertions.
- Schedule form rendering still expects a 94px all-day lane, old `+ 1` action
  and visible profile text. Bind to the accepted Inspector/date-lane contract:
  **150px** collapsed, **192px** after expanding a third item, current show-more
  label, and collapse back to 150px. Retain Inspector item/opener identity,
  coarse-period/date metadata and profile in the accessible name, without
  reintroducing redundant visible metadata or invented clock geometry.

Only eleven existing test files, this ledger and their registry records change.
No product code, generated client, schema/Dictionary or applied migration changes.
No case is skipped, removed, xfailed or silently deprecated; case count remains
unchanged. Static candidate preparation: scoped Ruff/format and Web typecheck
PASS. Pytest/Vitest/Playwright execution of these corrections is **NOT_RUN** and
reserved for the owner. Broad normal acceptance and the subsequent E2E audit/
expansion remain pending; this is not the 27-group gate or a global PASS.

## 2026-12-13 — Fast backend run finds an obsolete Session HTTP inventory

Owner terminal on **e07c1a27f**: ff-only update succeeded; filename check
**546 PASS**, registry/discovery **548/548**, structural integrity PASS.
Selected backend suite: **80 PASS / 1 FAIL in 12.82 s**. The sole failure is
`test_b08_session_http_operations_and_duration_contract_are_explicit`:
its exact path set predates the accepted recording batch and explicit
Non svolta read. The new backend request/projection cases completed; this
is not an all-green backend run. The guarded shell stopped before Web
typecheck/Vitest; all expanded Web runtime assertions remain NOT_RUN.

Reconcile the existing test against current owner routes and the separately
frozen 211-operation Temporal inventory: add exactly
`/activities/{activity_ref}/sessions/editor/batch` and
`/activities/{activity_ref}/sessions/not-performed`, retaining full Temporal
prefixes. Also pin their POST/GET operation IDs. Do not remove set equality,
hide unexpected paths, drop legacy compatibility capabilities, change duration
fields, skip the case or alter production/OpenAPI/generated files. Its other
identity, mapping, duration and input/rejection checks remain intact.
Registry keeps UNREVIEWED for this older file; execution evidence alone is not
semantic qualification.

Correction execution is **NOT_RUN**, reserved for the owner. Next authorized
step is the **whole normal/non-browser suite**, rather than another tiny
filtered rerun: all Backend pytest including PostgreSQL, Web and shared-package
unit tests, eval/observability tooling and prototype contracts, with normal
structural/type checks. E2E/Playwright remains the following separate phase
after normal checks pass. This does not claim a complete 27-group gate,
browser acceptance, lint/format/generated/build success or an upgrade proof.

## 2026-12-13 — Fast Session regression expansion before E2E expansion

Phases 1–2 published at **ba93a2346**: one normative Session contract and technical
owner references, stale routing removed, historical proof retained. Phase 3.1
adds **32 cases** to five existing owners, with no production changes and no
new test files. All new/expanded test execution is **NOT_RUN**, reserved for the
owner. Existing file qualification statuses remain unchanged; the registry
records the new invariant and execution frontier.

| Existing owner | Added cases | Observable coverage |
| --- | ---: | --- |
| `unit/temporal/test_staged_session_deletions.py` | 12 | 101/102 boundary for timing/outcome selections, invalid complete-impact tokens, distinct main/named namespaces and required operation identity. |
| `unit/temporal/test_unstarted_session_review.py` | 6 | DST fallback civil-midnight expiry before/at/after, 100 parts with one resolved and another Activity of the same name, Stop without plan/future replan, unresolved temporal boundary. |
| `session-recording-time-rules.test.ts` | 8 | Earliest now/parent cap, exactly one available minute between adjacent intervals and parent, midnight rollover, non-finite input refusal. |
| `activity-session-recording-editor.test.tsx` | 5 | Footer/X/Escape retain staged removal when continuing, discard never writes; child/main removals form one Save; rejected Save retains draft and stable operation identity for retry. |
| `context-rail.test.tsx` | 1 | Resolve one of 100 parts under its Session-name search; all 99 siblings and search survive refresh, with only the chosen explicit absence written. |

Static preparation only: Web typecheck PASS; changed Python Ruff/format PASS;
changed Web tests formatted. Mypy on the two changed test modules is BLOCKED_ENV
(the copied venv interpreter is unavailable); no mypy PASS is claimed. No pytest,
Vitest or Playwright execution occurred.
Run the selected fast owners together with the existing Inspector, transport,
live panel, runtime-boundary, OpenAPI and Dictionary checks, preserving original
assertions. These model/component tests do not replace real PostgreSQL or browser
geometry. The prior 35 PostgreSQL / 7 browser PASS remains on c13c35e0e.

### E2E audit and next-stage routing

Preliminary inspection: the seven existing authenticated recording journeys are
active (no skip/fixme); retain them. They already cover single named correction,
main+child atomic Save and Activity Edit deletion, two-parent resumed identity,
invalid intermediate drafts/date popup, near-now blank interval, Non svolta
reopening/deletion, and grouped review with partial resolution/search. The two
pressure cases in `home-structure.spec.ts` own 100-part/many-card geometry.
Do not duplicate these as a new parallel suite or treat fixture geometry as API
proof. Legacy standalone Session API tests remain compatibility tests. Immediate
Objective-result deletion in `temporal-stateful-runtime.spec.ts` belongs to the
Objective owner and is not obsolete because Session editors now stage deletion.

**After the owner passes phase 3.1**, audit the adjacent Session browser suites
and extend the existing real journeys where ownership fits: independent named
parts/all-day plan and another viewing zone; multi-interval correction across
parent pause with persisted identity; deletion confirmation then X/Continue/
discard and mixed replacement Save; pending sibling/other Activity retention
across quick absence, recording and refresh; plan-derived review versus early
real Stop; stale/refused Save/retry with canonical readback. Allocate further
journeys only for capabilities that cannot be observed coherently in the
existing ones. Review DST and recurrence instance isolation at their existing
owners before adding overlapping setup. No deprecation or removal is authorized
by filename alone: accepted invariant, actual assertions, current replacement
and evidence must be mapped first. The E2E expansion is deliberately pending
the requested fast-test result, not marked complete or PASS.

## 2026-12-13 — Consolidate the Session contract and remove competing routing

All current Activity Session product rules now live in the existing normative
`docs/domain/decisions/activity-session-operational-lifecycle-v2.md`: identities,
100 named parts / 100 active intervals, live admission and directional cascade,
retrospective hierarchy/pauses, stable invalid drafts, future/minute/DST limits,
three recording sections, explicit absence/reopening, Save-only deletion,
planning locks, recurrence boundaries and grouped review with search/scroll.
Recording/panel references are technical owner maps with direct links, not
competing product contracts or accumulations of old execution banners.
The rail reference retains Cronologia/Objective ownership while routing Session
semantics centrally. Domain/index navigation points to the same authority.

Knowledge coverage: current rules moved centrally; API/migration/source
boundaries remain in the technical reference/Database Dictionary; existing
execution evidence stays in this ledger; abstract import/split/merge futures
stay in the broader Session concept. One UI-only historical result previously
only in the editor reference is retained here: **e1e4d6c**, one real-stack
recording journey PASS in **20.9 s** after graphical reorder; predecessor
**9eefa40** was one PASS in 22.0 s. These do not accept future test expansions.
Removed text is redundant or superseded routing, recoverable in the parent Git
revision; no applied migration, generated client, product code or test changed.

Residual sources reconciled: obsolete independently timed named rows/old panel
status banners, v1 claiming current presentation authority, the frontend B08
NEXT banner, obsolete Salva registrazioni wording and mixed pending/accepted
proof banners. v1 stays historical; the intervals decision still owns planned
envelope semantics. Objective-result immediate deletion and legacy API tests
are separate capabilities, not deprecated Session-editor tests. The owner's
generated backup stash remains untouched, neither reapplied nor dropped.

Phases 1–2 are documentation/routing cleanup only. No tests were run. Prior
owner evidence c13c35e0e (35 PostgreSQL, 7/7 authenticated) and dc6e3683a (2/2
pressure cases) stays scoped to those sources. Next: review/extend the existing
fast-test owners, let the owner execute them, then review and expand real E2E
journeys after the fast checks pass. No speculative full-gate PASS or deprecation
is inferred from filenames. Objectives remain outside this bounded Session work.

## 2026-12-13 — Owner accepts deferred recording deletion on c13c35e0e

Owner log `Markdown incollato(20261213-110459).md` shows the dedicated generated
client backup stash, successful ff-only update from dc6e3683a to **c13c35e0e**,
and the guarded `set -e` sequence completing both requested suites:
- Targeted PostgreSQL: **35 successful cases**, 100%, no failures. The four
  requested modules cover Session recording/editor batches, Activity atomic
  Edit, and both current catalogs at revision **20261213_196**. The subsequent
  browser command and returned prompt establish exit zero; pytest duration is
  not printed in this log.
- Authenticated Chromium: **7/7 PASS in 1.4 min**, one worker, disposable
  PostgreSQL 18.6. Updated journeys exercise prepare-without-persistence,
  Cancel/discard canonical readback, definitive Save, Activity Edit companion
  changes, and real/Non svolta removals alongside existing recording/review cases.
- Production build **430 ms** and bundle budgets PASS: entry **294169 B**,
  lazy Faro **203818 B**. The chunk-size message remains a non-fatal build warning.

This accepts the candidate's targeted transactional deletion and catalog checks;
it is not a full repository gate, manual visual acceptance, or a separately
proven data-bearing production upgrade. The preceding run whose pull aborted
ran the older working tree; its successes are not evidence for c13c35e0e.
The generated client backup remains in the owner's dedicated stash and is not
reapplied over the now-published generated contract. No application changes or
new test execution accompany this evidence update. Previous NOT_RUN notes below
describe the scratch implementation frontier before this owner run.

## 2026-12-13 — Stage recording deletions until the owning editor Save

Approved behavior implemented in both Activity Edit and Session Recording Editor:
confirmation prepares a local removal; **Salva modifiche** commits it, together
with the other edits. **Annulla**, X and Escape follow the existing unsaved-change
confirmation and discard the prepared removals. Popup copy explicitly states
that deletion occurs on Save. This covers real recordings and Non svolta outcomes;
it does not change the separate Objective-result deletion capability.

Both existing Save commands accept the same typed deletion group. The shared
server phase runs in their SERIALIZABLE transaction: ownership, complete recording
snapshot (real Sessions plus explicit outcome timestamps), child-first real
deletion, existing absence reopening, companion changes and final response
receipt. A validation failure rolls back the complete Save. Replaying the same
operation returns its original response without touching newer recordings;
reusing that identity for a different intent is refused. Standalone legacy
commands remain compatible but neither of these editors calls them on confirmation.
A real main cannot be removed while recorded children remain; prepare children
first, then main, in one draft. Main Non svolta reopening retains its existing
inherited-outcome behavior. New named absences cannot be saved orphaned after
removing their main.

Migration `20261213_196` follows 195, adding one private receipt table and two
owner-scoped SECURITY DEFINER routines. Candidate topology is
`249|5|280|111|506|450|621` (534 dictionary objects); PostgreSQL verification
is pending, not inferred from source inventory. Mappings and dictionary align.
OpenAPI and Orval output were regenerated, including the already-existing
Non svolta read that was absent from the published client. Its stable operation
ID is now explicit; the frozen Temporal inventory reconciles 209 to 211 actual
operations (published prior contract had 210). No HTTP endpoint was added here.

The existing new-recurrence conversion is a separate transaction: combining it
with pending deletions is refused with guidance to save deletions first. Wide
series edits likewise cannot silently drop per-instance removals. Ordinary
instance edits, including companion title changes, use the atomic Save.

Focused scratch verification before the owner requested to run remaining tests:
- Web: 212 PASS across seven focused files; final editor rerun 56 PASS after the
  last local-state cleanup. API client: 11 PASS. Web/client typechecks PASS.
- Backend pure/schema/inventory: 52 PASS. Scoped Ruff and mypy (eight files) PASS.
- Production build and bundle budgets PASS (entry 294103 B; lazy Faro 203818 B).
- Registry and filename integrity PASS: 548 registered/discovered records.
- PostgreSQL cases collected only: 35 across the editor, atomic Edit and two
  catalog modules. Actual PostgreSQL/upgrade and seven updated authenticated
  browser cases are **NOT_RUN**, delegated to the owner's WSL environment.
- Scoped ESLint retains 20 pre-existing violations in three touched legacy
  files; the same rule/count inventory was reproduced on remote baseline
  `0741b696c` before restoring candidate content. No full-lint/gate PASS claimed.
- The generator wrapper rejects this host's Node/pnpm engine versions; export
  and installed Orval 8.26 CLI ran directly with the repository config, followed
  by normal generated-file formatting. Generated code was not hand-edited.

Owner runs the two PostgreSQL behavior modules and two current-catalog modules,
then all seven authenticated cases in `temporal-session-recording-editor.spec.ts`
with Chromium and one worker. The existing auth stack upgrades Alembic to head.
Previous owner 7/7 recording and 2/2 scroll evidence below remains attached to
its previous source, not this new transactional deletion behavior.

## 2026-12-13 — Owner accepts both nested-scroll pressure cases

Owner terminal rerun on `dc6e3683a` (ff-only update from b23f50b01),
`e2e/home-structure.spec.ts --workers 1 --grep "Review and History keep"`:
**2/2 PASS in 5.0 s**, at 1856px and 1121px. The retained assertions now
complete: 12 Activity cards, 100 children plus main per card, three visible
standard rows, reserved scrollbar space, independent inner/outer scrolling,
last-card reachability, stable page scroll/rail geometry, canonical border
color after skin, and 25 History cards with bounded scrolling. Test-mode build
(436 ms) and bundle budgets PASS (entry 294203 B; lazy Faro 203818 B).

This confirms the viewport preparation diagnosis; no production fix was
needed after b23f50b01. The 21 other structural cases passed in the previous
b23f50b01 run; this filtered rerun is not a new unfiltered 23/23 on one SHA.
The authenticated 7/7 in 1.5 min with disposable PostgreSQL 18.6 remains
separate b23f50b01 evidence. Proxy ECONNREFUSED messages remain from ancillary
fixture reads to the absent backend; they do not prove API success or invalidate
these fulfilled geometry assertions. Full repository gate and manual visual
acceptance remain separate.

Update the Home rail reference and exact browser registry entry with the
accepted rerun. Also restore the Apple account-grant test's original generic
audit note: the preceding documentation edit had mistakenly attached the
Home viewport failure note there. No Apple test, status or behavior changed.

## 2026-12-13 — Owner recording acceptance and scroll-test viewport setup

Owner log `Markdown incollato(20261213-093609).md` shows the ff-only update
87ed46e8f → b23f50b01, followed by both requested suites, one worker:
- Authenticated Chromium: **7/7 PASS in 1.5 min**, real disposable PostgreSQL
  18.6. This includes the expanded three-child review journey: main prerequisite,
  Cancel, main timing save, child quick absence, another child's timing save,
  pending sibling retention under Session-name search, final resolution and
  canonical readback. Production build (401 ms) and bundle budgets PASS.
- Home fixture/browser: **21 PASS / 2 FAIL in 27.5 s**. Both pressure cases
  (1856px and 1121px) pass the rail-height bound, 101 rendered Session rows,
  three visible standard rows, scrollbar/button separation, independent inner
  scroll and positive outer scroll offset. They stop at the first final-card
  viewport assertion, before the border and History pressure checks.
  Test-mode build (402 ms) and bundle budgets PASS.
- Proxy ECONNREFUSED noise concerns the fixture suite's existing ancillary API
  reads to an absent backend. It is not the reported assertion failure; the
  authenticated run starts its own real stack and passes.

The new pressure test opened Home at the page top, where content above Today
can leave the lower rail outside the browser window. Setting the outer list's
scrollTop moves that list, never the Home page. Checking the last card against
the browser viewport without first positioning the rail mixes those scroll
boundaries. Correct **test setup only**: scroll the complete rail into view,
assert its full viewport inclusion, then exercise the two internal scrolls.
Keep both final-card viewport assertions and add checks that window.scrollY
stays unchanged during internal scrolling. Heights, row counts, data pressure,
color checks and timeouts are retained; no application, API or auth changes.

The existing registry records now distinguish the owner-verified 7/7 from the
fixture failures and the pending viewport-setup rerun. Focused source checks PASS: E2E ESLint, changed test/registry/rail-doc Prettier,
filename/registry integrity (547 discovered/registered), and discovery of exactly
the two pressure cases. The test adds seven lines: full rail viewport setup and
page-scroll isolation; the previous final-card assertions remain. Corrected
browser cases remain NOT_RUN
in scratch because Chromium is unavailable (previous BLOCKED_ENV); rerun the
two cases with `--grep "Review and History keep"` in the owner's WSL.
Full gate and manual visual acceptance remain separate.

## 2026-12-13 — Bound review/history lists and clarify main/secondary actions

Approved correction after owner clarification: the reported disappearance was
Non svolta on the main, whose existing canonical cascade includes children.
Keep that rule. Show the unresolved main first, indent secondary rows with tree
connectors and disable their quick Non svolta/Registra until main recording is
saved. Explain the prerequisite and cascade beside the list. Independent-child
mode stays directly actionable; clicking the card still opens the shared editor.
A secondary outcome resolves only that target; pending siblings remain.

Remove the review intro sentence. Preserve canonical card border colors after
the generic skin, for review and History. Size containment stops the rail's
contents from growing the Home grid; existing outer card-list scrolling now
works in both tabs. Review Session lists scroll independently after about three
standard rows, reserve scrollbar space and accept keyboard focus. Long names
wrap instead of overlapping buttons. No schema/API/generated changes.

Review search includes Activity title, queue fallback descriptions and canonical
names of every configured Session, including resolved ones. Keep pending owner
cards mounted but hidden while filtering so a name absent from current queue
rows can still load. Resolving a searched Session leaves matching owner cards
with other pending work visible. All-resolved cards leave the canonical queue.

Regression boundary: expand the existing rail fixture to three children, reverse
queue order, saved-main gating, sibling retention and name search after partial
resolution/initial reload. The existing authenticated journey now uses three
children, asserts disabled actions before main save, then main save, one quick
absence, a child timing save, remaining sibling and final absence, with canonical
readback. It retains its unique auth slot; no extra sign-in journey.
Existing Home structural browser suite adds 1856/1121px pressure cases with
12 Activities, 100 children each and 25 History cards: three visible rows,
independent scroll offsets, last-row reachability, stable rail geometry,
scrollbar/button separation and canonical accent after skin.

Focused evidence on the dirty scratch candidate based on fb24b2aa3:
- PASS: three selected regressions FAIL against the two original review
  components (ordering/gating and Session-name retention) and PASS after the fix.
- PASS: 113 Web cases across rail (22), remote Inspector, recording editor,
  time rules and runtime boundary; Web typecheck; changed Web/registry Prettier;
  card/test ESLint; filename and registry integrity (547 discovered/registered).
- PASS: current production Vite build (987 ms) and bundle budgets (entry 294103 B,
  lazy Faro 203818 B). The existing large-chunk advisory remains.
- FAIL (pre-existing): ContextRail ESLint react-hooks/set-state-in-effect at
  setPastLoading(true) in the unchanged History loading effect. It also exists
  in the remote baseline; no new hook suppression or unrelated flow rewrite.
- BLOCKED_ENV: new fixture-browser execution cannot start Chromium in scratch;
  the system launcher points to a missing executable and the browser download
  returns HTTP 403. No geometry PASS is claimed. The two pressure cases are
  present and discoverable. Expanded auth journey: NOT_RUN here, discovery still
  finds seven unique-account journeys; owner WSL/PostgreSQL remains authoritative.
- NOT_RUN: manual visual acceptance and the complete 27-group repository gate.

Owner commands after the usual ff-only pull on this branch:
`pnpm --filter @dante/web exec playwright test e2e/home-structure.spec.ts --workers 1`
and `pnpm --filter @dante/web exec playwright test --config playwright.auth.config.ts --project chromium --workers 1 e2e/auth/temporal-session-recording-editor.spec.ts`.
The owner's previous 1/1 on 87ed46e8f remains evidence of the preceding journey,
not these expanded assertions. Full repository acceptance is separate.

## 2026-12-12 — Owner focused grouped-review journey PASS on 87ed46e8f

Owner terminal transcript shows the fast-forward to `87ed46e8f`, then the
recording-editor suite filtered by `Review groups unresolved Sessions`:
**1/1 PASS in 23.6 s**, Chromium one worker, disposable PostgreSQL 18.6 and
loopback SMTP capture. Production build (516 ms) and entry/Faro bundle budget
checks PASS. The supplied console output is the evidence; no trace was required.

The complete new journey now passes: one Activity card with two unresolved
Sessions, accepted planned-time label, shared-editor entry from row and card,
Cancel without writes, main-only timing preserving unresolved child, quick
explicit child non-performance, canonical facts/marks/queue readback and
refresh retaining the search. It resolves the reported planned-time failure;
the preceding account-isolation correction also reaches successful sign-in.

This is the focused review journey on `87ed46e8f`. Preserve the other six
passes from the prior run separately; no seven-journey same-SHA or full repository
gate PASS is claimed. Prior PostgreSQL Session Panel/Home workspace proof
remains on `5d1ae086d`. Manual visual acceptance remains separate.
This update changes documentation only.

## 2026-12-12 — Load review placement independently of viewport observation

Owner rerun after the account-isolation correction, log
`Markdown incollato(20261212-101647).md`: **6 PASS / 1 FAIL in 1.4 min**,
Chromium one worker with disposable PostgreSQL 18.6. Authentication now
succeeds and the new review journey reaches its card. The planned-time assertion
expects 09:00 but receives only the provisional verification date
(`Da verificare dal 11 dic, 09:40`). Build (450 ms) and bundle budgets PASS.
The log does not print HEAD; this is the rerun after the `541cf16d9`
account fix, not a new whole-gate acceptance.

The card deferred its /children read until IntersectionObserver reported
visibility. DOM presence could therefore retain the provisional date without
loading accepted placement. Remove that viewport gate: mounted/filtered review
cards request canonical details immediately, retaining abort/obsolete-response
protection and resolved-instant/DST/viewing-zone formatting.
The browser journey explicitly scrolls the card into view and retains the
original 09:00 assertion; no retry or timeout increase.

Focused candidate evidence based on `541cf16d9`: the new component regression
(with an observer that never emits a visibility notification) FAILS before
and PASSES after; all 111 Web cases across rail/remote/editor/time/runtime PASS.
Web typecheck, card/E2E ESLint, changed Web Prettier, naming/registry PASS.
Playwright discovery selects the single new review journey for a focused rerun.
Updated real-browser execution, manual review and the full repository gate
remain NOT_RUN. The original source candidate's first-six passes and preceding
PostgreSQL evidence remain separate; no API/schema/migration change.

## 2026-12-12 — Isolate recording journeys after the seventh sign-in hits 429

Owner log `Markdown incollato(20261212-100407).md` on `5d1ae086d`:
`test_session_panel.py` and `test_home_workspace.py` complete at 100% without
failures (11 successful progress markers); the `set -e` shell continues into
Playwright, proving exit zero. The supplied log has no pytest duration.
Authenticated Chromium reports **6 PASS / 1 FAIL in 1.5 min**, one worker.
The first six recording journeys pass. The added grouped-review journey fails
at `signedInPage` before any feature assertion: POST auth/signin returns 429
where setup requires 200. Production build and entry/Faro bundle checks PASS.

Diagnosis: journeys five, six and seven reused slot 4 / synthetic account 84.
The real-stack auth config deliberately sets sign-in token capacity to 2,
and the limiter keys by normalized email. The third recent sign-in exhausts
that account's bucket. Give the sixth journey slot 3 and the seventh slot 2:
all seven now use distinct seeded slots 8,7,6,5,4,3,2. The helper maps these
to 21 distinct existing accounts across Chromium/Firefox/WebKit, all within
the runner's 431-account seed pool.

This change is exactly two test account arguments. The real sign-in HTTP 200
assertion, feature assertions, auth limits, helpers, retries, timeouts and
application/API/database source stay intact. Focused checks PASS: E2E
Prettier/ESLint, seven unique slots and valid cross-browser seeded accounts,
naming/registry integrity, and discovery of the same seven journeys.
The updated seven-journey browser run remains NOT_RUN; the review journey
itself remains unverified until it proceeds beyond setup. No global PASS.
The prior PostgreSQL/first-six evidence stays attached to `5d1ae086d`.

## 2026-12-12 — Grouped Da verificare, shared recording entry and quick explicit absence

Approved implementation: one card per Activity with title, canonical placement
labels, shared Activity color and unresolved Session names. Search matches
title/Session names; refresh preserves it. The counter counts cards. Non-Session
Reality/Objective/reconciliation controls remain owned by their existing flows.
Row Registra, heading, card body and keyboard all mount the same
ActivitySessionRecordingEditor as Inspector, outside the per-card lifetime.
The editor and labels share the Timeline's selected/effective viewing zone;
named-zone clocks use resolved instants, preserving DST fold choices.
Optional placement details load when cards enter view and abort when obsolete.

Quick Non svolta uses the existing atomic editor batch with no timing commands,
one explicit target and a stable operation id. It confirms the canonical mark
before invalidating/reloading; refusal or missing readback keeps the row and
shows an error, and retry retains the id. Main cascade is unchanged and no
Activity/Objective/Reality completion is inferred. In-flight duplicate actions
are blocked. Superseded queue responses cannot resurrect resolved cards.
The Python Session-review projection now admits untouched children immediately
after a real main Stop before plan end; an open/paused main still suspends
notices. Without a real Stop, all current Activity intervals must have ended.
Legacy reason/purpose codes and response schema remain unchanged.

Focused scratch evidence on the candidate based on `281123424`:
- PASS 110 Web cases across rail, remote Inspector, recording editor, interval
  rules and Timeline runtime; PASS 29 non-PostgreSQL projection/panel cases.
- Before the change, 11 selected Web regressions FAIL on the original rail;
  5 Backend cases FAIL on the original projection. Candidate sources restored
  before the passing runs. No weakened refusal assertions or timeout increases.
- PASS Web typecheck; changed Web Prettier; Ruff check/format on Backend paths;
  new card/remote/runtime/E2E ESLint; naming/registry integrity.
- The rail retains its existing chronology set-state-in-effect lint finding,
  also reproduced on the original rail source; no complete ESLint PASS claimed.
- Playwright discovery now includes seven real-stack journeys. The added review
  journey proves grouping/search, row and card entry, cancellation without writes,
  main-only recording preserving unresolved child, quick absence, canonical
  facts/marks/queue readback and search-preserving refresh.
- NOT_RUN updated real PostgreSQL integration, real-browser execution, manual
  visual acceptance and the full repository gate. Previous owner acceptance
  below remains on its original source. No migration, SQL capability, API schema,
  generated-client change or catalog-count change; candidate head stays 195.

## 2026-12-12 — Owner acceptance of direct Registra on c444fe1bb

Owner console transcript shared on 2026-12-12 records the fast-forward to
`c444fe1bb` and execution of
`e2e/auth/temporal-session-recording-editor.spec.ts` with
`playwright.auth.config.ts`, Chromium and one worker:
**6/6 PASS in 1.5 min**, using disposable PostgreSQL 18.6 and loopback SMTP capture.
The updated reopen journey exercises Registra directly from Sessioni non
registrate, keeps the saved main summary read-only, saves and reads canonical
child timing, then deletes the child before continuing the absence checks.
Production build (473 ms) and entry/Faro bundle budget checks PASS; Vite's
large-chunk advisory is non-failing.

This supplies the previously pending browser evidence for the direct action.
The standalone Backend/current-catalog tests were not rerun in this transcript;
their earlier focused acceptance remains on `4a1438063`. No new source/API/DB
change accompanies this documentation update. Manual visual acceptance and the
full repository gate remain separate. The next approved work is grouped
Da verificare with direct shared-editor entry, quick explicit Non svolta and
unresolved children appearing after real main Stop before planned Activity end.

## 2026-12-12 — Direct Registra action for unregistered children

Owner-requested addition: every Sessioni non registrate row offers Registra
beside Non svolta, including when a real main is already saved. It reuses the
existing assignChild-to-first-parent path already used by reopened named
outcomes; it does not enter main/sibling correction. Other parent intervals
remain available through the existing per-parent add/resume menu. The main
stays read-only, child timing is provisional until Save and removing that
draft returns the row to the lower section. With an open live main and no
editable retroactive parent, the direct action is disabled. No API, persistence,
migration, timing constraints or inherited-absence behavior changes.

Focused scratch evidence on the candidate based on `cbddebcd3`:
- Four new component regressions FAIL on the original source (saved main with
  existing sibling, two saved main intervals, draft main, open live main).
- PASS 65/65 Vitest cases across recording editor (56) and interval rules (9).
- PASS Web typecheck, product/E2E ESLint, changed Web Prettier, naming/registry.
- Existing six-journey Playwright inventory retained; the saved-absence reopen
  journey now also registers an untouched child directly, asserts unchanged
  read-only main summary, saves, checks canonical facts and removes the child
  before continuing the existing explicit-absence/deletion checks.
- NOT_RUN updated real-stack browser execution, manual visual review and full
  repository gate. Prior owner 6/6 PASS below remains on `4a1438063`.

## 2026-12-12 — Owner PostgreSQL/catalog and six-journey acceptance on 4a1438063

Owner log `Markdown incollato(20261212-090355).md` records a fast-forward to
`4a1438063` on `feature/timeline-temporal-operational` and the focused run:

- Backend: `test_activity_inspector.py`, `test_current_catalog.py` and
  `test_database_current_catalog.py` reach 100% with 18 successful progress
  markers and no failures. The `set -e` shell continues to Playwright, proving
  exit zero. The log omits the textual pytest summary and duration; neither
  duration nor a separate full-backend gate is inferred.
- Authenticated Chromium recording-editor suite: **6/6 PASS in 1.3 min**,
  one worker with disposable PostgreSQL 18.6 and loopback SMTP capture.
- Production build and entry/Faro bundle budget checks PASS. Vite's large-chunk
  advisory is non-failing and separate from the passing bundle budget.

This is focused acceptance of candidate migration 195 and its catalog, API
child-first deletion refusals, preserved facts/named configuration, current-time
warning and shared correction/deletion controls. The same six-journey suite
also retains atomic main/child recording, preserved identities and pause
readback, parent placement through invalid drafts, explicit absence versus
unregistered children, correction and confirmed deletion.
No code, migration, API or test changes accompany this evidence update.
Manual visual acceptance, persistent workstation DB migration and the complete
repository gate are not established by this disposable-stack run.
Next approved implementation remains grouped Da verificare, direct entry into
the shared editor, quick explicit Non svolta and unresolved children after a
real main Stop before the planned Activity ends.

## 2026-12-11 — Future warning, stable correction actions and main deletion guard

Approved fixes: a time beyond the current minute reports the future limit,
including an impossible blank second end; interval/pause constraints remain.
Correggi/Annulla and Elimina registrazione stay in one right-aligned interval
action group. A real main cannot be deleted while any saved child real attempt
or Non svolta remains: explicitly remove children first, then the main.
Recording editor and Activity Edit disable the action with the same explanation;
forward migration 195 enforces it inside the existing owner-scoped function,
retaining ownership, Activity serialization and impact-fingerprint checks.
API refusal is HTTP 409 `temporal.activity_session.children_recorded`.
Explicit main absence reopening/cascade and Activity/series hard-delete semantics
remain as established. No implicit deletion of real children or Schedule changes.
Dictionary, DB reference and both current catalog assertions follow `_195`;
topology remains `248|5|278|111|505|448|619`.

Focused scratch evidence: 148/148 Vitest cases PASS across recording editor,
Activity Edit/Inspector, remote Inspector and interval rules. Four new component
regressions FAIL on the original editor source, then PASS with this candidate
(child open/ended/absent veto and adjacent correction actions). Existing
near-now cases now assert the explicit future warning and revalidation after
clock advancement. Backend regressions cover running/paused/ended children,
owner refusal, unchanged facts after refusal, child-first deletion and saved
child absence. Existing E2E group journey adds disabled main deletion during
correction, adjacent Annulla/Delete and child removal with canonical readback.
PASS: Web typecheck; recording component/remote/E2E ESLint; changed Web
Prettier; Ruff for migration/API/integration/catalog files; SQL and PL/pgSQL
parsing; four direct Dictionary scope checks; naming and test registry integrity.
Pre-existing lint findings in Activity Edit and component fixtures remain outside
that scoped ESLint PASS. The Escape test now waits for dialog focus before the
key event, preserving its no-deletion/no-editor-close assertions.
New PostgreSQL/catalog, real-browser execution, manual review and full repository
gate remain NOT_RUN here; prior acceptance below is not transferred to `_195`.
Next step remains grouped Da verificare/direct editor/quick Non svolta admission,
including unresolved children after a real main Stop before planned end.

# Timeline / Temporal-Operational — Live Execution Ledger

## 2026-12-11 — Exact Registra assertion after adding Elimina registrazione

Owner log `Markdown incollato(20261211-105146).md` on `6f6025b27`:
authenticated Chromium 5 PASS / 1 FAIL in 1.3 min, one worker and disposable
PostgreSQL 18.6. The failing named-Session journey successfully saves and
reopens with Correggi visible, then its negative Registra assertion matches
the new Elimina registrazione button through partial accessible-name matching.
The other five journeys pass, including the expanded explicit-absence,
confirmation cancellation and deletion/readback journey.

Use exact accessible-name matching for the Registra absence assertion and
positively assert Elimina registrazione remains visible. No removed assertion,
timeout increase, product/API/DB change or changed test intent.
Focused candidate checks: Prettier, E2E ESLint, naming/registry PASS; Playwright
discovery selects exactly the one failed journey.
Owner focused rerun received 2026-12-11 on `edb80ac2c`: PASS 1/1 in 24.7 s,
Chromium one worker with disposable PostgreSQL 18.6. It verifies the named
Session registration, exact Registra absence beside Elimina registrazione,
correction with preserved Session identity and canonical pause readback.
The reported selector failure is resolved. Preserve the earlier five passes
on `6f6025b27` separately; no same-SHA six-journey or full gate PASS claimed.
Production build and entry/Faro bundle budget checks also PASS in the rerun.
Manual visual acceptance and the full repository gate remain separate.


## 2026-12-11 — Explicit unregistered/absent sections and confirmed deletion in recording editor

Approved scope: three parts (timing, Sessioni non registrate, Sessioni non svolte),
missing-row section in amber; only explicit Non svolta choices persist. Untouched
children stay unresolved after Save. Main Non svolta retains its cascade. Both
empty lower sections disappear and draft choices exclude absent children from
parent interval menus until cancelled/reopened.
Elimina registrazione reuses Edit’s confirmation and owner-scoped commands for
real ended/open attempts and saved Non svolta; actual attempt deletion uses the
current impact fingerprint. It commits immediately, preserves unrelated drafts,
reloads canonical facts and leaves the editor open. Cancel/Escape does not issue
a write; conflicts/changed preview do not remove local factual history.
Confirmation CSS is shared by the same component, extracted without restyling
from Activity Edit. No API/migration/database schema change.
Focused scratch verification on the worktree based on `824e4b344`:
- PASS 140/140 Vitest cases across recording editor, Activity Edit/Inspector,
  inspector remote and time rules; this includes 48 recording-editor cases.
- Six new regressions fail on the original editor source, then pass on this
  candidate (untouched-save, explicit partition, main/named open/ended deletion).
- PASS Web typecheck; recording-editor/shared-dialog/E2E ESLint; Prettier,
  naming/registry, unchanged extracted confirmation CSS and documentation links.
- Playwright still discovers six authenticated recording journeys; the existing
  reopen journey now proves explicit child absence, cancellation and confirmed
  deletion of both absence and real timing with canonical reads.
- NOT_RUN new real PostgreSQL/browser execution and manual visual acceptance.
  Earlier c14c19f51/e71c88768 browser evidence stays on those source revisions.
  No full repository gate PASS claimed.
Next step remains grouped Da verificare, direct shared-editor entry and quick
explicit Non svolta; main Stop should expose unresolved children before plan end.
These queue changes are approved but NOT implemented by this editor candidate.


## 2026-12-11 — Align recording summaries, hide empty absence groups, prepare work tabs

Approved visual scope: Non svolta below the main/named Session name; recorded
interval dates below their interval label, both left aligned with actions right.
Hide Sessioni non svolte whenever no rows remain, including no-child main and
all-children-assigned states; unassigning a child restores the group. Work rail
tabs increase from 10px to 14px/600; remove DA DANTE A TE. No queue admission,
navigation, persistence, API or database change.
Regression evidence: empty-group and heading checks fail before the fix, then
53/53 focused Vitest checks PASS (recording editor, time rules, context rail).
Web typecheck PASS. Recorded-source and browser-file ESLint PASS; context rail
has a pre-existing react-hooks/set-state-in-effect finding in chronology loading,
verified unchanged against its GitHub baseline. No complete lint PASS claimed.
Existing real-stack recording journeys now assert summary alignment and absence
of the empty group before/after save; existing Home structural cases assert tab
font and fit at desktop widths.
Owner evidence `Markdown incollato(20261211-090842).md` on `c14c19f51`:
- Authenticated Chromium recording suite: six cases started with one worker,
  disposable PostgreSQL 18.6; exit zero proven by the `set -e` shell proceeding
  into the second command. Its textual summary/duration is absent from the log;
  do not invent either. This includes the new alignment/empty-group checks.
- Home fixture structural composition: 11/11 PASS in 8.7 s with one worker,
  including desktop tab 14px/600, text fit and removed kicker checks.
- Production and fixture builds plus entry/Faro bundle budget checks PASS.
- ECONNREFUSED 127.0.0.1:8000 appears only during the fixture phase, whose
  optional data reads have no active backend. This is not API acceptance and
  does not negate the structural assertions; no product fix inferred from it.
Manual visual acceptance and the full repository gate remain separate.
Prior explicit 6/6 in 1.0 min remains attached to e71c88768.


## 2026-12-11 — Consolidated recording-editor workflow reference

Documentation-only consolidation in the existing frontend recording-editor
reference: entry/state and persistence tables; main/independent Session choices;
dynamic remaining children and cascade; timing constraints; correction to review
or actual timing; local vs footer Cancel; saved-outcome Edit protections; current
acceptance and source links. Domain review wording now resolves the formerly
deferred explicit Session disposition without changing queue admission rules.
Direct Da verificare editor navigation and desk/tab refinements remain open;
recording never implies completion of unrelated Objectives or Activity outcomes.
No code/API/DB/test changes. Existing 6/6 Chromium evidence on `e71c88768` is
preserved as source-candidate evidence; no new application test or global PASS.

## 2026-12-11 — Session recording editor visual finish and footer Cancel

Owner-approved visual scope: remove the collapsed main header separator, keep
Annulla beside Save in a persistent footer, and present Sessioni non svolte as
indented connected rows for cascade and dynamic remaining children. No changes
to Session timing, outcome persistence, correction rules or PostgreSQL.
Cancel reuses X's close callback and saving guard, discarding provisional edits.
Focused regressions fail before the change: three Cancel states and semantic
list rendering in cascade/dynamic cases. After the change, scratch Vitest PASS
43/43 (recording editor + time rules); Web typecheck, product/E2E ESLint,
Prettier, naming/registry PASS. Playwright discovers all six existing journeys;
the reopen journey now checks the collapsed separator, connected-list content
and footer cancellation followed by canonical absence readback.
Owner console evidence received 2026-12-11 on source `e71c88768`:
all six authenticated Chromium journeys PASS (6/6 in 1.0 min, one worker),
using disposable PostgreSQL 18.6. Build and bundle budget checks also PASS.
This includes the collapsed main separator, Sessioni non svolte list content,
Cancel without persisting the provisional absence, subsequent save/reopen and
actual recording. Manual visual acceptance of the layout remains separate.
No full repository gate PASS claimed.


## 2026-12-10 — Reopen saved non-performance and treat it as a registration in Edit

Approved correction: Sessioni non svolte label; Correggi returns to the initial
choice, Save without a choice restores review, Registra may replace the explicit
absence with factual timing. Main reopening includes its cascade. Edit displays
non-performance as a record with confirmed removal and the existing protection
rules for main vs completed named Sessions. Source migration 194 adds immutable
before/after operation receipts and replay protection. Owner evidence on `96d650500` is recorded below.
Scratch evidence on the worktree based on `ac7354df4`: Web typecheck PASS,
131 focused Vitest checks PASS (recording editor, Activity edit, settings and
Inspector remote boundaries), product/E2E ESLint PASS except existing unrelated
ActivityEditPanel assertions/memoization warnings; Python Ruff, Dictionary schema
and scope PASS. SQL/PLpgSQL syntax parses, without claiming an executed migration.
Owner output `Markdown incollato(20261210-105958).md`, 10 December 2026:
OpenAPI/Orval generation and Web typecheck PASS. The six-file PostgreSQL/backend
block reached 100% and exited zero, including migration/catalog reconciliation,
Session correction/replay/rollback, Activity snapshot/replan and capture policy.
The same candidate then ran all six authenticated recording-editor Chromium
journeys with one worker: 6/6 PASS in 1.0 min on disposable PostgreSQL 18.6.
The new non-performance -> reopen to review -> actual recording journey passed.
This accepts the focused correction scope on one published source candidate;
manual visual review and the full repository gate remain separate.


## 2026-12-10 — Preserve add-Session activation while confirming an invalid main clock

Owner rerun `Markdown incollato(20261210-083751).md` on `36f3ad7d5`:
Chromium 4 PASS / 1 FAIL (2.8 min). The remaining journey reaches the inverted
main range, clicks Registra sessione, then cannot find Lettura. The clock blur
can synchronously insert validation above the pressed button and move its target
before mouseup. Keep mouse focus on the clock until click activation, then focus
the trigger and open the menu together; keyboard activation uses the same click.
No changed time bounds, hierarchy or timeout. The existing component regression
now covers mouse down/up from a focused invalid clock; it fails before the fix.
The real-stack scenario asserts menu visibility immediately after the first click.
Focused scratch verification: component Vitest PASS 27/27; Web typecheck PASS;
Prettier and test registry PASS. ESLint product/E2E files PASS; the existing
component test file still reports ten unrelated require-await/no-base-to-string
errors outside the changed mouse interaction. No full lint or gate PASS claimed.
Owner acceptance received 2026-12-10 on `9cbce88a0`: the focused real-stack
Chromium journey `Inspector preserves editable child clock` PASSED (1/1 in 22.3 s,
1 worker, disposable PostgreSQL 18.6). It covers first-click menu opening while
the main clock is invalid, child clock correction, stable parent placement and
the date popup. This confirms the reported click regression is resolved.
The preceding four passes belong to `36f3ad7d5`; this focused result does not
claim all five journeys or the full repository gate passed on one new SHA.


## 2026-12-09 — Owner evidence: 49 Web PASS, backend exit zero, Chromium entry race

Owner output `Markdown incollato(20261209-112735).md` on published candidate
`4134af663` shows successful OpenAPI/Orval generation, naming/registry,
Web typecheck and 49/49 Vitest checks. The targeted backend block reaches
100% and the shell proceeds into Playwright: exit zero, without a printed
pytest summary. Preserve the owner's generated client changes.

Chromium: 2 PASS, 3 FAIL, 6.6 minutes. All three failures wait for the first
main date trigger in setClock. The helper tested Registra with immediate
count() before the asynchronous editor reads completed, skipped the initial
choice and waited for clocks that were still collapsed. It now waits for
Registra OR the date trigger, clicks Registra if visible, and asserts the
clock controls appeared. No timeout or functional assertion is relaxed.
This is a test-entry correction; the three real journeys still require the
owner rerun before recording Chromium PASS. Product source and DB unchanged.


## 2026-12-09 — Scelta Registra / Non svolta e sezione dinamica (candidate)

Esito persistente indipendente da una Sessione reale, migrazione 193; principale
con cascata, scelta per interne indipendenti, sezione dinamica sotto il gruppo.
Scrittura atomica con le registrazioni, lettura owner scoped e blocco di nuove
esecuzioni incompatibili. Queue e desk escludono gli esiti espliciti conservando
le regole di ammissione; card e dettaglio indicano Non svolta.
Verifica sul worktree modificato basato su `1b16aeb729abf40436395a994870d0ffee0a4330`:
- PASS: Web `tsc --noEmit -p apps/web/tsconfig.json`; ESLint dei componenti modificati.
- PASS: Vitest dei file `activity-session-recording-editor.test.tsx`,
  `activity-session-card-controls.test.tsx`, `activity-planned-sessions-card-detail.test.tsx`: 40/40.
- PASS: Ruff 0.16.2 sui file Python modificati, naming/registro test, schema delle nuove
  voci Dictionary e conteggi standalone; parser SQL/PLpgSQL pglast sulla migrazione.
- NOT_RUN: migrazione e regressioni PostgreSQL, Chromium reale, rigenerazione OpenAPI/Orval
  e gate completo owner. `uv run --locked` bloccato qui da uv 0.13.13 vs 0.12.5 richiesto;
  Python di sistema 3.12, progetto 3.14. Parsing SQL non equivale a migrazione eseguita.
- Check aggiuntivo dell'intera directory Temporal: FAIL preesistente RET504 in
  `draft_vault_api.py:328`, fuori dai file modificati. Nessun PASS globale.

La verifica reale va eseguita dopo aggiornamento DB a 193 e rigenerazione client
con il toolchain dell'owner. Pubblicazione sul branch richiesta dall’owner tramite connettore GitHub.

## 2026-12-09 — Spostamento degli orari con le frecce (candidate; verifica locale parziale)

Nel pannello Registrazioni delle Sessioni, confermare una freccia che porta
temporaneamente Fine prima di Inizio (o viceversa) conserva il valore scelto,
segnala la durata minima e consente di spostare l'altro estremo. Salva rifiuta
la bozza invalida; restano i limiti del passato, dei vicini e delle secondarie.
Regressione di componente con orologio fissato e controllo del rifiuto del
salvataggio: Vitest mirato 33/33. Verifica visiva nel browser dell'owner e
gate completo ancora da eseguire; nessun cambiamento a backend o database.

## 2026-11-27 — Keep an impossible recording end empty (candidate; owner review pending)

When the previous interval ends too close to the current or parent cap,
confirming the next end no longer displays an end earlier than its start.
The end stays empty while the user adjusts the existing intervals; no
neighboring factual clock is rewritten. The frozen-clock component regression
now checks this state and recovery once time advances. Scratch Web typecheck
and focused Vitest passed (32/32); owner real-app review remains pending.

## 2026-11-27 — Confirm the segmented clock as one control (candidate; NOT_RUN)

Owner run at ef40e305f: typecheck and registry PASS, 274/276 Vitest
(21/23 recording editor). The confirmed future end and earlier-than-minimum
start did not normalize. The shared clock now invokes the recording
normalizer after the child segment blur, as one synchronous confirmation.
Focus transitions within a clock do not confirm it; selecting a clock
option or spinner does. The normalized value reconciles local segments
even when the parent controlled value returns to its former value.
Existing clock callers without a normalizer retain their focus behavior.
Both regression expectations are retained, with real focus transitions
and checks that preceding values remain unchanged. No CSS, API or DB changes.
Owner verification pending.

## 2026-11-27 — Restore start-first interval defaults (candidate; NOT_RUN)

Add defaults the next start to the preceding end plus one minute.
When there is no feasible duration, leave the end empty, never the
start when the preceding end is known. Applies to main, independent
and parent-scoped named Sessions. Provisional starts outside available
space are not valid facts; Save still checks the minimum pause,
duration, current time and parent bounds. No layout or backend change.
Updated component and real-stack assertions; owner verification pending.

## 2026-11-26 — Revalidate incomplete factual ranges without a latched draft flag (candidate; NOT_RUN)

A near-now interval with no feasible minute must still respect its absolute
end cap when the user confirms that clock. Missing values are derived from
the actual controls, not a persistent unconfigured flag. Save revalidates
actual times, including the minimum gap, against the current clock. An
impossible slot reports the preceding interval's latest end instead of a
generic outside-limit error. Existing neighboring ranges are not silently
rewritten. Added frozen-clock component regression for 19:13 / 19:14 /
19:23 and recovery after time advances; pure slot boundary regression.
No layout, API or PostgreSQL changes. Owner-local tests pending.

## 2026-11-26 — Factual interval feedback and shared clock (candidate; NOT_RUN)

Conferma del campo con clamp automatico; rimosso Adatta ai limiti.
Messaggi locali con limite reale, bordo riga e solo orario interessato.
Nessuno spazio: precompilare la fine massima se disponibile, non
inventare un inizio incompatibile né replicare un intervallo completo.
Picker TimeControl condiviso: minuti esatti in ordine cronologico,
apertura centrata sul valore o sull'ora locale se vuoto. Nessuna
modifica al backend; regressioni componente e browser da eseguire.

## 2026-11-26 — Ripristino layout registrazioni (candidate; NOT_RUN)

Su richiesta owner, eliminato il layout separato degli intervalli
incompleti e le azioni Applica orari / Crea spazio. Le righe usano i
controlli DANTE standard, con ore/minuti vuoti quando non c'è spazio,
stessa X e normalizzazione alla conferma. Nessuna modifica automatica
del precedente. Questa decisione sostituisce la proposta di divisione
descritta nell'entry sottostante. Aggiornati i test componente, puri
ed E2E; nessuna modifica backend o migrazione. Owner WSL pending.

## 2026-11-26 — Inspector lifecycle after Save (candidate; NOT_RUN)

Closing the Inspector after a successful Activity or Event edit returns
to the Timeline and ends the local dialog instance. Reopening the same
card starts a fresh read-only Inspector, not the previous Edit or scope
state. Cancel inside an open Edit still returns to its Inspector;
explicit drag-to-Edit entry remains supported. The shared dialog
boundary now mounts the stateful content only while detail exists.
The coordinated-replan component test exercises Save → reopen on the
same card; the existing real-stack one-off Activity/Event lifecycle
journeys assert the same transition before any reload.
No backend or Session recording logic changed. Owner verification pending.



## 2026-11-26 — Registrazioni Sessioni: motore min/max e nuova riga senza duplicati (candidate; NOT_RUN)

Decisione finale: normalizzazione automatica soltanto alla conferma
del campo (non fra ore/minuti), durata minima e pausa minima di 1
minuto per nuove registrazioni. I limiti sono bidirezionali:
intervallo precedente, successivo, padre (solo secondarie) e ora
attuale. Motore puro in session-recording-time-rules.ts, test dedicati.
Nessuna correzione automatica occulta di altri intervalli o di
registrazioni già salvate.

Aggiungi propone un intervallo valido se esiste nel passato,
altrimenti «Da impostare» senza orari duplicati. È possibile
compilare il tratto da zero o approvare una proposta «Crea spazio»
che divide il precedente e lascia una pausa minima.
Blocco dei tagli che invalidano secondarie già registrate;
correzioni coordinate vanno confermate e salvate atomicamente,
preservando SessionRef e storico MaterialState. Verifica delle
assegnazioni stabili al padre prima del POST. Messaggi brevi e
specifici vicino al campo.

Sostituiti i test che accettavano esplicitamente la duplicazione;
regressioni pure e di componente su bounds min/max, modifica
dal basso, secondo intervallo non configurato, preview e
normalizzazione su blur. Nuovo E2E browser per duplicazione
in prossimità dell'ora attuale, conferma Create space e
scrittura della pausa. Nessuna nuova migrazione, mantenuta la
20261125_192 precedente. TEST DA ESEGUIRE NEL WSL DELL'OWNER;
nessun PASS attribuito alla candidata.


## 2026-11-25 — Riparazione editor registrazioni: modifica locale stabile (candidate)

Audit sul branch `feature/timeline-temporal-operational` HEAD
`68c662e` dopo le due correzioni dell'altro thread
(`9e2393c` con migrazione differita `20261125_192` e
`68c662e` con Add riga). L'owner segnala blocchi diffusi
nei campi e errori casuali in prova visiva. Il problema confermato
nel codice è la mutazione a ogni onChange di TimeControl: il
clamp immediato riscrive ore/minuti mentre vengono digitati e
l'assegnazione della secondaria è dedotta dall'ora parziale.
Quando l'ora produce per un istante una sequenza invalida,
`safeRanges` svuota tutti i padri, nascondendo/ricreando le
secondarie e rendendo impossibile completare l'input.

Candidate frontend: conservare per ogni tratto secondario una
assegnazione padre stabile durante la bozza, non eseguire clamp
nel change handler, non ordinare gli intervalli mentre si digitano,
mantenere visibili i padri anche nei valori locali intermedi
non validi, rendere l'errore rosso specifico della riga, offrire
«Adatta ai limiti» solo come correzione esplicita e validare tutto
prima di POST. Add/rimuovi/riprendi/correggi aggiornano coerentemente
anche l'assegnazione dei tratti. I calendar popup dentro la zona
scrollabile devono poter essere aperti e selezionati fino in fondo,
senza sovrapporsi al footer fisso. Il parent con ora
provvisoriamente invertita permette comunque di scegliere la secondaria
e di aggiungere sue righe provvisorie, senza mutare registrazioni reali.

Regressioni aggiunte: Vitest per digitazione fuori limite seguita
da correzione, modifica temporaneamente invalida del padre senza
smontare secondarie, ripresa in un secondo padre con input che
attraversa il confine e tre secondarie indipendenti configurate
insieme; Playwright autenticato con ora fuori limite, correzione
esplicita, calendario all'estremità dello scroller e conferma
della registrazione in PostgreSQL. Il contratto backend e la
migrazione `192` restano invariati e richiedono accettazione su
DB migrato. **NOT_RUN** finché non vengono eseguiti dal proprietario
sul nuovo commit. I precedenti test verdi non certificano la correzione.


## 2026-11-25 — Editor registrazioni: aggiunta intervalli alla prova manuale (candidate)

La prova manuale su `9e2393c` ha mostrato che il pulsante «Aggiungi
intervallo» bloccava la principale quando il tratto predefinito arrivava a
ora, e la secondaria quando il primo tratto riempiva l'intervallo padre.
Il vincolo appartiene al salvataggio, non alla creazione di una riga di
bozza: il pannello ora aggiunge una riga nel passato anche in quei casi,
lasciando correggere i due orari. Fino alla separazione, Save evidenzia la
sovrapposizione e non invia il gruppo. Il limite di 100 resta invariato;
nessuna modifica al database o alle Sessioni già registrate. Due regressioni
component sono state riprodotte RED prima della correzione. Sul diff corrente:
Vitest editor 14/14 PASS, Web typecheck PASS, ESLint mirato PASS; PostgreSQL
NON_APPLICABILE (nessun contratto DB modificato), Playwright NOT_RUN e prova
visiva dell'owner ancora aperta. Questo risultato non è un gate completo.

## 2026-11-25 — Registrazioni: correzioni prima della suite E2E estesa (candidate)

Il controllo su `e0f50f8` ha trovato tre difetti non coperti dai precedenti
E2E: l'aggiunta di un intervallo vicino a ora ne creava uno nel futuro; una
correzione valida di principale e secondaria insieme era rifiutata dal
controllo immediato della secondaria vecchia; una rilettura incompleta dopo
POST poteva sostituire le righe prima della conferma delle ricevute.
La UI ora propone soltanto intervalli conclusi e conserva la bozza e
l'operation ID finché la rilettura non è confermata. La migrazione forward
`20261125_192` sposta il guardiano principale/secondarie su un constraint
trigger differito della ricevuta, verificando lo stato finale anche per il
comando singolo. Nessuna migrazione applicata viene modificata. Lo schema
OpenAPI e il client Orval sono stati rigenerati con il tooling ufficiale.
Il catalogo e il Dictionary candidati diventano `246|5|273|107|503|444|616`.

Nello scratch Web typecheck PASS e Vitest mirato 13/13 PASS; Python/PostgreSQL
NOT_RUN (Docker non disponibile in questo ambiente). Il test PostgreSQL
regressivo prova sia il rifiuto della principale spostata da sola sia la
correzione atomica di principale e secondaria. Il nuovo SHA e la suite E2E
dedicata richiedono ancora la verifica nello stack locale dell'owner.

## 2026-11-25 — Registrazioni Sessioni: scroll interno, ripresa su più padri, chiusura dopo Save (candidate)

Dopo l'accettazione visiva preliminare, l'owner ha eseguito i test mirati
TypeScript e Vitest **9/9**, poi Playwright reale **2/2 in 23,5 s** sul
commit `f76dda4`. La prova manuale ha mostrato tre modifiche necessarie:
spostare la scrollbar nell'area centrale senza far scorrere testata e
footer Salva; consentire che **una stessa** Sessione secondaria abbia
tratti nei diversi intervalli della principale con una pausa fra essi;
chiudere editor e Inspector tornando alla Home dopo una scrittura accettata.

Candidata: «Registra sessione» nell'intervallo successivo espone
«Nome · Riprendi» per le secondarie già scelte. Il nuovo tratto viene
aggiunto ordinatamente alla stessa bozza o correzione; è una sola
SessionRef anche alla lettura canonica dopo il salvataggio. La ripresa
di una Sessione già salvata conserva SessionRef e aggiorna solo
MaterialState. La riga è visualizzata nel padre pertinente; il vincolo
di pause/contenimento rimane verificato sul server. La scrollbar è
interna al corpo, il pulsante Salva rimane nel footer fisso, e il pannello
chiude anche l'Inspector **solo dopo** conferma di receipts + rilettura.
In caso di errore, il pannello resta aperto.

Regressioni aggiunte: Vitest per i due tratti della stessa Sessione,
ripresa dopo registrazione, e footer fuori dallo scroller; nuovo E2E
real-stack con continuazione nel secondo intervallo, salvataggio,
rilettura distribuita, correzione della stessa identità e chiusura
verso Home; PostgreSQL per la pausa secondaria che copre quella del
padre e correzione senza nuovo tentativo. **NOT_RUN** sul commit
di questa candidata fino al prossimo risultato dell'owner; il precedente
2/2 non prova queste novità. Nessuna migrazione DB aggiunta e nessuna
modifica ai controlli live, al piano o alla ricorrenza.


## 2026-11-25 — Editor registrazioni: due livelli e gruppo atomico (candidate)

Decisione approvata dall'owner sul prototipo HTML v3/v4:
principale con intervalli attivi padre e secondarie configurabili sotto
ciascun intervallo, senza scrittura preventiva; senza principale,
le Sessioni secondarie hanno card indipendenti. Correggi appare a
destra degli orari salvati e mantiene SessionRef e storico.
L'editor riutilizza le celle data/ora Dante e usa un solo pulsante
Salva registrazioni. L'operazione di gruppo usa le routine SQL
già esistenti, in una transazione SERIALIZABLE con rollback totale.
I controlli includono intervalli ordinati, pause, contenimento,
CAS, owner, replay e lettura dopo la scrittura.
Nuovi/regrediti test PostgreSQL, component e Playwright sono
candidate, NOT_RUN: niente PASS fino alla verifica in WSL sullo
SHA pubblicato. Il nuovo contratto API richiede rigenerazione
OpenAPI e client generato dal tooling ufficiale. Nessuna migrazione
SQL è stata modificata.


## 2026-11-24 — Editor registrazioni delle Sessioni (candidate)

L'Inspector Activity espone un'azione Sessioni solo per attività con
configurazione principale/interna o tentativi già registrati. Il pannello
separa principale e secondarie, legge anche le pause e accetta solo orari
effettivi conclusi. Registra una sola volta per configurazione e corregge
un tentativo concluso conservandone SessionRef e storia MaterialState. Il
comando PostgreSQL `20261124_190` protegge owner, CAS, replay, gerarchia,
stato aperto e dipendenze Actual. Non è un controllo Play/Pausa/Stop e non
modifica le Sessioni pianificate. «Da verificare» non è ancora collegato
all'editor in questo candidate; la vista mantiene il comportamento attuale.
I test PostgreSQL e browser reale richiedono l'ambiente locale dell'owner.

Il primo run reale ha rilevato una colonna ambigua nel ramo di correzione SQL
e un rifiuto HTTP 422 dei valori data/UUID JSON nel comando API. La migrazione
forward `20261124_191` qualifica le colonne senza modificare la migrazione
già applicabile `190`; il comando accetta esplicitamente la conversione JSON.
I test mirati di modello/OpenAPI passano. L'owner ha eseguito il test PostgreSQL
su `a90a1de`: **1 passato**. La trace Chromium dello stesso SHA conferma POST
**201** e rilettura GET **200** della nuova registrazione; il test si bloccava
prima di verificare la correzione perché valutava `response.text()` dentro
l'asserzione anche con status corretto. La lettura superflua è stata eliminata.
Sul commit `9eefa40` l'owner ha rieseguito l'E2E autenticato Chromium:
**1 passato in 22,0 s**, inclusi Registra, Correggi, pausa, identità invariata
e rilettura canonica. Restano fuori da questi risultati la revisione visiva
manuale e il gate completo della branch.

La descrizione corrente delle icone della testata, della Cattura rapida e delle
tre viste del pannello destro è in
[Home Timeline — controlli e pannello](../frontend/home/timeline-context-rail.md).
I paragrafi datati più sotto conservano la sequenza delle decisioni e dei test,
ma non sostituiscono quel riferimento per il comportamento attuale.

## 2026-11-24 — Cronologia: color fidelity and historical search

The chronology cards and Timeline now use the same item color resolver,
including an Event instance that explicitly removes its source Life Area.
An item with no accepted individual/Area color stays neutral rather than
inventing the orange accent. The existing Inspector path is unchanged.

Owner chose only cards with an existing accepted Schedule: a virtual expected
Occurrence is not materialized by searching or refreshing. The new read-only,
owner-scoped cursor orders accepted past placements by end time and Schedule
reference, excluding retired/superseded/skipped owners and Activity planned
rows hidden by the canonical Timeline. Each bounded batch resolves the same
Timeline cards and opens the unchanged Inspector. Searching a title advances
through historical batches until a matching card is found or the cursor ends;
the field and refresh icon stay above the independently scrolling card list.
Refresh and Timeline invalidation rebuild the list, including after a move,
removal or deletion. The viewing timezone follows the same explicit device
projection as the Timeline window. Component and PostgreSQL cursor/owner
regressions cover the change. Real-stack browser acceptance and whole gate
remain pending; no performance claim is based on fixture tests.
On `93f8a99` the owner PostgreSQL test exposed unsupported `MIN(uuid)` in the
Occurrence Schedule selector. `0466c02` uses the canonical ordered first-row
selection instead; the owner reran the focused PostgreSQL test on that commit:
**1 passed, 3 deselected in 6.90 s**. Real browser and whole gate remain
pending. The current UI/API/read and refresh contract is in the Home reference
linked above.

## 2026-11-24 — Default Scaletta names and bounded add controls

Owner approved persisted `Scaletta N` for a blank Event Agenda row at Save, preserving order and authored names in Advanced Create, ordinary Event Edit, stand-alone Agenda Edit, recurring source and series review. Quick Create, legacy create runtimes and canonical backend application entry points share the same rule; a later reorder does not silently rewrite a previously saved label. The earlier Create filter that discarded empty rows and Edit's bottom-of-panel `Completa ogni punto della Scaletta` rejection are removed. At existing capacity the add control disappears for Event Scaletta and planned Activity Sessions in Create and Edit, with no numeric capacity copy in the product UI. No migration is required.

The first owner Chromium real-stack run passed the Event journey; the Activity journey stopped on an ambiguous test locator that also matched two remove buttons. The exact selector fix on `8aaf13e` passed the owner rerun: **2 passed in 21.9 s**, using two workers, separate signed-in accounts and disposable PostgreSQL 18.6. Both Event and Activity Create/Edit/reload assertions completed. The formerly red atomic Activity Edit regression passed on `d81cb61` (**1 passed, 16 deselected, 6.78 s**). The other focused backend and Web unit tests remain pending owner execution.

## 2026-11-23 — Persistent default planned Session names

Owner choice: keep Create/Edit fields and Session panel layout unchanged. When a planned Session has no supplied name, backend Create and atomic Edit persist `Sessione N` using its Activity-local planned Schedule order; a user name is kept. Clearing an existing name restores that row's default. Recurring Activity templates receive the same defaults before source or series-revision persistence so future Occurrences inherit them. Historical rows with NULL names are not bulk rewritten; their existing read fallback remains available. No Alembic migration or generated-client edit. Focused unit and real PostgreSQL regressions were added; the atomic Edit regression passed on the owner WSL stack on 2026-11-24, while the other focused cases remain to be rerun.

## 2026-11-23 — Session card border follows Activity color

Owner WSL evidence on `5e6ffb6`: Web typecheck PASS, Session component
11/11 PASS, and Session browser fixture 4/4 PASS. The owner then requested
the Session group's border to match its Activity card's Area/item color.
The Timeline already holds canonical Area assignments and per-item unassigned
colors, so Session cards now resolve the same actor-scoped color by
`activity_ref`. No new database query, Session command, grouping, or generated
API change is required. The visible border and left accent use this color;
when organization has not loaded the card remains neutral. A same-text
Activity title and planned Session name may be independently authored; that
collision does not justify hiding or relabeling a Session control. New
focused color regressions are **NOT_RUN** in this workspace pending the
owner's WSL checks on the new SHA.

## 2026-11-23 — Session panel: Activity cards with grouped Sessions

Owner accepted one card per Activity, containing the main Session and all
available planned Sessions in their existing order. The panel now gives each
Activity a bounded card with a title and internal row separators. Each Session
retains its current label, status, controls, disabled rules and command path;
no runtime or backend behavior changes. The list of Activity cards has a
bounded vertical scroll with a stable gutter and inner right padding, while
the panel heading stays fixed. Desktop panel width grows to 420px; the
existing 280px mobile fit remains. The existing component regression checks
main/child grouping, and two browser fixture scenarios cover independent
scroll geometry at desktop and mobile widths. Checks **NOT_RUN** in the cloud
workspace because pinned Node/pnpm versions are unavailable; owner WSL
verification is pending on the published SHA.

## 2026-11-23 — Vault header and Session panel typography

The Vault header now groups the smaller `N/100` count below “Bozze”, keeps
the close control in the upper right column, and retains the separator above
the fixed search field. The existing DV-STRESS-08 browser case checks this
geometry alongside scrolling. The Session panel removes the redundant
subtitle and enlarges its header, activity names, Session names and statuses;
its commands, statuses and grouping logic remain unchanged. The existing
Session component test checks the subtitle is absent. A proposed card layout
for Session rows awaits owner choice before implementation. Focused browser
and unit checks on this change are **NOT_RUN** in the cloud workspace (the
required pinned Node/pnpm versions are unavailable); no green claim is made.


## 2026-11-23 — Vault capacity popup: prevent phantom Create discard (DV-STRESS-09)

Owner non-auth Playwright first run at `1731083`: **DV-STRESS-08 PASS**,
**DV-STRESS-10 PASS**, **DV-STRESS-09 FAIL**. At 100/100 the save correctly
raised the capacity popup, but the subsequent popup's **Chiudi** pointerdown
was interpreted by `HomeCreateInteractionBridge` as an outside click because
the capacity dialog is portaled outside the Composer. It synthesised
`Escape` inside Create and switched `closeDecision` to `confirm-discard`.
The destructive discard viewport then intercepted the retry's Save button
until the 30-second Playwright timeout. This is a genuine UI contract defect,
not an acceptable test timeout.

Fix: mark the capacity portal with the already-supported
`data-temporal-create-portal` exemption. Preserve normal outside-Create
dismissal, Escape dismissal inside the capacity dialog, and the user's
unsaved title. Add a bridge integration regression reproducing the popup
pointerdown while Create is mounted, plus a DOM contract assertion and E2E
assertion that **no discard modal appears** after capacity popup dismissal.
No new `test.skip`, force-click, hardcoded sleeps, backend changes or
changes to older E2E suites.

The proxy `ECONNREFUSED 127.0.0.1:8000` on ancillary Home endpoints
in the non-auth fixture is independent: it models only authenticated Draft
requests; the real-stack E2E starts the isolated API itself.

Local normal PostgreSQL Compose starts postgres only. The **auth E2E harness**
explicitly invokes Alembic on its disposable isolated database on startup;
it does **not** prove the user's ordinary local named volume was upgraded.
Owner must rerun focused typecheck/unit and three non-auth E2E scenarios;
candidate status **NOT_RUN**.



## 2026-11-23 — Draft Vault hard 100 cap, full documentation and 10 new E2E

**Implementation:** introduce Alembic `20261123_189`:
100 inert Draft rows per `owner_person_ref` enforced by a BEFORE INSERT
trigger holding an owner-scoped transaction advisory lock. Existing Draft
revisions and deletes do not consume slots; the same save function is
used by atomic Move. SQLSTATE `PZ101` maps to
`409 temporal.drafts.capacity`; the client distinguishes it from CAS
conflicts and renders an accessible `Spazio Bozze esaurito` popup without
closing the user's edited Create form or discarding the Inspector.
Search treats empty stored titles as `Senza titolo` and alias
`Senza nome` for filtering only; panel shows `N/100`,
resets search on reopening and retains the established bounded list scroll.

**Canonical documentation:** rewrite
`docs/domain/concepts/draft-vault.md` as the complete owner, CAS,
capacity, life-cycle, copy/move/delete, Activity/Event, recurrence,
timezone, registered-fact-loss and error contract; add
`docs/domain/concepts/temporal-duplicate.md` for accepted-source and
Draft duplication, DST/interval/Session/Objective/participant mapping,
fail-closed restrictions and identity invariants. Document the current
known limitation: duplicate Activity planned Session names/order survive,
but copied planned times are deliberately unplaced (`timeEnabled=false`).
Do not claim perfect temporal fidelity.

**Tests:** 2 new real PostgreSQL cases for 100 cap, update-at-cap,
slot recovery, two concurrent creates and Move rollback with original
Event preserved; new unit cases for full capacity and 100-item search.
New untouched-existing-suite E2E inventory totals **10**:
7 authenticated real-stack journeys in
`apps/web/e2e/auth/draft-vault-real-lifecycle.spec.ts`;
3 non-auth browser stress journeys in
`apps/web/e2e/draft-vault-new-stress.spec.ts`.
Exact case ids and run commands:
`docs/development/draft-vault-duplicate-e2e-acceptance.md`.

**Evidence status:** all new backend/frontend/E2E changes are CANDIDATE,
not green. No WSL migration, tsc, Ruff, pytest, Prettier or Playwright
execution has been reported for this change set. Previous 66/66 focus
tests were green only on their earlier commit. Keep owner-formatted
pre-existing local files untouched and evaluate any failures at the new
commit before accepting E2E.



## 2026-11-23 — Owner Vitest 198/199: Event resumed Vault fixture

Owner WSL gate at `4efedb0`: Web TypeScript PASS, 198/199 focused
Web Vitest PASS. The lone RED was
`temporal-create-draft-vault.test.tsx` "Resume → Aggiungi ... event":
the test itself injected `activityStructure.captureMode='live'`
for **both** kinds, even though a canonical Event cannot own Activity
Sessions. The real U6 structural validator correctly rejected the invalid
Event seed with "Le Sessioni pianificate richiedono un’attività."
Narrow test-only fix: retain `live` and three planned Sessions for Activity,
but use the canonical `disabled` default for Event. Assert the distinction
before submitting; do not loosen production validation or reroute API.
The same local run showed 5/5 remote Vault boundary and 52/52 Event
Inspector assertions green.

Prettier gate reported formatting warnings for two touched tests:
`remote-draft-vault.test.ts`, `event-inspector-actions.test.tsx`.
Format only these focused files (and the corrected Create test)
using the repository's official `pnpm exec prettier --write`.
**New candidate remains NOT_RUN until owner WSL reruns Vitest,
typecheck and Prettier.**



## 2026-11-23 — Normal-test audit after Vault move fast fixes

Branch audit from `471bec0` through `4eaf98c`: three changes added
immediate native-subject card removal, timed/all-day stale-read tombstones,
readability for the Inspector and recorded-loss confirmation, and mock typing
corrections. Existing focused Web tests already cover both Inspector move
paths, Cancel, required two-step recorded-data consent, successful local
handoff, and the typed Activity/Event native-ref tombstone filter.
The existing four PostgreSQL Vault integration tests previously passed on
the earlier backend version; no new backend or generated-API changes were
introduced by these three UI commits.

Gap addressed without duplicating these tests: add **three remote boundary
rejection cases** (409 conflict, 500 failure, and malformed successful
receipt), asserting no `onCommitted`/Timeline invalidation and no separate
draft PUT or product DELETE on failures; add **one Event Inspector refusal
case** asserting that an API rejection leaves the original available,
preserves the inline review/error, and never calls its local-removal callback.
No new E2E tests in this pass; the owner will decide E2E scope separately.

**Evidence:** source-level review only for the new assertions. They are
NOT_RUN until the owner runs WSL TypeScript/Vitest/format checks. Do not call
this candidate green on the basis of the earlier passing test suite.



## 2026-11-23 — Readability and no intermediate colour flash on Vault move

Owner screenshot review accepted the review/reconfirmation flow and confirmed
**134/134 Web Vitest + TypeScript typecheck PASS** on `471bec0`.
Two final UX issues: tiny text in both the Inspector review and the
recorded-loss popup; and after a successful atomic Vault Move the Timeline
card briefly lost its Area colour before finally disappearing.

The successful `createRemoteDraftVault.move` now accepts an owner-visible
`onCommitted` callback invoked **only after** the returned committed receipt
has been parsed, **before** Timeline and Planning invalidations. The caller
synchronously tells the Timeline to remove the native Activity/Event card,
including all-day items, and closes Inspector. A presentation-only
native-subject tombstone filters any stale authoritative timed/date-lane
projections until the page changes; it never edits Schedule or persists
client-side delete facts. The Event path no longer reloads the whole page
when used in the Timeline; its separate callback handles the same local
removal as Activity. Rejected operations do not call `onCommitted` and
leave the original visible.

Increase Inspector review and dedicated second-stage loss dialog typography,
button heights and padding, with a 540px responsive maximum and semibold
recorded-loss warning. Existing unrelated deletion dialogs retain their
sizes. Targeted tests check callback-before-invalidation ordering, stale
projection filtering for both subject types, and the handoff to the parent
Timeline rather than fallback reload.

Status: **candidate pending owner-local typecheck/Vitest and browser review**
for this commit; previous green tests do not establish this revision green.



## 2026-11-23 — Vault review owner-local gate: strict TS + test-harness repair

WSL owner gate on `58c599b`: `pnpm --filter @dante/web typecheck`
failed on **2** `exactOptionalPropertyTypes` errors; targeted Vitest ran
**132 PASS, 2 FAIL** (134 total). No backend error was observed in these logs.

Repairs: pass the optional `TemporalDeleteDialog.error` and the test's
`TemporalCreateEntry.runtime` **only when defined**; make the Activity
Session-impact mock return the same fact snapshot on both Cancel → reopen reads without leaking into other tests;
and avoid constructing a new nested mock component type whenever
`EventDetailDialog` re-renders on Vault review, which was discarding the
test component's own React state. Retain the parent Inspector view contract
and the second destructive confirmation for recorded facts. These repairs
do not alter API, PostgreSQL, user records or recurrence semantics.

**Owner-local typecheck/Vitest rerun after this repair: pending.**



## 2026-11-23 — Vault Move replaces Inspector details; extra warning only on facts

Owner visual feedback rejected the previous **small Vault confirmation above
the unchanged Inspector content**. This was caused by per-action state living
inside `ActivityInspectorActions` / `EventInspectorActions`, while the parent
`EventDetailDialog` continued to render title, dates, Session controls,
Objectives, Event agenda and all other detail sections.

Contract and candidate: when owner clicks **Sposta in Bozze**, the action
component reports review mode to `EventDetailDialog`. The existing Inspector
surface remains anchored, but its irrelevant sections and owner toolbar are
hidden; only the short dedicated **Spostare nelle Bozze?** review and Inspector
close control remain visible. **Annulla** restores the pre-existing detail
view with its mounted child state. No separate modal for a clean standalone
Activity/Event. If active/paused/completed Sessions or Objective observations
exist, the inline Move button turns **red** and first opens a second, focused
irreversible-loss confirmation; only its final acceptance calls the existing
atomic Vault save + hard-delete endpoint. Cancelling either step is inert.
Series/occurrences remain ineligible.

Component tests cover both fact/no-fact paths, modal cancel and final
approval, as well as the parent Inspector's mode change. Reuse the existing
`TemporalDeleteDialog` focus/Escape management with optional heading and
description so this is not a second custom dialog implementation. No backend
changes or OpenAPI generation. **Owner WSL tests and visual acceptance are
pending for this commit**.



## 2026-11-23 — Draft Vault Resume → Add: jsonb key order / Home runtime

Owner browser regression after 174 focused Vitest tests + 30 focused Create
tests passed: **Resume → Aggiungi** failed for a standalone Activity with
three named Sessions/Objective and for an ordinary Event. No data loss was
observed, but the Bozza remained blocked.

Root cause 1: snapshots are persisted as PostgreSQL **jsonb**, which reorders
object properties. Canonical Create used `JSON.stringify(left) ===
JSON.stringify(right)` for Scheduling, execution and confirmation compatibility;
semantically identical saved values were rejected after Vault rehydration,
causing the false "legacy planning" error. Fix `sameJson` to compare JSON
values structurally regardless of object-key order; still reject actual
material changes and keep array order significant. Unit regression simulates
a jsonb round-trip for both subject kinds and checks retained meaningful
movement-policy rejection.

Root cause 2: `TimelineCreateBridge` supplies the B14 runtime as an explicit
`runtime` prop to the normal Create entry. A prior Event fallback guard
treated that prop as permission to fall through to the old **Activity-only**
runtime, which cannot create Events and returned the generic "La bozza è
ancora qui" failure. Fix the guard to refuse unsupported one-off Event
legacy authoring irrespective of the Home runtime injection. A supported
one-off Event must always route to canonical U2 authoring.

Add component regression with the same runtime injection used by Home, both
Activity and Event JSONB-style rehydrated snapshots (including 3 named
Activity Sessions and an Objective), and an explicit Event policy rejection
case. No database migration, no OpenAPI generation, no Draft identity change.
Tests remain **NOT_RUN** on this candidate until WSL reports them.



## 2026-11-23 — Vault Inspector inline review and legacy Create routing regression

Restore the familiar **inline Inspector** Vault confirmation for standalone
Activity/Event, removing the transient centered modal and its obsolete
`TemporalDeleteDialog.intent='move'` branch. Keep atomic owner backend
movement unchanged. The confirmation is deliberately short: one sentence
about preserving configuration and deleting the original, a red fact warning
ONLY for actual Session attempts/Objective observations, and side-by-side
Cancel / Sposta in Bozze actions. Recurrence/occurrence suppression remains
unchanged.

Create had a separate regression: inactive legacy Scheduling clock fields
could divert an otherwise ordinary Activity/Event away from canonical U2;
the production historical path cannot author Events and reports a generic
failure. Canonical compatibility now disregards only truly inactive
Scheduling date/clock values when there is no Scheduling constraint;
movement/fallback and other meaningful policies still fail closed.
Injected authoring tests no longer bypass that same gate. For genuinely
unsupported old options, show a more specific incompatibility reason
rather than blaming the visible planned Session row. This is a **candidate**:
the screenshot does not reveal which hidden legacy option was present.
Owner WSL tests and real-browser Add Activity/Event must confirm.



## 2026-11-23 — Standalone Activity/Event hard move to Draft Vault

Owner-approved UX replaces the old asymmetry (Activity **Sposta** using
retire; Event **Copia** bypassing Create) with one **Sposta in Bozze**
operation for standalone Activity and Event. **Copia in Bozze** is removed
from UI, test assertions and handler logic; **Duplica → Create → Salva bozza**
remains for a non-destructive copy. Toolbar buttons stay suppressed for
recurring source and Occurrence scopes, including generated Routine
Activities.

Moving a standalone Activity/Event uses a concise Inspector-local
review, spelling out permanent loss of
recorded Objective outcomes/observations, live/paused/ended Sessions when
applicable, attendance and factual history. Cancel performs no write;
Confirm sends a fresh inert snapshot plus authoritative current CAS to
`POST /api/v1/temporal/drafts/move/{source_ref}`. Backend serializable
single-transaction calls `save_self_temporal_draft` and the **existing**
`delete_self_activity_hard` / `delete_self_temporal_hard(event_once)`
functions. Failure rolls back both changes. No new SQL function, migration,
recurrence edit or client-generated API models. Activity subtree moves
remain prohibited. Successful UI invalidates Timeline, planning, live
Session and Vault views. Full normative details:
[Draft Vault](../domain/concepts/draft-vault.md).

This is a candidate pending WSL typecheck, real PostgreSQL, Web Vitest,
and browser E2E confirmation; static review is **not** execution evidence.


## 2026-11-23 — Draft cards match Timeline card rows

Owner visual review required the same inner card grammar in Draft Vault and
ordinary Timeline cards. Draft cards now render the shared kind marker/title
heading, its separator and the planned date/time row, followed only by the
three existing draft actions. The redundant “Non attiva” row is removed;
Drafts remain inert and retain the same resume/duplicate/delete behavior.
Ordinary cards use a kind marker scaled to the title text, and their top
padding is reduced without changing card height, runtime actions or Week
geometry. Fixture browser assertions cover marker/text alignment, separator,
row order and card top padding. Web typecheck, focused Vitest and browser
reruns are **NOT_RUN** pending owner WSL evidence.

## 2026-11-23 — Draft card readability and Timeline title size

Owner visual review found the Draft Vault cards pink and their text/actions
too small. Vault cards now use Dante's orange Timeline accent regardless of
the draft's saved appearance tone, with larger title, schedule, status and
white semibold action labels. This is a display-only change: the saved tone
is still available when resuming the draft. Production Timeline/Day card
titles grow by 1px, retaining truncation and the compact Week layout. Browser
fixture assertions cover draft accent/type/button contrast and the existing
Timeline card title scale. Owner WSL evidence at `3117f6e`: Web typecheck
**PASS**, Vite build/bundle gate **PASS**, and both focused Playwright cases
**2 PASS** in 4.0s. Vite's `ECONNREFUSED` proxy messages are unrelated Home
API calls with the backend stopped; they did not fail either fixture case.
The complete browser suite remains **NOT_RUN**.

## 2026-11-23 — Draft Vault panel and card presentation

The owner clarified that “X” means an open-ended number of saved drafts, not
the close control. The Draft Vault keeps its close action but shows only the
“Bozze” heading above the search. The panel is up to 520px wide and responsive.
The search adopts the established time-zone field proportions and filters
titles immediately. Only the list below it scrolls, at a capped height with a
stable scrollbar gutter; the heading and search remain visible for many drafts.

Draft cards use the Timeline's activity/event kind marker, title and stored
date/time intent. They retain the inert status and the
existing Riprendi, Duplica and Elimina actions beneath the content. The
browser fixture checks desktop/mobile geometry and independent list scrolling;
the component test checks timed/all-day previews and filtering. Owner WSL
evidence: Web typecheck **PASS**, focused Vitest **3 PASS**. The first focused
Playwright run **FAIL** at the fixture's expected eight cards: the test added
seven rows directly to its in-memory API after the Vault had loaded, without
publishing a refresh event. The test now publishes the existing Draft Vault
invalidation event after fixture insertion. Owner WSL rerun at `958d02b`:
focused Playwright **1 PASS** in 14.4s; Vite build and bundle gate **PASS**.
Vite proxy `ECONNREFUSED` messages concerned unrelated Home API reads while
the backend was stopped and did not fail the fixture test. The full browser
suite remains **NOT_RUN**.

## 2026-11-23 — Header actions and view-options retirement

The owner approved removing the obsolete «Vista e legenda» control and its
whole view-options path, while keeping the current-time line visible on the
current day. The optional free-time margin labels and milestone flags are
retired with their settings, state/actions, locale copy, CSS and fixture
test. The legacy HTML prototype's duplicate control and rendering path are
also removed. The Timeline's calendar, group split, reset, zoom and time-zone
controls are separate and remain available.

The remaining top-right action targets are 44px with 21px glyphs and more
legible count badges; this applies to Sessioni, groups, Bozze and the
conditional recurrence renewal notice. The header's existing two-row
responsive layout and the panels' current width/content remain unchanged.
The fixture browser regression checks desktop/mobile target geometry, the
absent view-options control and the current-time line. The owner will review
the visual result and the panel contents in later steps. Focused TypeScript,
browser and full local gates are **NOT_RUN** until owner WSL evidence arrives.


## 2026-11-23 — Main Session Stop and Save/Inspector lifecycle cleanup

Owner screenshots confirm the revised in-flow date-lane expansion is usable.
Remaining defects and **approved** rules:

1. Date bars must not show detached `‹` / `›` continuation characters
   between title and main Session controls. Keep date-period text and
   `data-range-*` semantics; remove only the decorative spans and their
   reserved CSS grid columns (including narrow Week/mobile).
2. **Main Session Stop is the effective end of Activity execution.**
   An all-day/multi-day Activity remains present in the **local Stop day**,
   even if worked for only one minute; its **future planned day-lane bars
   disappear**, while original Schedule and actual Session duration remain
   distinct and durable. Stopping a named internal Session does *not*
   cut the parent Activity, and Stop does not automatically confirm
   Outcomes/Objectives. The existing
   `projectTimelineDateLaneSessions` and `TimelineSurface` presentation
   pipeline already enforce the future-day clip; add an exact one-minute
   regression test instead of changing correct production logic.
3. Preserve current per-day sticky transition; no unrequested redesign
   or extra overlap/time-mapper complexity at this stage.
4. **Successful Save closes Editor and Inspector together** for ordinary
   Activity, Event and recurrence/instance editing. Current Activity
   one-off `ActivityEditPanel` and Event `EventInspectorActions` saved
   paths previously returned to a stale Inspector even when all-day
   converted to a timed card. Pass a completion callback and close
   only after successful Save. Cancel still returns to Inspector;
   failed/invalid Save stays in Editor with errors.
5. Comprehensive cross-product E2E and real PostgreSQL testing will be
   **planned after finishing UI fixes**, not interleaved with each small
   presentation tweak. Add focused regression expectations now for the
   known contracts, but the owner executes local tests.

Updated code scope: date-lane TSX/CSS, EventDetailDialog save callback,
EventInspectorActions save notifications, focused existing Vitest, this
ledger and the canonical Inspector presentation document. No backend,
migration, API, Activity replan or Session execution semantics change.
**All new tests are NOT_RUN until user WSL output is received.**



## 2026-11-22 — Real in-flow all-day expansion, not a detached popup

Owner acceptance found that the `20f429d` implementation still displayed
additional full-day bars as a **second panel floating below** the frame.
The intended interaction is to **physically expand the same neutral frame
downwards**, showing further bars within it. This follow-up removes the
absolute overflow positioning and adds a fourth in-flow CSS grid track:
header 34px, first 2 bars ×42px, up to 6 additional bars ×42px, footer
toggle 32px (when hidden items exist). The exact model height is shared by
`timelineAllDayLaneHeightPx(count, expanded)`, `TimelineAllDayLane` and
`applyTimelineAllDayGeometry`, including week-wide column alignment.
Collapsed heights 0/76/118/150px; 3 items expanded 192px; >=8 items
expanded up to 402px with thin internal scrollbar on the additional
rows only. No separate popover, floating panel or timer card overlay.

The expansion state is keyed by civil date in `TimelineSurface`, passed
through `TimelineDayStream`; open/close recomputes ruler, Now line, timed
card positions, inverse mapping and cumulative next-day offsets consistently.
Because expansion is an explicit user command, do **not** restore a
previous hour-centered scroll anchor on toggle: that would scroll newly
revealed bars out of view. The clicked date panel stays in view as timed
rows descend. During dragging, geometry remains frozen and toggling
is blocked. Closing via footer or
Escape returns focus; no outside-click auto-collapse so normal Timeline
interaction does not unexpectedly reflow. Activity Play/Stop and Inspector
remain separate click targets in a single Life-Area-colored row; unchanged
runtime/business semantics.

Focused tests for component expansion/collapse, 3 vs 21 entries,
6-row scroll limit, mapper/inverse, day offset and Week align were added.
TypeScript, Vitest, formatting and browser verification **NOT_RUN** at
publish time; owner runs them locally before the final visual review.
No backend/schema/migration/API changes.



## 2026-11-22 — All-day lane visual follow-up: neutral frame and integrated controls

The owner's screenshots exposed three regressions in commit `879e2eedb`:
the **continuous orange top stroke** looked like another temporal grid/Now
line, the **main Session Play/Stop buttons floated outside** the colored
date bar (separate sibling element), and **+N in the header** did not
visually belong to the hidden entries. The owner approved a neutral
**blue/gray full inset frame** with rounded corners, a small orange
*dot only*, visually **one colored bar including its main controls**,
and a **below-the-two-bars "Mostra altri N"** expander. Implementation
uses an accessible sibling button structure inside one styled wrapper
(no nested buttons) and retains the original execution handlers.
The overflow opens a max ~6-row independent scroll container whose scrollbar
has reserved space and overscroll containment. Escape, outside click,
focus return and keyboard invocation are supported; menu height does not
change when it opens.

Canonical layout sizes are header 34 px, row 42 px, optional footer
32 px: 0/1/2/3+ items -> 0/76/118/150 px. The existing mapper continues
to consume the exact same height as the painted lane; no overlay
or inconsistent hour offsets. The all-day Inspector's pointer anchoring,
week and multi-day continuity, Life Area colors, runtime priority and
Occurrence schedule action are preserved. All-day visual contract:
[Inspector presentation](../product/temporal/inspector-presentation.md).

Scope is Web UI, shared date-lane model, focused tests and docs only.
No backend, migration, API or Session/Recurrence semantics change.
**Owner local TypeScript, targeted Vitest, formatting and real-browser
acceptance are NOT_RUN for this follow-up.** Previous `879e2eedb`
passed 57 focused Vitest tests and TypeScript, but that does not prove
the new implementation correct.



## 2026-11-22 — Date-lane single-line presentation and anchored Inspector

The owner selected compact but readable **all-day bars**: one row with
kind/title/date-range and only the two main Session runtime controls where
applicable; child Session/Objective/status detail belongs to the dedicated
panels. Visual date-lane header 34px; each of max 2 visible rows 42px
(38px bar), visible overflow `+N` as bounded scroll, no displacement of
the minute ruler. The existing second 44px/34px left inset inside the
already ruler-excluded day grid is removed. An opaque slate surface, small
top DANTE orange accent and clean bottom divider separate the sticky lane
from timed activities; each item retains its own Life Area color.
Presentational ordering prioritizes running then paused main Sessions,
otherwise preserves canonical order. Expected-occurrence `Pianifica`
remains available; no schedule, execution, session or recurrence mutation.

A date-lane Inspector opens near the captured pointer position rather
than the far edge of a full-width bar; sides flip/clamp within the
viewport. Keyboard activation falls back to the title-side anchor.
The ordinary timed-card Inspector position is untouched. The exact same
anchor rule applies inside `+N`. The 42px layout constant is shared by
CSS, date-lane geometry, mapper, week and scroll logic; focused tests
cover model, overflow, session controls, pointer/keyboard placement and
ordinary Inspector positioning. **All local typecheck/Vitest/format and
real browser checks are NOT_RUN until owner WSL evidence arrives.**
Canonical details: [Inspector presentation](../product/temporal/inspector-presentation.md).



## 2026-11-22 — Renewal countdown corrected to 30 *occurrences*

After the candidate commits `3b2c762`, `20e1a16`, `91739c5`,
`ea024d8`, the finite “Dopo X” admission was still 999 rather than the
approved 730. This is now aligned across Create, Series Editor and the
backend API/validation, without changing “Data”.

A subsequent interpretation of the open “Mai” renewal trigger as **30 local
calendar days** was **incorrect** and explicitly reversed by the owner.
The normative threshold is **30 remaining expected occurrences**, with the
individual counter decreasing only as another occurrence is consumed, not
every day for weekly/monthly recurrences. The backend derives consumed slots
up to the account's current local day, honors skipped expected coordinates,
and expires a non-renewed notice on the day *after* the 730th authorized
occurrence. The final authorized date may show 0; the next date cannot
offer an expired renewal. No selection means no automatic extension.
“Termina” preserves the current cap; “Continua” adds another 730.
The original migration `20261122_188`, durable idempotent CAS decisions,
checkpoint fence, and +N popup (number of affected series, not remaining
occurrences) are unchanged. No new migration, endpoint or generator.

Additional focused coverage is integrated in existing backend evaluator,
PostgreSQL checkpoint and Web renewal popup tests: 30→29→0, daily/weekly/
monthly cadence, unchanged counts between weekly/monthly dates, no-action
expiry, extension, decline, replay and 730-cap enforcement. Focused owner
local tests, TypeScript, Ruff/Prettier and browser acceptance remain **NOT_RUN**
on this revision; do not claim they pass without the owner logs.


## 2026-11-22 — All-day Edit date geometry candidate

The owner found that all-day Edit rendered two narrow, left-aligned date
buttons while Advanced Create filled two equal columns. Ordinary Activity and
Event Edit and compatible recurring Event Edit now reuse Create's date-pair
grid; the shared date-picker stylesheet owns its layout and keeps any date
validation message below both buttons. No date, recurrence, Session or
Reminder behavior changed. TypeScript typecheck passed in the isolated
worktree; the focused browser geometry check and owner real-app review remain
NOT_RUN. The broader all-day behavior across recurring items, execution and
reminders is still under product discussion and has not been changed here.

## 2026-11-20 — Card detail breathing room and readable type candidate

The owner approved a restrained Activity/Event card pass: preserve existing
width, shape, Life Area colors, title ellipsis and actions; increase the title,
time, Area/status and detail-row type modestly. A Timeline/Day card now measures
its actual heading and footer after asynchronous Objective/Agenda/Session
details appear. Only content exceeding the existing 118 px floor asks the
elastic minute mapper for more height, with an 8 px bottom allowance. The
ordinary viewport anchor stays on the same clock point; pointer drag keeps its
frozen mapper. The seven-column Week retains compact type and geometry. An
existing viewport test covers the added floor and unchanged bare-card/Week
height. Owner-local typecheck, focused Vitest, visual browser and real-app
acceptance are NOT_RUN on this candidate.

## 2026-11-20 — Reminder popup uses the shared slate palette

The owner's Firefox screenshot on the pulled candidate showed that the native
Reminder popup still painted its selected row pink even though computed CSS
reported the same selected color as Recurrence. The shared Reminder control now
renders its own anchored, scrollable option list in the existing slate menu
palette. It retains every existing lead-minute value, a previously saved
nonstandard value, the disabled rule, and the same Create/Activity Edit/Event
Edit/series Edit change callbacks. Pointer selection, keyboard navigation,
Escape and outside dismissal are covered at the component boundary; the
existing Create browser visual check now inspects the actual painted option
rows and selection. The first owner run passed typecheck and 94 focused Vitest
cases but caught a Create browser failure: selecting an option in the new
portal triggered the global outside-click bridge. The reminder list is now
marked as a Create-owned portal so the existing bridge keeps the composer open.
Owner-local browser rerun and Firefox visual acceptance remain NOT_RUN on this
candidate.

## 2026-11-20 — Life Area catalog survives a versioned removal

Removing an Activity or Event from a Life Area retains a versioned assignment
with `life_area_ref: null`; the canonical unassigned list still contains the
item and its own color. The Web organization decoder previously required a
UUID for every assignment target, so that one valid removal rejected the
entire catalog read. Subsequent Life Area selections and new-area projections
then appeared missing even though the backend accepted their writes. The
decoder now preserves the null target and its revision, while retaining strict
UUID validation for non-null targets. The existing remote organization test
covers an assigned Event, a colorized unassigned Activity with a null target,
and an available Life Area in the same load. Owner-local typecheck, focused
Vitest and visual follow-up are NOT_RUN on this candidate.

## 2026-11-20 — Reminder native popup matches Recurrence

The owner compared the native «Ricorda» and «Ripeti» menus in Edit: the
selected Reminder option appeared with a pink/purple platform tint while the
Recurrence selection used the accepted dark slate palette. The shared
`TemporalReminderControl` now gives its `select` and `option:checked` the same
dark scheme and explicit background tokens as Recurrence. The rule applies to
Quick/Advanced Create and Activity/Event/series Edit wherever the shared
control is mounted. Reminder choices and persistence are unchanged. Actual
Firefox native popup appearance still requires owner-local visual acceptance;
no focused test has been executed on this candidate.
All native Create/Edit options and Inspector options use the same explicit
background shorthand as Recurrence, rather than mixing it with a weaker
background-color declaration for the selected native option.

## 2026-11-20 — Inspector border follows live Area and item color

The user observed that the Inspector kept its original border after saving an
Activity/Event with another Life Area or changing an existing Area color, and
remained orange for an unassigned item with an explicit card color. The open
Inspector now receives a current appearance projection from Timeline state,
without remounting its Session controls or changing edit/persistence commands.
Assigned Area colors take priority; without an Area the card's own color is
used; orange remains the fallback only when neither exists. The Life Area label
updates with the current grouping. The presentation contract and focused
component regressions reflect this approved rule. Owner-local TypeScript,
focused Vitest, format and real-browser checks are NOT_RUN on this change.


## 2026-11-20 — Inspector main Session header and shared palette follow-up

Owner screenshots after the Inspector candidate showed **main Play/Pause/Stop
misaligned alongside multi-interval schedules**, with live/recorded duration
appearing below the calendar placement, and **native Objective select menus
showing a purple/system palette inconsistent with Create/Edit**. The approved
fix now mounts `ActivitySessionCardControls` exactly once inside the
Inspector-only `timeline-event-modal__title-row`: title on the left and main
controls on the right, then the existing live/paused/recorded summary below
the title, then one/many intervals, then Life Area, then child Sessions. Event
details retain their title/time/Area hierarchy without Activity controls.
No Session handler, timer, capability, state transition, Activity Edit, Event
Edit, server action or mutation path is changed.

Inspector fields, native option menus, selected options and secondary buttons
now reuse existing root `--dante-temporal-editor-*` and
`--dante-temporal-menu-*` tokens from Create/Edit; Life Area affects the
outer accent/bullet only, with orange #EA5C12 for absent Area. Scoped CSS
keeps invalid red borders and runtime semantic colors. A dedicated Inspector
header DOM regression covers single/multiple intervals, live and recorded
summary order, single main control mount and Event without Activity Session.
The full binding and design rules remain in
[Inspector presentation contract](../product/temporal/inspector-presentation.md).

Before this follow-up the user's WSL had Web typecheck GREEN, 25/26
focused tests GREEN with one newly-added test assertion repaired and then
the final Event Agenda suite **5/5 GREEN**, plus Prettier **8 files formatted
locally and check GREEN**. The owner's local formatting changes were not yet
uploaded/published; **preserve them** before syncing the new remote commit.
The *new* header/palette follow-up is **NOT_RUN** in the owner WSL; do not
claim it passes until typecheck, focused tests, format and real-browser
checks execute on this new commit.



## 2026-11-20 — Inspector first owner-local gate and focused test repair

The user pulled `0bfead325` to WSL and ran the initial Inspector verification:
Web TypeScript **PASS** (`tsc --noEmit`), focused Vitest **25 passed / 1 failed**
(26 total, four suites), Prettier **8 files need formatting**. All seven
planned-session tests, all seven Objective tests and all seven runtime-detail
tests passed. The lone RED was the newly introduced long Event Agenda test:
`findByText(longPart)` normalizes a deliberately trailing whitespace while
the DOM retained its exact text and `title`; this is an assertion problem,
not a component data loss. The focused test now locates the exact `title`
and checks `textContent` to preserve full source text including whitespace.
The uninitialized i18next notice in runtime-detail testing is an existing
test-environment warning, not a failing assertion. Do not claim test or
format gates GREEN until the user reruns after this repair. Prettier must be
applied with the project formatter, with no bypass or suppressed failures.

## 2026-11-20 — Inspector Activity/Event presentation contract

The owner approved an **Inspector-only** refresh after screenshots of both
idle and live main Sessions. The complete normative design and guarded
acceptance matrix are in
[Inspector Activity/Event presentation](../product/temporal/inspector-presentation.md).
The candidate widens the read-only Inspector, uses the effective Life Area
border color with **orange #EA5C12 for null/no Area**, places Area after
clock/programming and before child Sessions, displays all Activity intervals
without inventing additional Sessions, improves Objectives and Event read-only
agenda typography, and adds conditional scroll/truncation. Invalid Objective
inputs show red border and short shake **only on Inspector Confirm**; the Home
rail keeps its prior validation admission. Existing session timers, Pause/Stop
cascade, recurrence guards, Results and Create/Edit are unchanged.
Focused Web and owner-local real-browser gates are **NOT_RUN on this candidate**;
do not infer completion from a code/document update.


## 2026-11-20 — Objective validation only after Edit Save

Owner screenshots show Objective errors appearing while authoring in different
Activity/Event Edit surfaces without an explicit current Save. The shared
boolean-result explanatory line is removed. Each Activity, Event and series
Edit resets its Objective field-validation state when loading a new draft or
changing its Objective rows; the red fields are armed only by Save or series
preview and remain visible until the next user edit. Advanced Create already
clears its failure target on a user draft change. Focused Activity/Event
regressions cover add, result-kind change, Save and subsequent editing; the
visual CSS E2E now expects no result hint for either qualitative or boolean.
Owner-local typecheck, focused suites and visual review are **NOT_RUN**.

## 2026-11-20 — Compact Objective error guidance

Advanced Create and all Activity/Event Objective Edit rows now render the same
short invalid-value message beside the field caption, never beneath its input.
The numeric inputs retain their spinner controls. Their form submissions bypass
the browser's native validation bubble and use the existing Dante validation;
malformed numeric input receives the compact local message after submission.
The qualitative-result explanatory sentence is removed. Unit remains optional
for dimensionless counts. Owner-local typecheck, focused tests and visual review
of this follow-up are **NOT_RUN**.

## 2026-11-20 — Objective field validation parity

Approved for Advanced Create and Activity/Event single and series Edit: on a
save/preview attempt the Objectives section and only the invalid field are
highlighted. Empty required inputs have no duplicated visible message; wrong
numeric/comparison values display short field-local guidance. Create and Edit
use one field validator and one Objective row. An Objective numeric range now
requires Max > Min in new UI authoring and server commands, with no silent
autocorrection; a point value uses Quantity with equality. Existing equal-bound
Objectives remain readable and historical results stay untouched. The legacy
database CHECK retains its inclusive bound to avoid rewriting accepted rows;
new public authoring is refused at the application boundary. Existing source
series remain readable; a proposed edit must satisfy the new strict rule.
The first owner-local run passed 47 focused Web tests and 37 backend tests.
Typecheck and two imported Web suites stopped on a misplaced JSX prop; Ruff
flagged only import order and formatting in the new Python test. Those source
issues are corrected here. The next owner-local run passed the 120 Activity and
Event Edit tests, plus Ruff check and format. Typecheck found one exact optional
prop mismatch in the shared Objective row; its declaration is corrected in this
follow-up. Owner-local typecheck rerun and real-app review are **NOT_RUN**.

## 2026-11-19 — Timeline header readability

The owner approved retaining the current month color while raising the month
label to 19px semibold. The week strip's weekday abbreviations and day numbers
use 11px and 13px semibold respectively; below 760px the month label uses
16px to limit pressure on the narrow header. Calendar opening, week navigation,
selected/today colors and temporal behavior are unchanged. Owner-local visual
review and tests for this CSS-only revision are **NOT_RUN**.

## 2026-11-19 — Month initials in visible date labels

The owner requested capitalized Italian month initials throughout the Web
date presentation. A shared Intl part formatter now capitalizes only the
month token in Timeline cards, inspector, ruler day annotation, calendar,
header, context rail, recurrence configuration, and the remaining named-month
date labels. Clock, weekday, numeric date, timezone projection, stored ISO
values and API payloads are unchanged. Existing component and browser
expectations are updated for the new display, with all twelve Italian months
checked in the focused Web regression. On an isolated scratch worktree,
Web typecheck passed and focused Vitest had 76/77 passing. The one failing
Activity replan assertion expects the old clock after the UI has already
received the new clock; it fails identically on the unmodified parent
10b345e. This unrelated RED is left unchanged. Owner-local tests, browser
tests and visual review on this revision are **NOT_RUN**.

## 2026-11-19 — Narrow Quick Activity timing order

Owner-local typecheck passed and the focused unit tests passed 24/24 for the
two-row Quick candidate. The browser regression then failed at its 390px
viewport: an older Activity-only max-width:560px selector forced the start
date into column one and the start clock into column two. That selector now
excludes the Quick two-row layout, leaving the Quick-specific time-left,
date-right rule in charge. Advanced and Edit retain the older narrow layout.
The same focused browser case already checks visual order, equal sizes and
containment at both widths. Owner-local browser rerun and visual review of
this follow-up are **NOT_RUN**.

## 2026-11-19 — Quick timing layout review and typecheck repair

The owner reviewed the two-row Quick timing layout and requested visible
Inizio/Fine labels outside the date buttons, with each row ordered as time
then full weekday/day/month date. The two controls now share equal grid
width and 48px control height. The time-band arrow is removed from Quick;
the same band menu remains available in Advanced. Date values, clock edits,
timezone handling and Advanced/Edit layout are unchanged. The focused Quick
browser case checks both widths, alignment, reading order, full date and no
overflow at two viewport widths. The existing top-controls test moves its
band action to Advanced. The four strict-nullability type errors reported in
the ruler regression test were corrected without changing ruler behavior.
Owner-local typecheck, unit tests, browser test and visual review of this
revision are **NOT_RUN**.

## 2026-11-19 — Ruler endpoint and secondary date labels

The owner chose a final visible-clock rule for each mode. The continuous
multi-day Timeline labels midnight at the following day's 00:00. At the
loaded window's end it leaves the boundary unlabeled rather than showing
24:00. The single Day view ends with 23:00 and an unlabeled boundary line; its
terminal 00:00/24:00 label is not rendered in any ruler. Week tick positions
remain unchanged. All ruler columns share the same tick positions and hour
typography.

A secondary time zone's small date annotation now appears only beneath a
displayed 00:00 in that zone, formatted as a localized abbreviated month and
day (for Italian, nov-19). This replaces the ambiguous MM-DD annotation on
the first tick of every primary day. The current instant projection and card
positions do not change. The focused renderer regression covers Timeline,
Day, Week, two comparison zones and local-midnight annotations. Owner-local
test execution and visual review are **NOT_RUN**.

## 2026-11-19 — Continuous Timeline midnight visual follow-up

Owner screenshots after the secondary-zone fix showed the primary ruler still
painting 24:00 underneath the next day's 00:00. Both primary and comparison
rulers now consume the same visible-tick list: in continuous multi-day mode,
one 00:00 tick belongs to the following day at each contiguous boundary.
Standalone Day and Week mode retain their prior tick behavior. No font-size
rules changed; clock labels in every zone share the same CSS classes. The
smaller MM-DD annotation below a secondary clock is that zone's local date,
not an additional hour; its presentation is pending owner review. The
focused renderer test checks the single boundary label, three-column position
and clock-class parity, with the Day endpoint unchanged. Owner-local test
execution and visual review are **NOT_RUN**.

## 2026-11-19 — Continuous Timeline secondary ruler seam

In the multi-day Timeline only, each secondary time-zone ruler now renders the
midnight boundary from the following day's 00:00 tick and skips the previous
day's terminal tick when that following day is contiguous and visible. This
removes the two identical, overlapping secondary clock numbers shown at the
day change (including with multiple comparison zones). Date-shift annotations
and the primary ruler remain unchanged. Day and Week modes remain unchanged;
the separately reported clipped last hour in Day mode is outside this fix.
The focused renderer regression covers two comparison zones, a contiguous
boundary and the preserved standalone Day endpoint. Owner-local test execution
and visual review are **NOT_RUN**.

## 2026-11-19 — Quick Create two-row date layout

After owner review, Quick Create places the complete weekday/day/month date and
editable time on an Inizio row and a Fine row. The time-band action remains
available; folded Advanced drafts preserve interval controls. Advanced Create
and Edit keep their five-column timing scale. Calendar values, full accessible
labels and existing date/time change handlers are unchanged. The focused Quick
browser case checks both rows for clipping at a regular and a narrow viewport.
Owner-local execution and visual review are **NOT_RUN**.

## 2026-11-19 — Authoring palette audit follow-up

The five top-level timing, recurrence, Area, Objectives and Description panels
already shared the section token. A CSS audit found remaining divergent
ordinary surfaces inside those panels: recurrence controls, Objective detail
cards, Event participant rows and controls, Session/agenda action controls,
and the Area picker overlay. Those now use the existing section, field and
menu tokens respectively; selected/focus/error states retain their distinct
accents. The existing focused browser case now asserts all five section
surfaces in real Activity/Event Create and the shared Edit style, plus the
Objective detail cards. The previously run focused browser case passed 1/1
before this follow-up; owner-local execution and visual review of this
revision are **NOT_RUN**. No domain handlers or data shape changed.

## 2026-11-19 — Location, Reminder and Description field parity candidate

Advanced Activity/Event Create and ordinary, selected-instance and series Edit
use one authoring field contract for Location and Reminder: a 44px row, 16px
text, the shared field surface and no extra top margin. Description uses the
same section spacing as Area with a 112px, 16px text field. Quick Create keeps
its compact sizing. The shared styling replaces stale Edit-only 42px and 14px
overrides; existing value/change handlers, reminder eligibility, focus/error
feedback and native dropdown behavior are unchanged. The focused browser
regression checks the rendered Create fields for both kinds and the Edit CSS
with the same markup; owner-local E2E and visual inspection are **NOT_RUN**.
Quick date overflow and Timeline ruler work remain separate.

## 2026-11-19 — Authoring heading and menu parity follow-up

The owner review showed that Area, Objectives and Description headings still
rendered smaller than Recurrence because more specific older rules won the
cascade. They now share an 18px heading token across advanced Activity/Event
Create and every Edit. Objective names, result controls, verification controls,
labels and hints use a readable 16/14px scale; control dimensions expand without
changing objective kinds or handlers. Native dropdown options in Create and Edit
share the Recurrence dark popup and selected colors, including Reminder and
Objective controls. Focus and disabled states remain. A focused browser check
covers both creation kinds, computed heading/menu styles and Objective kind
switching. Owner-local typecheck, focused E2E and visual inspection are
**NOT_RUN** for this follow-up candidate.

## 2026-11-19 — Authoring palette candidate

Advanced Activity/Event Create and ordinary, selected-instance and series Edit
share four authoring color properties: modal `#151d21`, section `#1b252a`,
field `#202b30`, and subtle border `rgba(159, 177, 184, 0.125)`.
Title, Area, Objective, agenda and Session name rows, and Description use the
field surface. The Area color swatch stays beside its text input and both
are 44px high. Timing, Recurrence, Area, Objectives and Description use the
section surface. The recurrence popup colors, focus/error indications and
field handlers are unchanged. The focused browser regression asserts the
shared recurrence section surface in Create and simulated Edit. Typecheck,
focused E2E and owner-local visual inspection are **NOT_RUN** on this candidate.
Other typography, compact Quick layout and timeline ruler fixes remain separate.

## 2026-11-19 — Recurrence settings visual parity candidate

The user requested a readable recurrence settings scale and one dark dropdown
palette in advanced Activity/Event Create, ordinary and selected-instance Edit,
and series Edit. The native recurrence selector now renders through
`TemporalRecurrenceChoice` in each flow; the series retains its calendar
families while using the same presentation boundary. Shared CSS properties set
the 17px settings scale and explicit popup/option colors, and the generic Edit
font rule no longer shrinks recurrence fields. The existing browser layout
regression now checks Create, simulated ordinary Edit and series Edit styles
for Activity/Event where applicable. The exact current SHA needs owner-local
Web typecheck, focused browser execution, and real-app visual inspection;
these are **NOT_RUN**. Other component color harmonization is deferred.


## 2026-11-17 — Create/Edit time-section parity follow-up

Advanced Create now applies the approved bordered timing section to both
Activity and Event. Ordinary Event Edit and the recurring series editor use
the same section treatment as Activity Edit; the Event series Area section
no longer has its own narrow color column. Ordinary and selected-instance
Event edits share their editor; following and protected-from-next edits share
the recurring editor. Events retain one date/time pair without Activity
intervals. The time-zone picker remains the shared component where the
underlying schedule permits an editable named zone. Scratch checks: 65/65
focused Vitest, Web typecheck, changed-test ESLint, Vite build and bundle
budget passed. Owner-local visual comparison and the full E2E inventory are
**NOT_RUN** on this follow-up candidate.

## 2026-11-17 — Area label and authoring hierarchy candidate

The owner selected “Area” as the visible short label for the existing Life
Area concept. Advanced Create and Activity/Event/series Edit present the
existing color/selection controls inside one bordered section with a small
heading, consistent with Objectives; Quick Create keeps its compact field.
Create/Edit typography uses the shared authoring custom properties (16px
primary inputs/section and type names, 15px semibold actions, 14px labels,
13px helpers). Database, API identifiers, canonical assignments and color
ownership remain unchanged. Scratch Web typecheck, ESLint, Vite build, registry
integrity and 207 focused Vitest cases passed. A broader Web run exposed one
pre-existing fixture missing the required nullable
`preserved_occurrence_ref` response field (1313/1314 initially passed); the
mock now supplies an explicit null, and its focused recheck passed 13/13
alongside the updated organization label. The broad run was not rerun after
that fixture-only correction, so it is not represented as one all-green run.
Owner-local visual and the whole E2E inventory remain **NOT_RUN** on this new
candidate.

## 2026-11-17 — Activity timing layout approved in visual review

The owner chose one bordered timing section for Advanced Create and Activity
Edit, with Orario/Tutto il giorno on the left and a compact selected-zone
control on the right. The shared zone picker shows the selected identifier,
uses the same globe/menu in Create, Event Edit, Activity Edit and series Edit,
and searches the real available time zones; floating local time remains offered
only where the authoring contract supports it. Activity intervals have stable
numbered labels (slightly inset), one aligned date/time grid for the primary
and additional rows, a reserved remove column, and an inset add button. The
previous CSS-only first-row shift is removed. No Schedule/Session semantics
change. Web typecheck, focused ESLint and 144 focused Vitest cases passed in
the scratch candidate; real-app visual acceptance and full E2E are **NOT_RUN**
on this layout candidate.

## 2026-11-17 — Create/Edit typography and time-zone parity candidate

The owner approved a full-width, untruncated time-zone control before the
date/time row in advanced Create and each relevant Activity/Event/series Edit.
Where shown, it must be actionable; changing a named-zone Activity preserves
the displayed local hours and revises its canonical Schedule placement.
Create/Edit text and action sizes use shared CSS custom properties so a later
preference can override the scale without changing each component. The owner
then reviewed and approved the interval layout above. The owner-local
PostgreSQL named-zone regression passed 1/1 at `6db643f`; real-app responsive
and visual acceptance of the later layout candidate remains **NOT_RUN**.

## 2026-11-06 — Start recurrence from an existing item candidate

Ordinary Activity Edit now offers calendar repetition from its saved plan.
The transaction creates a Routine, checkpoints the first occurrence and
binds the existing Activity, retaining its Schedule, identity and recorded
Session history. Ordinary Event Edit offers the same calendar controls;
`20261106_171` associates the existing Event with a separate recurring
source, structurally excludes the first coordinate and keeps the first Event
independently editable. Future instances use the accepted Event template.
CAS, owner scope, replay and one-card behavior have PostgreSQL regression
cases. The source is **NOT VERIFIED** against migrated PostgreSQL; the owner's
focused gate and real-app visual acceptance are pending. See handoff.

## 2026-11-06 — Event Edit close behavior

Event Edit now uses an internal discard confirmation and closes unchanged
one-off or selected-instance Save; 25 focused component checks passed locally.
Existing Activity/Event conversion to recurring remains open at the canonical
first-instance binding boundary; see handoff. WSL and real-app checks pending.

## 2026-11-06 — Owner correction on Event counter layout

Event Objective and Agenda counters now stack at full width like Activity
Session/Objective counters; Advanced Create Agenda uses the Edit connected
layout. Density and component checks passed 41/41 locally; browser geometry
and owner-local visual review pending. See handoff.

## 2026-11-06 — Event edit Agenda aligned with Sessions

Selected-instance Event edit hides the redundant scope banner. Event series
edit places numbered Agenda directly under the title; both Event edit forms
use the Session-like spine without the surrounding series box. Focused
Event Inspector suite 23/23; see handoff for scratch-check limitations. Owner-local
visual review pending.

## 2026-11-06 — Event footer visibility and Activity repeat gap

Visible A/E and recurrence markers removed. Event card density reserves room
for title, time, Life Area and Agenda/Objective counters; both counters share
one footer row. Existing Activity `Ripeti · Mai` is read-only, and safe
one-off-to-Routine conversion remains OPEN pending an atomic owner/CAS
contract; see handoff. Source candidate awaits owner's WSL and visual gate.

## 2026-11-06 — Corrected card format; Activity recurrence error open

Same-day timed cards now show one trailing planned date; overnight cards label
each endpoint. Aligned A/E markers replace circle/diamond; recurrence arrow
remains. Event occurrence detail read falls back to inherited Agenda if its
instance detail request fails. Owner's new Activity recurrence Timeline error
needs the failing checkpoint/GET response and backend cause before a safe fix;
no backend resolution is claimed. See handoff.

## 2026-11-06 — Card identity and Event edit visual candidate

Timed/all-day cards use canonical Activity circle, Event diamond and Occurrence
recurrence arrow. Timed planned rows include both short dates; Session actual
projection retains the original planned date. The Event Scaletta indicator is
regression-covered. Event edit scopes suppress the Inspector action toolbar's
inline fallback, leaving the modal X. Source candidate awaits owner WSL tests,
full gate and visual acceptance; see handoff.

## 2026-11-06 — Global DST behavior candidate

Calendar Activity/Event Create chooses the first real instant only in a
repeated hour, rejects newly entered spring gaps on the visible clock field,
and keeps a single wall-clock Timeline slot. Event Edit preserves untouched
historical resolution and refuses newly entered gap times. Recurring candidates
skip gaps and select one instant in overlaps. Session truth uses real instants.
Timeline Schedule moves choose the first fold for new wall-clock placements,
retain the stored fold for Undo, and refuse missing spring hours.
Domain Recurrence and Session specs record the accepted policy; focused Web
tests and the existing Backend evaluator/Session tests await owner execution.


## 2026-11-06 — Event local-time UI simplification candidate

Event Edit removes the DST selector; Event Create defaults to the earlier
repeated-hour instant, while existing Event Edit preserves a saved later
instant. Focused Web and owner visual verification are pending. The Event lock,
layout and `_170` migration candidate remains subject to the same focused
PostgreSQL/Web gate; see handoff.

## 2026-11-06 — Event lock and edit visual candidate

Forward `_170` extends self-owned placement lock to Event and Event Occurrence
Schedules. Shared Inspector lock, timezone layout, matching action buttons,
and conditional ambiguous-hour control are source candidates. Focused WSL
tests and user visual review remain **NOT_RUN**. See handoff and DB reference.

## 2026-11-05 — Generated-client full gate repair

Owner's 27-group gate on `6d1fe62` was source-stable and 20/27 green:
PostgreSQL, generated drift, typecheck, Vitest and all browser groups passed.
The seven red groups concern test/endpoint inventory and Python/Web quality
checks. The candidate repairs those exact findings; Ruff backend static and
targeted Web ESLint passed in scratch, but user WSL gate and visual acceptance
are pending. See handoff for exact boundaries.

## 2026-11-05 — Event selected-instance focused gate

The owner pulled `b117b4e` and reran the selected Event Occurrence aggregate
PostgreSQL regression: **1 passed**. Earlier at `9950bef`, Event Inspector
Vitest **20 passed** and Event Edit scrolling Playwright **1 passed**. The
previously red Objective creation path now uses the canonical Occurrence
routine. Generated OpenAPI/Orval, complete same-SHA gate and user visual
acceptance remain outstanding; see the handoff for scope and exact evidence.

## 2026-11-05 — Event focused red gate repair

Owner-local tests on `377768e` found a retired Event Schedule listing called
by the selected-instance aggregate, an ambiguous participant assertion and a
scrolling geometry failure. Forward `_169` supplies an exact owner-scoped
Schedule identity capability; the test assertion and form flex layout are
corrected. This repair is unverified pending the owner's focused rerun. See
the handoff for the original counts and outstanding generated/full gate.

## 2026-11-05 — Event selected-instance aggregate candidate

The Event-only `only_this` path now keeps Agenda, Life Area, expected
participants, metadata, Schedule, reminder, Reality and Objectives in one
owner-scoped Occurrence edit transaction; the Event Inspector loads effective
instance state. Forward migration `_168` and focused PostgreSQL/Web
regressions are source candidates. Ruff and Web TypeScript passed in scratch;
PostgreSQL, generated API/Orval, browser and real-app visual acceptance have
not run. The user will execute the local gate after pulling the candidate.
See the handoff for the exact implementation boundary and remaining proof.

## 2026-10-13 — B14 gate repair continuation (GitHub candidate, unverified)

Current repair series after the previous `ff7cc98b` handoff includes narrow backend typing corrections for the elapsed/weekly recurrence and Activity authoring, and browser fixture scenario migrations for the new Life Area color/selector, rail-bound pinnable Create, root planned Session/capture, calendar recurrence, and the inert Draft Vault (replacing the retired "Da collocare" workflow in the non-auth UI harness). Draft Vault fixture tests explicitly stub only the HTTP contract; durable PostgreSQL behavior remains owned by auth/real-stack tests and is not proved here. The Home Timeline gesture bridge now avoids mutating the new aria-hidden date/time transport inputs after the controlled reseed, with an additional colocated regression.

This is **source repair only**. Neither the edited browser files nor the amended backend types were executed locally in the user's WSL; their result is UNKNOWN until typecheck/Vitest/Playwright/PostgreSQL probes run on this exact SHA. The user's previous 27-group gate on `6476a5c1` remains RED and should not be relabeled. In particular, `temporal-create-planning-tray.spec.ts` has a new mock HTTP contract that must pass real Chromium fixture execution; the old drag cases belonged to retired canonical unplaced authoring and cannot be claimed as Draft Vault coverage. The `_143` data-bearing migration path, current full-stack Create responses, historical Activity truth policy, and substantial Ruff/mypy/ESLint/format debt remain open. **B14 is not closed.**


## 2026-10-13 — Post-gate Create controlled-state correction

The current branch includes a Home Timeline open-Create reseed fix (bridge event → controlled Create state) and its colocated unit regression in four code/test commits ending at `d0d6fbf5`. This resolves a source mismatch exposed by the new button-based date picker; it does not prove browser behavior without a WSL run. The `6476a5c1` complete gate remains RED (18/27 PASS), and previously patched objective/Dictionary tests and Docker-only retry logic have not received a same-SHA full rerun. Preserve remaining browser, formatting, mypy, ESLint, PostgreSQL, and historical migration acceptance as open.


## FULL GATE REPAIR — 2026-10-13

At `6c3975ba` the user's focused WSL PostgreSQL check reports **6 passed**
for Alembic drift, relative-anchor/index and exact catalog, advanced
Recurrence and conditional Reminder journeys. Whole PostgreSQL and full
gate remain open, as do the `_143` data-bearing upgrade and browser/quality
groups. See the current gate report for the command and limits of this proof.

User WSL gate at `cdad6bb2`: 27 groups, 19 PASS / 8 FAIL. Current unverified candidate `_145` repairs B11-A relative elapsed-anchor nullability and two occurrence-policy index definitions. Browser test helpers now supply required timezone and dynamic recovery port; responsive quick Create is moved out of the hidden rail. Local Web typecheck and focused component test pass, but the full PostgreSQL/browser gate is still red until rerun; inherited code quality and stale Create journeys remain open. The exact evidence and historical migration risk are documented in `docs/development/full-gate-baseline-2026-10-12.md`.

## REAL-APP REGRESSIONS — 2026-10-12

User screenshot acceptance is red despite the prior `_142` technical gate. A focused candidate fixes mounted Session capability refresh, numeric Objective edit feedback before writes, recurring root untimed planned Session materialization, displayed-minute card alignment and route/scroll feedback. Local Web typecheck and focused tests pass; user PostgreSQL and real-app confirmation are pending. `Ripeti` from one-off Activity Edit remains unimplemented and needs a new governed conversion contract; see handoff. No B14/B15 closure.

## GENERATED CLIENT PUBLISHED — 2026-10-11

The user committed and pushed the two generated API files at `72735407`; remote branch readback confirms the commit. `_142` technical proof is cumulative and green. Real-app visual and workflow acceptance is next, with historical execution locks/correction and past authoring still open.

## VERIFIED TECHNICAL GATE — 2026-10-11 `_142`

User WSL gate reached `_142`: 19/20 PostgreSQL tests passed and all non-PostgreSQL checks passed; the only red catalog test omitted the new completed-stage literal. After the narrow correction `f497cb0b`, the user reran that test: **1 passed in 24.59s**. This is cumulative technical evidence across two commits. The two locally generated API files have not been published. Real-app acceptance of Play, adaptive card geometry/actual time, Stop and past review remains open; Session history protection and past authoring are still separate proposals.

## CURRENT CORRECTIVE CANDIDATE — 2026-10-11

The first collision/Stop patch was rejected by real-app testing: unrelated ended Activity Sessions hid Play; projected cards moved without remapping the timeline; short cards kept old time labels; past never-started work did not enter policy review. Current candidate changes card-local Session attribution, adaptive day mapper/offsets, real/plan labels and owner-only derived review function in forward revision `_142`. The existing `238|5|228|103|486|421|596` topology is unchanged by `CREATE OR REPLACE FUNCTION`; the cumulative PostgreSQL gate now passes. Real-app walkthrough remains required. Historical edit locks, auditable Session correction and repeat-start authority are separate open work.

## USER REAL-APP FINDINGS 2026-10-11 — Session history protection / past editing

**Follow-up candidate on 2026-10-11:** Timeline lanes now use final painted pixel rectangles, including readable minimum height and actual Session bounds. The Session desk suppresses an ended planned row by its exact Schedule link even when Stop precedes its planned start; inline controls show `Sessione conclusa` instead of offering Play after refresh. Focused workspace checks passed: 16 Session panel unit tests, 25 Web tests, Web typecheck and affected Ruff. Real-app acceptance and PostgreSQL guard proof remain open. Main Session association across several Activity intervals uses nearest planned start because an explicit main Session→interval identity is absent. Direct start API still permits a distinct attempt; historical lock/correction/past-authoring policy below remains a proposal.

Following local `_141` technical gate and generated client publication, user screenshot exposed: visually overlapping/shifted Activity cards (actual geometry applied after collision layout), a concluded early Session e.g. 09:49–09:51 attached to a 10:00–10:30 planned card, and Play returning after Stop. Source review confirms both a window-overlap-only stopped-attempt check in `session_panel_api.py` and independent inline controls that re-enable Play whenever there is no open Session. Current `activity_replan_api.py` broadly rejects only **open Sessions or accepted Actual**, leaving an ended Session without an Actual insufficiently guarded.

User requests cross-entrypoint lock after Start/recording, explicit historical correction/retraction rather than accidental Activity deletion, and explicit past Event/Activity authoring. **All these additional semantics are PRODUCT PROPOSAL / NOT IMPLEMENTED** until scope is agreed; see `docs/workstreams/timeline-session-history-protection-and-past-authoring-proposal-2026-10-11.md`. Recommended lock scope is the **executed Activity interval/Occurrence**, not unrelated future intervals; separate planned intent, real Session and verified Actual. Do not claim B14 UX accepted from earlier green technical gates. Continue with user decision, then implement one coherent source/DB/test block; no CI and no migration rewriting.

## CURRENT VERIFIED FRONTIER — B14 live Session + Home workspace (2026-10-10)

**Technical gate GREEN for source through `b71bf532` / Alembic `20261010_141`, based on successive user-executed WSL checks; real-app visual/product acceptance remains OPEN.** The initial full gate passed PY_SYNTAX, PY_UNIT, GENERATE, GENERATED_CHECK, API_TYPECHECK, VITEST and BROWSER. The first repair completed **14 functional PostgreSQL tests**. The subsequent targeted repair passed RUFF, WEB_TYPECHECK, WEB_LINT and VITEST_CHANGED, plus **7 of 8 PostgreSQL catalog checks**. The sole remaining `test_current_database_cross_representation_is_exact` was corrected to the live exact topology and the user then ran it: **1 passed in 6.75s**. Current catalog topology is **238 tables | 5 views | 228 routines | 103 triggers | 486 indexes | 421 foreign keys | 596 CHECK**. These are cumulative local evidence, **not a fresh full-suite rerun on one commit**, and GitHub CI was not used.

**API ARTIFACTS PUBLISHED:** user committed and pushed all **14 generated OpenAPI/Orval files** (3 modified, 11 new; 1,419 insertions) to this branch in commit **`a9a8353a`**, with `[skip ci]`; the reported worktree is clean. No regeneration, CI or further automatic gates are needed for unchanged source. **IMMEDIATE NEXT:** start the usual authorized local app stack with `export DANTE_E2E_CONTROL_ID=temporal-b08-d-usertest` and `uv run --project apps/backend python tooling/run-access-auth-stack.py`, then manually accept: independent planned child Play with main disabled, main Pause/Stop cascade and independent child Resume, five-minute Session desk/right-edge placement, Stop retiring operational rows, three Home rail tabs, bounded truthful Conclusi/Da verificare, persistent Objective draft and explicit ✓ Conferma both in Home and Inspector, mobile behavior. **Do not close B14/B15 until the actual app is accepted.** All older red-gate paragraphs below are dated historical diagnostic evidence, not current action items.

## B14 WORKSPACE — ultimo gate locale e fix catalogo (2026-10-10)

**Stato: una sola verifica PostgreSQL ancora aperta.** Ultimo gate WSL sul commit `6612db6b`: `RUFF=0`, `WEB_TYPECHECK=0`, `WEB_LINT=0`, `VITEST_CHANGED=0`; `POSTGRES_CATALOG=1` con **7 passed, 1 failed**. Il test `test_current_database_cross_representation_is_exact` conteneva ancora tre literal obsoleti per `scope.json`: `physical_indexes=484`, `foreign_keys=420`, `check_constraints=593`. Il catalogo migrato e lo scope corrente concordano invece su **486/421/596**, con topology `238|5|228|103|486|421|596|0|0|0`. Il test ora verifica tutti e tre i numeri effettivi e non modifica schema né migrazioni. **Fix pubblicato, verifica ancora NON eseguita dall'utente.** Ripetere soltanto `cd apps/backend && uv run --locked pytest -q --no-cov -m postgres tests/integration/database/test_database_current_catalog.py::test_current_database_cross_representation_is_exact` dopo `git pull --ff-only origin feature/timeline-temporal-operational`. Tutti gli altri gate precedentemente verdi vanno conservati, non ripetuti. Conservare i **14 artefatti OpenAPI/Orval locali** fino al gate verde; successivamente pubblicarli, poi accettazione UI reale di Sessioni interne, tre viste e conferma Obiettivi. Niente CI/reset/clean.

## LATEST B14 WORKSPACE REPAIR EVIDENCE — user-local 2026-10-10 21:45 +02

The user's second targeted WSL repair gate at prior head `2552cb64` reported **RUFF=1, POSTGRES=1 (14 passed/2 failed), WEB_TYPECHECK=2, WEB_LINT=1, VITEST_CHANGED=1**. Both PostgreSQL failures were *only* exact database catalog assertions expecting **485** indexes where live PostgreSQL has **486**: the new `temporal_objective_input_draft` has **one primary-key index plus one owner lookup index**. The functional PostgreSQL suite (including staged/confirmed Objectives, owner isolation, independent planned Sessions and ended history) had **14 passes**. Web typecheck/Vitest were blocked by a stray closing parenthesis in `objective-controls.test.tsx`; ESLint found unsafe `String(assessment)`; Ruff found one `B023` closure capture and a blank line.

**Corrections have been saved to the same branch**: pass Activity identity explicitly into the stopped-session helper; normalize Ruff spacing; remove the extra test parenthesis; narrow the Objective draft parser's assessment type checks; reconcile Dictionary scope, catalog assertion, and current DB/roadmap/map/handoff text to **238|5|228|103|486|421|596**. The remaining user-local gate script `tooling/verify-b14-session-home-workspace-repair-local.sh` now runs the *catalog-only* PostgreSQL tests plus Ruff, Web typecheck, Web lint and changed Vitest, preserving the already green 14 functional PostgreSQL cases, API generation/check/client typecheck and browser. **These newest commits have not been user-locally verified yet.** Preserve all generated OpenAPI/Orval artifacts, no CI, reset, clean, or further API generation before green.

## B14 LIVE GATE DIAGNOSTIC — 2026-10-10

The first complete local gate at branch `63400e9b` proves Python syntax, Python unit, API generation/drift/typecheck, original Vitest and Playwright; Ruff, all PG fixtures, Web typecheck and ESLint were red. PostgreSQL's first failure is psycopg3 interpreting raw `%ROWTYPE` in the **unapplied** `_139` migration as `%R`; **do not misreport 16 blocked fixture errors as 16 independent product defects**. The `_139` candidate DDL has been repaired in place because this transaction could not apply; other accepted migrations remain untouched. New fix commits also organize Ruff imports, remove unused pytest, guard tab index values, remove React setState-in-effect/memoization mismatch and correct test fetch mocks/typed decimal payload. **No retest yet**, especially no claim `_140`/`_141` PG proof. One repair-only script at `tooling/verify-b14-session-home-workspace-repair-local.sh` reruns red checks + Vitest for changed test files without API regeneration or CI. User-local generated API artifacts must remain untouched until accepted and published.

## CURRENT LIVE LEDGER — B14 independent Sessions / Objective workspace (2026-10-10)

**Approved behavior implemented as UNVERIFIED SOURCE CANDIDATE** on feature/timeline-temporal-operational; Alembic forward head 20261010_141, expected Dictionary topology 238|5|228|103|486|421|596|0|0|0. Contract: docs/domain/decisions/activity-session-live-timeline-v1.md §8. Persistence: _139 actor-owned Objective provisional value and save/list/atomic confirm with CAS/operation replay; _140 bounded actor-only recent concluded Session/recorded Actual list and pending Objective work; _141 trusted owner-guarded independent planned Session start with no direct runtime grant and existing generic main mode guard preserved. API endpoints for objective-inputs, objective input-draft, confirm-input, and home/finished-work, home/objective-work. UI ContextRail three views, shared ObjectiveControls, single popup at Timeline right-inner edge and Stop retirement. New tests cover Postgres owner isolation, staged vs accepted result, independent child Play, three tabs and Playwright. **No local PASS for new code.** NEXT: user pulls with ff-only, runs one bash tooling/verify-b14-session-home-workspace-local.sh; preserves generated OpenAPI, sends red logs if any; no CI, reset or clean. Prior _138 green remains separate historical technical proof.

## CURRENT ACCEPTANCE DEFECT LEDGER — 2026-10-10

During real-app walkthrough user reported: Session desk wrongly positioned under its top icon, main Stop leaving the same planned row visible as `Pronta`, planned internal Sessions absent without Activity `live` capture (including some drag-to-now scenarios), and unexpected emptiness of Home `Da verificare`. **Root causes verified in source:** `timeline-session-panel.tsx` originally rendered the `aside` beneath its button; `build_panel` lacked ended-attempt exclusion and the browser optimistically cleared `execution` to NULL, recreating a ready row; `list_self_session_panel_inputs` owner CTE admits only `live`/`record_and_live` plus already-running Sessions; `resolution_queue_api.py` is a policy-scoped work queue rather than finished-work history.

**New candidate code saved (not yet user-locally tested):** overlay host after Timeline header (inner-right), Stop removing ended rows immediately and suppressing already-finished executions on read in the current planned window, targeted Python/PG/RTL/Playwright regressions, `tooling/verify-b14-session-desk-realapp-fixes-local.sh`. No API shape, migration or generator change in this targeted fix. **Open**: decoupled internal Session capture policy from optional main is not solved by these patches; requires explicit Domain/DB/API rule. Three-view `Conclusi / Da verificare / Obiettivi` and two-step Objective confirmation remain **unapproved product proposal** only. See `docs/workstreams/timeline-context-rail-three-views-proposal-2026-10-10.md`. Do not mark real-app acceptance or B14/B15 closed.

## CURRENT: live execution / Session hierarchy / Timeline projection — 2026-10-10

**TECHNICAL VERIFICATION GREEN (user-local) at branch head `8097918d`.** User pulled and ran `bash tooling/verify-b14-session-live-repair-local.sh` on 2026-10-10: **PY_SYNTAX, RUFF, POSTGRES, WEB_TYPECHECK, WEB_LINT, VITEST and BROWSER all exit 0**. This resolves the precise first-gate red components; prior PY_UNIT, GENERATE, GENERATED_CHECK and API_TYPECHECK had already passed. Source frontier Alembic `20261010_138`; expected database topology remains `237|5|222|103|484|420|593|0|0|0`. For exact log location and outstanding client paths see `docs/workstreams/timeline-session-live-local-gate-2026-10-10.md`. **NEXT:** publish the seven existing uncommitted Session panel OpenAPI/Orval artifacts from user's WSL, then run authorized-app visual acceptance of preview, hierarchy, cascading pause/stop, single-card real overlay and responsive boundaries. Technical pass is **not** UI acceptance. The older _135 evidence and first red gate remain historical and must not be mistaken for current status. No CI; no reset/clean; no repeated full gate.

- **Status:** HISTORICAL U6 ledger checkpoint, superseded by 2026-10-10 live execution frontier above
- **Branch:** `feature/timeline-temporal-operational`
- **Roadmap authority:** `docs/workstreams/timeline-temporal-operational-roadmap.md`
- **Validation evidence:** `docs/workstreams/timeline-temporal-operational-validation.md`
- **B10-D closure evidence:** `docs/workstreams/timeline-temporal-operational-validation.md#b10-d`
- **B10-E closure evidence:** `docs/workstreams/timeline-temporal-operational-validation.md#b10-e`
- **B11 closure evidence:** `docs/workstreams/timeline-temporal-operational-validation.md#b11`
- **B13-A gate authority:** `docs/workstreams/timeline-temporal-operational-b13-a-scope-2026-09-28.md`
- **B13-A implementation checkpoint:** `docs/workstreams/timeline-temporal-operational-b13-a-implementation-2026-09-28.md`
- **B13-A closure evidence:** `docs/workstreams/timeline-temporal-operational-validation.md#b13-a`
- **B13-B scope authority:** `docs/workstreams/timeline-temporal-operational-b13-b-scope-2026-09-28.md`
- **B13-B closure evidence:** `docs/workstreams/timeline-temporal-operational-validation.md#b13-b`
- **B13-C scope:** `docs/workstreams/timeline-temporal-operational-b13-c-scope-2026-09-29.md`
- **B13-C closure evidence:** `docs/workstreams/timeline-temporal-operational-validation.md#b13-c`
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
- **B14/B07 working ledger:** `docs/workstreams/timeline-temporal-operational-b14-ui-consolidation-2026-09-30.md`
- **B13-D scope:** `docs/workstreams/timeline-temporal-operational-b13-d-scope-2026-09-29.md`
- **B13-D candidate gate:** `docs/workstreams/timeline-temporal-operational-b13-d-gate-2026-09-29.md`
- **B13-D closure evidence:** `docs/workstreams/timeline-temporal-operational-validation.md#b13-d`
- **DB overlay:** `docs/database/timeline-temporal-operational.md`
- **Historical persistence source frontier:** `20260929_93` (B12-C focused local proof)
- **Reported current catalog topology:** `_93` / `196|5|155|100|397|344|497|0|0|0` (focused local gate)
- **Completed functional frontier:** B12 ✅ CLOSED / qualified user-reported acceptance 2026-09-30
- **Historical implementation cursor:** B12-D and B12 closed on qualified user-reported acceptance; B14/B07 active as one user-guided product/UI cycle; U1 Create-entry candidate is ready for user visual proof; B13-D post-repair web rerun unreported
- **Historical U6 cursor:** Candidate `_103` adds named future planned Schedule rows and corrects Advanced Create placement and controls after the user's real-app screenshots. The `_102` atomic/catalog gate passed 9 PostgreSQL tests at `39c846d0`; the atomic B08 minimum test passed (1) at `8b9e9158`. The `_103` PostgreSQL/catalog gate and corrected real-app acceptance are pending. Follow `timeline-temporal-operational-b14-u6-candidate-2026-10-02.md`.
- **Activity interval cursor (2026-10-05):** Candidate `_106` adds separate Activity `interval` roles and authoring while preserving `planned` for future Sessions; Timeline projects distinct intervals and hides the technical envelope for these Activities. Product decision: `docs/domain/decisions/activity-intervals-and-sessions-v2.md`. Local migration/build and real-app acceptance pending; direct coordinated interval replanning remains open.
- **CI:** not authorized; local tests are run by the user

---

# 1. Permanent semantic boundaries

```text
Person != Account != Principal != Actor
Activity != Event != Routine
Routine != Recurrence != Occurrence
Occurrence != Schedule
Schedule != Temporal Constraint != Movement Policy
Schedule != Session != Actual
Session != Actual != Outcome
Actual != Outcome != Confirmation
Expected outcome != Outcome
Outcome != Observation
Outcome != lifecycle / operational state
Confirmation != Authority != Verification
Confirmation != Decision / Approval
Reconciliation != universal truth
Reconciliation != Confirmation != Outcome
Responsibility != Participation
participant != responsible actor != organizer/owner
planned/intended != happened
Step != Activity
Plan != Activity
Dependency != hierarchy
ordering != dependency
decomposition != execution precedence
proposal != accepted effect
projection != canonical truth
current accepted state != latest row
MaterialState payload != mutable runtime record
idempotency key != Domain identity
Undo != history rewind
```

---

# 2. Closed frontier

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
B10 Actual / Outcome / Confirmation / Reconciliation ✅ CLOSED 2026-09-26
  B10-A Actual / realization core                ✅ CLOSED / PROVEN 2026-09-25
  B10-B Outcome                                  ✅ CLOSED / PROVEN 2026-09-25
  B10-C Confirmation                             ✅ CLOSED / PROVEN 2026-09-26
  B10-D Reconciliation / resolution workflow     ✅ CLOSED / PROVEN 2026-09-26
  B10-E Final integration + acceptance           ✅ CLOSED / USER-REPORTED ACCEPTANCE 2026-09-26
B11 Advanced Recurrence / Conditional / Reminder ✅ CLOSED / USER-REPORTED ACCEPTANCE 2026-09-28
  B11-A Advanced Recurrence                      ✅ CLOSED / PROVEN
  B11-B Conditional Temporal Behavior            ✅ CLOSED / PROVEN
  B11-C Schedule-relative personal Reminder      ✅ CLOSED / PROVEN
  B11-D Whole-block integration gate             ✅ CLOSED / PROVEN
```

B10 closure evidence:

```text
B10-A timeline-temporal-operational-validation.md#b10-a
B10-B timeline-temporal-operational-validation.md#b10-b
B10-C timeline-temporal-operational-validation.md#b10-c
B10-D timeline-temporal-operational-validation.md#b10-d
B10-E timeline-temporal-operational-validation.md#b10-e
```

B11 closure evidence:

```text
timeline-temporal-operational-validation.md#b11
```

---

# 3. Active execution order

```text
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

Sequence authority:

```text
B09 → B10 → B11 → B13-A → B13-B → B13-C → B13-D → B12 → B14+B07 → B15
```

No CI/GitHub Actions. The user runs local automated gates.

---

# 4. B10 closed chain

## B10-A — Actual

```text
20260925_74
159|5|115|93|305|258|435
```

```text
Session END != Actual
absence of Actual = unknown
known realization_occurred=false != absence
Session evidence != Actual identity
```

## B10-B — Outcome

```text
20260925_78
163|5|119|93|317|268|440
facet: outcome.disposition
one Outcome per Actual
```

Outcome disposition is pinned to one exact Actual realization MaterialState. The temporary `_75` vocabulary/result identity is superseded and must not return.

## B10-C — Confirmation

```text
20260925_79
167|5|123|93|329|279|446
facet: confirmation.attestation
```

```text
identity = (target Outcome MaterialState, confirmer Person, purpose)
absence of Confirmation != false
Confirmation != Authority / Verification / Decision
```

## B10-D — Reconciliation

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

Canonical identity:

```text
(outcome_disposition_material_state_ref, purpose_code)
```

Authority:

```text
Outcome owner is resolver
can confirm != can resolve
resolver identity is state data
```

Evidence pins exact Confirmation attestation MaterialStates. Corrections are append-only/current-history transitions and do not reinterpret older evidence.

Actions:

```text
unresolved
select
accept_multiple
defer
escalate
```

Generated client:

```text
cebfb557196d3fc0f412262a1d12feae9291b875
345 generated files deterministic/current
```

Final user-run B10-D gate:

```text
web typecheck PASS
web controls 6/6 PASS
api-client typecheck PASS
generated check PASS
backend B10-D/B10-C/OpenAPI inventory 6/6 PASS
```

Earlier PostgreSQL/runtime/API proof:

```text
4 passed in 14.94s
```

## B10-E — Integration / acceptance

Repository integration coverage:

```text
apps/backend/tests/integration/temporal/test_b10_e_whole_block.py
apps/web/src/features/temporal/timeline-truth-inspector.test.tsx
```

The real Home timeline runtime mounts the B10 truth inspector. The user performed the integrated walkthrough and reported the chain working, including Outcome correction without implicit transfer of old Confirmation/Reconciliation.

Classification:

```text
B10-E CLOSED / USER-REPORTED ACCEPTANCE
B10   CLOSED
```

---

# 5. B11 closure record

B11 is CLOSED / USER-REPORTED ACCEPTANCE 2026-09-28.

B11-A completion-relative and anchor-stream-relative recurrence uses `_81` and is locally proven. B11-B bounded `actual_realization` Condition uses `_82`–`_85`; its focused local gate passed at generated client `e79f6870` (PostgreSQL 4, OpenAPI 6, web 3, deterministic generation 361 files, client/web typechecks). The shared `_86` catalog probe measured `184|5|144|100|370|323|480|0|0|0`; both exact cross-representation tests passed after the CHECK-name and mapping-registration repairs.

B11-C has the approved narrow Schedule-relative self Reminder scope at `timeline-temporal-operational-b11-c-scope-2026-09-27.md`. Commit `9878b441` publishes forward-only `_86`, guarded self functions, mapping, API, OpenAPI inventory and focused tests. Commits `9d806355` and `e9a0f760` add existing-Schedule controls and the Create two-command partial retry path. Generated client `d0378e17` and focused local backend 5/web 16 gate passed; the `_86` topology probe and exact catalog tests passed.

B11-D verifies A/B/C together through `timeline-temporal-operational-b11-d-scope-2026-09-27.md`. The full local gate reported OpenAPI 7, PostgreSQL 14, generated check 364, both typechecks, web 24 and final Ruff pass after import-order repair. The first real-app attempt exposed recurring Create `Senza Life Area` validation and Advanced Recurrence `autobegin=False` read defects; both were repaired. The final isolated B11-D PostgreSQL rerun passed (`1 passed in 6.81s`) and the user reported the restarted integrated walkthrough working.

Closure authority is `timeline-temporal-operational-validation.md#b11`. B11 is historical closed scope; do not describe its walkthrough as pending.

---

# 6. Closed frontier — B13-A Work Structure Core

Gate authority:

```text
docs/workstreams/timeline-temporal-operational-b13-a-scope-2026-09-28.md
```

Frozen distinctions:

```text
Plan != Activity
Step != Activity
Dependency != hierarchy
ordering != dependency
decomposition != execution precedence
```

Current goal:

```text
canonical Plan
→ Plan-owned internal work structure
→ structural Step semantics
→ optional reference to a real Activity without identity collapse
→ explicit ordering separate from decomposition
→ deterministic accepted/current-state + history behavior
→ bounded author/read proof
```

The discovery checkpoint chose flat `Plan -> Step`, existing Plan NativeRef, Plan-owned internal Step references, normalized immutable structure revisions, explicit presentation position and same-self Activity references. `_88` repaired replay and catalog names; `_89` qualified the accepted-current binding. OpenAPI, web/API typechecks, generated client and the UI test passed. The final focused PostgreSQL/catalog suite passed **9 tests in 24.09s** at `_89`; see `timeline-temporal-operational-validation.md#b13-a`.

Forbidden in B13-A:

```text
generic work_item/node/edge ontology
Dependency semantics
B13-C execution constraints
B12 solver/replanning
automatic Schedule mutation
proposal acceptance semantics
```

---

# 7. Later gates

## B13-B — Qualified Dependencies

Closed / proven at forward-only `_90`. The user-run PostgreSQL/catalog gate passed **11 tests in 41.75s**; the focused web gate previously passed **6 tests** and both typechecks. See `timeline-temporal-operational-validation.md#b13-b`. Whole-B13 acceptance remains B13-D.

## B13-C — Execution Structure Constraints

Closed / focused proof at forward-only `_92`. Immutable Plan Step revisions carry Plan-contextual divisibility, optional maximum proposed-slice count and bounded proposed-slice merge permission. Read-only assessment counts explicit proposed slices and reuses the Activity Temporal Constraint evaluator. Spacing, preparation and recovery remain unsupported and not editable. The user-run B13-A/B/C plus exact catalog suite passed **13 tests in 29.16s**; the earlier web suite passed **11 tests**, with generated-client determinism and both typechecks. See `timeline-temporal-operational-validation.md#b13-c`. Whole-B13 real-app acceptance remains B13-D.

## B13-D — Whole-block Integration / Proof / Acceptance

The candidate integrates B13-A/B/C on one Plan in a PostgreSQL test and one Home panel test. Its scope and executable local gate are `timeline-temporal-operational-b13-d-scope-2026-09-29.md` and `timeline-temporal-operational-b13-d-gate-2026-09-29.md`. The initial user-run gate passed: generated check (383 files), both typechecks, web **12**, backend contract/unit **3**, PostgreSQL **14**, and Ruff. The direct Activity-to-Step repair removed manual UUID linking. Screenshots confirmed both linked Steps and the Record → Mix `Actual avvenuto` Dependency in `sconosciuta`; the user then reported overall acceptance with “ok va chiudiamo” after the full walkthrough. The final seven-file web rerun was not reported, so its expected 16 tests are unverified. B13-D and B13 are closed on user-reported real-app acceptance with this explicit verification gap; see `docs/workstreams/timeline-temporal-operational-validation.md#b13-d`.

## B12 — Replanning / Conflict / Solver

Block and B12-A scopes are in `timeline-temporal-operational-b12-scope-2026-09-29.md` and `timeline-temporal-operational-b12-a-scope-2026-09-29.md`. B12-A is closed / proven: generated 389, both typechecks, web 4, API contract 1, Ruff, PostgreSQL/catalog 11 passed in 26.14s in the user's worktree; see `timeline-temporal-operational-validation.md#b12-a`. B12-B is closed / proven on the user-run focused local gate: generated 393, both typechecks, web 3, backend 8, Ruff and PostgreSQL/catalog 11 passed in 24.63s; see `timeline-temporal-operational-validation.md#b12-b`. B12-C is closed on the reported focused local gate: generated 397, both typechecks, web 4, Ruff, backend 9 and PostgreSQL 19 passed. See `timeline-temporal-operational-validation.md#b12-c`. B12-D scope was approved; the original user-run gate passed on `75891447` (web 11, backend 9, PostgreSQL/catalog 20, generated 397, both typechecks and Ruff). The affected automated rerun and itemized real-app observations are unreported; the user accepted qualified closure. See `timeline-temporal-operational-validation.md#b12`; proof and commands are in `timeline-temporal-operational-b12-d-implementation-2026-09-29.md` and `timeline-temporal-operational-b12-d-gate-2026-09-29.md`. The user accepted B12 closure without itemized final real-app proof; the gap is recorded in the closure. Proposal != accepted Schedule; solver UNKNOWN != INFEASIBLE; AI != scheduling authority.

## B14 + B07 — user-guided product and UI consolidation

The user directs a live list of changes while using the product. Each item can modify UI placement, interaction behavior and the owning rule or persistence layer. The Create completeness rule remains active: every editable field must be canonically supported/proven, truthfully handed off, presentation-only, or hidden. The active ledger is `timeline-temporal-operational-b14-ui-consolidation-2026-09-30.md`.

## B15 — Whole Vertical Closure

Final whole-vertical reconciliation, regressions and dogfood after all functional/create/UI blocks are complete.

## 2026-10-06 — B14 placement lock candidate

The Activity Create placement lock candidate is at `_110` / `9d2b6130` with Timeline reconciliation follow-up `84161fa5`. It separates a persisted user lock from B04 automatic movement policy and guards canonical Schedule placement history. This is **candidate / unproven**: user-run PostgreSQL, OpenAPI/generated-client, web and real-app gates are pending. Complete recurring-Activity template inheritance (intervals, planned Sessions, Sub-Activities, Reminder, outcome review, protection) is approved but **not implemented**; the explicit Create guard remains. Follow the current B14 recurring authoring contract for the product boundary.


## 2026-10-06 — B14 recurring Activity current candidate

Current Create/Timeline candidate now carries full per-Occurrence Activity
template inheritance (intervals, planned Sessions, Sub-Activities, Session
settings, outcome review, Reminder lead and placement protection) and restores
Life Area/color parity with one-off Activity Create. The virtual unassigned
Timeline bucket is presentation-only and non-authorable. Timeline organization
refresh is sequenced after authoritative read/checkpoint so newly materialized
Activity assignments and colors are visible. Root start-time edits preserve
duration and cannot silently manufacture an overnight first interval.

Status remains **candidate / unproven**. Event recurrence parity is a subsequent
shared-infrastructure pass; Activity-only structure semantics are not Event
semantics.

## 2026-10-06 — Create closure mini-roadmap

Use `timeline-temporal-operational-create-closure-mini-roadmap-2026-10-06.md` as the current product/UI execution cursor for Activity/Event Create. It does not reopen B01-B13 closures; it selects and composes already-proven capabilities, plus one new bounded Objectives vertical using accepted Criterion/Evaluation/Observation semantics.

## 2026-10-06 — Verification rail candidate

The B14/B07 Today rail candidate at Alembic `20261006_117` extends the shared lower edge of Timeline, Context Rail and Quick Create by 48 px and derives pending Reality/Objective/B10 Reconciliation cards from canonical state. Activity review requires a completed bounded Session; Event and Event Occurrence review uses the accepted placement end in the person's effective IANA zone, including date spans. The Reality response carries the exact Session/timing basis; Objective responses write Observation/Evaluation through the existing owner API. The branch candidate is unproven pending user-run local migration, generated-client/typecheck, focused PostgreSQL/web and real-app acceptance. The active details and gate are in `timeline-temporal-operational-b14-ui-consolidation-2026-09-30.md`.

## 2026-10-08 — Active B14 Inspector / Edit / Duplicate cursor

**This append-only checkpoint supersedes older M0/U6/B14 candidate status
paragraphs above where newer local evidence is available.** Live branch
baseline at reconciliation: `39e8ab96`. The authoritative, itemized status
and newest user-approved global edit scope are at the end of
`timeline-temporal-operational-b14-ui-consolidation-2026-09-30.md`.

Focus: Activity Inspector/editor is partially implemented and **not**
whole-block accepted. Coordinated Activity interval add/remove and planned
Session replan is focused-gate green (Ruff, 4 unit, 15 PostgreSQL,
15 web, generated/client proof; generated files published in `c22f04ae`).
New post-create Activity Objective ADD is web-gate green (typecheck,
17 Vitest). Remaining order: **M1** selected-instance edit scope
`Solo questa / Questa e le prossime`, **M2** versioned Objective
corrections and no-delete past facts, **M3** Activity residual fields
(existing planned Session names, Life Area unassign, retirement guard),
**M4** faithful Activity/Event duplication and Event Inspector parity,
**M5** user real-stack acceptance / B15 whole vertical.

A past selected instance is ALWAYS included, even when following future
instances are also selected; **other past instances are never rewritten**.
No unanchored `Le prossime` scope and no silent rewrite of current
Objective results. B14+B07 stay ACTIVE; B15 stays OPEN.

## 2026-10-08 — M1-A green / M1-B read-only inventory candidate

M1-A: focused Ruff PASS / 18 unit PASS reported by the user.
M1-B: forward-only `_122`, new self-scoped 10k bounded
materialized-Occurrence inventory function + GET read API and
PostgreSQL/catalog tests. Exact Dictionary now expects 197 routines,
unchanged 231 tables, 5 views, 103 triggers, 471 indexes, 405 FK,
572 CHECK. Status **candidate / no user local gate yet**.
Returned inventory is materialized-only, not permission to apply.
M1-C transactional CAS/scope apply, Activity/Event binding,
overrides and future source-template revision remain OPEN. Details
and user gate in the B14 UI consolidation ledger. No CI.

## 2026-10-08 — M1 _123 atomic metadata edit candidate

_122 user local green: Ruff 0, PostgreSQL 10/10, client generation/
deterministic 484, API/Web typechecks 0. New _123 source-wide
immutable revision, scope/past isolation, conflict guarded CAS,
readback in Activity and Event Timeline, Activity materialization,
Activity profile save UI and shared API are a candidate pending ONE
whole local gate. Candidate Dictionary `232|5|202|103|473|408|576`.
Global scope is `Solo questa` or `Questa e le prossime`, clicked
always included, other past never changed. Application to Objective,
Session/Scaletta, Schedule and remaining independently-governed
settings remains open under M2/M3/M4, not implicitly implemented
by the metadata endpoint.

## 2026-10-08 — M1 _124 one-off Activity read correction

The _123 unified gate returned 18 unit PASS, 21 Web PASS,
generation/check 489 PASS, API/Web typecheck PASS, and
4 PostgreSQL Activity Inspector/read failures plus 2 Ruff I001.
_124 is a forward repair with deterministic PL/pgSQL NULL
Occurrence guard in `get_self_activity_profile`, CASE guard
in Activity Timeline, import sort corrections and regression
test. Dictionary/catalog stays 232/5/202/103/473/408/576.
_124 local gate **PENDING**. Do not claim M1 whole domain or
B14 closed.

## 2026-10-08 — M1 focused technical closure on published client

After user rerun of _124: `RUFF=0`, `POSTGRES=0`, `GENERATED_CHECK=0`, `API_TYPECHECK=0`, `WEB_TYPECHECK=0`, `VITEST=0`. User published the nine generated API files in `55a017b9`, with clean `git status`. **M1 general-metadata recurrence edit vertical focused-gate CLOSED.** Preserve B06/B11 existing functional authority. _124 catalog 232 tables, 5 views, 202 functions, 103 triggers, 473 indexes, 408 FK, 576 CHECK. Final visual dogfood still B14 M5/B15. M2 Objective same-logical-identity definition/result correction and historically valid audit is OPEN; M3 remaining field/domain edits, M4 Event inspector/duplicate and M5/B15 also OPEN.

## 2026-10-08 — M2 bounded Objective edit+reality correction candidate

M1 closed only for recurring general metadata on user green gate `55a017b9`; B14 overall active. Two new forward-only migrations `20261008_125` and `20261008_126` implement same-identity Objective definition revisions, immutable result correction and deterministic evaluation, and accepted selected/future Objective definition inheritance for canonically template-generated recurring occurrences. Strict owner/CAS, source-specific idempotency, protected future facts and rollback of an entire conflicting series apply. New Activity UI controls cover definition edit, result correction and trusted Objective series scope. Existing Activity/Event Objective create/read/record are reused. No manual-result copying or past deletion. Catalog target **234/5/207/103/477/414/586**; new local whole gate **PENDING**, not claimed green. M3–M5/B15 still open.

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

## 2026-10-08 — Current cursor after locally GREEN M2

**M2 is CLOSED at focused automated technical-proof level**, superseding prior candidate/failed-gate entries. The user-reported whole M2 gate ended `SYNTAX=0 RUFF=0 POSTGRES=0 GENERATE=0 GENERATED_CHECK=0 API_TYPECHECK=0 WEB_TYPECHECK=0 VITEST=0`; the generated client was pushed in `09dc26f9`, verified as remote HEAD. Objective logical identity/current accepted corrected value, append-only versions, factual Observation/Evaluation correction, deterministic assessment, Routine and Event generated Objective scopes are part of this proven bounded vertical. No original historical facts are deleted; future unobserved instances do not acquire manufactured results.

M1 recurring general-metadata remains closed; **M3 is next and OPEN** (existing planned Session title edit without historical identity replacement; null/unassign primary Life Area; missing temporal/settings editing paths; Schedule/Reminder/policy boundaries; history-safe retirement). **M4 OPEN** faithful duplicate and Event Inspector parity. **M5/B15 OPEN** true user visual/real-stack full-vertical acceptance, catalog/ACL/negative invariants. No fabricated acceptance and no GitHub CI.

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

## 2026-10-08 — M3 _127 green technical subvertical (supersedes previous red status)

The user's complete M3 gate returned eight zeros (`SYNTAX/RUFF/POSTGRES/GENERATE/GENERATED_CHECK/API_TYPECHECK/WEB_TYPECHECK/VITEST`). Generated API client pushed `6fdda05f`, now remote HEAD. _127 canonical model includes nullable primary Life Area with monotonic assignment revisions, unchanged-ID planned Session label corrections, and retirement refusal when Activity recorded facts exist; B05, B14, M2 regressions and exact physical/Dictionary catalog were within passing PostgreSQL suite. Catalog 234/5/208/103/477/414/586, standalone total 447. **M3-A technically accepted (focused automated), not final M3-wide approval.**

Remaining M3 frontier is source/template propagation and temporal edit-surface parity: current new Life Area/planned Session name edits permit only selected-instance changes and explicitly reject selected+following in the UI; broader recurrence behavior needs authoritative domain design and test. Existing editing paths must be inventoried to avoid duplicate behavior. M4 Event inspector/duplicate, M5 UI dogfood and B15 remain open. No CI.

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

## 2026-10-08 — M4 integrated technical gate accepted

The user reran `bash tooling/verify-b14-m4-local.sh` after the consolidated repair `06e4b7a7`: all ten stages (`PULL`, `SYNTAX`, `RUFF`, `UNIT`, `POSTGRES`, `GENERATE`, `GENERATED_CHECK`, `API_TYPECHECK`, `WEB_TYPECHECK`, `VITEST`) returned zero. Evidence `/tmp/dante-m4-whole.5cpYvA`. The script committed and pushed seven verified generated client files as `77968de6`; GitHub branch readback confirmed. M4's implemented Inspector/edit and supported duplication technical paths are green; real-app M5 visual acceptance, guarded unsupported duplication and B14 following-source parity debt remain explicit. Next: one integrated M5 click-through, collect visible defects and then review B15 closure. No repeat M4 micro-gates or CI.

## 2026-10-09 — M5 Session editor, validation and Objective Inspector repair candidate

User real-app screenshots exposed three defects after the green M4 technical gate: Edit's planned-Session clock controls inherited broad Timeline input/button styling, Create showed an English range paragraph with a misplaced section-wide red outline, and entering a numeric Objective observation in Inspector opened the error boundary. The Web candidate excludes the shared Session clock controls from those broad editor selectors, removes the Edit-only offset, localizes the bounded structure message, and targets the invalid Session's date/time row. Numeric Objective input now snapshots the DOM value before React's deferred state updater. A dedicated Inspector regression records `8 km`; targeted Create validation checks outside-range and reversed Session times, and a form test confirms the inline Italian error and precise invalid row.

Coding-workspace proof: Web typecheck, changed runtime/new-test ESLint and four focused Vitest files (54 tests) pass. The older Create entry test file has pre-existing ESLint violations and was excluded from this lint command; its tests are included. No user WSL run, real-app visual proof, or PostgreSQL proof is claimed for this candidate. Alembic `_129/_130` untimed planned-Session persistence and Docker-assigned acceptance port are already on branch HEAD `ec648022`, but their user-local PostgreSQL/catalog gate remains pending. M4 stays technically green, M5 remains open, and B15 parity debt for `Questa e le prossime` Life Area/planned Session labels remains unchanged. Run one consolidated affected gate after publication; no CI or extra M4 gate.

## 2026-10-09 — User-local M5/untimed acceptance gate, Ruff repair pending

After pulling `b1b74c6d`, the user's WSL gate reported 13/13 PostgreSQL integration and exact-catalog tests passing on `_130`, Web typecheck passing, and 54/54 focused Vitest tests passing. Ruff alone reported four style violations in `test_b14_u2_authoring.py`: literal dict, compound assertion, and two intentionally naive datetimes for floating-local placement. The focused repair preserves test semantics and marks those two datetimes with `DTZ001` exemptions. This repair is not yet user-local Ruff verified; no second PostgreSQL/Web run is needed solely for this test-style change. The Create entry test also emitted an existing React cross-component setState warning while all tests passed; track separately from this blocking Ruff gate. M5 visual acceptance remains open; B14 source-following Life Area/planned Session naming remains guarded.

## 2026-10-09 — M5/untimed focused technical gate GREEN

The user pulled `0754ba1e` in WSL and reran the exact focused Ruff selection; **All checks passed**. The preceding run on `b1b74c6d` had already passed 13/13 PostgreSQL integration and exact-catalog tests, Web typecheck, and 54/54 focused Vitest tests. The intervening commit changed only test lint/syntax and documentation, so this completes the bounded technical gate without repeating green PostgreSQL/Web checks. The React cross-component update warning seen in an existing Create-entry test remains a non-failing follow-up observation. Next: the user inspects planned Session clock layout in Activity Edit, the localized precise range validation in Create, and numeric Objective input/recording in Inspector in the real app. M5 visual acceptance and B14 source-following `Questa e le prossime` parity debt remain open; no CI/Actions.

## 2026-10-09 — M5 Activity Edit follow-up candidate

The current candidate includes `_132` planned Session retirement distinct from removing its time, the first placement-lock CAS fix, Session control cache invalidation, new Life Area creation in Edit, Inspector title controls, and Activity Edit layout corrections. It requires a single user-local migration/backend/Web gate and real UI acceptance. The renewed Objective crash needs the actual `Show Error` trace; do not claim it resolved. M5 and B15 remain open; no CI.

### 2026-10-09 — M5 generated contract and whole-block gate

Source generation now covers `_129`–`_132` OpenAPI/Orval shapes, including `delete_planned_sessions`, and is deterministic in the coding workspace. The consolidated user-local gate is `bash tooling/verify-b14-m5-local.sh`; it includes focused PostgreSQL/catalog, Objective, Activity Edit and Web checks. No PostgreSQL or real-app PASS is claimed. The Objective white-page recurrence remains unconfirmed without the boundary detail. M5/B15 remain open.

### 2026-10-09 — Activity Edit planned time and Timeline runtime candidate

The Activity Edit `Orario` switch now adds or withdraws a planned Session time through coordinated preview/apply. A new guarded `_131` placement capability preserves the Schedule identity when timing an unplaced planned row, including after a previous unschedule; the edit snapshot keeps untimed planned rows visible. New planned rows may be saved without a time. Core Edit requests have bounded database and web timeouts with an Italian retry error instead of an endless spinner. Timeline Activity cards show a combined Play/Pausa button and Stop. Workspace web typecheck and 40/40 focused Vitest tests pass; Python syntax and diff checks pass. PostgreSQL/Ruff and real-app acceptance await the user's local gate. No CI/Actions.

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
## 2026-10-19 recurring edit scope decision

The latest accepted scope rule is
`docs/domain/decisions/recurring-series-edit-exception-policy-v1.md`.
For an instance with recorded facts the series choice starts at the next
instance; protected future exceptions retain their own plan and facts. This
supersedes the historical M1 wording elsewhere in this ledger that says the clicked instance is
always included or that any protected future causes a whole-series refusal.
Candidate `_161` covers metadata scope and preview only; structural source,
cadence and materialized-plan reconciliation remain open. See the latest
workstream handoff for the implementation and verification boundary.

## 2026-11-04 Event edit continuation

Candidate `_167` admits retirement of an unobserved one-off Event Objective
with owner, revision, replay and historical-result guards. The Event
integration regression is in `test_event_profile_edit.py`; PostgreSQL proof
is pending user execution. This is one persistence prerequisite for Event
edit parity. One-off aggregate Save and separately scoped recurring Event
edits remain open; see the current handoff for precise boundaries.

The `_167` PostgreSQL/catalog selection passed 5/5 in the user's WSL on
`5c43af2d`. The Event Objective batch helper is a later, untested source
candidate. It composes under a future Event aggregate transaction; no new
Event edit API or all-fields UI Save is available yet.

The Event profile editor has a visual layout checkpoint using the shared
Create/Activity title row and bounded form shell. It retains the profile-only
Save boundary while the aggregate Event command is incomplete.

## 2026-11-07 — Existing recurrence full-gate repair

See the latest handoff: the `368d71f` 27-group gate supplied exact failures.
The follow-up candidate fixes generated OpenAPI/client inventory, Dictionary
scope, Python quality/types, read transactions in the two new PostgreSQL
regressions, and stale date-bearing card assertions. PostgreSQL conversion
and real browser checks require a new owner-local gate on one published SHA.

## 2026-11-21 — Palette Space Warm per i pannelli temporali

Candidate visuale approvata: Quick Create, Advanced Create, Edit ordinario e
di serie e Inspector condividono le superfici calde `#121A22` / `#1B2930` /
`#26363B`, i menu neutri `#1B2A2E` con selezione `#3C4C4F`, il testo
`#F3F0EA` e i bordi dei controlli `#778C8D`. I token risiedono in
`temporal-panel-controls.css`; i pannelli isolano i colori neutri senza
ricolorare la Timeline, le card, l'accento della Life Area, gli stati runtime
o gli errori. La stessa geometria e gli stessi comportamenti restano invariati.
Il browser fixture `temporal-create-unified-ui.spec.ts` copre campi Quick,
menu/section Advanced, CSS Edit e superfici Inspector; typecheck, fixture
browser reale e accettazione visuale utente sono **NOT_RUN** su questo candidate.

## 2026-11-21 — Palette blu notte attenuata nei pannelli temporali

La verifica sullo schermo reale ha mostrato che i campi verdastri della
precedente proposta staccavano troppo dalla Timeline. Dopo il confronto delle
anteprime, il proprietario ha scelto la via intermedia vicina al campo
«Scrivi a DANTE…»: pannello `#0D1524`, sezioni `#111C2D`, campi `#172438`,
menu `#111B2D` e selezione `#2C3B53`. Bordi dei controlli `#4A5E76`,
cornici decorative `#34445C`; testo principale caldo e arancione Dante
rimangono. Gli stessi token sono consumati da Quick/Advanced Create, Edit
ordinario/di serie, Inspector e dialogo dei fusi; nessun cambiamento alla
geometria o alla semantica Life Area, runtime ed errori. I browser fixture
esistenti hanno le aspettative cromatiche aggiornate. Typecheck e Playwright
su questa revisione sono **NOT_RUN**, riservati alla verifica locale del
proprietario.

## 2026-11-21 — Gerarchia delle sezioni Inspector

Su richiesta visiva, i titoli delle sezioni Area, Sessioni, Obiettivi,
Scaletta, Descrizione e Partecipazione condividono la stessa tipografia
nell'Inspector Activity/Event. L'Area assegnata ha un separatore sopra di sé.
L'Event presenta titolo → orario → Scaletta (quando presente) → Area (quando
assegnata) → Descrizione, conservando un'unica lettura della scaletta e i
contenuti condizionali. L'Activity conserva orario → Area → Sessioni/Obiettivi.
Regressioni nei test owner di header e scaletta, inclusa la scaletta vuota;
typecheck, Vitest e browser **NOT_RUN**, in attesa della verifica locale.

## 2026-11-21 — Descrizione in fondo all'Inspector

La Descrizione delle Activity e degli Event, se presente, è un riquadro
bordato finale dopo le altre sezioni condizionali. Nel caso Event la stessa
lettura del profilo alimenta Scaletta e Descrizione, renderizzata nello slot
finale senza una seconda richiesta. Il testo di contesto di un elemento
secondario è distinto dalla descrizione e si trova nella sezione «Contesto»
prima del riquadro finale, non sotto il titolo. I test owner coprono l'ordine
del DOM, il caso senza scaletta e la lettura singola; typecheck, Vitest e
browser **NOT_RUN** su questa revisione, riservati alla verifica locale.

## 2026-11-21 — Correzione duplicazione descrizione nell'Inspector

La verifica visiva dell'utente dopo il commit `981abd8` ha mostrato la
descrizione Activity ancora sotto il titolo: la seconda stampa proveniva da
`ActivityInspectorActions`, non dalla sezione finale. Rimossa quella stampa;
la Località dello stesso profilo resta disponibile in una propria sezione
verso il fondo. La sezione Descrizione di Activity/Event ora ha intestazione
fuori dal riquadro e solo il testo dentro la cornice. Regressioni aggiunte
all'owner delle azioni Activity e ai test Inspector Activity/Event; typecheck,
Vitest e browser **NOT_RUN** su questo nuovo candidate.

## 2026-11-21 — Allineamento del test Inspector Activity

La verifica locale dell'utente sul commit `bfc46bf` ha dato typecheck PASS,
92 test PASS e uno FAIL: il test di apertura dell'editor cercava ancora la
vecchia descrizione «Nota» sotto il titolo, ora correttamente rimossa.
L'aspettativa verifica l'assenza del duplicato, mentre resta l'asserzione che
l'editor riceva il profilo persistito. Il nuovo candidate è **NOT_RUN**;
richiede una nuova verifica locale.

## 2026-11-21 — Scroll delle Sessioni nell'Inspector

L'utente ha confermato 73/73 test PASS su `df277bb` e ha mostrato che,
con molte Sessioni pianificate, la barra di scorrimento coinvolgeva anche
il titolo della sezione e copriva i controlli runtime. La lista scorre ora
dentro un unico riquadro bordato, mentre «Sessioni» resta fuori dalla zona
mobile; lo spazio a destra della lista lascia liberi Play e Stop. Il
componente conserva il caso con poche Sessioni e l'accesso da tastiera
quando le righe superano quattro. Aggiunte regressioni DOM e geometria browser;
typecheck, Vitest e browser **NOT_RUN** su questo candidate, in attesa della
verifica locale.

## 2026-11-21 — Verifica dello scroll Sessioni e aspettativa Obiettivi

Sul commit `573df26` il typecheck e i 16 test Vitest mirati sono PASS; il
nuovo controllo browser della scrollbar delle Sessioni è PASS. Il controllo
browser preesistente dell'Obiettivo lungo è FAIL perché confrontava nome e
target sulla stessa riga, mentre l'Inspector già li dispone su due righe.
Aggiornata soltanto quell'aspettativa geometrica: ora controlla il nome
troncato entro il pannello e il target sotto di esso, conservando le misure
dei pulsanti e del contenimento. Il nuovo candidate è **NOT_RUN** e richiede
la verifica browser locale.

## 2026-11-21 — Date Tutto il giorno e materializzazione immediata

I due pulsanti data dello span civile condividono il bordo e la superficie
dei controlli orari in Create rapido/avanzato e negli Edit Activity/Event,
incluse le serie compatibili. Il percorso U2 singolo materializza nella
corsia Tutto il giorno la risposta Schedule accettata per Activity/Event;
la successiva lettura Timeline riconcilia la stessa identità canonica.
Regressioni su entrambi i tipi, assenza di Schedule e date inclusive/esclusive;
typecheck e Vitest mirati eseguiti nell'ambiente scratch con dipendenze
collegate al workspace locale. La prova browser e il gate WSL dell'utente
restano **NOT_RUN** su questo candidate. Card, Inspector e simboli di tipo
restano oggetto della discussione successiva con l'utente.

## 2026-11-21 — Marcatore condiviso Attività/Evento

Scelta A approvata: rombo vuoto per Attività e cerchio vuoto per Evento, con
identiche dimensioni, tratto e colore caldo. Un componente SVG condiviso è
centrato nella cella a sinistra del titolo in Quick Create, Advanced Create,
Edit ordinario e di serie. Nelle card orarie e Tutto il giorno precede il
nome senza interrompere il troncamento; nell'Inspector precede il titolo. La
classificazione delle Occurrence usa il tipo della sorgente canonica, senza
modificare i permessi o le azioni dell'Inspector. La geometria delle card
Tutto il giorno e il posizionamento dell'Inspector restano da discutere.
Nel workspace scratch: Web typecheck e 94 test Vitest mirati PASS (4 file),
browser e gate WSL **NOT_RUN** sul candidate finale. Il browser fixture copre
anche il centraggio del simbolo in Quick/Advanced e il titolo lungo della card.
Il primo browser WSL su `74fde7c` ha restituito 2/3 PASS: il test del titolo
lungo ha misurato `gap=-11px` perché una regola produzione più specifica
forzava la card Activity a `display:block` dopo il layout condiviso. La regola
ora mantiene `display:flex` per la card e il drag overlay; quel browser test
richiede un nuovo run, non è considerato PASS sul fix.

## 2026-11-21 — Azioni del titolo in Create/Edit

Il browser WSL dell'utente ha confermato PASS (1/1) per il titolo lungo della
card su `e7f1960`. Negli editor la regola tipografica della riga titolo
ingrandiva «Blocca spostamenti» soltanto per Activity, lasciando Event alla
dimensione base: ora il controllo condiviso ha la medesima scala per entrambi
in Advanced Create, Edit ordinario e di serie. Anche `+ Scaletta` in Advanced
Create usa il padding verticale del contenitore `+ Sessione`; i pulsanti
condividono già la classe e il margine sinistro di 28px. Il browser fixture
misura scala del lucchetto, altezza e offset dei due pulsanti. Typecheck e
138 test Vitest mirati (3 file) PASS nello scratch; browser WSL e gate completo
restano **NOT_RUN** sul nuovo candidate.
### 2026-11-22 — Open calendar recurrence renewal

The Activity/Event `Mai` calendar rule remains open in the canonical
Recurrence state. Generation has a separate, durable 730-coordinate allowance
per source. The Timeline only exposes renewal at 30 or fewer remaining
coordinates; the owner can grant another 730 or decline. Decline suppresses
the notice and stops generation at the authorized boundary while retaining
historical Occurrences. Finite `Data` and `Dopo` rules do not participate.
The existing Advanced Create `Dopo` validation remains 1–999; its inline
message now states that range. Migration `20261122_188` and the evaluator,
checkpoint and UI changes are pending the local PostgreSQL, typecheck and
browser gates on the same revision.
The existing catalog and migration tests previously pinned `_181`; their
head, stage inventory and catalog assertions now match the current `_188`
Dictionary candidate. Those checks remain NOT_RUN until the owner executes them.

The owner's `_188` PostgreSQL run returned 28 PASS and four FAIL. The latest
head's downgrade refusal still matched `_181` text; catalog drift exposed
the `_185` converted-first Event state pointer/FK, `_187` named-zone end
boundary/CHECK, and two `_185` SQL functions absent from the Dictionary and
mappings. This candidate reconciles those existing objects, the expected
topology `245|5|269|105|502|441|614`, and the current-head refusal test.
The four failed checks and the full gate remain NOT_RUN on this correction.
## 2026-11-24 — Home: Cattura rapida e Cronologia (candidate)

La Cattura rapida, ancora mock, si apre dal controllo nella testata Timeline;
il pannello destro «Attività e risultati» occupa tutta l'altezza disponibile.
La prima vista è «Cronologia»: legge le collocazioni accettate dalla stessa
Timeline in pagine di 62 giorni, mostra Activity/Event il cui intervallo è
passato, in ordine inverso, e apre il medesimo Inspector dalla card. Non
introduce Play/Stop o stati di verifica sulla card. Le viste «Da verificare»
e «Obiettivi» mantengono le funzioni precedenti. Un cambiamento di collocazione,
un'eliminazione o un'invalidazione della Timeline rilegge la vista; le
occorrenze solo attese, ancora prive di Schedule materializzato, non hanno
una card apribile in Inspector. Il solo Stop di una Sessione non dichiara
terminata l'Activity prima della fine del suo intervallo pianificato.

Typecheck Web e 15 test Vitest mirati sui componenti Home/ContextRail PASS
nello scratch; browser reale, PostgreSQL e gate complessivo NOT_RUN su questo
candidate. Il formato più ricco delle altre due viste resta lavoro successivo.

## 2026-11-25 — Inspector: visibilità dell'editor Sessioni

Due verifiche visive locali hanno mostrato l'azione assente anche con la
Sessione principale registrata o quattro Sessioni pianificate visibili. La
condizione precedente richiedeva il successo di `/sessions/editor` già
all'apertura dell'Inspector; un errore della nuova lettura nascondeva l'icona.
Ora la presenza deriva dalle capacità e definizioni di `/children` e dalla
storia di `/sessions`, tollerando il fallimento di una delle due letture.
`/sessions/editor` viene richiesto soltanto all'apertura del pannello e
mostra lì un eventuale errore. L'editor richiede comunque la migrazione
`20261124_191` sul database persistente. Typecheck Web e 82 test Vitest mirati
PASS nello scratch; la verifica browser sul DB locale resta aperta.

## 2026-11-25 — Editor registrazioni: intervalli effettivi e secondarie per tratto

La revisione visiva dell'owner ha respinto la UI a campi Inizio/Fine più
«+ Pausa» e le secondarie raccolte in fondo al gruppo. Il nuovo candidate
usa le righe data/ora di Crea/Modifica per 1–100 intervalli attivi: le lacune
tra righe diventano le pause fattuali al salvataggio, senza cambiare l'API o
la storia delle Sessioni. Dopo la registrazione della principale, le
secondarie compaiono sotto il tratto attivo nel quale iniziano; «+ Sessione»
in ciascun tratto sceglie quelle ancora da registrare. Le secondarie senza
principale restano indipendenti. Correzione, CAS, controllo della dipendenza
dei figli e limite temporale della principale rimangono sul backend canonico.

Typecheck, ESLint mirato, 7 test Vitest e test registry PASS nello scratch;
due scenari browser real-stack sul candidate aggiornato restano **NOT_RUN**
in WSL. La precedente prova browser 1/1 sul layout respinto non qualifica
questa revisione visiva né il gate completo.
