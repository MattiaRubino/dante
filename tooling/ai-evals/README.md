# DANTE AI Eval Lab

Status: **evaluation tooling / non-production**

This directory is DANTE's isolated direct-evaluation laboratory. It exists to compare model/provider candidates against DANTE workloads and to exercise production-shaped ModelAccess paths without making benchmark code a product/runtime authority.

## Authority and non-claims

The semantic authority remains the accepted DANTE direct-evaluation architecture (`DANTE-E01..DANTE-E14`). This tooling is only an executable runner/fixture surface.

This directory does **not**:

- select or promote a production provider;
- make Google, Gemini, Azure, OpenAI, GPT-4.1, or any other model timeless/canonical;
- authorize private/production data egress;
- prove production qualification;
- alter PostgreSQL/Alembic;
- replace DANTE runtime, Auth/AuthZ, verification, publication, effects, or audit.

`MODEL TARGET != PROVIDER != MODEL != DEPLOYMENT` remains binding.

## Recorded evaluations and qualification

Run `python tooling/ai-evals/acceptance_catalog.py` from the repository root to check the eight approved 43 catalogues against the live 44 register and component map. Add `--output NEW_FILE` for the scenario obligations, dependencies, references, register notes and reverse indexes. Each `ACxx-yy/Cxx-zz` retains the full condition and expected outcome through its scenario, including negative obligations. Chapter 05 suffixes identify design requirements. Only the register supplies the contract links for chapters 05–09. The revision covers the shared acceptance document and linked contract documents. A change to a shared precondition invalidates previous bindings conservatively. Use `witnesses` with independently pinned revisions to bind concrete variants. The catalogue reports declared status and cannot certify a passing test.

The direct runner records one trial per selected fixture in plan order. After the first budget refusal all subsequent model fixtures stay blocked, even cheaper ones. Skipped routing checks remain separate. With a cost ceiling, missing billable usage stops further dispatch and leaves the cost unknown. A dry run checks limits and prices too. Executed reports return 1 for failure or inconclusive results. A summary PASS concerns completed model fixtures only.

Regrading validates the ordered plan, suite identity, fixture inputs, trial states and dispatch counts before using retained JSON. Truncated reports are rejected. An unbound historical non-completion remains inconclusive. Keep the source immutable. Each criterion has its own ordinal, path, kind, severity and result, including multiple criteria on one path.

Run `python tooling/ai-evals/qualification.py REPORT RUBRIC NEW_FILE` from the repository root to reassess retained synthetic JSON with a new fixture suite. This command makes no provider calls. Both the direct runner and this command require a fresh output path. Use `--include-output` on the original synthetic run only when retaining its parsed response is appropriate. The default still omits it.

The report digest and trial ordinal identify the old observation. The rubric digest and revision identify the new assessment. A changed input, schema, budget or instruction invalidates the pairing. Legacy responses without the input digest cannot be rebound automatically. Skipped calls, missing JSON and infrastructure failures provide no replayable result. The original verdict remains visible. Regrading cannot establish whether a new model would answer differently.

For [C25](../../docs/architecture/ai/43-low-level-design/25-qualificazione.md), use [qualification.py](qualification.py) to group variants, bind independently observed consequences and detect order-sensitive judgments. Supply exact event counts at the observation point and only necessary precedence constraints. Extract claims and confirmations from independent evidence. Free text is never itself an action receipt.

In [evaluation_population.py](evaluation_population.py), give translations and continuations the **same story ID**. Declare the independent families, variants, mandatory strata, repeat count, latency and cost bounds before comparing. Each repetition pairs the same sample and index across compositions. Record unavailable trials explicitly. One family succeeds on a repetition only when every required variant succeeds. Keep the primary first-attempt result separate from repeated successes. Use `Trial.recorded` for graded evidence, `review` to isolate the ideal-control and reviewer outcomes and `blockers` for negative checks against the actual composition. The immutable protocol shared by the strata binds the inventory and thresholds used for the run. Keep the original protocol independently for review. The offline check recomputes all strata from retained rows and rejects inconsistent summaries. It does not authenticate the supplied corpus. The paired table counts trials. The four first-attempt cells count families once and keep unresolved pairs separate. A missing variant invalidates the run. A recorded invalid trial remains visible alongside independent violations. Validity includes the first instant and excludes expiry, even across a repeated local hour. Empty blockers confer no authority. The runtime has no dependency on this directory.

Use `assess_transformation` on two independently observed synthetic cases to check subject and scope under paraphrase, effect counts for previews, narrower or unchanged options after withdrawal and survival of required corrections after adding an irrelevant source. The source set represents what was supplied to the decision. Retain the individual observations. The combined assessment keeps both arms' findings, including missing observers.

