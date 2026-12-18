# 01 — DANTE baseline and integration constraints

**Status:** initial read-only reconnoiter; not a complete source audit.  
**As of:** 2026-12-18.  
**Pinned source:** `main` at [`3bc6acb015bdd621af46088493ac6125ce5264a8`](https://github.com/MattiaRubino/dante/commit/3bc6acb015bdd621af46088493ac6125ce5264a8).  
**Research scope:** Intelligence and assistant preparation. No runtime execution, no model calls, no production or private-data qualification performed here.

## 1. What changes the research direction

DANTE is not starting from zero. The current [docs/PROJECT-STATUS.md](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/PROJECT-STATUS.md) records the deterministic low-level AI foundation as closed/integrated through PR #63, Home/World Focus reconciliation through #65 and Timeline/Temporal lifecycle through #92. It explicitly does not claim AI production/private-data qualification. The existing AI architecture predates the new Timeline integration; the next step is to find the newly real owner seams, not rebuild the architecture from a blank page.

The repository tree at the pinned revision was inspected (4,148 entries; complete, not truncated). A targeted set of governing documents, two runtime source files and route artifacts was read at that exact revision. Tree presence is not proof of deployed behavior. Old stage/branch status in historical workstream files does not override the current protected-main status.

## 2. Authority and historical evidence

| Source | Role for this study |
| --- | --- |
| [AGENTS.md](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/AGENTS.md) | Working rules; bounded scope, current truth, approvals, integration discipline |
| [docs/PROJECT-STATUS.md](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/PROJECT-STATUS.md) | Current protected-main integration record; authoritative status over old workstream prose |
| [docs/ROADMAP.md](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/ROADMAP.md) | Deferred work and sequencing; D11 Worlds/goals/programs/calendar links deferred; D19 Global Search/command/governed AI authoring partial |
| [docs/architecture/dante-ai-implementation-baseline-final.md](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/architecture/dante-ai-implementation-baseline-final.md) | Accepted implementation-entry architecture and invariants; historical code/DB-entry counts and next-stage status are not current implementation facts |
| [docs/architecture/dante-ai-search-intelligence-boundary-amendment-2026-09.md](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/architecture/dante-ai-search-intelligence-boundary-amendment-2026-09.md) | Binding boundary correction: an Intelligence vertical need not depend on Global Search |
| [docs/workstreams/ai-implementation.md](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/workstreams/ai-implementation.md) | Historical low-level implementation scope and explicit deferrals; its PR-pending prose is superseded by current status |
| [docs/workstreams/ai-foundation-closure-2026-09-05.md](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/workstreams/ai-foundation-closure-2026-09-05.md) | Exact historical development qualification, route identity, limitations and evidence |
| [docs/workstreams/ai-runtime-model-target-closure-acceptance-2026-09-05.md](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/workstreams/ai-runtime-model-target-closure-acceptance-2026-09-05.md) | Accepted development route decision |
| [docs/workstreams/ai-implementation-roadmap-amendment-2026-09-05.md](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/workstreams/ai-implementation-roadmap-amendment-2026-09-05.md) | Retained sequencing evidence, superseded by current roadmap/closure |
| [docs/frontend/home/world-focus-current-checkpoint.md](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/frontend/home/world-focus-current-checkpoint.md) | Existing World Focus engineering/contextual surface checkpoint; does not establish finished World domain or real AI integration |
| [docs/product/v1-user-context-and-safety.md](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/product/v1-user-context-and-safety.md) | Context, editable user facts, provenance, reliability and active constraints |
| [docs/product/v1-goal-and-program-creation.md](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/product/v1-goal-and-program-creation.md) | Goal/program creation modes, explicit user declarations and source semantics |
| [docs/product/v1-learning-context-and-ai-boundary.md](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/product/v1-learning-context-and-ai-boundary.md) | DANTE assists coordination/planning of learning, not an unrestricted education provider |

## 3. Existing foundation — confirmed inventory

### 3.1 Model access

The actual [apps/backend/src/dante/modules/intelligence/application/model_access.py](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/apps/backend/src/dante/modules/intelligence/application/model_access.py) contains the asynchronous `ModelAccessRuntime`, request/route preflight, harness/binding lookup, provider attempt execution, usage normalization and runtime evidence seam. [apps/backend/src/dante/bootstrap/intelligence.py](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/apps/backend/src/dante/bootstrap/intelligence.py) exposes development runtime composition. Existing architecture keeps provider-specific types behind private adapters and DANTE owns the public model invocation contract.

Observed source-tree locations:

- `apps/backend/src/dante/modules/intelligence/adapters/outbound/model/gemini_http.py`
- `apps/backend/src/dante/modules/intelligence/adapters/outbound/model/gemini_interactions.py`
- `apps/backend/src/dante/modules/intelligence/adapters/outbound/model/openai_responses.py`
- `apps/backend/src/dante/modules/intelligence/adapters/outbound/model/openai_sdk.py`
- `apps/backend/src/dante/modules/intelligence/application/{model_access,cancellation,structured_output}.py`

Adapter file presence does not mean every adapter is enabled. The accepted architecture makes model target, provider, physical model, harness profile and deployment distinct. DANTE Runs may contain zero model invocations. Deterministic calculations and solvers are conceptually separate from model access.

### 3.2 Exact route situation

Directly read [apps/backend/config/intelligence/revisions/gemini-flash-dev-v2.json](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/apps/backend/config/intelligence/revisions/gemini-flash-dev-v2.json) (schema version 3) and historical candidate [apps/backend/config/intelligence/revisions/openai-terra-candidate-v1.json](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/apps/backend/config/intelligence/revisions/openai-terra-candidate-v1.json).

| Target or route | Observed state |
| --- | --- |
| `structured_interpretation` | Gemini development route, deterministic champion selection |
| `general_reasoning` | Same development route |
| `deep_reasoning` | Dormant; no champion binding or harness |
| `gemini-flash-dev-v2` | Accepted development binding, `gemini-3.8-flash` in historical closure; native Interactions protocol, low reasoning, structured output on |
| OpenAI Responses candidate | Inactive qualification-only artifact; not a selectable production provider |

Current v2 artifact marks streaming, background, continuation, native tools, provider storage, retry and fallback off; private-data ineligible, production off. The closure explains why the route is immutable and previous qualification is external evidence, not a reason to rewrite its bytes. No claim is made here about external API availability as of today; this is a repository observation, not a live provider check.

Historical acceptance dated 2026-09-05 recorded native-runtime smoke and mini/decision model fixture results (13/13 and 15/15 composite semantic passes), and deterministic closure evidence. These are not new test results for December main. The research should inspect old evaluation fixtures, oracle corrections, failure evidence and native protocol assumptions before designing new experiments, so existing paid qualification is not repeated unnecessarily.

### 3.3 Intelligence, Search and safety

The pinned tree contains the separate `dante.modules.search` foundation and the `dante.modules.intelligence` module, including typed contracts for context, retrieval, model access, work, verification, publication, effect, egress, route identity and evidence. The closed workstream describes deterministic Search contracts and Intelligence request-local contracts as implemented; it explicitly defers actual product owner integrations.

Accepted boundary: Global Search is independent, deterministic-capable and cannot import Intelligence. Intelligence may use Search through its public surface where discovery is genuinely required, but can otherwise query an owning capability's typed public read seam through its semantic query orchestration. It cannot run arbitrary cross-capability SQL or become the canonical owner of Calendar/Goals/etc.

The accepted architecture separates canonical records, derived data, provider artifacts and runtime state. PostgreSQL owns canonical persistence and material history. User content is data, not automatically a current instruction. Model confidence, retrieval similarity and a generated summary are not proof, consent, confirmation or canonical fact. Context access is not permission to disclose it to a provider. Publication and effect authorization have their own constraints; cancellation requested is not proof of cancellation.

## 4. Product seams and implications

### Timeline

Timeline and Temporal lifecycle are integrated through PR #92, making Calendar a plausible first bounded read-oriented Intelligence vertical. Its actual API, owner queries, occurrence identities, schedule/session/actual distinctions, objectives, review states, permissions and time-zone behavior must be audited before choosing a first scenario or calling a model. A question such as active time on a past activity should use the existing reliable deterministic measurement rather than an LLM reconstruction.

Potential research scenarios (not selected implementation requirements): explain a recorded session, distinguish planned from actual time, show unresolved activities, formulate a structured proposal for a calendar change without performing it. Confirmed and derived objective outcomes retain their owner semantics; the model cannot create facts from elapsed schedule or assume that a missing registration means the activity did not happen.

### Worlds and Goals/Programs

World Focus has a validated engineering/contextual conversation surface checkpoint; that document lists several closed UI/platform stages including deterministic conversation adaptation. This is not equivalent to a qualified language-model assistant, finished World domain lifecycle or Goal/Program execution engine. The current Roadmap still explicitly defers D11. Inspect real public seams and the active World Focus source before deciding what can be used.

Research may use synthetic scenarios for assisted goal definition, program alternatives, constraints and Calendar proposal generation. Implementation must consume the eventual real ownership contracts for Worlds, goals, plans, activities and outcomes; it must not introduce parallel canonical goal or memory stores to bypass them.

### Account, user context and operations

User context sources, editable preferences, valid time ranges, constraints, provenance and explicit confirmation are existing product concepts. A personal assistant will need authoritative identities, authorization, visibility/consent, and actual user/profile/owner boundaries. Existing foundation has policy/resource/egress/evidence contracts, but historical closure does not claim that production sinks, authorization integration or private-data gates are complete. Infra/account work should provide those real seams; external model research can proceed against synthetic examples meanwhile.

## 5. What is explicitly not ready (as claimed by current status and bounded closure)

- A production/private-data-qualified AI service.
- A real product Ask DANTE vertical and owner-context integration; the prior closure explicitly left this open.
- Real Search families/data adapters where the owning product requires them.
- Production orchestration of effects, sovereign user memory, solver integration, semantic/vector retrieval, background/proactive workflows, voice/realtime and computer/code/external agent execution.
- A second active provider, qualified local model, failover or deep-reasoning binding.
- A complete Worlds/Goals/Programs lifecycle.

These are scope and readiness distinctions, not claims that no supporting files or prototypes exist anywhere in the current repository. Verify actual implementation and dated approved decisions as the audit continues.

## 6. Research consequences

| Topic | What can already be reused | What to investigate |
| --- | --- | --- |
| Model layer | ModelAccess, immutable route identity, normalized usage/outcomes, structured validation | Candidate models per workload, native vs compatible adapters, model availability, local inference, eval costs and eligibility |
| Assistant runtime | DANTE work/context/policy/effect/publication architecture and contextual UI groundwork | How real agent/assistant implementations handle bounded tasks, permissions, cancellation, recovery, proactivity and interaction |
| Memory | Canonical-vs-derived distinction, user context/product provenance rules, retrieval contracts | Concrete memory owner, lifecycle, scoped retrieval, correction/deletion, knowledge store trade-offs |
| Planning | Existing domain boundaries and deterministic compute/solver separation | Real temporal query seam, constraints and future goal/program ownership; how a model proposes rather than commits |
| Infrastructure | Existing provider adapters and operational architecture | Cost, routing admission, data residency/retention, resource limits and evidence sinks with actual deployment |
| UI / voice | World Focus contextual surface, upcoming product work | Low-latency interaction, interruption, optional speech, no provider-specific UI coupling |

## 7. Next audit agenda

Read the remaining detailed architecture in precedence order, in particular AI-03 context/retrieval/memory, AI-04/05 governed execution and effects, the accepted search/intelligence boundary and actual Temporal public query/auth contracts. Verify implementation paths, available test/evaluation artifacts and current World Focus behavior, including the extent of deterministic adaptation. Map which parts are implemented, contract-only, historical, deferred or dependent on current product work. Do not select or activate a new provider as a byproduct.

Then external research can compare models, assistant frameworks, retrieval strategies and cost/deployment on their own evidence. The conclusions must be mapped back to these documented DANTE seams rather than copied as standalone generic architecture.

**Checkpoint limitation:** current document is a targeted initial inventory, not exhaustive review of the code, database or prior design decisions; no tests, provider calls, benchmark runs or deployment checks were performed. The official main roadmap remains authoritative.
