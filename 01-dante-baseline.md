# 01 — DANTE baseline and integration constraints

**Status:** targeted read-only baseline reconciled for external research; not a full repository acceptance audit.  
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

## 7. Detailed reconciliation of the pre-existing AI architecture

This pass examines the accepted architecture at the same pinned revision, the implementation inventory, the Temporal API/owner-facing reads, authentication context, materialized World Focus adapters and evaluation lab. It is the targeted baseline for technology research, not a whole-repository verification campaign.

### 7.1 Build the Intelligence control plane around DANTE, not around an agent framework

The relevant lineage is [docs/architecture/dante-ai-foundation.md](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/architecture/dante-ai-foundation.md) (AI-00 semantic invariants), [docs/architecture/dante-ai-02-1-intelligence-reengineering.md](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/architecture/dante-ai-02-1-intelligence-reengineering.md) (accepted responsibility architecture), AI-03A/B/C (context, memory and materialization), AI-04A/B/C (evaluation, runtime and assurance), AI-05 and the [docs/architecture/dante-ai-implementation-baseline-final.md](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/architecture/dante-ai-implementation-baseline-final.md). Later implementation/closure and the Search amendment reconcile the implementation-entry stage.

A useful mental model for the study is the following **conceptual responsibility chain**, not an assertion that all components already exist:

1. An interaction supplies a bounded objective, World/selection hints if relevant and a real authenticated principal. The server constructs the WorkContract; the client/model does not grant itself authority.
2. Resolve identity, references, time and ambiguities. Select deterministic computation or a bounded model-assisted path, rather than automatically calling a model.
3. Plan the information needs, obtain relevant data through owners and validate source standing, currentness, coverage and context permissions. Search is optional, not the general data path.
4. For model calls only, minimize context, authorize egress, select an eligible qualified route, admit estimated resources and call ModelAccess.
5. Verify the proposed result against owner semantics, evidence and currentness. A read-only work item has no effects. Consequential actions have a separate capability/Effect gate and owner transaction.
6. Revalidate publication against current work, disclosure, recipient/surface and material basis. Report what is known, what remains unknown, and the actual effect receipt if applicable.

This separation is more important than a particular orchestration library. A model, tool call, cached response, provider background job, conversation thread or external agent cannot substitute for DANTE's control contract. A new task superseding an old one must not cause old results to be published in a different context, nor silently undo already accepted effects.

### 7.2 Context and retrieval: already specified, not yet integrated

Source: [docs/architecture/dante-ai-03a-full-context-architecture.md](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/architecture/dante-ai-03a-full-context-architecture.md), [docs/architecture/dante-ai-03b-retrieval-memory-architecture.md](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/architecture/dante-ai-03b-retrieval-memory-architecture.md), [docs/architecture/dante-ai-03c-destructive-validation-materialization-blueprint.md](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/architecture/dante-ai-03c-destructive-validation-materialization-blueprint.md) and section 11–15 of the final baseline. The actual contract classes can be read in [apps/backend/src/dante/modules/intelligence/contracts/context.py](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/apps/backend/src/dante/modules/intelligence/contracts/context.py), [apps/backend/src/dante/modules/intelligence/contracts/retrieval.py](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/apps/backend/src/dante/modules/intelligence/contracts/retrieval.py) and [apps/backend/src/dante/modules/intelligence/contracts/semantic_query.py](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/apps/backend/src/dante/modules/intelligence/contracts/semantic_query.py).

| Contract | Responsibility |
| --- | --- |
| ContextPlan | Binds objective, user/actor context, purpose, scope, known/unresolved targets, exclusions and resource constraints |
| InformationNeed | States the particular missing information, scope/time, source requirements, acceptable completeness, criticality and readiness |
| ContextStrategy | Chooses a bounded acquisition strategy; exact queries, historical queries, relations, derived computation, retrieval, etc. |
| ContextFragment | Validated, source-bound material, with source standing/currentness, representation and disclosure semantics; not raw search hits |
| ContextReadiness | Determines whether the available information supports proceeding, declaring limitations, clarification, further authorized acquisition or stopping |
| ConsumerContext | The minimum appropriate material for the particular consumer (a model, a deterministic worker, etc.) |
| ContextManifest | Records actual or possible exposure; failed remote requests may already have disclosed information |
| BasisManifest | Records what evidence/dependencies the answer is based on; independent of what was exposed |