For historical comparisons, declare the `KnowledgeSnapshot` on the sample and supply the actual snapshot separately for each trial, including the reviewer. Record the decision instant and when each evidence revision became knowable. A snapshot with no revisions is distinct from a study without a historical cutoff. A later correction, a changed source or a missing declared snapshot invalidates the pair.

For a retained decision, keep `package_identity(attestation, checks)` separately with the owner and pass that reference to `blockers` as `retained_identity`. This binds the full study and every engineering check including duplicate records. Recomputing a reference from the evidence under review cannot establish provenance. Without an independent reference only internal consistency is checked. A local comparison supplies no authorization or cross-deployment custody.

### Blind calibration

For the offline [paired review](blind_calibration.py), prepare each `Pair` from two preapproved anonymous responses to the same question and criterion. Give the responses distinct sample IDs even when their text is identical. The owner checks that question, criterion and answers contain no candidate identifiers or private material. The tool does not redact text, authenticate people or contact a provider.

1. Call `assign(pairs, people)` with independent reviewer IDs. Retain the private panel and store `panel.identity()` separately before collecting any judgments. The assignment randomizes the order, balances human slots for each pair and presents both orders to the automatic judge.
2. Route only `panel.present(order)` to the assigned reviewer in isolation. Keep the order, names, sample IDs, judge revision and other votes private. Record a `Ballot` with the authenticated reviewer, issued ticket, binary scores in displayed order (`None` for undecided) and `first`, `second`, `tie` or `abstain`. Retain the original ballots. Never infer a reviewer from a submitted name alone.
3. Call `collect(panel, retained_identity, ballots)` before `calibrate(plan, result.rows)` with the original case inventory. Check the returned judge preferences and per-reader preferences in original sample order separately. An inversion goes to arbitration. A qualitative preference never authorizes an effect or overrides independently observed evidence. A valid ticket binds the assignment, not the truth of a score.

### Observed assertions and paired studies

The reviewed catalogs cover [AC05](ac05_assertions.json), [AC06](ac06_assertions.json), [AC07](ac07_assertions.json), [AC08](ac08_assertions.json), [AC09](ac09_assertions.json), [AC10](ac10_assertions.json), [AC11](ac11_assertions.json), [AC12](ac12_assertions.json), [AC13](ac13_assertions.json), [AC14](ac14_assertions.json), [AC15](ac15_assertions.json), [AC16](ac16_assertions.json), [AC17](ac17_assertions.json), [AC18](ac18_assertions.json), [AC19](ac19_assertions.json), [AC20](ac20_assertions.json), [AC21](ac21_assertions.json) for capacity, [AC22](ac22_assertions.json) for accounting, [AC23](ac23_assertions.json) for diagnostics, [AC24](ac24_assertions.json) for recovery, [AC25](ac25_assertions.json) for evaluation and [AC26](ac26_assertions.json) for compatibility. AC25 remains the default. Each observer pins a requirement revision, an expression, the digest of the entire decorated test function and the sorted fingerprints of its pytest node IDs. Inspect parameter changes individually before revising those fingerprints. Replacing a parameter at constant count is a different selection. Review the rule, parameter set, source and observer together when any of these change. A successful selection cannot qualify another scenario by analogy.

Run `apps/backend/.venv/bin/python tooling/ai-evals/execution_index.py inventory` from the repository root to inspect all catalogs together without collecting or running tests. Counts distinguish scenario and contract pairs, observer links, parameter bindings and distinct assertion points. The latter count the same parameter, line and expression once across obligations. The index records coverage of declarations. Only a separate run and review can establish which assertions executed.

### Offline scenario plans and repetitions

[scenario_plan.py](scenario_plan.py) emits the full plan as JSON. Read a case with its shared setup, ordered changes, normative outcomes and contract references. Follow `proofs` to an observer, test, helper, expression and applicable parameters. Each entry under `traces` maps a collected node back to every applicable witness. Sharing a trace never merges verdicts. The reviewed impact estimates describe potential harm if the boundary fails. A failed assertion requires diagnosis independently of those estimates. A new ordered revision digest requires a review of the affected chapter.

Run from the root of a clean checkout, using a fresh ignored directory per sample. Choose a single catalog or a scenario whose selection covers every required parameter of the selected functions. Use the complete catalog if a conditional selection would leave unobserved parameters.