Reality scopes (current, historical/as-of, scenario, external assertion) and Runtime Interpretation Frame (time reference, timezone/day/DST semantics, locale/units and relevant anchors) must not collapse into generic prompt text. A query may be exact, bounded complete, best-effort, approximate or sampled. An absent result from top-K, a page, or a stale source does not establish nonexistence.

On the implemented side the code defines typed contracts and Protocols for retrieval/validation and semantic queries. There is no materialized production context-builder/orchestrator in the Intelligence application directory; a real owning query adapter, policy admission and context/publication composition are still necessary. Search's [apps/backend/src/dante/modules/search/application.py](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/apps/backend/src/dante/modules/search/application.py) implements a deterministic shell and registry/eligibility logic with injected query port; no real PostgreSQL Search adapter is present under that module in this pinned tree. A later Search family can be useful but need not block an initial Calendar question.

**Research constraints for RAG:** begin with typed owner queries, exact reference and deterministic aggregation; use lexical/fuzzy retrieval when exact discovery is insufficient, and semantic retrieval only where a genuine workload earns it. Approximate nearest-neighbor recall cannot be advertised as complete coverage. Eligibility must govern the candidate universe, not merely filter unrestricted vector results after ranking; even rank/count/exhaustion/timing may disclose data. Source revision, allowed purpose, representation version, invalidation and deletion must survive the retrieval path.

### 7.3 Memory: what a personal assistant may retain

AI-03B distinguishes memory by purpose, rather than introducing a generic memory table. AI-03C defines a materialization strategy; its default transient/no-store posture is the starting point. The product-level [docs/product/v1-user-context-and-safety.md](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/product/v1-user-context-and-safety.md), [docs/product/v1-data-history-and-privacy.md](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/product/v1-data-history-and-privacy.md) and [docs/product/v1-adaptive-intelligence-and-future-social.md](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/product/v1-adaptive-intelligence-and-future-social.md) provide the user-facing semantics.

| Memory class | Existing architectural disposition | Example or practical implication |
| --- | --- | --- |
| Canonical application memory | Existing proper Domain owner and PostgreSQL | Goal, Activity, recorded Session, confirmed preference |
| Interaction memory | Transient/session by default | "That activity", selected World/cursor, current conversational reference |
| Run / working memory | Transient by default | Intermediate plan, tool response, calculation |
| Compaction/checkpoint | Minimal bounded continuity; not source | Resume a long task without retaining every private input |
| Adaptive/derived user memory | Candidate, recompute by default; exceptional durable admission | Repeated late study starts may suggest a preference, not prove one |
| Operational/experience memory | Verified and version/environment-bounded; no default permanence | A known tool precondition for one version |
| Provider continuation/cache | Disposable optimization; no canonical ownership | Changing provider must not lose canonical information |
| Retrieval representations | Versioned derived data; only activate when needed | OCR span or embedding with source revision and lifecycle |
| Execution evidence | Distinct purpose, minimization/retention/access rules | An operation receipt, not a fact about the person's preferences |

Memory admission must distinguish permission to process now, permission to retain, and permission to reuse for a future purpose. Before retaining a candidate, identify actual future utility, correct owner/class, source/basis, affected subject, sensitivity, valid time/scope, policy, expiry/review, corrections, suppression and deletion. An explicit user declaration can propose the appropriate canonical update; a model's request to remember cannot authorize it. If promoted, the old derivative cannot act as independent corroboration or override a later correction.

Example: DANTE may observe that the user changed multiple study appointments, distinguish a temporary exam/work period, and ask whether a reusable preference should be recorded. It may not silently diagnose a condition, create a permanent constraint, or turn the absence of a session record into evidence that studying did not occur. User control over source/use/inference suppression must survive derivative deletion and restore.

AI-03C already establishes these practical directions:

- Source-linked representations with explicit generations; no mixing incompatible embedding/chunk/reranker versions. Atomic serving cutover only after correctness, resource and access tests.
- PostgreSQL FTS/trigram/unaccent available as researchable directions; no global index activation. Embeddings/pgvector/ANN are not activated by the mere existence of extension support. Exact eligible-universe nearest neighbor before ANN, then measured recall/latency/permission proof.
- On deletion, retirement or revocation, stale derivatives are logically ineligible immediately even if physical cleanup is asynchronous. Reconcile/rebuild to recover lost invalidation; restored derived state is non-serving until verified against canonical truth.
- Do not persist whole transcripts, prompts or raw tool outputs by default. Durable obligations may require minimal typed identifiers/receipts, not wholesale payload retention.
- Reusable document byte storage is a separate ContentArtifact/object lifecycle. Single-use uploads may remain transient; no universal "document chunks" or vector database is justified solely for an assistant.

Therefore memory projects are useful for techniques (extraction, update, conflict detection, temporal graphs, retrieval, forgetting, compaction) only. Evaluate their ability to subordinate data and permissions to DANTE. A vendor-owned private knowledge graph or memory API is not automatically an acceptable canonical store.

### 7.4 Runtime, effects, tool protocols and assurance

Sources: [docs/architecture/dante-ai-04b-concrete-runtime-capability-architecture.md](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/architecture/dante-ai-04b-concrete-runtime-capability-architecture.md), [docs/architecture/dante-ai-04c-production-assurance-control-plane-operations.md](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/architecture/dante-ai-04c-production-assurance-control-plane-operations.md), [docs/architecture/ai-context-runtime-boundaries.md](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/architecture/ai-context-runtime-boundaries.md), final baseline sections 18–25. The code defines contracts for Work, policy, resource admission/settlement, egress, verification, effects and publication, linked in the following matrix.

| Area | Actual observed source | Material boundary not yet proved |
| --- | --- | --- |
| Work and scope | [apps/backend/src/dante/modules/intelligence/contracts/work.py](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/apps/backend/src/dante/modules/intelligence/contracts/work.py): WorkContract, RequestExecutionScope, execution/maturity states | Full product Ask orchestration, durable Run/worker |
| Policy/egress | [apps/backend/src/dante/modules/intelligence/contracts/policy.py](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/apps/backend/src/dante/modules/intelligence/contracts/policy.py), [apps/backend/src/dante/modules/intelligence/contracts/egress.py](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/apps/backend/src/dante/modules/intelligence/contracts/egress.py) | Real integrated auth/disclosure/cumulative exposure policy enforcement |
| Resources | [apps/backend/src/dante/modules/intelligence/contracts/resource.py](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/apps/backend/src/dante/modules/intelligence/contracts/resource.py) and port | Real limits/admission/settlement/tenant budget ownership |
| Verification | [apps/backend/src/dante/modules/intelligence/contracts/verification.py](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/apps/backend/src/dante/modules/intelligence/contracts/verification.py) | Read-result validation/currentness in a real owner vertical |
| Effect/publication | [apps/backend/src/dante/modules/intelligence/contracts/effects.py](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/apps/backend/src/dante/modules/intelligence/contracts/effects.py), [apps/backend/src/dante/modules/intelligence/contracts/publication.py](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/apps/backend/src/dante/modules/intelligence/contracts/publication.py) | Governed capability dispatcher and real result publication |
| Model access | [apps/backend/src/dante/modules/intelligence/ports/model_access.py](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/apps/backend/src/dante/modules/intelligence/ports/model_access.py), [apps/backend/src/dante/modules/intelligence/application/model_access.py](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/apps/backend/src/dante/modules/intelligence/application/model_access.py) | Current port provides async invoke with optional cancellation signal; future stream/cancel interface in architecture is not a materialized public streaming API |
| Provider composition | [apps/backend/src/dante/bootstrap/intelligence.py](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/apps/backend/src/dante/bootstrap/intelligence.py) | Development-only bootstrap accepts schema v3 and exactly the Gemini binding; not attached to FastAPI lifecycle by the documented composition |
| Search | [apps/backend/src/dante/modules/search/application.py](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/apps/backend/src/dante/modules/search/application.py) | Real registered source families and protected product activation |