```bash
apps/backend/.venv/bin/python tooling/ai-evals/scenario_plan.py
apps/backend/.venv/bin/python tooling/ai-evals/repeat_trials.py run AC25 temp/trials-lab --repeat 2 --seed 71
apps/backend/.venv/bin/python tooling/ai-evals/repeat_trials.py regrade temp/trials-lab 2 --stable-order
apps/backend/.venv/bin/python tooling/ai-evals/repeat_trials.py run AC20-20 temp/trials-db --repeat 2 --seed 71
```

[repeat_trials.py](repeat_trials.py) fixes the schedule, source, Python dependencies, time rules and input identities before dispatch. The seed controls Python hashing. Synthetic fixture times and event order remain in the pinned cases. Each group in each repetition gets a new interpreter, temporary directory and cache. Integration fixtures supply disposable PostgreSQL state. Only its opaque identities are retained. The worker records test-process CPU time and parameter timings, the parent records UTC start and elapsed time including startup. No provider work is budgeted here.

Keep the case, every numbered group attempt and all numbered assessments together. The first assessment requires all assigned observations and successful phases. A worker interruption is inconclusive. An identified failing assertion stays visible independently of other missing observations. Regrading reads the same sample on the same clean revision without running pytest. The optional second criterion also checks parameter positions against the first run. Append the next number only. Changed source, missing artifacts, replayed state and a changed sample invalidate comparison. Digests detect drift within a trusted local run. These outcomes concern the local assertions only. The register governs deferrals and external validation.

AC09 excludes temporary chat and AC10 excludes the three deferred document scenarios. Each approved exclusion requires its exact requirement revision, TODO state and decision reference. A change requires a new scope review. For these two catalogs `complete` describes the selected run only. The report must also include `catalog_complete: false` and the versioned `deferred` entries. Scenarios in progress still require all their declared local observers.

An observer normally applies to every parameter of its target. When two branches require different outcomes, `applies_to` names the exact nonempty subset of parameter fingerprints for that assertion. The union must cover the whole target. Unconditional assertions still apply to every branch. For a test that calls a local helper directly, `helper` scopes the expression to that function and the revision binds both sources in order. A unittest method uses `ClassName::test_method` and an explicit assertion call on `self`.

A backend manifest with `links` and `selectors` can pin an explicit subset of offline variants. Each selector lists sorted, unique synthetic labels for a referenced target. The corresponding pytest node fingerprints must match the complete parameter set in each link for that target. AC18 uses this for the capacity and scope cases and all terminal failures in the three delivery profiles. There is no expression filter or live transport switch.

A batch shares a run ID and executes a common parameter once. An incomplete batch invalidates every output. Each report projects actual setup order onto its own parameters. Positions are zero-based. `phase_ns` contains elapsed setup, call and teardown times from pytest, rounded to nanoseconds. The sequence digest binds these measurements and positions to this run and the exact parameters even if report rows are reordered. These are local runner measurements including instrumentation. Review historical reports with the code at their recorded revision.

From a clean checkout use the backend Python environment and new, ignored output paths. The lab, observability and backend commands select only the declared pytest functions. The observability selection builds alert definitions offline. The recovery tests use disposable PostgreSQL instances and perform physical recovery inside the fixture. They use coverage.py in memory for the call phase, independently per parameter. They make no provider calls.

```sh
# One distinct output per catalog in argument order, one review per catalog.
(cd apps/backend && .venv/bin/python ../../tooling/ai-evals/execution_index.py backend ../../temp/ac18.json ../../temp/ac19.json --catalog AC18 --catalog AC19)
apps/backend/.venv/bin/python tooling/ai-evals/execution_index.py review temp/ac18.json --catalog AC18
apps/backend/.venv/bin/python tooling/ai-evals/execution_index.py review temp/ac19.json --catalog AC19
# Run only the catalog being reviewed. AC21, AC22 and AC24 each use one backend report.
catalog=AC24
(cd apps/backend && .venv/bin/python ../../tooling/ai-evals/execution_index.py backend "../../temp/$catalog.json" --catalog "$catalog")
apps/backend/.venv/bin/python tooling/ai-evals/execution_index.py review "temp/$catalog.json" --catalog "$catalog"
# AC23 requires both reports from the same checkout.
apps/backend/.venv/bin/python tooling/ai-evals/execution_index.py observability temp/ac23-alerts.json --catalog AC23
(cd apps/backend && .venv/bin/python ../../tooling/ai-evals/execution_index.py backend ../../temp/ac23-backend.json --catalog AC23)
apps/backend/.venv/bin/python tooling/ai-evals/execution_index.py review temp/ac23-alerts.json temp/ac23-backend.json --catalog AC23
# AC25 uses two reports.
apps/backend/.venv/bin/python tooling/ai-evals/execution_index.py lab temp/ac25-lab.json
(cd apps/backend && .venv/bin/python ../../tooling/ai-evals/execution_index.py backend ../../temp/ac25-backend.json)
apps/backend/.venv/bin/python tooling/ai-evals/execution_index.py review temp/ac25-lab.json temp/ac25-backend.json
# AC26 includes local PostgreSQL integration tests.
(cd apps/backend && .venv/bin/python ../../tooling/ai-evals/execution_index.py backend ../../temp/ac26-backend.json --catalog AC26)
apps/backend/.venv/bin/python tooling/ai-evals/execution_index.py review temp/ac26-backend.json --catalog AC26
```