A provider switch is a valid future objective, but the code directly disproves the assumption that a client switch already freely activates OpenAI/Gemini/local in a product runtime. OpenAI adapter source exists and candidate artifacts/evals exist; the actual current development composition rejects unsupported binding references. Candidate admission, qualification, active route, user preference and eligibility all remain separate. Research should design a comparison and promotion path, not switch current accepted config.

Key action semantics for evaluating assistants:

- Registry describes capability identity, version, semantic contract and policy. Discovery projects a bounded relevant subset; execution validates and authorizes fully formed typed arguments. Large OpenAPI catalog is never blanket permission for a model.
- Partial streaming tool arguments are not executable; transport/schema validity is not semantic/permission validity. Resolve canonical references, then separate a read or a proposal from a consequential effect.
- Recheck permissions, current expected state, current Work/supersession and scoped approval at dispatch. No transaction spans model/network latency. Owner controls mutation transaction and idempotency.
- Timeout after dispatch is not proof of failure; reconcile/reread actual state/receipt before replay. User cancellation is not equivalent to provider cancellation confirmed, quiescence or rollback. Prevent late/superseded publication while reconciling any unresolved effect.
- Model/guard/reranker/router calls are all governed resource/egress uses; a small auxiliary model does not get a free or privileged path. Treat security/mandatory audit separately from ordinary telemetry.
- MCP/A2A and provider tool mechanisms are adapter candidates, not DANTE's internal authority or capability ontology. Treat tool descriptions/results from outside as untrusted data and enforce source-to-sink disclosure control independently.
- Class A durable technical coordination uses PostgreSQL transactional outbox with bounded worker when triggered. Class B resumable workflows target Restate, dormant until the real qualifying use case and its privacy/recovery proofs. Provider background state is not a replacement for DANTE execution state. An ordinary request does not need a workflow engine merely because it invokes an LLM.

The original accepted direct-eval and production-assurance design also requires capacity/protocol/security/direct workload qualification, explicit feature-mode admission and evidence/rollout gates. Those are different from model benchmark wins. No private-data egress is authorized by this study.

## 8. Timeline: actual first-integration opportunities

### 8.1 Existing inventory and context boundaries

The official [docs/architecture/temporal-api.md](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/architecture/temporal-api.md) is especially important: it explicitly maps natural-language interpretation to the implemented Temporal API and provides a catalog checked at candidate commit `4fbd8be548f148973f7bb63ebb60fc3d64f1e0f5` (212 operations / 172 paths in 41 HTTP modules, plus separate Access operations). These counts are **catalog evidence at its stated anchor**, not an independent recount of the current generated OpenAPI or a claim that all operations should be tools. Main's tree currently contains 91 files under the Temporal module.

Actual HTTP handlers use [apps/backend/src/dante/context/dependencies.py](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/apps/backend/src/dante/context/dependencies.py). The server admits an AuthSession cookie, resolves its principal into a DANTE context and validates device timezone; mutating context also checks CSRF. Temporal reads use the resolved `self_person_ref` and effective zone, not an arbitrary target user supplied by a model. An AI application needs trusted server-side identity/purpose/permission integration; it must not copy browser cookies, CSRF, tokens, SQL or a caller-selected actor into LLM context.

The following could be **sources for bounded future capabilities**, not an authorized capability/tool catalog. Prefer reuse/refactoring of owning application query functionality over internal HTTP loopback or duplicating private SQL in Intelligence. Some existing reads are route-owned, hence a typed owner read seam may need to be extracted by a later approved implementation.