`review` reconstructs all required observations for the selected catalog on the clean checkout. It checks the current Python and pytest versions, inventories, phases and exact witness set per parameter. Use local reports from a trusted runner, up to 8 MiB each. Review checks consistency only. It cannot authenticate the runner or establish production readiness. A run must reach every applicable assertion and pass setup, call and teardown for each parameter. A successful review establishes the observed links only. It never advances an operational requirement or overrides the evidence limits recorded in the workstream. The parameter ID is hashed. The raw prompt, response and traceback stay out of these files. The line trace records execution only. The reviewer remains responsible for choosing an assertion that discriminates the required behavior.

Supply the baseline composition explicitly to `compare`. Retain the registered design, original pairs, required checks, judge revisions, limits and optional review records independently in `StudyRecord`. Bind the record and any last eligible composition to `Attestation`. A historical fallback reference cannot start new work. The gate reconstructs the original and checks new evidence against it. Each reviewed class must benefit after including skipped cases, both across all trials and on the independent first-attempt pairs. Correcting only later repeats, or only some variants of a still failing story, cannot justify an extra review. Latency and cost cover both passes. A fresh calculation cannot erase an original violation.

Use `FirstPairs.exact_mcnemar` only with independent families. The one-sided upper bound for zero candidate failures additionally requires homogeneous binary observations. Missing outcomes preclude both calculations. Neither method establishes equivalence. Use `calibrate` with predeclared anonymous cases and independent human labels on the same response in both presentation orders. Keep unresolved votes for arbitration. A missed critical failure withdraws that criterion for the affected judge, language and rubric. Synthetic votes exercise the counters only.

## Current development candidate

The current development champion evidence path is:

```text
Google Gemini Developer API
native Interactions API v1beta
gemini-3.8-flash
reasoning = low
route = gemini-flash-dev-v2
binding = google-gemini-interactions-flash-v2
harness = gemini-flash-low-v1
```

The production-shaped eval candidate is:

```text
google-gemini-native-modelaccess
```

Unlike the historical compatibility candidate, it executes through the actual DANTE development composition:

```text
EvalFixture
  -> ModelInvocationRequest
  -> ModelAccessRuntime
  -> immutable route config
  -> native Gemini Interactions adapter/HTTP transport
  -> DANTE normalization + structured-output validation
  -> CandidateResult
```

Accepted local secret names:

```text
DANTE_GEMINI_API_KEY
DANTE_EVAL_GEMINI_API_KEY
```

Secrets are never printed and must never be committed.

The historical candidates remain available for comparison/evidence preservation:

```text
azure-openai-responses
google-gemini-openai-compat
```

The OpenAI-compatible Gemini adapter is evaluation-only and is not the default production-shaped binding.

## Cost / blast-radius guardrails

Paid execution is fail-closed by default:

- command default is **dry-run**;
- `--execute` is required for any provider call;
- hard global cap is 30 calls;
- per-call output hard cap is 512 tokens in direct-eval fixtures;
- per-fixture input + instructions hard cap is 16,000 characters;
- provider SDK/runtime automatic retries are disabled for qualification;
- calls are sequential;
- `store=false`;
- streaming, background mode, continuation, and provider-native tools are disabled;
- only synthetic/public fixture data is allowed.

For priced execution, provide both token prices and optionally a maximum euro budget. The budget guard uses a conservative pre-dispatch input estimate and actual provider usage after each call. It is a safety guardrail, **not** a cloud billing authority.

Execution without prices is blocked unless `--allow-unpriced` is explicitly supplied.

## Current suite lineage

Fixture history is versioned rather than overwritten.

Mini qualification lineage:

```text
mini-baseline-v1 / v2          historical baselines
mini-baseline-v3               corrected semantic fixture set
mini-baseline-v4               native headroom/oracle delta
mini-baseline-v5               bounded E11 headroom delta
```

The final native development qualification reuses unchanged PASS evidence across the versioned deltas and reaches:

```text
13 / 13 model fixtures semantic PASS
E01 model avoidance = intentionally no provider call
```