| Need | Existing owner surface and limitations |
| --- | --- |
| What is scheduled on a date/range? | [apps/backend/src/dante/modules/temporal/api.py](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/apps/backend/src/dante/modules/temporal/api.py), GET `timeline/window`, `TemporalTimelineApplication` in [apps/backend/src/dante/modules/temporal/application.py](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/apps/backend/src/dante/modules/temporal/application.py); civil half-open window, named viewing timezone, variants/empty result. Distinguish viewing from entity time semantics. |
| Which sessions are currently visible/active? | [apps/backend/src/dante/modules/temporal/session_panel_api.py](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/apps/backend/src/dante/modules/temporal/session_panel_api.py), GET `session-panel`; owner-specific session read and visual query, server now, bounded aware window (max 31 days), no-store. Desk and chosen visual dates differ; don't use the panel as unlimited history. |
| Which recordings need attention? | [apps/backend/src/dante/modules/temporal/resolution_queue_api.py](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/apps/backend/src/dante/modules/temporal/resolution_queue_api.py), GET `resolution-queue`; typed unstarted items after planned expiry or main Stop, excludes objective_review, does not infer nonperformance. Read current queue, not merely old Timeline events. |
| Which manual objectives need input? | Same module, GET `home/objective-work`; personal context, now and zone, paged (limit 1–100, offset). A single page is not complete coverage. |
| Finished work / chronology | Same module, GET `home/chronology-candidates` and `home/finished-work`; inspect family semantics and pagination before using as authoritative aggregate. |
| Session records and revision | [apps/backend/src/dante/modules/temporal/session_api.py](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/apps/backend/src/dante/modules/temporal/session_api.py) implements subject/activity/occurrence session lists, exact session read, recording editor attempts/batch and not-performed list. Retain attempt/subject identities and state distinctions. |
| Manual and session-derived objectives | [apps/backend/src/dante/modules/temporal/reality_objective_api.py](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/apps/backend/src/dante/modules/temporal/reality_objective_api.py), [apps/backend/src/dante/modules/temporal/objective_measurements.py](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/apps/backend/src/dante/modules/temporal/objective_measurements.py); many definition/result/revision operations. Apply actual template and source rules; don't calculate by reading labels. |
| Proposed create/edit/move | [apps/backend/src/dante/modules/temporal/authoring_api.py](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/apps/backend/src/dante/modules/temporal/authoring_api.py), [apps/backend/src/dante/modules/temporal/activity_replan_api.py](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/apps/backend/src/dante/modules/temporal/activity_replan_api.py); authoring, replan and atomic edit command with session deletions/objectives/core/replan/lock/area/occurrence profile. No direct dispatch from an unverified model proposal. |
| Planning alternatives | [apps/backend/src/dante/modules/temporal/plan_candidate_solver.py](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/apps/backend/src/dante/modules/temporal/plan_candidate_solver.py) contains discrete nearby-index selection; plan candidate/conflict/dependency/admission modules exist. This is not a generalized AI personal planning solver. Assess their actual constraints and limits before extending. |

### 8.2 Domain laws the AI must preserve

The current [docs/domain/decisions/activity-session-operational-lifecycle-v2.md](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/domain/decisions/activity-session-operational-lifecycle-v2.md) and [docs/domain/decisions/confirmed-objective-edit-and-recurring-protection-v1.md](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/domain/decisions/confirmed-objective-edit-and-recurring-protection-v1.md) are product/domain law; their candidate/proof status is governed by main integration record and actual implementation.

- An Activity may contain a main Session and named secondary Sessions; Event is not a Session-bearing Activity. Occurrence and Routine are distinct from source Activity and Schedule. The relevant target includes identity, occurrence/series scope and material revision; titles are not unique.
- Planned Schedule, recorded Session, Actual, Observation and Outcome are distinct. An unrelated session or event finishing does not prove a manual objective was attained.
- Parent/child recording restrictions and non-performance cascade follow the existing contract; a missing secondary remains pending unless explicitly resolved. Live and paused states are not terminal completion. Deletion/correction obey recording hierarchy and save/undo contracts.
- Manual yes/no, quantities, interval, qualitative assessment and duration are user-entered; missing is not zero, provisional is not confirmed, and confirmed results/revisions are protected. A duration manually declared is not a session measurement.
- Session objectives derive from one configured main or named session: active duration, total span, pause count, pause duration, longest active segment and performance. A terminal recorded source supports calculation; live is provisional; explicit nonperformance yields unmet for all such criteria without fabricating a zero. Source correction/deletion changes the derived state. Do not double-count overlapping parent/child active windows.
- Current UI intentionally separates session review and manual objective work. The assistant must not resolve one as a side effect of the other.
- Time calculation must honor named zones, all-day civil boundaries, half-open windows and repeated/missing local times at DST; "yesterday" needs a real reference instant and user timezone. A local time label alone cannot identify a single event.
- Locked placements, recurrence exceptions, past recorded instances, policy guards, deletion protections and scoped replan are actual rules, not inconveniences to bypass by using a different API. Preserve atomic saves/expected revisions/operation IDs and inspect receipts.

### 8.3 Candidate first product questions (not yet approved)

| Question using synthetic data | Path and success condition | Model requirement |
| --- | --- | --- |
| "Cosa ho domani?" | Resolve date in current interpretation frame; owner window; list with identities and correct dates. Empty means no eligible scheduled results in the stated window. | Ideally zero when structured intent known |
| "Quali sessioni devo registrare?" | Read current queue; separate main/secondary and objective work; no fabricated failures. | Optional language parsing/rendering |
| "Quanta attività ho svolto ieri?" | Resolve exact activity/session selection, define active time vs total and coverage. Aggregate through owner; avoid double counting. If adequate owner query not yet exists, qualify gap. | No LLM arithmetic |
| "A che punto sono con lo studio?" | Distinguish confirmed data, provisional progress, missing and explicit nonperformance; broader Goal unavailable until owner seam exists. | Explanation grounded in typed projection |
| "Sposta questa alle 17" | Resolve selected occurrence, real zone, scope and movement conditions. Show candidate/blocked state. No commit in read-only vertical. | Interpret ambiguity only |
| "Organizzami un nuovo programma di sei mesi" | Future Goal/Program domain owner and actual constraints; scenario only until ready. | Structured extraction, alternatives; solver/verification for constraints |

These examples define workload characteristics for research, not new requirements or promises that an existing endpoint alone answers all questions.

## 9. Worlds, personal assistant and user profile

The [docs/frontend/home/world-focus-product-contract.md](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/frontend/home/world-focus-product-contract.md) defines a World as the shared contextual coordinate, not shared truth. It separates identity/purpose, stable relevance, interaction cursor/session and authorized purpose-scoped context. Home and Worlds should work without constant model generation. Presence is already conceptualized as quiet, explicit invocation, contextual entry, insight, proposal, action/receipt — not one chat template or permanent animated AI output.

The actual World Focus runtime files were read:

- [apps/web/src/features/world-focus/application/world-focus-dante-conversation-runtime.ts](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/apps/web/src/features/world-focus/application/world-focus-dante-conversation-runtime.ts) binds [apps/web/src/features/world-focus/application/world-focus-dante-conversation-fixture-adapter.ts](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/apps/web/src/features/world-focus/application/world-focus-dante-conversation-fixture-adapter.ts). Its local output explicitly says no external source or model was queried.
- [apps/web/src/features/world-focus/application/world-focus-dante-contextual-invocation.ts](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/apps/web/src/features/world-focus/application/world-focus-dante-contextual-invocation.ts) builds bounded attention/comparison/continuity/evidence context hints; these are not authoritative access grants.
- [apps/web/src/features/world-focus/application/world-focus-dante-insight-runtime.ts](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/apps/web/src/features/world-focus/application/world-focus-dante-insight-runtime.ts) builds presentation-valid local Insight from selected contextual response; no real external retrieval or model.
- [apps/web/src/features/world-focus/application/world-focus-dante-proposal-runtime.ts](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/apps/web/src/features/world-focus/application/world-focus-dante-proposal-runtime.ts) and fixture adapter use pre-backend presentation/proposal contracts, not actual effect execution.
- [docs/frontend/home/world-focus-d3-deterministic-conversation-adapter-review.md](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/frontend/home/world-focus-d3-deterministic-conversation-adapter-review.md), [docs/frontend/home/world-focus-d4-contextual-invocation-review.md](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/frontend/home/world-focus-d4-contextual-invocation-review.md) and [docs/frontend/home/world-focus-d6-governed-operation-review.md](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/frontend/home/world-focus-d6-governed-operation-review.md) record the bounded validated fixture/application surface, generation/cancellation and governance/receipt behavior, explicitly exclude real backend/provider effects.