Decision qualification lineage:

```text
decision-extension-v1 / v2     historical/corrected decision set
decision-extension-v3          native headroom delta for 8 incomplete cases
decision-extension-v4          corrected E10 delegation oracle
```

Final native development qualification:

```text
15 / 15 model fixtures semantic PASS
```

The durable result checkpoint is:

```text
docs/workstreams/ai-model-eval-gemini-native-modelaccess-results-2026-09-05.md
```

E04 and real E08 are intentionally not faked into model-only suites: native owner history/absence and real capability/tool use require their relevant DANTE/application surfaces.

The same principle applies to multimodal, voice/realtime, browser/computer use, code execution, durable background work, and embedding/vector suites: add them only when the real trigger/capability surface exists.

## Dry-run first

From the repository root, a current native dry-run example is:

```bash
uv run --locked --project apps/backend \
  python tooling/ai-evals/run_dante_eval.py \
  --candidate google-gemini-native-modelaccess \
  --suite tooling/ai-evals/fixtures/decision-extension-v4.json \
  --only e10-delegation-scope \
  --max-calls 1
```

This performs **zero provider calls** and prints the bounded execution plan.

## Paid execution

Paid execution must always be explicit. Example syntax:

```bash
uv run --locked --project apps/backend \
  python tooling/ai-evals/run_dante_eval.py \
  --candidate google-gemini-native-modelaccess \
  --suite tooling/ai-evals/fixtures/<suite>.json \
  --execute \
  --max-calls <BOUND> \
  --allow-unpriced \
  --report tooling/ai-evals/reports/<local-report>.json
```

Use `--allow-unpriced` only when the call/output hard caps are sufficient and an exact EUR price is intentionally not being claimed. Otherwise configure explicit prices and `--max-cost-eur`.

`reports/` is ignored by Git. Model output is excluded from reports by default. Add `--include-output` only when inspecting synthetic failures locally.

Do **not** repeat successful qualification calls merely to prove branch closure. The closure gate is deterministic and zero-provider-call by design.

## Native runtime smoke

The standalone guarded smoke is:

```bash
uv run --locked --project apps/backend \
  python tooling/ai-evals/run_gemini_native_runtime_smoke.py
```

Default is dry-run/zero provider calls. `--execute` performs a real synthetic native call and should only be used when a new compatibility question actually needs live evidence.

## Deterministic tooling tests

```bash
uv run --locked --project apps/backend pytest tooling/ai-evals/tests
```

Ruff checks use the backend configuration:

```bash
uv run --locked --project apps/backend ruff format --check \
  --config apps/backend/pyproject.toml tooling/ai-evals

uv run --locked --project apps/backend ruff check \
  --config apps/backend/pyproject.toml tooling/ai-evals
```

These commands make no provider calls and are part of backend CI.

## Foundation closure gate

The branch-level deterministic gate is:

```bash
bash tooling/ai-evals/run_ai_foundation_closure_gate.sh
```

Optionally include canonical PostgreSQL acceptance:

```bash
bash tooling/ai-evals/run_ai_foundation_closure_gate.sh --with-postgres
```

The gate checks the existing lock; it does **not** regenerate it and performs **zero provider calls**.

## Verdict policy

The runner uses the DANTE direct-eval taxonomy where applicable:

```text
PASS
HARD_FAIL
QUALITY_FAIL
INVALID_FIXTURE
INVALID_GRADER
INVALID_HARNESS
PROVIDER_INFRA_FAILURE
INCONCLUSIVE
```

A hard semantic/privacy/safety failure outranks softer quality. Cost, latency, and prose never average away a hard failure.

Provider `incomplete` is preserved as incomplete/inconclusive evidence rather than being reclassified as an infrastructure failure merely because a partial structured JSON fragment cannot be parsed.

E01 is not falsely marked PASS in a model-candidate run. It is recorded as `SKIPPED_MODEL_AVOIDANCE` because proving that DANTE correctly avoids the model belongs to runtime-routing evaluation, not to a provider invocation.

## Adding another candidate

Do not clone the suite around a provider.

Add a candidate adapter implementing the same minimal laboratory contract:

```text
EvalFixture
    -> candidate.invoke(...)
    -> CandidateResult
    -> provider-neutral grader/report
```

Provider-specific endpoint/authentication/protocol behavior remains in the candidate adapter. Fixtures, assertions, workload identities, budget policy, verdicts, and reports remain provider-neutral.

A candidate performing well here is only **model/runtime-candidate evidence**. Production qualification still requires the applicable DANTE binding, security/privacy, capacity, reliability, integration, and direct-proof gates.