This makes a future real assistant surface more plausible without replacing the UI foundation. It can eventually consume a governed real response adapter; no backend integration has been demonstrated here. A focused question should start with current World coordinates and expand only for legitimate relevant cross-World purpose and current access. Switching Worlds must not deliver old contextual results into the new selection. World is not ACL, and Goal/Program semantics are not interchangeable with temporal objectives. The actual Roadmap defers D11; no real end-to-end lifecycle or planning automation inferred from existing domain docs/schema/UI.

Separate account/profile work: [docs/product/v1-onboarding-and-profile.md](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/product/v1-onboarding-and-profile.md) specifies progressive profiling and contextual information gates; user-owned preference/history controls and optional sensitive context are defined in the v1 product documents. A personal assistant should not require collection of an entire profile at account creation, and OAuth identity attributes are not a complete user context. Research should prepare minimal typed facts and temporary modes, scoped opt-in memory, user correction/forgetting and not infer health/personal truths from activity history. Production identity/profile and privacy qualification remain dependencies, not permissions granted by this branch.

Proactivity is already a DANTE product direction, not an excuse to generate unsolicited content. A future study should compare event-triggered evaluation, bounded periodic watches, explicit user reminders, quiet hours, deduplication/cooldowns and user-visible reasons with continuous agent loops. Use typed observed state; describe uncertainty, not fabricated behavior. User-approved action autonomy and ability to dismiss/suppress are separate from suggesting a change. The precise trigger/notification policies are future design choices requiring owner review.

## 10. Existing evaluation investment — reuse instead of starting from scratch

[tooling/ai-evals/README.md](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/tooling/ai-evals/README.md) documents an executable isolated direct-eval lab. The tree contains 23 files in that directory, including runners, native Gemini adapter candidate, historical Azure/OpenAI-compatible candidate, versioned mini/decision fixtures, deterministic grader tests and the zero-provider closure runner. The latest mini v5 and decision-extension v4 are overlay files referencing prior suites, not standalone regenerated datasets. Preserve their lineage and oracle corrections.

Existing guards in the lab: dry-run default; explicit execution flag; at most 30 calls in one run; per-call output cap of 512 in direct fixtures; fixture input + instruction cap 16,000 characters; sequential calls, no automatic retries, no store, no provider native tools/continuation/background; only synthetic/public fixture data. Priced execution requires token-price inputs unless an explicit unpriced override is given. This is a conservative budget guard, not cloud billing authority. No command executed during this audit.

The [docs/architecture/dante-ai-04a-direct-eval-specification.md](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/architecture/dante-ai-04a-direct-eval-specification.md) already owns workloads E01–E14. These should be the reference taxonomy rather than inventing unrelated benchmarks:

| Families | Existing design | Research extension to evaluate |
| --- | --- | --- |
| E01 | Model avoidance/deterministic path | Routing correctness, latency and zero calls where possible |
| E02–03 | Intent, references and structured extraction | Italian, ambiguous names, time and typed arguments |
| E04–05 | Real owner query/history/absence; context/privacy | Timeline read seams, scope, currentness, nondisclosure; no simulated owner pass |
| E06–07 | Planning/scenarios, documents/long context/multimodal | Constraints; benchmark only real trigger for multimodal |
| E08–10 | Capability, effect and delegation boundaries | Typed tool validation, approval, denied/stale/uncertain operations |
| E11 | Adaptive memory | Corrections, scope, suppression, temporal applicability, no inferred canonical facts |
| E12–13 | Currentness/failure/supersession; external research | Timeout, stale publication, source-backed research |
| E14 | Proactivity/attention and notification truth | Event causality, quiet periods, avoiding repeated/false attention |

Voice/realtime, browser/computer execution, code, durable mechanics, embedding retrieval and specialist generation are trigger-gated additional evaluation families. E04 and real E08 were deliberately not turned into false model-only successes. E01 model avoidance is not a provider-call pass. The past native Gemini qualification is composite across versioned fixtures (13/13 and 15/15), not a new rerun; historic incomplete/oracle/harness outcomes are material. See [docs/workstreams/ai-model-eval-gemini-native-modelaccess-results-2026-09-05.md](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/workstreams/ai-model-eval-gemini-native-modelaccess-results-2026-09-05.md).

Current backend tree also contains 26 files matching Intelligence/Search unit-test paths (including helper/init files; not a test count). The previous integration evidence and actual contract tests are reusable; nothing was run and no new PASS claimed. Research should specify an identical provider-neutral fixture matrix and hard-failure gates before cost/latency/quality ranking. Consider adding OpenAI/local candidates in a later approved implementation using the same normalized result contract and recorded configuration, not cloning fixtures around providers. If a candidate cannot support a feature, report unsupported/inconclusive, not fabricated success. No repeat spending for already qualified immutable historical binding without a real reason; current model/version availability needs independent verification.

## 11. External research baseline and prioritized questions

There is a substantial prior dated technology review: [docs/architecture/ai-production-engineering-state-of-the-art-2026.md](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/architecture/ai-production-engineering-state-of-the-art-2026.md), 2026-09-01. It examines fast path, model harness, context, retrieval, tools, structured output, effects, durable execution, policy, sandbox, data, hybrid retrieval, memory systems, caching, artifact plane, generative UI, MCP/A2A, multi-agent, voice, governance, eval and self-hosted inference. It already names LangGraph-class runtimes/Agents SDK/ADK, Restate challengers, Mem0/Zep/Graphiti/LangMem/Letta, pgvector and vLLM/SGLang/TensorRT-LLM. Treat it as a September research snapshot; reconfirm external claims with current official documentation and new evidence only where useful. Do not create a duplicate generic survey or reopen accepted DANTE choices without a demonstrated advantage.

| Priority for external research | Why | Decision that remains open |
| --- | --- | --- |
| P1 model candidates, low-cost/headroom and local inference | Existing native ModelAccess and fixtures, time-bounded experimentation opportunity; no Worlds prerequisite for synthetic evaluation | Which models/harnesses per workload, compatibility and true incremental value |
| P2 agent/assistant implementations | DANTE control contract specified but no end-to-end Ask/product integration | Which patterns or thin libraries improve implementation without surrendering ownership |
| P3 memory/RAG/knowledge | Rich constraints already accepted; no real universal memory activation | Which mechanisms earn adoption for specific retrieval/continuity/lifecycle needs |
| P4 interaction and voice | World Focus already has UI/fixture seam; realtime deferred | Text first or speech pipeline later, latency/interrupt/cost scenarios |
| P5 infrastructure/cost | Must be cheap at idle; paid GPU and private data not assumed | Hosted vs local/hybrid, actual CPU/GPU memory/runtime/latency, total monthly cost |
| P6 integrated design and evaluation | Tie together real owner seams; Worlds and profile still separate development | Proposed sequence, exact acceptance gates and experiment budget, user approval |

A minimal-entry research hypothesis is a deterministic/read-only Timeline vertical through real owner query semantics, with model calls only for interpretation or explanation where they add measurable value. It is not a decision to implement that vertical first, to activate models on real user data, or to defer the importance of Worlds. Synthetic model tests and architecture research can proceed independently from unfinished domain work; real user-facing planning and writes cannot.

## 12. Checkpoint and verification limits

**Targeted baseline reconciled** for the purpose of external technology research. Confirmed directly: current main ref, complete source-tree inventory, selected architecture and domain sections, actual ModelAccess port/composition, typed Intelligence contracts, deterministic Search shell, representative authenticated Temporal handlers, real World Focus fixture bindings and existing evaluation lab/overlays. Not confirmed by execution: deployment, enabled feature configuration, full code/database correctness, runtime costs/latency, actual auth/effect non-interference, real production/privacy qualification and exhaustive owner seam coverage.

Source pin remains `3bc6acb015bdd621af46088493ac6125ce5264a8`; compare live main and relevant scope again before drawing implementation conclusions. This branch is comparative study only. Next document: model landscape and execution constraints; reuse existing benchmark definitions and September engineering corpus. During the next research steps preserve evidence date/version, licensing and actual distinction between demonstration/qualification/deployment. No paid calls, tests, external data disclosure, installation, migrations, code changes or main edits were made.
