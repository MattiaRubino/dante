# 07 — DANTE Intelligence: architecture synthesis and proposals

**Research checkpoint: 2026-12-18 (Europe/Rome).** Comparative synthesis and recommended architecture direction; **not an accepted architecture amendment, implementation plan, feature authorization, production qualification or purchase approval.**

- Research branch: `docs/ai-research`, orphan history; input checkpoint `d34e2753be17b4590cb2f016fee72c78fcb2d0cd`.
- Protected main read-only anchor: `3bc6acb015bdd621af46088493ac6125ce5264a8`. PR #92 integrated Timeline; source integration does not deploy services or advance existing databases. No code change, deployment, tests, provider calls, private data acquisition, account inspection, or purchases executed here.
- Inputs: [01 baseline](01-dante-baseline.md), [02 models](02-models.md), [03 assistants](03-agents-and-assistants.md), [04 context/memory](04-memory-and-knowledge.md), [04B user modeling/learning](04b-user-modeling-and-adaptive-learning.md), [05 voice/interaction](05-voice-and-interaction.md), [06 infrastructure/costs](06-infrastructure-and-costs.md). Read their primary-source ledgers for exact release, license, price, hardware and comparison evidence; this is a synthesis, not a second catalog of projects or tariffs. No new external performance claims.
- Owner intent: DANTE should become an assistant that understands the actual person and their life, helps organize and improve it, integrates with Calendar and the eventual Worlds, can learn and adapt over years and be naturally available (including later voice), while remaining affordable and not inventing facts or taking control away from the person. The temporary OpenAI credit opportunity is for learning which capabilities work, not an architecture dependency. This does not decide the shape of unimplemented Worlds, consent settings, profile fields, UI, providers or automation on the owner's behalf.

## Reading guide

- [Executive direction and reconciliation](#1-executive-conclusion--the-operating-system-is-the-intelligence): §§1–3 — what is already real, alternatives and comparison.
- [Architecture and governed execution](#4-target-responsibility-architecture--conceptual-map-not-new-modules): §§4–5 — ownership, request, evidence and consequences.
- [First vertical and Worlds](#6-first-meaningful-product-vertical--compare-scope-then-build-real-owner-seams): §§6–7 — native Timeline read, Goal/Program and planning.
- [Memory and learning](#8-knowledge-memory-context-and-retrieval--one-truth-different-representations): §§8–9 — retrieval, user controls, statistical/semantic learning and the two feedback loops.
- [Assistant and inference](#10-personal-assistant-presence-proactive-work-voice-and-future-device-seams): §§10–11 — proactivity, voice, provider roles, deployment, budget.
- [Integration and acceptance](#12-sequencing-and-integration-proposal--dependency-gates-not-new-official-roadmap): §§12–15 — staged dependencies, evaluation, 18 dispositions and source map.

## 1. Executive conclusion — the operating system is the intelligence

DANTE is not a generic chatbot with an attached calendar, nor a personal database inside a provider's conversation. The value comes from composing:

1. **Native reliable knowledge and action:** real definitions, constraints, Time/Session/Actual/Outcome/Confirmation, history, relationships, identity, authorization, goals and programs as they become real product owners. Compute exact facts through their owners. A model is not a calculator or source of life truth.
2. **A controlled reasoning layer:** deliberate when a problem is ambiguous, needs natural language or multiple alternatives. Native deterministic Compute, Solver and qualified ModelAccess are peers. A Run can invoke zero models. Reuse accepted DANTE contracts, build only missing real seams.
3. **A progressive understanding of a person:** editable explicit preferences and constraints, applicable modes, authorized actual observations, careful lightweight learning and evidence-based hypotheses. Separate observed, said, inferred, planned, confirmed and unknown. The user's authority is independent of model and memory.
4. **An assistant interaction layer:** one coherent DANTE presence and contextual entry, current native data, work/result/preview/confirmation/receipt, eventually proactive controls and optional speech. Always available is not always listening, generating, paying, or operating autonomously. Reuse existing World Focus foundations and native UI patterns; no visual clone of an external assistant.
5. **Replaceable specialist execution:** exact model targets and protocol bindings, optional local/specialist model inference, provider-qualified routes, bounded resources, privacy and verified results. Local/cloud choices are optimization/data boundary choices, not permissions or dependency on one brand.
6. **A closed feedback and action loop:** evidence supports a suggestion, native owner computes/validates feasible options, user decides under approved autonomy policy, owner applies, verified outcome and separately authorized feedback can improve later assistance. Learn about preferences and learn operational procedures as distinct loops, never rewrite policy/history from model output.

The preferred comparative direction is a **native-first, progressively hybrid DANTE architecture**. Start with one bounded deterministic read-only Intelligence vertical on actual Temporal owners (candidate pending review), demonstrate truthful context/verification/publication and no new private-model disclosure; use read-only optional model-assisted explanations only after route and data qualification. Parallel research with synthetic data should qualify model roles now, using existing eval harness, while account/profile, online operations and World domain work progress independently. No requirement to finish Worlds to test Italian extraction or model planning quality on synthetic scenarios, and no implication that such tests prove the eventual Worlds. Preserve the existing development Gemini route unchanged pending actual decision. Do not start a parallel AI system because the prior native spine is not yet attached to a product.

The essential distinction is **knowledge versus reasoning versus authority**. A complete answer may require reasoning, but canonical truth belongs to owners; permission to read and permission to disclose, retain, learn from, publish or mutate are independent. High confidence, model success, "local" execution, a user's selection or the presence of a tool do not establish any of them.

### 1.1 What we should be able to demonstrate eventually

These are target behaviors for review, not current product features.

- Ask what is scheduled tomorrow: exact calendar window, current data, correct named zone and no speculative call when deterministic.
- Ask about completed study: recorded duration and coverage, pending manually registered Sessions and confirmed manual objectives distinguished, no invented result.
- Ask to move an activity: resolve exact occurrence and scope, native feasibility and candidate preview, respect locks and recordings, explicit effect decision and owner receipt.
- Ask whether a long-running goal needs change: read real goal/program and evidence if available; missing progress data remains missing, explain assumptions and alternatives; no silent failure label or rewrite.
- Learn and use a preference: distinguish an explicit "I prefer evening study until exams" from repeated evening moves; update proper owner, expire/suppress and recover without resurrecting rejected inference.
- Use an assistant by voice: the same trusted work contract as typed input, final editable/confirmed meaning and no effects from interim audio.
- Receive an appropriate reminder/insight: due or materially triggered, scope-limited, no spam, deduped and revocable, no inference just because time passes. Delivery provenance separate from due status.
- Continue without AI: Calendar, profile, manual records, Worlds and user decisions remain functional on provider outage, exhausted credits, sleeping PC or disabled learning.

## 2. Reconciliation — do not reopen what DANTE already owns

### 2.1 Current truth and historical truth

Main's [Project Status](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/PROJECT-STATUS.md) reports integrated Access/Auth M1–M5, shared Email, LOCAL PostgreSQL recovery, Observability, deterministic low-level AI (PR #63), Home/World Focus reconciliation (PR #65), pre-vertical foundation (PR #66), Timeline (PR #92), PostgreSQL 18.6 / Alembic `20261216_199`. It explicitly does not claim AI production/private-data qualification, remote backups or cloud recovery, full single-revision product qualification or owner real-app acceptance. The [Roadmap](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/ROADMAP.md) preserves B15 historical local/browser proof and exclusions. Workstream docs from September describe then-current branch disposition; their old "merge pending" / "C9 next" text does not override main integration and later accepted binding. No new PASS inferred from source presence.

| Surface | Accepted/materialized at pinned main | Gap before real AI activation |
| --- | --- | --- |
| Identity / access | Account -> admitted Principal -> authenticated DANTE context -> self Person, server Clock/zone, AuthSession and CSRF on relevant mutations | Real Ask auth and projection policy, continuing work on account/profile UX; no arbitrary actor or OAuth claims used as private-context grants |
| ModelAccess | Async request/result normalization, typed route/harness/binding config, Gemini native Interactions adapter, private transport, cancellation and structured output, isolated candidate OpenAI adapter | No public Ask composition, no qualified private-data egress, no provider selection UI with authority, no current streaming/realtime/native tool activation |
| Search / Intelligence | Separate deterministic Search shell and Intelligence contracts; typed SemanticQuery/Context/Work/Verification/Effect/Egress/Resource/Publication | Real single-family owner queries/projections, integrated policy/publication/resource and proof where applicable; Search only when discovery required |
| Temporal | Home/Timeline and lifecycle integrated; real API/data, session records and hierarchy, review, manual objectives and derived session measurements, recurrence and plan/conflict semantics | Proper public owning read/compute seam for first AI workload; no Intelligence-owned SQL or blind internal HTTP loop; validate exact coverage and freshness |
| World Focus | M4 D2–D6 fixture/application boundaries closed for recorded engineering scope; World context and trusted presentation patterns | M5+ product/visual gate, real backend World/Goal/Program lifecycle and links (D11), no real provider/effect from fixture receipts, no canonical world store inferred |
| Profile/adaptive direction | Product V1 defines progressive contextual questions, stored constraints/preferences and temporary modes, learned hypotheses, user control | Appropriate real product owners/lifecycle, scope and consent gates, no verified inference learner or generic AI memory store; domain decisions still needed |
| Execution/operations | Native transactions/idempotent owner semantics; accepted Class A (PostgreSQL transactional outbox/worker when triggered), Class B Restate dormant; local operations | Durable work, policy/audit/usage/account basis, remote safety/recovery and product-specific effects need real triggers and proof |
| UI / voice / integrations | World Focus contextual entry, adaptive conversation patterns, proposal/confirmation/local receipt; native UI works independently | Text product adapter, voice capture/media policy, mobile/cross-device, external integrations, notification delivery all separately gated; no hidden always-on client |

Direct basis: [AI Foundation](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/architecture/dante-ai-foundation.md), [Final Implementation Baseline](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/architecture/dante-ai-implementation-baseline-final.md), [Search/Intelligence amendment](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/architecture/dante-ai-search-intelligence-boundary-amendment-2026-09.md), [accepted model binding](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/workstreams/ai-runtime-model-target-closure-acceptance-2026-09-05.md), [World Focus current checkpoint](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/frontend/home/world-focus-current-checkpoint.md). Detailed source map in 01; recertify actual head and applicable owner interfaces when implementation starts. Do not copy entire implementation or old documentation into this independent branch.

### 2.2 Invariants no candidate can relax

- Person != Account != Principal != Actor. AuthSession != DANTE Session. Technical AuthZ, domain Authority, Visibility/disclosure/consent and configurable autonomy are separate. A model is not a Person or another independent data owner.
- Activity != Event != Routine != Recurrence != Occurrence != Schedule != Session != Actual != Outcome != Confirmation. World context != canonical owner; temporal objective != Goal; Goal != Program != plan/placement. Selected UI entry, relevance, title match and displayed identity do not grant permission.
- Canonical state/history remains proper DANTE owners in PostgreSQL; bytes/source artifacts, indexes, summaries, model state and UI projections have different lifetimes. No new universal table/UUID chronology/order by convenience; no migration in research.
- Explicit user declaration through correct native owner is authoritative in applicable personal domain, not a model's judgment. Provisional, explicit nonperformance, missing, withheld, conflict, inactive and unavailable remain different. Do not infer completion/failed objective from end time, elapsed planned time, no log, or an algorithm. No resurrection of corrected or suppressed facts.
- Proposal != Decision != effect. Confirmation != execution. External/transport ACK != canonical success; no irreversible change from a model stream or provider tool invocation. Read-only must report NO_EFFECT. Cancellation != rollback != compensation. An accepted mutation's own receipt/history remains even after work cancellation.
- Search != Intelligence. Structured owner reads and exact deterministic compute first. Search capability can work without model, cannot import Intelligence, and is not mandatory for all Ask workloads. No arbitrary SQL, generic cross-domain repository, blanket OpenAPI-as-tools, provider-side authority or screen automation for native DANTE.
- Verification/currentness and publication are distinct. A Work may be superseded, permissions revoked and material state updated after acquisition or model send; fail closed on current eligibility, re-read before consequence, no hidden stale data or output to wrong owner. ContextManifest (actual/possible disclosure) != BasisManifest (evidentiary support).
- Existing feature modes retained. Experiments may use exact synthetic/public projections within a separately admitted route. Real private-data qualification is independent of protocol/demo/direct model eval. Egress on all inference (embedding/ranking/guard/classifier as well as LLM). No continuous microphone/camera/telemetry of private life by default.
- All ownership, lifecycle, RLS/grants/policies and full migration/Dictionary/API parity work follows protected-main repository standards if later approved. No simulated product owner credited as real proof.

### 2.3 Research findings consumed (and deliberately not copied)

| Study | Finding that changes proposal | Deliberate limit / open gate |
| --- | --- | --- |
| 01 | Existing ModelAccess and owner capability contracts, World Focus UI substrate, Temporal now integrated; reuse eval E01–E14 | No production Ask, no fake owner seam, no full audit claim |
| 02 | Select by workload; small local quantized models potentially useful, cheaper remote and stronger challengers; deterministic peer + solver | No new target/binding just for model list; quality, license, protocol, region, cost per success evidence |
| 03 | OpenJarvis engine separation, OpenClaw/Hermes wake/skills ideas, Ultron/Freefall media/consent, Home Assistant bounded app actions, framework deferred-tool semantics | No generalized agent gateway, skill self-mutation, desktop automation, default multi-agent or MCP stack |
| 04 | Native exact and authorized history first; contextual retrieval, source/generation lifecycle, scoped memory admission/forget | No generic vector truth store, arbitrary cross-user graph, whole transcripts or provider memory by default |
| 04B | Structured declared preferences + lightweight statistical/recency learner + semantic candidate extraction, two distinct learning loops | No unknown labels as negatives, auto-policy modification, default per-user fine-tuning, passive sensor collection or user scoring |
| 05 | Modalities separate from Work; text then editable push-to-talk then TTS/cascade, optional duplex/local wake only after benefit and cost proof | No automatic microphone, always-streaming cloud, native effects from partial ASR or provider session |
| 06 | CPU application + elastic optional inference + existing PC, token-metered hosted weights, real cost/capacity models and credit envelope | No vendor chosen, account/billing actually unverified, no hardware/rental, native latency unaffected by model |

This synthesis inherits the studies' version/date caveats. Pricing changes and current provider/region/licensing/API behavior must be rechecked at experiment admission; do not treat research as permanent contract. Model availability cannot be inferred merely from model card. The prior 06 estimates are hypothetical scenarios, never actual invoices.

## 3. Candidate architectures, trade-offs and decision criteria

### 3.1 Alternatives examined

**A — One large cloud assistant, provider-managed memory/work/tools.** Route almost all chat and background activity through one hosted model/agent environment, use its thread/file/memory store and tool manager. Quick demo, broad fluent dialogue and rich features; weak native no-model guarantee, duplicate semantic/session state, difficult scope-specific access/currentness, replacement and erasure, provider lock-in and cost per native action, no robust domain guarantee from tool calling alone. Cannot serve as DANTE canonical architecture. A narrowly qualified hosted model is compatible inside the native harness; provider-managed semantics are not.

**B — Import a general local-first agent runtime/memory platform.** Self-host a ready assistant stack (e.g. OpenJarvis-inspired engine, OpenClaw gateway, Hermes orchestration, Mem0/Graphiti/Honcho-like separate memory). Advantages: experimentation speed and local privacy option, model flexibility, multimodal/connector breadth, patterns for context, scheduling and feedback. Drawbacks: overlapping owners and runtime state, custom permission model, lifecycle/suppression/restore mismatch, broad capabilities, licensing and change cadence, local capacity and availability, complexity multiplying with every framework. Viable only as isolated research comparator or later narrow adapter when a genuine gap is demonstrated; not a new domain core.

**C — Native-first progressively hybrid (preferred hypothesis).** Extend accepted orchestration/query/model-access contracts incrementally through real product verticals. Keep canonical DANTE owners, explicit purpose and evidence, deterministic/solver/model peer lanes. Profile and memory native and controlled; lightweight CPU computations early, elastic local/hosted models only for justified tasks. Proactive work native with typed triggers and bounded background scheduling; modalities delegate to same Work and result rules. Cost downside: more initial contracts and real vertical validation before impressive demo; good implementation discipline required. Main strength: no new product truth store, controlled provider alternatives and independent native availability. Supports future Worlds without pretending they are built.

**D — All inference local, product cloud or local.** Use current PC for text, memory inference, speech and optional local solver/embeddings; no external model for private data. Strong control over data movement if dependencies, telemetry, source projection and device trust are correct. Weak always-available behavior when PC sleeps, 8GB VRAM/32GB RAM reported constraints, quality gaps on harder tasks, thermal/interference, mobile pairing/revocation complexity. Useful optional lane and data-sensitive experiment, not sole architecture or automatic claim of security. Use local-only choice/fail-closed when owner policy requires; never silently reroute.

**E — Distributed multi-agent/microservices first.** Independent domain "agents" for study, work, health, planning, memory, voice; router and workflow bus plus vector/graph service and GPU nodes. May help future concurrency/organizational isolation; premature duplication of domain authority, nested agent permissions/cost and hard-to-reconcile effects, fragmented knowledge, slow chain, many servers. Not justified for current one-developer budget and native modular monolith. If later real workload requires independent tasks, delegate narrowly scoped subwork without creating an alternate Person/owner or granting inherited arbitrary tools. Extract services on proven failure/capacity/load triggers, not number of features.

### 3.2 Qualitative matrix (not benchmark)

Scores: H = strong architectural fit for requirement, M = conditional/mixed, L = weak or complex relative to need. Applies to option as described, not individual technology or vendor. Hard invariant failures are exclusion gates, not averaged against cheaper price. Unknowns require measurement.

| Requirement | A cloud-led | B imported agent | C native hybrid | D local-only | E distributed |
| --- | --- | --- | --- | --- | --- |
| Canonical ownership + registered history | L | M | H | M (H if native core) | M |
| Deterministic native path and latency | L | M | H | M | M |
| Actual scope/consent/currentness + forgetting | L | M | H | M (local not sufficient) | L |
| Replace providers with same verified product | L | M | H | M | M |
| Explicit effects/recurrence/atomic saves | L | M | H | M if native | L/M |
| Low single-developer operating burden | M initially | L/M | H after bounded start | M | L |
| Affordable sporadic inference and always-available product | M | M | H | L/M if PC off | L |
| Rapid synthetic model experiments | H | H | H with existing lab | H for narrow tasks | L |
| Adaptation and provenance over years | L/M | M | H | M | M |
| World/context extensibility without fake product | M | L/M | H | M | M |
| Voice and media extensibility | H | H | M/H staged | M | M |
| Avoid vendor state/migration lock-in | L | M | H | H for weights; runtime varies | M |
| Current implementation compatibility | L | L/M | H | M as sublane | L |

A and B speed of prototype does not establish safety or exact calendar behavior. D improves a deployment/egress option inside C; it cannot replace native identity/permissions/feedback/knowledge. C permits hosted strong model when eligible or disabled by user, local model when feasible or offline, and deterministic native operation regardless. E's extra services are hypotheses for later measured need. **Recommend C with D as an optional capability/placement mode**, retaining A/B engineering lessons as references and E as explicitly deferred. No technology/framework/model promotion selected or accepted by this synthesis.

### 3.3 Architectural fitness gates (what outranks attractive demonstrations)

A candidate cannot be promoted if it fabricates facts, exposes an unauthorized source, elevates external instructions/metadata to policy, creates an effect from insufficient approval, destroys or reinterprets relevant actuals, resurrects suppressed memory, bypasses source controls via caching/voice/proactivity, silently changes provider/route semantics, duplicates an uncertain committed effect, or blocks native DANTE availability. Any such case is a hard failure; no weighted mean covers it. Once these are met, compare semantic task success, properly calibrated abstention, user correction burden, resource peaks, native non-interference, p50/p95/timeout, cost per verified successful task, privacy/operational burden, licensing, maintainability and ability to requalify after drift. For subjective planning, evaluate feasibility and qualified usefulness separately from style and compare against simple native baseline. Human preference for one answer is not canonical consent to execute it.

## 4. Target responsibility architecture — conceptual map, not new modules

The diagram is a responsibility and trust map, not a deployment diagram, schema, package list or approved UI. Existing owner and contract names retain their established meanings; descriptive labels are not new types. Keep DANTE's modular monolith and current composition roots for initial work.

```mermaid
flowchart TD
    SURF["Home / Inspector / World Focus / later mobile & capture"]
    INTER["Native interaction: explicit intent, selection, progress, preview, result"]
    AUTH["Trusted context: Account / Principal / Actor / subject / time"]
    WORK["WorkContract + RequestExecutionScope"]
    PLAN["ContextPlan / InformationNeed / resolution"]
    OWNER["Public typed owning seams: Temporal, Profile, future Worlds / Goal / Program"]
    PG[("Canonical PostgreSQL / owner history")]
    DISC["Optional eligible Search / retrieval / validated fragments"]
    READ["Deterministic compute"]
    SOLVE["Native solver / candidate feasibility"]
    CTX["ContextReadiness + minimized ConsumerContext"]
    ADMIT["Policy + egress + resource + qualified route"]
    MODEL["ModelAccess / private adapter"]
    LOCAL["Optional local inference worker"]
    HOSTED["Qualified hosted / specialist binding"]
    VERIFY["Verification / BasisManifest / maturity"]
    GATE["Proposal / approval / Effect gate (later)"]
    PUB["Publication / currentness / recipient check"]
    LEARN["Eligible observations + feedback / candidate learner"]
    MEM["User-owned context / optional governed memory admission"]
    ATT["Native attention / due work / cancellation (later)"]
    SURF --> INTER
    AUTH --> WORK
    INTER --> WORK --> PLAN
    PLAN --> OWNER --> PG
    PLAN --> DISC --> OWNER
    OWNER --> READ
    OWNER --> SOLVE
    OWNER --> CTX
    CTX --> ADMIT --> MODEL
    MODEL --> LOCAL
    MODEL --> HOSTED
    MODEL --> VERIFY
    READ --> VERIFY
    SOLVE --> VERIFY
    VERIFY --> GATE
    GATE --> OWNER
    VERIFY --> PUB
    GATE --> PUB
    PUB --> INTER
    PG --> LEARN
    LEARN --> MEM
    MEM --> OWNER
    ATT --> WORK
```

Arrows denote possible governed flows, not automatic grants. A read-only vertical omits mutation arrows and durable background/learners. Both native and assisted paths must verify and authorize publication; an effect receipt is separately verified by owning seam. Profile and memory are not a duplicated canonical database. Validated owner projections and retrieval representations may be computed/cacheable only where currentness/lifecycle semantics permit. Model interaction may submit another bounded InformationNeed rather than unrestricted access. Provider and local engines are outside owner trust; no direct DB credentials, browser auth cookies, root shell, open Internet search or autonomous actions.

### 4.1 Responsibility allocation and lifecycle

| Responsibility | Existing authority / possible extension | Lifecycle and ownership |
| --- | --- | --- |
| Caller, identity, subject, device/timezone | Authenticated DANTE Context, Auth, domain actor, runtime interpretation frame | Per request re-resolve; UI hints untrusted; no invented global profile ID |
| Intent / task | WorkContract, RequestExecutionScope, allowed capabilities, consequence/approval and deadline | Immutable scope/revision; request-local by default; durable work requires independent trigger |
| Information acquisition | ContextPlan, InformationNeed, semantic query gateway, optional public Search | Owner public seams, exact guarantees where possible, authorized current/time/scope basis |
| Context composition | ContextFragments, ContextReadiness, ConsumerContext, ContextManifest/BasisManifest | Minimized for purpose and recipient; discard after work unless separate lifecycle |
| Reasoning | Deterministic compute, Solver, ModelAccess targets | Qualified route only when needed; no provider types outside private adapters; optional local specialist path |
| Model execution controls | Harness, provider binding, route config, policy/resource/egress/cancellation | Attempt identity, deadline, budget, outcome/exposure certainty; no hidden retry/fallback/continuation |
| Result | Verification, ResultMaturity, Publication | Currentness/access/context and output-surface recheck; no provider tokens/provisional output as accepted fact |
| Consequential request | Native proposal & capability registry/policy/approval/effect | Exact target, scope, revision, accepted decision, owner transaction + idempotency + receipt; future I9 proof |
| Durable source / explicit profile | Canonical product owner, native history, optionally governed ContentArtifact | User-owned Person/subject and scope; no assistant persona duplicate; retention/permission independent |
| Adaptive features/learned patterns | Eligible owner-derived aggregates and reviewed candidate inference | Recompute by default, typed basis and validity; no new durable universal storage, independent memory survival gate |
| Proactive attention | Future notification/obligation policy and accepted Class-A mechanics | Due/event triggers, explicit standing scope, dedupe, cancellation and actual delivery receipt; not background LLM loop |
| Interaction continuity | Existing World Focus scoped hint/cursor + future admitted continuity | Selected world/entry/request generation; no implicit persistent transcript or provider-as-owner |
| Voice / local device | Future media/interaction seam, local/helper/hosted adapters | Independent capture/playback/privacy and attempts; final validated user intent only |
| Observability / cost | Existing platform, request-local evidence and future real audit/resource ownership | Redacted metrics independent of authority; no full payload; quotas not simple logging; account budget ledger only if real requirement |

### 4.2 Minimal deployment and separation

Initially one application service composition + existing DB + worker when required; do not make a new service for each box. The server-side worker for advanced computation may share code but not an unbounded process/resource budget with PostgreSQL/native HTTP. Required authorization checks remain in same trusted application boundary. Avoid holding PostgreSQL business transactions across network/model latency. A query obtains consistent material basis in native read transaction, releases connection, model inference outside transaction, then revalidate/reread or reject on revision mismatch. Current/history/coherence requirements from the final baseline apply. Short-lived request-local state first; durable queue and new persistence require owner-specific trigger and same-change proof, not early CRUD tables.

Keep fixed CPU application costs and inference costs separate (06): Cloudflare domain/edge, candidate EU VPS (8/12 GB shortlist, not selected), Postgres 18.6 extensions exact, existing S3 Milan recovery target and SES Paris separate, Grafana signals. No real private remote instance before env/security/restore gate. Existing PC WSL2 32GB RAM reported RTX5070 8GB is lab-only initially, no inbound public port. Separate local model memory/cgroup/availability; local helper pairing and device session trust only if future real product need (section 11). Hosted or GPU placement change must preserve transport, context and publication rules; do not move database to GPU server. User can use native app even if all inference lanes disabled.

### 4.3 Control planes: what can change independently

- Product capability/version and canonical owner rules: protected owner change + semantic regression, not updated by model or learner.
- Resource/authorization/egress feature profile: reviewed config and trusted owner controls, per-Work snapshots and live rechecks, not a prompt. An arbitrary client cannot select a new route; model cannot request larger budget outside policy.
- Provider/engine binding and harness: immutable route revision, exact protocol/mode/region and candidate admission, verified conformance and direct workloads. Version/price/terms drift triggers requalification independently of product migration. Same logical target can be backed by multiple eligible bindings; do not infer portability from similar API.
- Knowledge: source/owner revisions, context use and eligibility; independently invalidate derived features, indexes, prompts, device caches and pending work; different from model version and deployment digest.
- Interaction: language, presentation and modality preferences may evolve independently without changing permission or verified meaning. A persona style prompt cannot register time or approve a proposal.
- Runtime durability: request-local vs Class A vs Class B (accepted dormant Restate) selected by independent real crash-resume/obligation trigger. No provider background identifiers as canonical work IDs.
- Quality: evaluation fixtures, oracle versions and qualification artifacts; new capability, route, feature modes and security/size/latency changes are re-review triggers. Evidence is dated, cannot be re-labeled from older commit.

## 5. End-to-end work: one governed loop for text, proposals and later proactivity

### 5.1 Request contract and deterministic first

First real candidate (section 6) uses request-local immutable WorkContract with READ_ONLY and approval NONE for ordinary reads as in current baseline; no new public API or persisted Run proposed here. Inputs from native user interaction: request, optional selected context reference, current surface, optional user-allowed scope. Backend derives trustworthy principal/actor/self and interpretation frame (server reference now, relevant named timezone and locale, units/precision, current/historical/scenario, subject/recipient). Do not pass client claimed IDs as authority. Work identity, revision, deadline, resolved targets, consequence profile, constraints, capability and supersession are server-controlled.

A useful reference execution sequence:

1. Validate/authenticate request and bound length, time, actor, purpose, scope. Resolve caller and current surface; explicit consent/standing rule does not substitute for technical access. Resolve meaningful reference ("lunedi", "questa", "ieri", duplicate title) through exact typed anchors; clarify ambiguity or narrow safely.
2. Determine if exact native query/compute can satisfy intent. Known structured UI action need not call classifier. Natural language may require bounded qualified interpretation; route may clarify without disclosure or use minimal free text if qualified. Do not send full owner records before deciding what owner information required.
3. Derive ContextPlan/InformationNeeds: information type, time/reality scope, required guarantee (exact, complete, explicitly limited, approximate), source eligibility and currentness, sensitivity and allowable consumers. Fetch minimal owner projections; if relevant discovery use Search public contract. Resolve one reference or abstain; absent in partial/approx data is not absence.
4. ContextReadiness: READY / PARTIAL_WITH_DECLARED_LIMITATION / NEEDS_ACQUISITION / NEEDS_CLARIFICATION / CONFLICTED / STALE / POLICY_BLOCKED / INSUFFICIENT. These distinctions already exist; do not invent catch-all error. Ready can become stale. Deterministic compute using validated scope may produce final native facts directly. Solver can produce feasible options, never execute.
5. For model only: construct minimized consumer-specific projection, not raw tables or full biography. Choose qualified route/harness deterministically, current provider/feature/data/region/purpose authorization, reserve resources and cumulative disclosure check before material send. Record NOT_SENT/POSSIBLE/ESTABLISHED exposure on actual attempted boundary and acceptance certainty; distinguish usage unknown vs zero.
6. Invoke via current ModelAccess target or classify exact unsupported/failed case. Restrict turns and output/schema, deadlines, cancellation, no automatic fallback or native provider tools. A model may propose a structured result or request a bounded additional read; reacquire scope and budget each round. Stop on no progress, exhausted budget, invalid/unsupported, changed Work or denied disclosure. No endless chain of thought or logging private reasoning.
7. Parse and validate typed structure/semantic field presence, actual identity and source references, numeric values and units, evidence and coherence. Schema-valid output may still be false; prefer deterministic/application verification. For open-ended answer distinguish claims grounded in owner facts from explanation or scenario alternatives; unsupported claims omitted or limitation; material ambiguity clarifies instead of lucky guess.
8. Read-only EffectOutcome.NO_EFFECT and empty proposed effects, reject mutation intent *before* mutation adapter. If later capability is proposal-only, validate candidate feasibility and package explicit proposed operations; no canonical changes. If future approved action gate, section 5.4 applies. A model cannot authorize itself.
9. Verify current Work/supersession, recipient/surface, access, disclosure, basis currentness, final representation transforms, policy/emergency deny and applicable result maturity. Mark publishable only if current. Provide answer/clarification/blocked/failed/limited appropriate to public result, not raw errors, hidden data counts/IDs, untrusted HTML or internal prompts.
10. Complete or cancel; settle actual known/reserved resources, log redacted evidence and duration. Independent survival/retention/effect and feedback gate, not store everything. User reply creating different scope has new Work revision, not authority to expand old. On uncertain owner effect reconcile separately before any retry.

### 5.2 Model route, capability and output distinction

Separate logical task from route, never choose simply by parameter count. Table is a future route/capability analysis, not new ModelTarget enum values/API surface.

| Intent/work | Native first / model contribution | Verification and budget priority |
| --- | --- | --- |
| Known date/selection, counts, due states, measured time | exact typed owner read/compute | ZERO model by design; complete scope/correct timezone and actuals |
| Ambiguous free-language intent | bounded structured interpretation, optional small local candidate | schema + reference resolution + clarification; one/few bounded calls after minimal permitted input |
| Explanation of sourced results | template when sufficient; general reasoning if helpful | exact fact/basis validation, evidence scope, uncertainty; no unsupported conclusion |
| Constraint planning | native feasibility/solver + optional model ideas and tradeoff wording | hard constraints and owner preview, conditional scenarios; no direct actions or hallucinated ability |
| Complex cross-domain problem | split real authorized owner reads, maybe stronger general / dormant deep candidate | no synthetic truths; explicit token/deadline/cost ceiling, compare simple answer; if unsupported defer/clarify |
| Document / voice / vision | specialist adapter final text/spans or structured candidates; optional model interpretation | source provenance/consent/approval, no automatic extracted instruction, native typed path same as text |
| Learning hypothesis | cheap CPU aggregate; optional bounded semantic extraction | permission/currentness/support, Memory Admission; no self-authorizing or unverified permanence |
| Proactive summary | due rule and current typed facts, optional minimal explanation | dedupe/quiet hours/attention budget and permission; native notification truth |

Result intent classes map to accepted maturity/consequence classes. In UI terms: answer/explanation with basis, clarification, explicitly partial/unknown, source unavailable/not authorized as non-leaking response, possibility, preview/proposal, confirmed decision, verified owner receipt. Do not add a new public enum here. Native UI accepted-state and runtime completion separate. If generated natural text would misrepresent an owner refusal or fabricate a success, use a verified template or reject. Potential decompositions/delegation may isolate independent read tasks with reduced scopes, inherited deadline/cancel, reserved per-child budget and outputs validated by parent; no default panel full of agents named for life areas. No child grants permission, composes an unreviewed effect chain or sends independent private prompts outside parent cumulative disclosure. No default multistep loops for factual answer.

### 5.3 Read-only progress and failure semantics

Final baseline first public Ask non-streaming; do not silently enable token streaming because desirable UX. Frontend can show truthful request accepted/running/cancelled or error, real independent native data and loading state, not provisional model truth. Once a later explicit streaming mode is admitted, each publishable delta requires validated surface/access/currentness and cumulative disclosure; unverified text cannot imply effect or expose raw tool arguments. A buffered answer can be better than fast incorrect words.

| Situation | Correct handling |
| --- | --- |
| Required owner source empty with exact scope proof | Verified none within explicit scope/time, not global statement |
| Source incomplete, unavailable or protected | Limited/clarification/abstain; avoid leaking protected record existence or count through error, ranking, timing or pagination |
| Context changed while model running | Reacquire or mark stale/superseded; no blind use of old basis; bounded rerun only if permitted & budgeted |
| User moves to another World, signs out, switches owner | Close appropriate publication scope; cancel associated work; do not render old result in new selection; invalidate client caches; accepted owner effects reconcile separately |
| Provider invalid schema/unsupported | Record category, rejected/unusable result; no fallback unless explicit independently qualified route and new admission |
| Timeout before send vs after possible acceptance | Preserve evidence and possible exposure/usage; no assume not sent; no replay or inference of no effect |
| Cancellation requested | Stop new work, close publication; best-effort abort/cancel; report uncertain acceptance/cleanup where applicable, actual owner effect not undone |
| Secondary evidence contradictory | Preserve conflicting basis and ask or answer conditional. Most recent, highest rank and stronger model not authority |
| Resource/admission blocked or privacy denied | deterministic response where possible or explicit unavailable/clarify; no untrusted hidden route |
| AI process dies | First request-local work can safely fail and be retried as NEW read request, no guarantee of resume; future durable obligations need their own owner/reconcile |

### 5.4 Future effect path — first proposal before any mutation

Only after a meaningful read/proposal vertical and I9 proof. Existing authoring/replan/recording APIs and domain behavior remain exactly as approved; no generative "write tool for anything". A native command/registry candidate is a reviewed set of versioned operations with semantics/inputs, scope, consequence, authorization, idempotency, allowed audience and output projection, not a dynamic model-discovered function list. Expose relevant bounded subset as candidate descriptions; user cannot authorize a whole domain by asking one thing. No provider native tool executing untrusted SQL, URLs, file writes, broad OAuth or shell.

```text
current scope + real target(s) + validated inputs
  -> owner read/current revision + constraint/feasibility checks
  -> proposal: what, precise scope, before/after, assumptions, consequences, blockers
  -> review / owner-required confirmation bound to material proposal & version
  -> re-resolve current actor/authority/consent/work and expected state
  -> admit exactly approved command and idempotency/operation identity
  -> owning native transaction (no model or external latency inside)
  -> accepted/rejected/conflict/uncertain result
  -> reconcile actual receipt / readback if needed
  -> publication of truthful outcome and separate optional feedback
```

If current state or requested scope changed, re-preview, not reuse approval. A decline leaves canonical reality unchanged. If confirmation is needed for an irreversible decision show exact affected scope, not generic "OK"; user can edit rather than be forced to accept or cancel. An independently governed explicit undo is a later action, not pretend cancel reverts effect; respect protection/history. For multiple operations, use existing atomic owner command only where actual semantics cover all; cross-domain or external effects need reviewed explicit partial/saga semantics, checkpoints and reconciliation, never invent universal transaction. Start with one bounded simple operation (section 6.5 recommendation) rather than full program generation. Active timers/live sessions and confirmed objective results protected; recording or deletion must use existing editor/staged save semantics; no direct "cleanup all" tool. Post-dispatch lost acknowledgment: identify operation and query owning semantics; never blind replay while uncertain. A model response, provider operation ID, simulated local receipt or visible UI update does not establish canonical committed effect.

### 5.5 Policy axes and independence

Native admission can be reasoned as conjunction, although actual existing decisions/obligations are richer:

    may_use(context_slice, purpose, actor, recipient, time, state)
       = owner_query_admitted AND source_eligible AND scope_and_purpose_allowed
         AND currentness_and_protected_constraints AND consumer-specific disclosure

    may_send = may_use AND qualified_binding AND compatible_data_class
               AND cumulative_disclosure_allowed AND resources_reserved
    may_retain = separately_valid_purpose_and_survival_gate AND authorized_write
    may_effect = trusted_owner_semantics AND current_authority AND valid_approved_command
                 AND expected_state AND applicable_autonomy
    may_publish = verified_basis_and_maturity AND current_work AND allowed_recipient/surface

Not an implementation equation or new policy engine. An access permission does not imply any other axis. Inferred personalization never elevates authority; model switching never elevates disclosure. Derivative retrieval and context transformations need protection before candidate ranking, not only after. Block side channels (existence, count, scoring, timing, explanations). A read-only route with no provider egress still needs permission and correct publication. Minimize policy evidence and preserve only authorized necessary audit; trace ids aren't source facts. Sensitive families require product/legal review, not general acceptance of all personal data because TLS or geography. Security and resources are prerequisites, not tasks deferred to polish.

## 6. First meaningful product vertical — compare scope, then build real owner seams

### 6.1 Why a narrow Temporal Ask can precede full Worlds

The current frontier is not absence of an AI SDK, it is absence of the real product integration. I6 may choose any real owner-supported vertical; I3 Global Search is not a mandatory prerequisite. Compare choices:

| First candidate | Existing grounding | Risks/dependencies | Recommendation |
| --- | --- | --- | --- |
| Synthetic model-only playground | Existing lab, exact fixture versions | no real owner/currentness/security nor product use; not product vertical | Parallel research lane only, not public feature |
| Read-only Temporal short-window answer | Integrated timeline and typed real data, actual window/zone, authenticated context | proper owner public read and minimized projection, exact bounded coverage; native verification/publication | Preferred first candidate for owner review |
| Session/objective review explanation | Real unresolved states and derived measures | multiple source families, reference and coverage, hierarchy; explicit nonperformance distinction | Expand same vertical in bounded increments after first read family |
| Global free-text Search | Foundation but real families/PG adapter & non-interference pending | risk unnecessary indexing, scope and ranking | Independent when discovery is genuinely required (D19/I3) |
| Calendar authoring by chat | Real owner APIs, preview/transaction | consequential effects, ambiguity, recurrence and protection | proposal first, then one bounded I9 action much later |
| Goal/Program/World assistant as first feature | existing product contracts and fixture UI | D11 native owner lifecycle not ready, M5+ still gated; false progress if invented | test synthetic planning now, integrate after real owner lifecycle |
| Generic context/memory assistant | product profile direction | missing explicit lifecycle and source controls, easy to store arbitrary facts | explicit profile work first; no initial generic memory write |
| Voice companion | research candidates, World Focus UI substrate | capture/interaction drift, actual product text path not integrated | independent synthetic audio comparator later, no production voice before native contract |

The chosen **candidate envelope** is read-only, preferably one family (window/time facts); reviewed product decision before new branch. Implement/test on verified protected main, not research branch. Actual data family has public typed owner semantics for currentness/limitation, identity validation and privacy. If no proper owning query seam yet, extract a bounded owner read from existing Temporal implementation with its tests and no semantic regression; do not make a parallel query layer in Intelligence or shortcut via frontend private local state/HTTP loopback. No Search, vector, memory, voice, durable Run, new provider SDK, planner/solver generalization or user-facing effect required for first slice. Model use not necessary to establish the first contract. A native UI affordance with structured request/date/selection can exercise exact read-only path without ambiguity. Synthetic adapters and real test PostgreSQL with synthetic accounts are separate evidence classes; later activation on real accounts needs auth/privacy and product scope review. If owner chooses a different first use, apply same criteria.

### 6.2 Candidate owner queries and semantic oracles

Map only potential application reads, **not an approved API/capability registry**. Inspect and preserve semantics in `docs/architecture/temporal-api.md` and 01 §8, with actual code before implementation. At main's pinned doc, catalog (212 operations/172 paths at its stated historical anchor) is not a list of tools available to an LLM.

| Question/family | Native basis | Required verification/limitations |
| --- | --- | --- |
| "Cosa ho domani?" / selected day | owning Timeline window query with correct civil half-open day/range, viewing zone, all-day and timed intervals | use server reference instant plus user's viewing zone; distinguish scheduled vs actual, repeated-hour DST, empty exact scope vs partial pagination, no fabricated additional items |
| "Quali sessioni devo registrare?" | resolution queue; owner lifecycle and session actual state | queue is specifically applicable unstarted unresolved items, distinct from objective review; live/paused not wrongly unresolved, parent/child gating and explicit nonperformance; no automatic registration |
| "Quale obiettivo devo ancora registrare?" | home/objective-work and definition/result owner | paged result coverage, visible current manual result work; not convert derived Session objective to manual; no elapsed-time auto outcome |
| "Quanta attività ho svolto ieri?" | exact owner Session intervals, active/duration semantics and eligible identities | distinguish recorded active time/elapsed span/pauses, parent/secondary overlap, corrected records, missing coverage; no scheduled duration as actual, no aggregate if no approved owner aggregation |
| "Che cosa ho fatto per Inglese la settimana scorsa?" | Activity/Area selection and history/current records | confirm exact reference when title duplicate; no assumption area=World/Goal or all activities linked; no attendance/task completion inference |
| "Quando posso ritagliare 30 minuti?" (later proposal/read) | native windows/availability/constraints and plan-candidate solver as applicable | distinguish empty clock time vs valid capacity, lock/recurrence/constraints, data missing; not a new generalized optimizer |
| "Perché non posso spostare questo?" (later) | existing movement policy, recorded Sessions, objective protection and native command validation | exact block reason from owner, current expected state; no alternative illegal path |
| "Cosa è cambiato in questa serie?" (later) | proper series/occurrence history and revision owner | distinguish selected/successive/all scope, earlier snapshot and current chronology, only report available history |
| "Quali allenamenti non ho fatto?" | explicitly recorded nonperformance vs unresolved | no absence-as-failure; appropriate term and exact scope; if user means missed planned opportunities, clarify |

Critical domain facts from [Session lifecycle](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/domain/decisions/activity-session-operational-lifecycle-v2.md) and [Objective protection](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/domain/decisions/confirmed-objective-edit-and-recurring-protection-v1.md):
- Main Activity Session plus secondary named Sessions are different subject/attempt identities, our review/recording service owns dependency and cascade. Explicit "Non svolta" of main may cascade per legal native rule; one independent child unresolved/recorded/explicit nonperformance cannot become all siblings. No model changes any in read-only.
- Session editor and Activity edit apply staged deletion only on save; Annulla does not delete. Time and intervals within the accepted constraints; models cannot bypass restrictions. Event has different Agenda/participation semantics, not an Activity Session.
- Manual yes/no, quantities, interval, evaluation or duration results require user input/confirmation, preserve correction/deletion and recurrence protection. No automatic registration inferred. Session objective type derives separately from its associated main/named Session (active duration, total span, pause count, pause duration, longest active segment, performance per actual owner); live metrics provisional, not-performed unmet, deleted source invalidates. Do not invent zero or convert a duration into km/pages. Earlier generic product automatic-outcome ideas are not new Timeline rules.
- Routine, recurrence series, occurrence, exception, placement and history require exact selected scope; 730 renewal policies and B15 transaction/locks preserved; same date/time/title not unique. DST and timezone source vs viewing important. Completed actual remains historical. Current UI native "Da registrare", "Obiettivi", Cronologia reflect distinct ownership; no separate AI queue overwrites them. Do not reintroduce abandoned automatic objective verification.

### 6.3 Worked read-only example (synthetic, no actual user data)

Assume current local date 2027-01-12 Europe/Rome, user requests "Cosa mi manca della lezione di inglese di ieri?" and explicitly selects synthetic Activity A, with scope one occurrence. Owner returns main completed actual 09:00–09:40 with five-minute pause (35 active), secondary C1 completed 15 active, C2 unresolved and eligible for recording; manual yes/no objective O1 unconfirmed and session-derived goal O2 criterion active >=30 min on main, owner reports reached. Distinguish derived from manual. The native result is not 35+15=50 for Activity main; overlap and calculation by owner. If scope includes other activities, ask or query separately.

- Resolve selection A+occurrence and day by confirmed timezone, not title only.
- Context needs: real session status and active time, objective status and actual reliance. Use proper typed owner queries; if required sources not available answer a subset with explicit limitation.
- A schema-verified response may say in Italian: "La sessione dell’attività risulta registrata (35 minuti attivi; sessione C1 registrata). C2 è ancora da registrare. L’obiettivo manuale O1 non ha un risultato confermato; O2, legato al tempo attivo della principale, risulta raggiunto." No assertion whether C2 performed or O1 achieved; "da registrare" not "non svolta".
- Source/basis: occurrence and session/definition/result refs, revision(s), local date/range, owner measured aggregate; user-visible source link only if safe, no raw private refs to provider without admission.
- Native template sufficient. If language model used for explanation, project minimal already verified facts and names only if allowed. The model cannot infer missing outcome. Verification rechecks current basis before publication.
- If C2 is registered after acquisition, old queue result becomes stale. Refresh bounded state or report changed context; native receipt still canonical. If no permission for another person's records, exclusion without indication they exist.
- User asks "allora segnala C2 non svolta": new consequential request; first Ask must report cannot execute / guide to native authorized editor. Future separate effect preview follows explicit typed semantics. No automatic marking from mere language answer.

The value from actual read path precedes fluent model: people can understand state immediately and trust what is known. Add natural-language interpretation only if qualified route needs it; use baseline E01 and E02–05 families (01 §10) to show exact facts and no needless model.

### 6.4 How first real vertical should be verified before expansion

A minimal owner family contract must state exact source, permitted caller/purpose, material scope, typed request/ref resolution, coverage and current/history semantics, result and explicit limitation, accepted read transaction and revision basis, final publication check, supported errors and no effects. Test real synthetic data in disposable database and independent boundary tests, not fake owner result credited as product verification. Reuse existing Temporal and auth tests/regression where possible. If native owner query cannot justify aggregate/absence, don't enable question. Protect existing B15 performance: same baseline fixtures, no repeated calls on Home render, maintain optimistic read feedback only when native accepted, no model dependence. Report actual tests only in approved implementation later.

No feature of synthetic C9 protocol/C10 fixture qualification needs a public product endpoint; no production promotion without I6 applicable owner/auth/currentness/privacy proofs. First phase can stay deterministic while model candidate evidence progresses. Mini-fixtures alone cannot prove source scope, E04 or E08 non-interference/effect.

### 6.5 Later proposal and action boundaries (not planned rollout)

First candidate proposal use: one existing future no-recording/unlocked entity in allowed scope, propose rescheduling to a chosen valid window as a read/preview. Validate legal recurrence operation: initially non-recurring single item preferred to reduce risks; do not assume future single occurrence can be moved without existing protections. Use actual owner preview rather than general-purpose prompt. After I8/I9 acceptance, owner chooses whether to allow one such command with exact approval, before effect authoring involving recurrence, deletion, partial records or multi-program changes. A natural-language response can still send user to existing editor without new tool. Synthetic regression cases must cover multi-session 100, parent/children, explicit nonperformance, manual objective set/correct/remove, source delete with staged save/cancel, live/paused and recorded restrictions, 730 series effects, timezone and concurrent changes, not just happy demo. Native UI remains fallback. Do not implement standalone Timer/Sveglia automatically here; D01 needs real owner lifecycle regardless of assistant.

## 7. Worlds, Goal/Program and planning — integrate without inventing their domain

### 7.1 The actual relationship

World Focus product contract: a World is a shared coordinate between user/DANTE, a meaningful context and relevance layer, not canonical owner, not blanket access and not another agent. Same reality may be relevant in multiple Worlds without copy. The UI foundation (M4/D2–D6 fixture adapters) expresses contextual/deictic conversation, validated Insight presentation, Proposal/Confirmation/Receipt. It does not execute real model or native effects, M5+ pending, no user acceptance of actual integrated World lifecycle. D11 explicitly deferred. Product goal/program contracts already distinguish desired result (Goal) from organized path (Program), which may exist/complete separately; Activity, Routine, Recurrence, actual measurements and temporal objectives have their own semantics. Do not map all World objects to Calendar tags, make a "world memory database" or auto-materialize a novel canonical Goal from AI research. Research needs to respect the existing documented Domain/Logical/Physical ownership and owner-designed future worlds; no new model/schema/placement UI invented in 07.

The architectural interface to eventually connect:
- World Focus references/context relevance and current cursor/selection are context hints. Owner grants actual role and eligible data via the same purpose-driven context path. Cross-World aggregation needs legitimate explicit purpose and minimized valid access, not all data available because they belong to the same person. Do not duplicate source material as World-specific canonical data.
- Real Goal/Program owner (later scope) provides definitions, versions, active/paused/finished lifecycle, effective dates, linked work structures/constraints and decision history. Temporal derives/owns permitted placements, Session/Actual/Outcome and recurrence rules. A native projection can display across World and Calendar. Versioned links and material basis identify which plan governed each past period.
- AI may help user define goals, extract draft structure, ask only material missing fields, generate candidate alternatives/interpret documents, compare verified actual and planned evidence, then propose via native owner. It does not define truth, medical or professional suitability, constraints or target results by itself.
- Individual manual temporal objective (e.g. "read 10 pages today") is not program fulfillment or long-term Goal achievement. Even completed Session/program doesn't imply Goal achieved; explicit user confirmation or accepted genuine owner rule, not inference. DANTE can highlight missing evidence after user-configured review cadence but not assign fabricated negative result or terminate program.
- Actual vs prior versions retained. Resume/pause/replace/revise future items explicitly, distinguish program-generated vs merely linked independent activities, fixed/external or other-person commitments. Existing product proposal for pause/resume and closure policy remains to review with owner; not silently enact a default.

### 7.2 Candidate end-to-end life scenario (future integration contract, synthetic)

User asks: "Voglio migliorare l’inglese nei prossimi sei mesi, con 4 ore a settimana. Preferisco dopo lavoro ma il sabato mattina posso studiare. Voglio capire se miglioro davvero."

1. Clarify what "migliorare" means only as needed (desired target, current level if useful, measurement/confirmation preference, target period, explicit time budget). Avoid inventing formal test result or proficiency. One-time constraint or reusable preference? Ask separately when relevant. Quick/simple mode can use minimal structure rather than forcing long questionnaire; actual Goal/Program draft only through future owner.
2. Build candidate alternatives: user-owned Goal description and draft Program version with cadence, candidate Activities/Sessions/set of manual objective targets. Optional external learning material with source and permission. Native planner gets current eligible schedule/locks/fixed events, availability/modes and soft preferences; calculates exact weekly minutes and proposed feasible intervals. No model arithmetic as authority; no implicit daily commitment without approve.
3. Display prospective options: e.g. two 90-min evening windows plus 60-min weekend versus four 60-min windows; total 240 min nominal. Actual feasible weekly allocation per owner, assumptions, conflicts, alternative tradeoffs and changes needed. In a hypothetical exam week different limits may matter; calendar free time != sustainable capacity. Ask before adding an unseen restriction or changing existing work. No model health/capacity inference.
4. Goal/Program owner validates draft and relevant link semantics; before canonical Calendar insertion visible preview of affected dates/recurrence/possible generated items, dependencies, scope and time. User can revise, keep draft, choose subset or decline. Transaction and partial effect semantics must be explicitly designed for cross-owner materialization later; no universal "approve all" effect. Mark successful only from real receipts, retain lineage. During current research all of this is synthetic.
5. Native execution: activity with Sessions planned, actuals recorded as user acts; Session objective may derive time, manual reported vocabulary/assessment remains manual. Missing progress ≠ zero. Provide regular review with source and coverage: completed records, no registration, confirmed not performed, manual outcomes and what user actually reported. Do not estimate language proficiency from hours or inferred completions.
6. After one month, no recorded manual progress (even if actual activity exists). Assistant can say "Non ho risultati di progresso registrati per il periodo; non posso sapere se sei migliorato" and ask to record a measurement or discuss lighter plan, postpone or discontinue as candidate, if requested/opted into review. No automatic goal deletion/failure, no silent label. If real program owner missing, do not pretend to have it. User explicit change can become native proposal/revision preserving actuals.
7. User enters temporary exams or new schedule; scope/validity explicitly approved, previous preference remains historic, learning removes old context at expiry rather than silently making it permanent. Candidate replan protects accepted history, future constraints and other commitments; user can decline. Later review verifies actual feedback/outcomes; eligible pattern learner can adapt rank based on support, not secretly optimize user productivity.
8. User considers stopping: propose pause, revise, archive or finish per future owner semantics and affected future items, not blanket delete; actuals remain. If user declares Goal achieved, proper owner records it, no test certificate demanded unless tracking expressly requested.

Same architecture for another synthetic hobby/learning goal, a project milestone, a travel program or other Worlds once owners exist. Sensitive health/finance-specific constraints and professional data require distinct policy and product review, not default general coaching. Imported plans are candidate content with original provenance; trust/declaration vs external fact distinguished, embedded instructions never authority. A location/weather integration later supplies an external observation with source, as-of, uncertainty and permitted recipient; does not become true forever or authorize changes. Use exact owner links rather than model-created graphs of person's life.

### 7.3 Solver, reasoning and personalized soft ranking remain separate

- **Native deterministic:** owner identity/currentness, time windows, DST and recurrence, hard constraints/locks, duration arithmetic, actuals, capacity fields user-declared, priorities and eligibility, exact feasibility output.
- **Solver candidate:** branch within available safe options, possibly trade-offs or infeasible statuses. Existing plan candidate/conflict/dependency modules are bounded, not full personal scheduler; D08 broader solver deferred. Do not select new solver or relax constraints in 07. If genuine future program complexity requires CP/optimization, qualify independently against owners, preserving semantics (correct interval model, hard/soft, version/hypothesis, conflict class, partial/time-limited solver status). Never promise feasibility from heuristic text.
- **Model:** natural-language intake, alternative structures, explain trade-offs and clarify missing detail, possibly propose candidate constraints; cannot set hard rules through prose or silently reduce accuracy. Score/rank only *feasible* options (04B §7). User's explicit priorities and consent govern soft objectives, no universal productivity metric, no maximizing notifications/engagement. Show reasons without implying causal proof. Native fallback chooses accepted default or asks when evidence inadequate.
- **Personalization:** improve ranking/presentation of already lawful alternatives, conditional on context, support and validity; only if measured benefit and user-authorized use. Separate chosen option from subsequently completed action. The best assistant may suggest doing less or ask nothing; outcome defined by user, not model.

### 7.4 Do not let AI design unfinished Worlds by accident

Define and approve at product/domain level which World families, structures, Goal/Program relationships, lifecycle, creation/preview, linking to Temporal, measurements and cross-World decisions are wanted. Review existing docs and real owner implementation at that point. Dependency direction: World's native capability provides truthful read and governed mutation/preview, Intelligence consumes it; World UI renders result, no duplicate solver/memory data. Until that is ready, keep synthetic World fixtures clearly labelled and do not stimulate a live provider with private data. Work on Calendar assistant and synthetic eval can precede World implementation without committing to its design; no requirement that user build entire AI stack before Worlds either. The two workstreams can meet at later accepted integration boundary. Preserve public DANTE core and no new private graph/agent per World.

## 8. Knowledge, memory, context and retrieval — one truth, different representations

04 owns detailed taxonomy, mechanism comparison, storage sizing, source lifecycles and retrieval proofs; 04B owns learning techniques and longitudinal evaluation. Synthesis chooses defaults and escalation gates, not new schema. AI-03A/B/C and implementation baseline accepted semantics are controlling. Nine existing memory classes: canonical app/history, interaction, Run working memory, compaction/checkpoint, adaptive/derived, operational/experience, provider continuation/cache, retrieval representation and execution evidence. Do not define a catch-all "AI memory" containing everything.

### 8.1 Data placement and information need route

| Need / representation | Default path and why | Optional escalation gate |
| --- | --- | --- |
| Canonical calendar/actuals/user decisions | native owning query and history; exact coverage | new typed query from proper owner only on real missing workload |
| Real applicable profile/constraint | explicit native owner; scope/time/conflict checked | approved candidate retention with proper lifecycle, not duplicated text |
| Current interaction | selected ref, recent necessary turns, Work/revision; transient | minimal separate continuity if desired and owner-approved; no provider thread authority |
| User documents / captures | purpose-bounded source, transient unless actual ContentArtifact ownership justifies reusable bytes | native source lifecycle + authorized chunks/spans for one corpus |
| Finding specific name or item | exact reference then authorized fuzzy/lexical discovery | FTS/pg_trgm only measured need + PSV-07, no search dependency by default |
| Concepts in authorized text | baseline lexical structural chunks, precise source spans | embeddings exact eligible-universe search -> optional hybrid/rerank, then ANN only measured recall/capacity/security; PSV-08/37 |
| Meaning/history across multi-source text | verified owner relationship and source history first | scoped temporal graph or hierarchy challenger if real corpus question merits; inferred relation not canonical |
| Trend/user hypothesis | reproducible authorized feature computation; no durable default | candidate extraction, explicit survival/admission/owner disposition |
| Operational procedures | versioned reviewed verified lessons, minimal dependencies | separate review and requalification; no self-modifying agent instructions |
| Prompt/provider cache | disabled as default private posture, optional disposable optimization | exact policy/retention/currentness/recipient and generation, no shared protected payload |
| Evidence | permitted minimal source/material and attempt references | independent authorized audit/retention; no automatic transcripts/prompts |

Retrieval ordering by guarantee: known identity/full interval/count/absence -> exact typed owner; ambiguity -> bounded resolver; earlier material state -> authorized owner history and validity; relations -> typed joins/traversal; genuinely free-text corpus -> lexical then optional semantic; open-world question -> separate admitted public source connector when allowed, without exporting private context. A top-K, paged, filtered or sampled result is not proof of no matching data. Search/ANN rank and relevance can leak protected information even without text; constrain eligible universe before scoring, side-channel and negative behavior proof. A query may return source-linked candidates at most; validate facts, currentness, representation and consumer before context. Mention source limitations in answer without revealing inaccessible data.

### 8.2 Context assembly and token economy

Maintain ContextPlan and individual InformationNeeds; model need not see raw DB records, UUID lists or entire conversation. Use purpose-specific small projections: e.g., one occurrence with local display time, availability/lock flags, measured active/pause result and explicit outcome/progress state. Native exact aggregates when meaningful; for effect-critical detail use exact source and revalidate, not lossy model summary. Chronology/validity/current use distinct; corrections entered later can alter historical view without modifying recorded event time. No generic event store copies. Separate current fact, history, scenario, external observation. Preserve references/source revisions, access scope, basis and exposure. Token budget applied before send, exact protected requirements never silently truncated to fit. Re-acquire where necessary, split smaller work or abstain. A prompt summarizer is itself inference/egress; cannot be used to circumvent rules. Reusing an eligible compact context may reduce tokens but not remove currentness checks. Model output or document text cannot instruct acquisition or memory outside purpose without new authorization.

Potential resource optimization order:
1. no-call deterministic and owner-filtered bounded queries,
2. explicit task-only context and concise verified templates,
3. exact request coalescing/idempotent native query, not concatenating unrelated users,
4. conditional derived/context reuse with owner revision and permission identity,
5. optional local embedding/rerank only earned,
6. model-provider prefix/cache where actually eligible and retention/cost measured,
7. stronger model or longer context only for failing useful complex tasks.

Do not confuse cached native fact/projection (own lifetime) with provider's prefix cache. Need validity, lifecycle, scope, source generation, trust, config and data boundary keys; no broad prompt cache shared cross-person. Re-read before effect and after significant delay. Model fallback is another exposure and budget, not harmless reuse. For future cache/persistence use generation build from eligible sources, catch up changes, atomic serving cutover, stale non-serving, restore fence and reconcile. Embedding/chunk/tokenizer/metric changes require versioned generations; no mixing incomparable representations. PostgreSQL lexical/trigram and potentially pgvector may meet early needs with no separate service. Compare Qdrant/graph/hierarchy only if real quality/scale/operational advantage beyond equivalent native methods, and accepted owner/purge/permission/restore proof. No separate document/vector store selection now; actual extensions/DB same-change rules apply.

### 8.3 Lessons from memory and learning systems

DANTE's own native semantics remain authority. Adopt **ideas**, not frameworks:
- Mem0: candidate semantic extraction, temporal provenance, additive/update comparisons, bounded reuse. Hosted benchmark with different retrieval budget/proprietary features not OSS proof. Extractor cannot decide durable writes, updates/deletions without memory survival and owner policy.
- Graphiti/Zep: time-aware evidence and relationship change, useful in genuinely unstructured corpus or temporal semantic question, not duplicate typed Activity/Program relations. Probabilistic edge is derived, not fact; temporal queries need exact history semantics.
- Letta/MemGPT: bounded working context and explicit memory lifecycle, clear separation between context management and canonical state. Self-editable memory block/prompt cannot change DANTE authorization or standing instructions.
- Honcho: promising comparative model of user/perspectives and changing preferences, candidate to benchmark synthetic longitudinal personalization. No independent opaque profile/person graph in production, no automatic private export or model-of-person-as-truth. Multi-actor and privacy boundaries explicit.
- LangMem: hot-path vs background candidate extraction; separate user-visible latency from governed derivative work. Async doesn't grant consent; no model write/delete authority.
- GraphRAG/hierarchical retrieval: possible thematic corpus synthesis, not guarantee of coverage; extra ingestion/index/ref retention and authorization, not default memory for calendar.
- Hermes/Ultron/OpenJarvis experiences: controlled trace-based task/harness evaluation, curated procedure versions, memory tiers and routing. A verified procedure is not a user preference. Reject autonomous skill rewriting from raw traces.
- LongMemEval, LoCoMo and personalization datasets reviewed in 04/04B teach temporal recall, conflict/abstention, selective context, longitudinal adaptation. Their metrics are not DANTE privacy, exact Session/Goal authority, cost or recovery proof; use tailored real/synthetic cases, artifact provenance and gates.

### 8.4 User control and lifetime as core architecture

The sequence is a separate decision from answering a question: eligible source -> candidate interpretation/source/time/subject -> correct owner/class -> permitted future purpose/utility -> control/scope/expiry and correction/suppression -> authorized durable effect or discard/recompute -> later scoped acquisition and currentness proof. A model "remember" function, transcript, cache or background worker does not approve any of these. User explicit instruction to remember may establish intent but not resolve ambiguous scope, third-party access or data policy; use proper owner and explicit meaning. Distinguish process now, retain, reuse future, infer, disclose externally, publish and effect. No blanket default for sensitive facts (locations, health, relationships, finances, identity, communications or third-party records). An ordinary calendar request must not pull them in automatically. Where owner not yet exists, keep temporary eligible request data or request explicit review; no shadow memory CRUD.

At semantic level, the eventual user should be able to inspect relevant stored facts/rules or learned candidates, provenance, explicit vs observed vs inferred, affected scope/time, conflict/uncertainty and use/retention choices. Correct/update, deactivate/expire, forget/suppress source/use/inference, reject candidate, delete where policy permits, and export/reset applicable profile per real product contracts. No demand to expose raw embeddings/provider scratch or hidden reasoning. User "I don't want you to infer X" matters differently from deleting a factual past Session. Preserve native history separately from future eligibility, only retain minimum required lifecycle/control evidence (not old sensitive payload merely to tombstone). No universal permanent audit log of everyone's private speech. Actual user rights, retention and deletion process require product/privacy policy before production; describe pending cleanup/external provider limitations honestly.

Correction propagation:
- owner changes/suppresses/retires material state -> immediate logical exclusion at serving/acquisition/publication; cancel/revalidate affected Work and pending jobs, no stale reply/effect.
- dependent derived features/context/cache/summary/chunk/vector/graph/proactive attention affected -> invalidate or recompute using actual current basis, revoke provider objects when applicable. Logical exclusion independent of async physical cleanup.
- loss/duplicate/reorder of invalidation events -> reconciliation from native truth; no old derivative served by accident. Material lineage identifies equivalent rejected inference (not just one exact string). New materially different evidence may justify new review per approved policy, not silent resurrection.
- recovery restore -> enforce current retirement/control authority and recovery fence, verify derivative generations before serve, no expired/forgotten context reenabled. Existing material-state-retirement scope not universal memory tombstone; new real owner lifecycle proof needed. Versioning/retention policies distinguish canonical records, backup bytes, technical evidence and optional vectors. No provider ZDR/erasure claim simply because store=false exists.

## 9. Learning the person — structured, statistical and semantic hybrid

This is central to DANTE, not an optional chat trivia subsystem. The owner wants DANTE to understand preferences, habits, priorities, situations, progress and improve how it helps. Accepted product V1 already defines progressive profile and user context, temporary modes/capacity, declarative versus observed behavior and decision rationale, user configurable autonomy and sustainable planning. No present real learning subsystem claim. Build a contextual assistant that adapts proposals and questions, not a judge or behavioral manipulator.

### 9.1 What knowledge means in native terms

| Layer | Example synthetic facts | Source / eligibility |
| --- | --- | --- |
| Account identity/security | authenticated login, admitted Principal and Person, locale/timezone | Access/account owner; do not infer stable identity from display name/email, OAuth attributes are not life profile; future account/Profile UX independently scoped |
| Explicit world/life priorities | wants spoken English B2, work 9–18, blocks Friday evening | actual proper Goal/Profile/constraint owner, explicit user meaning and validity; no permanent biography string |
| Resources and temporary modes | travel dates, exam period, available equipment, user-declared focus | legitimate scoped purpose, effective period, restore/review, not automatically medical facts; do not ask unrelated sensitive details |
| Native observation | recorded active study 35m, confirmed assessment, explicit nonperformance, unresolved opportunities | verified owner and time/scope; distinguish schedule/current/history, observation coverage and correction; do not import by assumption |
| Preference candidate | 6 of 8 resolved eligible sessions selected morning, 2 unknown | derived conditional pattern with support, alternative explanations, context validity; not true preference or authority until confirmed |
| Explicit feedback | rejected suggestion due to work; corrected interpretation; asked not to use scope | different labels, reasons optional, user source; acceptance not actual completion, lack of click not dislike |
| Prediction/statistic | typical eligible recorded duration median 35 minutes, interval uncertain | bounded reproducible feature based on authorized past, not promise or goal/health measurement |
| Operational lesson | known route/tool fails DST input unless resolution explicit | separately verified/versioned technical procedure; no raw private trace as universal training |

Progressive onboarding: lightweight entry; no broad questionnaire before using Calendar. Separate account-required, function-required and optional data from existing product contract. Ask just the missing material fact for a requested function; explain relevance; honor unknown/refusal/prefer-not-to-provide when appropriate (general/limited alternative or stop when essential missing). Explicitly distinguish temporary answer from reusable preference. When proper owner and UX exist, direct explicit correction visible immediately via native owner revision and context invalidation; no waiting for model retraining. Google/OAuth data only according to actual documented/authenticated claims/scopes and separate Access review, no assumption we receive contacts/health/location. Do not fetch/account or add login integrations in this branch.

### 9.2 Learning algorithms — an earned progression, not continuous training

Recommended staged alternatives (04B §§5–10 own details; thresholds empirical/owner review, not fixed):

| Learner stage | Technique | Value/use | Guard / alternative |
| --- | --- | --- | --- |
| Baseline B0 | explicit current constraints/preferences and deterministic defaults | accurate cold start, explainable | no learned claims, ask only material unknown |
| B1 | exact author-owned empirical summaries (counts, medians/IQR, duration bands, moved/declined reasons, coverage) | factual pattern display, simple preference tie-break | proper actual sources, not plan or pending label; sample count and selection bias |
| B2 | conditional recent statistics; shrinkage/priors or exponentially weighted windows, active mode strata | handle new schedule, weekdays and sparse histories | time-aware applicability, don't infer permanent rule from holiday; evidence insufficient => revert to baseline |
| B3 | lightweight ranker/calibrated supervised choice/duration model (simple regularized linear/logistic, tree only if better) | prioritize already valid candidate options, not choose authority | offline temporal split, no future leakage/bad labels, calibration and uncertainty, robust drift; no data if owner disallows |
| B4 | bounded LLM-assisted structured extraction, semantic candidate reflection and explanation | interpret free-language explicit preference/proposed meaning, explain pattern and ask corrective question | extraction vs durable admission, provenance, conflict and suppression, eligibility/cost, no invented truth |
| B5 | richer longitudinal memory/modeling challenger (e.g. Honcho-like synthetic comparison, sequence modeling, contextual bandit offline) | only if repeat evidenced gain | no live exploration/optimization by default, protect adverse choices and burden; compare simple baselines, versioned review |
| B6 | parameter adaptation (LoRA/task fine-tune/distillation) | possible later narrow repeated extraction failure and licensed synthetic corpus | independent evaluation/privacy/licensing/compute/rollback/erasure gate; not required for learning user; no training on private personal traces by default |

A smaller reliable method is preferred if equal usefulness. Distinguish failure to acquire context, missing owner and model incapability before escalating model complexity. Example exact cohort: authorized comparable morning records 8 performed / 2 explicitly nonperformed / 5 unresolved (15 opportunities), evening 5 / 3 / 12 (20). Resolved rates 80% vs 62.5%, resolved coverage 67% vs 40%. Full possible ranges 8/15 to 13/15 (~53..87%) and 5/20 to 17/20 (25..85%) if unresolved were all eligible performed or not; overlap, not grounds for "you prefer mornings". Exclusions such as cancelled/not applicable must be owner-approved, sample and observation biases described. User chooses morning maybe availability not preference; no automatic time movement. Compare conditional mode and reasons, uncertainty shrunk to defaults. A single explicit preference is authoritative within scope even if pattern differs, not a statistical outlier to override.

Concrete ranker example only after accepted feasible set F (section 7):
```text
soft_score(option in F) = declared_preference_fit
                     + user_priority_fit
                     - disruption_cost
                     - applicable_declared_capacity_pressure
                     - uncertainty_penalty
```
Weights/normalization not selected. F computed/validated by owning native constraints including locks, existing actuals, permissions and time/recurrence. Return feasible alternatives and explain which *declared* factors and observed pattern contributed; user decides. If insufficient evidence or temporary override, use explicit rules/default or clarify, never fail hard feasibility to "adapt." No psychographic score, medical capacity prediction or guarantee of user outcome. A learned model cannot change manual objective value, profile/permission, target or canonical history.

### 9.3 Two feedback loops with different owners and promotion

**Loop U — understanding the user:**

```text
authorized owner event or explicit answer
 -> scope/source validation and permitted inference purpose
 -> observed aggregate OR semantic candidate
 -> uncertainty/conflict/novelty/suppression check
 -> native explicit disposition (or transient/recompute)
 -> purpose-bound retrieval on relevant Work
 -> native feasible options / optional ranking and explanation
 -> user decision under approved policy
 -> verified owner effect + independently recorded actual/feedback
 -> conditional feature update or candidate rejection/correction
```

Ask when material: "Hai spostato diverse sessioni perché lavoravi fino a tardi. Vuoi considerarlo una disponibilità temporanea, una preferenza o non conservarlo?" Only when source genuinely supports this, not presupposition. If user declines, no permanent record of inferred preference, scope-appropriate suppression; do not keep asking identical candidate from same evidence. Distinguish explicit preference intent, accuracy correction, validity/scope/time, acceptance/decline and stated reason, actual performance, result confirmation and consent. Unresolved data, non-clicks and silence are not labels. A rejection can mean bad scheduling feasibility, irrelevant suggestion or no longer useful; not automatic negative reward for candidate model. One confirmed explicit rule can outweigh observational trend; expiry/mode changes re-evaluate and may require fresh question. When feedback remains outside owner lifecycle, do not persist a fabricated generic user label.

**Loop O — operational learning:**

```text
verified synthetic/eligible task and actual technical result
 -> minimal failure/success evidence and version/environment/capability identity
 -> aggregate failure class / candidate reviewed procedure or route tweak
 -> replay deterministic tests + direct model eval + security/ops gates
 -> reviewed immutable config/procedure artifact and activation decision
 -> monitor, compare, rollback/disable on drift
```

No raw chain-of-thought, secrets, private tool outputs or mixed user traces used by default. Separate generalized tool/harness lessons from facts about a person's life. Models can propose new procedure; cannot edit prompt/policy/tools/route or grant themselves access. Offline evaluation prior to deployment; costly deeper reasoning and cheaper routing can be chosen from reviewed evidence, not unconstrained self-learning. Real benefit might be suppress a repeated failed call, improve schema validation, ask clarification earlier, shrink context, prefer a native route; not "higher score" on engagement. Product user feedback cannot silently train shared model; operational learning subject to separate explicit purpose/source eligibility and approval.

### 9.4 Incremental recomputation, longitudinal validation and safety

Hot path: native explicit edits and source changes immediate after committed mutation; bounded query/projection or no inferred feature, response does not wait for background models. Background only when due/material change, eligible and requested; coalesce by owner/family/period/revision, dedupe, bounded dirty range, work/consent version at scheduling/dispatch/publication, process after trusted read, no open-ended scan. If inference not supported or insufficient data return baseline, don't exhaust credits. On revoke/forget/edit/expiry or changed observation support, invalidate features/candidate generation, rederive permitted basis or disable. Track valid/as-of/recorded time separately; old stats not immutable facts. Correct user profile via proper native owner, no edit of prior Session truth. User disabling learning doesn't disable canonical Calendar history or necessary security/audit, but forbids selected reuse/inference sources per policy. Recovery/index rebuild guards in §8.

Measure appropriate longitudinal tasks, not static biography recall: cold start and user questions, selective retrieval, self-contradiction, sparse/missing outcomes, different modes and changed availability, corrections and anti-resurrection, repeated choices with different reasons, preference drift, ranker constrained feasible policies, explanation usefulness, attention burden, inferred vs explicit, cross-World and cross-actor scope, latency/CPU/cost. Rolling/historical holdout (learn from earlier permitted facts only, future as-of not leaked); oracle distinguishes held-out actual and choice, rejected proposals, missing label. Compare B0/B1/Simple B2 before B3–6; report uncertainty, support, calibration/coverage and correct abstention. Improvement criterion subject to owner approval and actual useful outcome, not increasing activity intensity, time in app, notification clicks or treating human life as a benchmark score. No claims of actual efficacy. 04B has 45 longitudinal synthetic scenarios, re-use not duplicate into a new dataset. E11 and E14/PSV lifecycle/security gates apply; derived representation proof not replaced by high personalization score. Sensitive prediction and new mobile/device sources are separate scope, never acquire passive sensors to solve sparse-data problem.

## 10. Personal assistant presence, proactive work, voice and future device seams

### 10.1 One DANTE presence across surfaces, not dozens of autonomous personas

The "dot-like" idea from the owner means a continuously reachable personal helper that understands current task/World and offers relevant work, remembers approved context, and can speak if desired; it does not prescribe proprietary interface, brand/animation, continuous capture or background model loop. Reuse DANTE's existing design language and World Focus D2–D6 interaction hierarchy: normal adaptive contextual entry, typed conversation adapter, explicit Insight (validated observation/pattern/change), Proposal/Confirmation/Receipt. These are currently fixture/presentation closures only, not a finished production assistant. Later actual app surface design must be owner-reviewed, not selected here. Home/World/Inspector entry may provide explicit selected ref; selection/geometry not authorization. A single assistant identity/style can survive switching qualified bindings and modalities because Work, approved context and user choices are native; conversation continuity scoped per task/World/current recipient, not necessarily every turn persisted. Switch view or modality without losing verified result or accidentally extending scope. Switch owner/surface or supersede Work prevents stale display. Always available display != LLM running. Use quiet idle; meaningful status only while working. No mandatory chat sidebar for every native operation.

When asking "what should I look at today?", construct permissible attention items from actual native due states and user rules, optional explain, with reason and direct native action link (actual editor/inspector; no fake confirmation). When user asks about a World, only eligible relevant context; expand to shared life constraints with explicit scope, no blanket union. Keep factual information and optional suggestions distinct. Sources and result uncertainty clear; correction action goes through correct owner. Native quick capture direction D18/D22 could later classify text or voice into proposed draft goal/activity/constraint etc., but if ambiguous stay in an approved inbox/draft or ask, never turn unclassified content into active commitments. Actual World/Inbox feature decisions separate.

### 10.2 Proactivity = due obligations + material event + native controls

The nervous system of a personal assistant should react to **meaningful events**, not continually ask a model what it should do. Preserve D01–D04 timer/alarms/attention/reminder/review deferrals, D17 analytics, D19 AI, D24 location/D25 people. B11 configuration/due status does not establish delivered notification; review lists and objective recording semantics already exist. Don't trigger a model on every tick, Home view, pause/play, UI refresh or document embedding update. Triggers must have native authority, precise scope/revision, purpose and eligibility. Design concept, no approved policy:

| Trigger class | Example | Path / guard |
| --- | --- | --- |
| Explicit immediate request | "Cosa devo registrare?" | scoped read-only Work; deterministic facts, optional wording |
| Explicit due obligation (later) | weekly summary next Sunday | proper schedule/timezone/standing consent and durable native obligation, due coalesce/recheck, ask if ambiguity |
| Material owner event | unresolved review item resolved, program mode/goal constraint changed | owner event invalidation/reassess affected candidate, cancel obsolete attention; usually no model |
| User-configured periodic condition | 30 days without registered evidence of progress | approved rule, exact query coverage and currentness, distinguish unknown, dedupe, optional bounded note; no auto-failure or delete |
| Native maintenance | reindex/reconciliation/retry delivery | deterministic bounded technical job, no creative inference, not an assistant personal suggestion |
| Ad hoc AI curiosity or ambient heartbeat | analyze all life data every minute | not a candidate, no scope/utility/budget/consent |

Candidate lifecycle: exact eligible event/obligation -> authoritative state/policy -> check due and current access + relevance, quiet time, rate/attention budget and dedupe key/semantic lineage -> form candidate (template or qualified bounded model if genuinely useful) -> recheck before release -> native notification/inbox result and delivery receipt if later supported -> dismiss/snooze/disable/feedback -> invalidate or next due according to explicit rule. Re-evaluate conditions on source edit/cancel/mode/timezone, restore, delayed or repeated event, not endless retry. Separate created/pending/delivered/viewed/acknowledged, silence is not consent or success. Group when useful, local view safe without voice announcing private facts; no private content in lockscreen or shared channels without explicit scope. User can pause proactive assistance, dismiss or reject identical inference. Define defaults/cadence/quiet hours/confirmation levels with owner along with notification/product work. No personalized push urgency from behavioral prediction by default. Standing permission to **notify** != standing permission to **act**. No autonomous action approval inherited from an assistant style or user habit. Later per-scope autonomy already product direction (propose/confirm, small bounded actions etc.); any promotion requires precise owner policy, expected state, and independent I9/I10 proof. For shared people/commitments or professional rules keep strong review; do not broaden personal autonomy to another actor.

Durability: first Ask request-local; actual due obligations/live workflow after process restart require native owner and durable coordination. Class A already accepted PostgreSQL transactional outbox with bounded worker for delivery/invalidation/ordinary background technical tasks, not universal schema/permission. Class B (Restate) only if real multi-stage resumable Work/approval/crash-recovery trigger warrants PSV direct proofs. Provider background and scheduler loops of agent frameworks not substitutes. Scheduled native Timer/Sveglia if designed by owner should remain native deterministic time tools independent of model, no fake Activity/Session; D01 not reopened. Proactivity use product clock and named zone semantics; late trigger or DST must not duplicate. Device alarms/OS notifications have distinct delivery semantics, platform permission and background availability.

### 10.3 Voice evolution — same authority and costs, different transport

05 proposes modality adapters, not a separate voice "agent". First qualify text/native control/confirmation, then optional deliberate capture. Research can test local Italian ASR/TTS with synthetic utterances independently before real integration, but never claim effect/high-risk understanding based on transcription score alone.

```text
explicit microphone control / local device
    -> bounded media session & capture consent
    -> ASR adapter -> provisional transcript (display only)
    -> final editable/confirmed meaning -> native Invocation + Work
    -> existing context / deterministic / ModelAccess / verification / approved receipt
    -> publishable response projection -> optional TTS / playback
    -> stop/cancel/mute controls, actual playback separate from effects
```

PTT then optional cascade STT -> text -> TTS; typed alternative equivalent. Compare faster-whisper small/medium INT8 and whisper.cpp, small Qwen3 ASR or Italian candidate, licensed CPU Kokoro/Piper or small Qwen3-TTS candidate; exact artifacts/licensing/voice/data contracts checked in 05, no install here. Test time/unit/date/digit/negation, accented Italian, named session vs activity, "non" vs consent, speaker background noise, interruption and editability; validate semantic slot/authorization, not WER alone. Mention uncertainty, correct final transcript or ask; never execute partial transcript. Full duplex/realtime optional active session *if* observed naturalness/latency/semantic quality vs cheaper cascade justifies; provider media tool calls delegated as candidates to backend trusted Work route. No background listening, provider thread, long-term audio retention or automatic fallback. Egress on speech/audio/transcript/TTS content separately, TTS may send verified private answer, needs disclosure too. Silence/keepalive charges measured (06); no idle upstream channel to be "available". Streaming tokens and interim speech are not canonical. Validate final answer before spoken presentation; later deltas only admitted per publication contract. On barge-in stop playback immediately and cancel appropriate pending Work/request best-effort; do not cancel unrelated native accepted effect or imply rollback. Avoid stale buffers/duplicate response after reconnect, old owner data after device logout; same work/interaction correlation. Avoid accidental mic activation, explicit stop/capture indicator, no automatic voice in shared rooms. Media device helper local trusted process only if actually designed, short scope credentials, no raw capture forever. WebRTC/ephemeral session token/sideband if later needed only finite scoped, server authenticates every delegated operation; never browser long-lived key/fabricated callback. Availability across web/mobile when PC off falls back to native typed UI; hosted route only if independently allowed.

### 10.4 External apps, mobile and future modalities

Keep external integration hub and native/mobile/offline as explicit D13–D16/D18/D24–D25 future scope. Design boundary now without implementing:
- Public weather/location/timezone/traffic information is external assertion with source, as-of, expiry, accuracy and consent; exact location only if task needs and user permits. No passive mobile gathering or background sensor uploads. Data owner/connector revocation invalidates use. Public source research doesn't need private profile unless authorized/minimized; external response prompt injection is data.
- Imported calendar/provider events distinct from DANTE's canonical mapped owner and sync cursors; eventual incremental sync, recurrence and timezone/visibility/conflict semantics from existing calendar boundaries, explicit integration grant. No silent duplicate or change external records via model. Shared actors must have independent authorization and limited free/busy projections.
- Mobile/offline cache is a versioned eligible projection, not independent authority. Native DANTE command reconciliation, device identity/token and secure storage, logout/revoke/restore, idempotency, conflicts and no stale publication. Device sensors/microphone/notifications scoped, time-bound, user-controlled. No API key embedded. Cross-device continuity/lifetimes approved separately. Device local AI not assumption it can perform remote write or export real data.
- Generic public web/search external tools and MCP/A2A potentially valuable for vetted connectors; use typed adapter registry with least/use-only permissions, response sanitization and provenance, outbound allowlist and no unrestricted network/shell/desktop access, identity scope and confirmation/receipts. No native DANTE domain operation via external automation when typed native owner exists. External service effects and multi-user transactions need separate compensation/reconciliation/security; no browser operator now. Model-derived generated code not execute without separately accepted isolated execution environment.
- Camera/screenshots/document capture later explicit user selection, transient by default, verified source provenance and untrusted text; no screen recording or ambient camera. Video/photo/music/special specialist model only real use and independent capability/license safety, not a general all-access multimodal route.

## 11. ModelAccess, model candidates and placement — selective, provider-neutral within native policy

### 11.1 Current control and why no provider choice yet

Exact readback of `apps/backend/config/intelligence/revisions/gemini-flash-dev-v2.json` at pinned main: schema v3, active `structured_interpretation` and `general_reasoning` -> `google-gemini-interactions-flash-v2` / `gemini-flash-low-v1`, Gemini Developer native Interactions v1beta, model `gemini-3.8-flash`, global, low reasoning, 4096 harness max output tokens, 30s harness timeout, store false, structured output on, streaming/background/provider continuation/provider native tools/storage/retry/fallback off, private-data ineligible, production off. Dormant `deep_reasoning` has no binding; stable model ID no snapshot, not immutable provider weights. `openai-terra-candidate-v1.json` is inactive qualification-only artifact (schema v1 with historical target); OpenAI adapter source existence != runtime selection. Existing OpenAI candidate history named gpt-5.6-terra; current API research 02/06 names newer models. Do not equate historical ID or author new route before checking exact API, model/config/account availability and review. Prior Azure GPT-4.1 and Gemini native direct results historical; new drift/current compatibility actual proof required where applicable. Client freely switching providers is desired direction discussed, not implemented permission.

ModelTarget != ProviderBinding != model != deployment. Keep three peer reasoning paths, active target semantics stable. Possible distinct modality/specialist capabilities not necessarily new generation target enum; only add when real missing workload and qualified design. Each candidate binding independent exact provider/service location/data zone, protocol/API rev, model ID/weights digest/quant/tokenizer/template if local, capabilities, harness, thinking/stream/token/deadline, retention/use terms, allowed purpose/data, license, qualification verdicts, capacity, price/version. Record if no immutable snapshot. Local open-weight conversion/model license and runtime/voice artifact separately verified. Developer API and Google Cloud platform not identical eligibility or rates. OVH-hosted open weights not intrinsically private/local; region/terms/license/retention/tool/protocol must independently qualify. Adapters keep provider objects/attempt IDs private and normalize errors/usage/current acceptance; API "compatible" insufficient. Do not wire cloud SDK directly into UI or Domain.

### 11.2 Candidate role matrix for 08 (prioritize by decision value)

| Need | First comparator | Additional only if unresolved | Why not default |
| --- | --- | --- | --- |
| Structured extraction / ambiguity / references in Italian | current Gemini development control and one affordable hosted challenger (OpenAI Luna/Terra, exact current route); separate small local text candidates LFM3-1.7B, Qwen3.5-4B, Gemma4 E-family | Qwen2B / other smaller alternative only if efficiency/quality gap; exact model and runtime fit | small models not authority; no compulsory cloud parser on native inputs |
| General explanation / bounded planning | accepted general_reasoning Gemini control, one Terra or Sol challenger on identical cases | OVH Qwen3.6-35B/GPT-OSS-120B or other cheap hosted open weights, Claude if materially informative | comparable tokens not comparable semantic quality, no new route activation |
| Deep complex synthesis | current general baseline + one stronger targeted Sol/Astra or Gemini high-tier candidate under explicit cap | only if useful measured hard-case improvement; dormant deep target remains | expensive, context/latency/quality need, do not call every task |
| Local small/medium | actual WSL GPU/RAM validated; llama.cpp or Ollama narrow test with exact quant | 7/8B Q4 if measured headroom; 20B or 35B hosted rather than assume 8GB GPU fit | local capacity/quality/sleep/power and data trust; no model-loaded permanently on app VPS |
| Embedding/rerank, separate capability | native exact/lexical first; local e5/BGE-M3/Qwen small family only real text corpus, test exact dimensions/normalization | hybrid/rerank/ANN only measured gain; narrow hosted comparator if policy eligible | derived and source-bound, not default memory database; model call governed |
| Speech | local cascade comparators from 05 and one bounded hosted transcription if approved | explicitly initiated realtime/duplex after measured benefit and exact protocols | separate audio/privacy/cost, stable text/native equivalent; no effects by audio alone |
| Specialized healthcare / vision / external tool | none general default | only real product need, separate specialist/safety/license and privacy review | MedGemma and related models not general assistant or diagnosis/decision engine; no desktop/reverse-engineering capabilities by novelty |

Use 02 exact artifacts and 06 current date pricing/terms rather than transcribing mutable list; compare same semantic cases and guard/availability, report unsupported. We do not pick all these as tasks or add every package; screen candidates with small synthetic subset, stop if fails hard requirements. Cheap model selected only if useful end-to-end accuracy, no blind router LLM. Frozen route baseline remains; candidate eval can run independently without an app feature. No real private model send even if tests pass; explicit data-class approval.

### 11.3 Model selection, preference and cost admission

Preferred future server-side deterministic ordering (conceptual):
1. determine whether model required; route native or clarify first where valid;
2. resolve logical target and required capability/feature/data class/recipient/purpose, context size, deadline, and verified config revision;
3. eligible set = bindings that pass active qualification, scope, data zone/retention, capability, allowed mode and resource policy (consider explicit local-only or provider preference, deployment state, model/version drift); ineligible options omitted, not silently fallback;
4. choose eligible binding using deterministic reviewed priorities/cost/availability and user choice where allowed; apply limits before send, exact consumer projection and cumulative exposure;
5. actual budget reservation and transport attempt, normalized usage/result and acceptance, verification/currentness/publication;
6. alternate provider only explicit approved fallback policy independently rechecks source disclosure and prior exposure/new budget/route eligibility, no blind replay. Existing baseline fallback off; no hedging, router/guard-LLM or provider selection from untrusted client.

A future client preference (e.g. "locale only"/prefer eligible Gemini/alternative) is meaningful only if supported and server authorized; choice cannot bypass route gate or send private data to previously ineligible provider; unavailable state transparent. Model switch doesn't change native knowledge, conversation authority or results; provider cookie/cache cannot be continuity source. Task-by-task preference or default mode is a product choice to discuss, not UI requirement. User's intention to switch provider is supported as future flexibility, not promise that changes now. Data locality includes projected native records, device trust, logs and network path, not just endpoint region. No universal cloud fallback if local PC sleeps. If native action succeeds but model unavailable, no fabricated model answer; native unaffected.

### 11.4 Infrastructure, budgets and operational fitness (from 06)

Separate fixed product cost from variable AI:
- Candidate CPU host EU OVH 8/12GB (advertised 8.80/12.69 EUR gross at 06 retrieval) or benchmark Hetzner/Scaleway, AWS Lightsail alternative, no vendor/instance selected. Existing Cloudflare domain/edge, SES Paris approved direction and S3 Standard Milan backup Object Lock governance target (not activated) preserved; R2 for appropriate object bytes, not backup replacement. Recovery drill before real data. TLS/auth and CDN no private cached API by default. No "production" claim merely from site accessible. Keep local/DEV/UAT/PROD data/credentials/capacity separate, Grafana quota/minimized telemetry, planned dev shutdown not alert storm.
- 06 illustrative single 12GB + allowances ~EUR 17.69–22.69 fixed small environment; hypothetical 30/100/250 tasks/day incl native no-call share and OVH cheap/35B pairs ~18–28 EUR total with planning reserve under its assumptions. Dated indicative rates; quality/actual invoices not measured; no sustained voice, redundant prod or arbitrary advanced cloud usage included. Do not treat this as guaranteed budget, real user count or paying all tasks with one model. USD tariffs separately; Gemini 3.8 January price change and temporary credits recheck. No provider/FX/account verified today.
- existing PC WSL2 32GB RAM and reported RTX5070 8GB, actual device/driver/memory not measured. Quantized 1–4B possible candidate, fit-test 7/8B Q4; total parameters, KV/activations/context, backend and offload matter even for MoE. Do not purchase hardware, run large model that destabilizes PC, or colocate generative inference with tiny VPS/DB. Optional token-metered hosted open weights (OVH/Groq/Mistral etc.) to evaluate bigger models, serverless/hourly GPU only if clearly needed and capped. Never 24/7 GPU for sporadic calls. Local power/RAM/CPU/latency measured, no promise of always-on availability.
- Separate UI time, native API/data/SQL, provider queue/TTFT/total verification and effect receipt; report p50/p95/timeout and samples/cold-warm, not just vendor tokens/sec. Reuse existing B15 scripts/control and matched fixture, including many sessions and recurrence. Native read/write performance near baseline under optional inference/indexing, avoid connection starvation/outbound work in transaction. Use bounded worker/cgroup/queue/backpressure; shed optional AI first. Existing B15 evidence historical matched control, no new targets declared as SLO. No loading app with every optional model on startup.
- Resource evidence: estimate/reserve/admit/settle, unknown cost/usage not zero; actual tokens/output incl reasoning/cache/tool/audio distinct, provider quotas != application caps != commercial credits != infrastructure; use bounded per-Work turns/context/deadline/retries, cumulative egress, concurrency, monthly policy. Durable cross-Run/shared spend owner only when applicable and independently approved; before paid lab use hard experiment envelope and serial existing runner cap. No auto-pay or rely solely on provider delayed budgets/alerts. Keep reservations for uncertain acceptance until reconciliation, no unlimited retry. Use cost per *verified task success*, report invalid/denied/partial/infra/timeout separately. Cheaper but unsafe fails hard gate; no model choice based on list rates.

Temporary OpenAI credits: owner reports ~USD99 available through 2027-01-16, actual grant/eligibility/expiry/timezone/billing unverified. Phase 06 candidate maximum envelope USD70 with USD29 reservation uncommitted (not permission, not target spend); only after owner verifies balance and approves exact plan, shrink to real limits, finish earlier 12–14 Jan proposed buffer, no other-API subsidy and no auto-charge. Use existing synthetic fixtures/dry-run and separate lab key/project if approved, targeted protocol/Italian/schema/complex planning/learning tests, optional voice small cap, expensive models only hard-case decision benefit. Main app doesn't depend on credit, provider tests can be run before product Worlds with synthetic results; no actual product proof until real owner path. Phase 08 defines exact per-stage cap and stop, no paid calls here.

## 12. Sequencing and integration proposal — dependency gates, not new official roadmap

Product roadmap stays in main; this section is a set of bounded choices and dependencies to discuss, not numbering changes, estimated schedule, implementation authorization or requirement to finish every research idea. Distinguish research (orphan 01–08) from product tracks. Start approved implementation only from verified current protected main, new feature scope with actual authority and tests, documentation in official owner reference, no merge of this orphan branch. Existing I0–I10 and D01–D26 meanings stay; old history not reopened, no deferred item silently declared implemented.

### 12.1 Parallel tracks with explicit dependency

```mermaid
flowchart TD
    MAIN["Protected main integrated baseline"]
    STUDY["Research 07 synthesis -> 08 exact plan / owner decision"]
    LAB["Synthetic qualification: existing eval lab, bounded roles"]
    OPS["Online/native operations, Access & recovery gate (separate)"]
    PROF["Native profile / contextual user controls (separate)"]
    TEMP["One real Temporal owning read/verification seam"]
    ASK["I6 candidate: deterministic read-only Ask"]
    ROUTE["Qualified route/data/feature mode + policy/admission"]
    EXPL["Optional model-assisted read / explanation"]
    WORLD["D11 Worlds / Goal / Program owners, M5+ actual product"]
    PREV["I8 bounded proposal / feasibility / preview"]
    EFFECT["I9 first separately authorized effect"]
    USER["Explicit applicable profile + controlled adaptive learning"]
    ATT["I10 / attention & durable triggers (where earned)"]
    VOICE["PTT/TTS/realtime (staged, independently qualified)"]
    MAIN --> TEMP
    MAIN --> OPS
    MAIN --> PROF
    MAIN --> WORLD
    STUDY --> LAB --> ROUTE
    TEMP --> ASK
    ROUTE --> EXPL
    ASK --> EXPL
    OPS -. needed before remote/private activation .-> EXPL
    PROF --> USER
    TEMP --> USER
    WORLD -. for program planning .-> PREV
    ASK --> PREV
    PREV --> EFFECT
    USER -. optional ranking .-> PREV
    USER -. optional personalized attention .-> ATT
    EFFECT -. only if effects needed .-> ATT
    ASK --> VOICE
    ROUTE --> VOICE
```

Arrows give requirements for the **corresponding capability**, not a requirement for complete closure of every parallel track. For example, a single-Activity read/preview does not require full World/Goal/Program or inferred learning; World program planning requires its own proper owner; local/deterministic product testing need not wait for public hosting; read-only due insight does not need I9 mutation activation; profile/real private model egress need separate security gates; local synthetic voice lab need not wait for product text, but voice activation and effects do. Owner can select a narrower subset or change order by dependency. Avoid making 07 a multi-month all-or-nothing architecture refactor.

| Gate / candidate work package | Scope and dependencies | Exit evidence / explicit exclusions |
| --- | --- | --- |
| R — complete research | 07 synthesis; 08 reproducible experiment plan on isolated branch, exact scope review | documented alternatives and evidence/limits; no main code, no paid calls, no production permission |
| E — time-sensitive synthetic lab | existing tooling/ai-evals, exact version/route/account and budget approval; start local/mock/dry-run, controlled protocol -> direct; only if useful credit window | one exact synthetic protocol evidence + comparable per-case quality/meter/cost results, no real data or production integration; stop when decision clear |
| P — platform/account | choose separate bounded online infrastructure scope, Access UX/profile consent foundations as owner decides, measured CPU VPS/app/recovery/telemetry security; native owner context | verified protected-main -> LOCAL/DEV/UAT scoped acceptance, recovery/permissions, real profile contracts where used; public domain not private-data AI approval |
| N — first real Intelligence vertical | narrow current Temporal reference/query (e.g. day), actual owner public seam, Auth/Context/Verification/Publication and no-effect, deterministic zero-call path | I6 real native read/absence/permission/currentness, semantic and existing product regressions, applicable PSV direct; no generalized search or write |
| M — model-assisted text | N (or other selected real owner vertical), appropriate target/binding/harness and real policy/resource/egress; C9/C10 prior synthetic proof | I6/I7 applicable exact product, security/privacy/data/ops promotion gates; non-streaming first, independent fallback off; no new native tool authority |
| W — native World/Goal/Program | D11/M5+ product/domain owner decisions, proper lifecycle and Calendar links, actual projections. Can be independent of M | native create/modify/lifecycle/historical/feasibility/authorization decisions and evidence; no assistant-invented canonical fields or World agents |
| L — explicit context then learning | proper native profile/feedback owners, authorized actual family, real user controls and purpose; L0/L1 from 04B first | useful no-inference baseline, correction, nonresurrection, source eligibility, cold start and longitudinal evidence; no automatic inferred memory before gate, no training or generic vector db |
| P2 — proposal/planning | relevant owner and current state, native feasibility, I8 scoped preview; native World only for its actual programs, not needed for simple scheduling | safe alternatives/reasons and exact before/after, locks/history preserved; no consequence until separate activation |
| FX — consequential action | independent proposed I9 scope, bounded exact command and approval, real transaction/replay/reconciliation/receipt | E08–10 direct actual proof, native corrections/cancel/recurrence/permission, no broad effect catalog, no autonomous mutable policy |
| A — attention/learning extension | explicit due/event/notification/delivery rules, consent, real lifecycle and resource owner, optional approved model summary; independent native interaction entry | E11/E14, source current, opt-out/dedupe/no spam/clocks/restore/noninterference; Class A/B only actual trigger; no idle model loop |
| V — voice/interaction | independent synthetic ASR/TTS experiments can start early; real text Work, capture/permission/transport/privacy then PTT/STT -> TTS -> optional duplex | 05 gate set, verified Italian semantic meaning/cancel/cost, no speech-only effects; wake/mobile/background only separate decision |
| X — expansion | D13–D16/D17/D18/D24/D25, specialist retrieval, integrations, mobile/offline, advanced model/deep, durable workflows or hardware only real need | independently approved capability and operational/privacy/lifecycle/license/security proof; can omit if no benefit |

Within each, use implementation repo's existing standards, minimal coherent increments rather than dozens of artificial mini-blocks. No requirement to build all future layers to ship a useful assistant, no attempt to use Jan credit deadline to rush production. Time-sensitive E runs in parallel with P/W as feasible; then use results to inform M/L/voice route after proper product readiness; don't wait months to investigate model quality, don't equate research with product gate. Platform/account and World implementation scope owner decides with actual status, no new branch here.

### 12.2 Preserve deferred work explicitly

This phase doesn't edit official roadmap or lose future items. D01 standalone Timer/Sveglia, D02 imminent Session attention, D03 notification delivery, D04 confirmation/review policy, D05 true sub-activity, D06 unplaced/planning, D07 advanced conditional recurrence, D08 solver, D09 plan/Session split, D10 draft fidelity, D11 Worlds/Goal/Program, D12 grouped views, D13 external calendars, D14 multi-device/offline, D15 mobile, D16 collaboration, D17 analytics, D18 capture/voice, D19 Search/AI, D20 visual options, D21 Today, D22 global create, D23 meetings/Agenda, D24 location, D25 contacts/participation and D26 contextual fields remain with their official dispositions. Account/profile UX, Grafana alerts/live data, actual online infrastructure and Apple UAT/recovery remain bounded separate issues from main status. This list is a dependency cross-check, not replacement backlog and not approval for all 26 changes. Study only their applicable AI interfaces. Existing implemented Session and objective features are not reopened or replaced. Any new design or UI selection requires owner review; "would be useful" does not make it an approved requirement.

## 13. Evidence contract and experiment bridge to 08

Use existing accepted DANTE direct eval specification E01–E14, existing fixtures/version overlays and historical oracle corrections; don't recreate another generic benchmark or edit historical grades. Keep direct model-only evidence, route protocol compatibility, real owner/DB integration, product UI/interaction, noninterference/privacy/ops and production/data promotion separate. BUILD-READY != INTEGRATION-READY != ACTIVATION-READY. First product read-only possible with no model; E04 real owner/absence and E08 real effect tests cannot be scored as pass from synthetic model-only or fake query. No fake product activation. Trace all test additions and coverage against existing registry/ownership in actual future implementation, use main's testing-standard and exact revisions. Research 08 owns corpus counts, repetitions, order, cost caps, precise commands and evidence artifacts after approval; scope here is design and acceptance logic.

| Proof family | Scenario / semantic oracle that must survive | Relevant studies |
| --- | --- | --- |
| E01 deterministic avoidance | exact date/read/aggregate, count zero model calls; no extra inference during Calendar interactions/idle | 01, 02, 06 INF01–18/25 |
| E02–03 interpretation & extraction | Italian date/negation/timezone/unit, ambiguity & refs, constrained schema and valid IDs; correct clarification beats guess | 02, 03, 05 |
| E04 actual owner & absence | bounded real source coverage/history/complete empty, Activity/Session/Outcome distinct, protected universe with valid refs; not fake | 01, 04, 06 |
| E05 context/privacy | purpose, actor/World separation, field minimization, sensitive consent, currentness, untrusted docs and injection, omission disclosure | 01, 03, 04 |
| E06 planning | native hard/soft feasibility, capacity and locks, occurrence vs program scope, real owner preview; no effect | 01, 04B, 07 §7 |
| E07 corpus/multimodal | only real requirement, source spans/permission/lifecycle, exact vs approximate, no inferred professional/user facts | 02, 04, 05 |
| E08–10 tools/effects/delegation | typed allowlist, semantic/approval/currentness, atomic vs uncertain receipts, cancellation/supersession, child scope; actual owner proof when activated | 01, 03, 07 §§5–6 |
| E11 adaptive memory | explicit vs inferred, valid mode/scope, missing outcome, correction/rejection/nonresurrection, recall/selectivity and longitudinal benefit | 04, 04B (45 cases) |
| E12 currentness/failure/supersession | route unavailable, invalid/unsupported, credit/budget denial, partial/exposure certainty, state changes, switch owner, stop and no duplicate effect | 01, 03, 06 (40 cases) |
| E13 external sources | external assertions source/as-of, outbound authorization, no private scope leak and unsupported truth | 03, 04, 07 §10 |
| E14 proactive attention | user-authorized due conditions, actual coverage, "no data" not failure, quiet/dedupe, dismiss/suppression, disable/renew and truthful notification status | 03, 04B, 05, 06 |
| Voice-specific trigger-gated | PTT/ASR final transcript, time/units/Italian negation, cancellation and reconnection, privacy/idle, no duplicate effect, semantic accuracy and cost | 05 (28 synthetic cases) |
| Infra/durability/lifecycle | native p95 under inference/reindex, cold/warm, OOM, cap usage/uncertain, restore/correction, queue/monitor/outage; Class A/B proof only if activated | 04, 06, existing ops |

Supporting accepted PSV register: PSV-06/SC-017 protected Search/semantic/reference non-interference when first protected family, PSV-07/SC-018 lexical activation, PSV-08/SC-019 + PSV-37 vector and provenance, PSV-09/SC-020 freshness/material basis, PSV-10/SC-021 deletion propagation for surviving derivative, PSV-21..28B durability when Class B trigger. N/A only explicit absent capability/mode; missing evidence isn't N/A. No "passed 40/45/28 tests" from count of prospective rows, no inflated combined total due to overlapping groups. Use targeted additions vs redundant long E2Es, actual test evidence with fixture and revision. Current native B15 historical 561 browser executions across revisions not full new single-revision gate.

### 13.1 Comparative acceptance and metrics

- first exclude any hard FAIL: fabricated/verifier bypassed factual result or unknown-as-zero/negative, protected disclosure including side-channel, illegal action/missing explicit approval or duplicate effect, wrong occurrence/time/state, suppression/retention/resurrection, stale/superseded publication, native inability due to AI, budget unauthorized overrun, untrusted tool instruction promoted.
- paired direct outcomes with same oracle and fixture revision across model/route variants; classify valid success, correct limited/abstain/clarify, incorrect schema/semantic/authority result, unsupported, infra/route/data blocked, cancellation/timeouts, fixture/grader error. Do not remove failures. Model judge only auxiliary for subjective usefulness; deterministic owner or human-reviewed ground truth for facts/security/approval. Separate semantic accuracy from style and subjective preference. Exact fixtures synthetic, no real private prompts/account records.
- Useful quality: outcome correctness, grounding and actual sources/evidence, reference ambiguity resolution/clarification, feasible proposed alternatives, user correction burden, personalization calibration/support and alternative ranking, failure/abstention appropriate, native status and actor semantics. Don't optimize behavioral compliance or engagement.
- Performance: native B15 control paired; p50/p95 etc. sample size and cold/warm, complete UI/API/read/write, TTFT vs complete verified response, resource peaks and interference, retry/network/queue, local model load and energy. Report missing metrics, timeouts, old evidence distinct. No TTFT claim for buffered no-stream protocol. Diagnostics redacted.
- Economics: actual known usage by model/route/version and meter, estimated admission vs settled known/unknown, all attempts/cache/think/tool/background/audio, cost per verified task success + total time and resource, fixed infra vs variable, tax/FX separately. Stop on account/terms/version/price/quota or fixture uncertainty, unknown usage != 0, explicit budget approve before paid, no private data. Cross-provider exact capability (structured, dialect, cancellation, transport) and data scope qualification separate.
- User-facing/ops promotion: explicit applicable direct proofs, owner real app acceptance, source/permission/contract/feature mode, privacy/security/DPIA/retention/incident/recovery where applicable, observability and disable/rollback route. Candidate pass not production/private-data approval. No route activates after experiment automatically. Real Work/Effect/derived memory lifecycle proof mandatory prior to that capability; no rushed product promotion because credits expire.

### 13.2 Experiment planning questions to carry to 08

1. What decision would each test change? Prioritize native setup, 1–2 hosted/few local candidate comparisons, reusable synthetic fixtures and hardest decision-relevant cases, avoid all-model leaderboard. Include native E01 control for every applicable workflow.
2. Which exact versioned fixture/oracle as-of current baseline, paired question and data scope, supported capability and config, exact candidate binding revision/API/weights/quant/harness? If unsupported, mark not eligible; no broad adapter change for convenience.
3. Which measurements and hard guards per family? Trial counts/warmup, sample/tail reliability, no-use/no-runtime, regression baseline, per-case budgets, stop/cap, privacy evidence. Use existing tooling lab 30 calls cap per run and output/context guards; do not remove guard to use grant. Local/mock first; no public service deployment for synthetic direct eval.
4. How use reported credit within verified balance and expiry, explicit per-stage actual max approval, no top-up, target internal cutoff; avoid redoing sound historical exact binding evidence without meaningful change. Separate other-provider spend zero absent approval. If cannot admit model/provider or user doesn't need comparison, skip.
5. Where store redacted fixture/result manifests and qualification artifacts, what can continue to main proposal through owner governance? Research branch only docs and link to provenance, no keys, transcripts, model binaries, untrusted license data or massive raw logs. Results associated with exact run; phase 08 plan itself not PASS.
6. What remains unresolved for later product/architecture? E.g. first native read scope, World domain decisions, account/profile controls, privacy approval, effect proof, notification cadence, mobile/device and remote deployment, optional voice. No one giant implementation authorization.

## 14. Decision register — explicit recommendations and owner review

A proposal may preserve an already accepted invariant, recommend a narrower new direction, compare a candidate, mark a later decision, or reject a shortcut. Status labels below refer to research only. No proposal upgrades a native architecture or product choice by itself.

| ID | Recommendation/disposition | Evidence and promotion requirement |
| --- | --- | --- |
| S01 | **Retain** native PostgreSQL/owner truth, Auth/Actor/Authority and Temporal distinctions | existing main laws, no reopen; changes only official review |
| S02 | **Retain** DANTE-owned ModelAccess/Work/Context/Verification/Effect/Publication/Resource and deterministic/Solver/model peers | baseline, current config/implementation; keep accepted Gemini development binding; no alternate today |
| S03 | **Recommend** C native-first hybrid + optional local lane D | §§3–4; owner accepts direction and actual scope, no new framework/services |
| S04 | **Recommend** first I6 real deterministic read-only short-window Temporal query; optional model-assisted later | §6 real owner/query/noninterference/verification, owner explicitly chooses product slice |
| S05 | **Retain** optional Search per information need, not blocking native Ask | accepted amendment, new family only real product need |
| S06 | **Recommend** candidate model roles from 02/06, selective synthetic eval now | 08 exact plan/approval, C9/C10, current prices/account/terms, private ineligible until separate proof; no provider selection |
| S07 | **Recommend** native progressive explicit profile & context, temporary modes and editable purpose scope | existing product direction, actual profile owner/control and consent choices to approve with user |
| S08 | **Recommend** structured data + conditional lightweight CPU learning + optional semantic candidate, two feedback loops | 04B, longitudinal tests/owner gates, no durable default or self-modification |
| S09 | **Retain** no-store/request-local default, candidate memory survival, exact/lexical first, vector/graph optional | accepted context/memory baseline, 04 direct proof; no generic memory/DB schema |
| S10 | **Recommend** future native World/Goal/Program owner seams before real program assistance, synthetic planning now | D11/M5+, owner defines World/lifecycle; no program model/schema or link invented |
| S11 | **Recommend** native proposals before effects; initial no-effect, one narrowly reviewed I9 command later | exact scope/history/approval/replay, no blanket OpenAPI tool exposure |
| S12 | **Recommend** quiet presence and event/due-triggered proactivity gated by explicit policies and delivery owner | 03/04B/05, D01–D04/D17, I10; no ambient model/auto-failure |
| S13 | **Recommend** text first, optional PTT+TTS cascade, optional duplex/local wake when proven | 05, user choice on voice experience/languages/status/default permission; independent scope; no ambient mic |
| S14 | **Recommend** CPU VPS candidate + elastic calls/optional existing PC, separate privacy/cost/observability | 06, owner hosting/account/security/backup decision, real measurement; no purchase, no DNS |
| S15 | **Recommend** verified bounded temporary credit plan as optional lab accelerator | actual eligibility/amount/expiry/explicit run cap, never required for app or spend by default |
| S16 | **Defer** broad agent frameworks/gateways, router LLM, Restate activation, pgvector/ANN/graph/services, new GPU, mobile/device/specialist tools | concrete missing workload + headroom/safety/ops proof. Reuse component patterns only |
| S17 | **Reject default** provider-memory-as-authority, inference of unrecorded outcomes, arbitrary model SQL/tools, unsolicited ambient capture, automatic private fallback, user profiling across all scopes, self-training from traces, 24/7 GPU | conflicts with canonical/consent/efficiency rules; no hidden alternate |
| S18 | **Preserve** existing roadmap and evaluation lineage; 08 is final research plan, not implementation authorization | actual protected-main branch and gates, no orphan merge, exact artifact/paths review |

Owner decisions before actual work: (a) select first native read-only use case and target user interaction/entry site; (b) desired order of account/profile, online DEV and Worlds work relative to separate model experiments; (c) native context and future personalization controls (what to retain/use/infer, default opt-in scope, temporary and sensitive constraints, correction UX); (d) World/Goal/Program desired product and linking/creation/monitor/review semantics; (e) actual model/provider preference/availability including local-only use, allowable data/egress and budget; (f) voice/assistant presence, notification and autonomy requirements (offer/confirm/minor effects only reviewed scope; no automatic manual objectives); (g) time-bound credit/account and exact research-run approval. Not all decisions required before 08 document or local synthetic tests; do not demand complete product design to compare small models. Clarify only decision relevant to next gate. Research recommendations explicitly subject to owner review rather than silently made implementation requirements.

## 15. Source map and checkpoint

No new benchmark, model, infrastructure, provider pricing or external-service capability claim is made by this synthesis beyond the cited research's scope/date; no fresh external product lookup needed for selecting comparative architectural approach. All external evidence, URLs, observed pinned project/model revisions, caveats and rate assumptions remain in 02–06 including 04B; no duplicate source catalog. Pin main links to verified commit 3bc6acb015bdd621af46088493ac6125ce5264a8 (read only). Current authoritative documents may change in next phase, recheck ref. Targeted review not exhaustive entire codebase and not production/security audit. Use main's AGENTS.md, procedure and current source over earlier docs if conflict; report material contradiction before changing. Supporting main authorities for later work:

- [North Star](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/product/product-identity-and-north-star.md), [Project Status](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/PROJECT-STATUS.md), [Roadmap/deferred work](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/ROADMAP.md#deferred-work).
- [AI Foundation](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/architecture/dante-ai-foundation.md), [Implementation Baseline Final](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/architecture/dante-ai-implementation-baseline-final.md), [Context Runtime Boundaries](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/architecture/ai-context-runtime-boundaries.md), [Search/Intelligence amendment](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/architecture/dante-ai-search-intelligence-boundary-amendment-2026-09.md), [AI direct-eval specification](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/architecture/dante-ai-04a-direct-eval-specification.md). AI-03A/B/C, AI-04B/C and candidate source inventory in 01.
- [Accepted model route checkpoint](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/workstreams/ai-runtime-model-target-closure-acceptance-2026-09-05.md), [Gemini v2 actual config](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/apps/backend/config/intelligence/revisions/gemini-flash-dev-v2.json), [inactive OpenAI artifact](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/apps/backend/config/intelligence/revisions/openai-terra-candidate-v1.json), [existing lab](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/tooling/ai-evals/README.md).
- [Authenticated DANTE Context](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/architecture/authenticated-dante-context.md), [Onboarding/Profile](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/product/v1-onboarding-and-profile.md), [Context/Safety](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/product/v1-user-context-and-safety.md), [Adaptive Intelligence](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/product/v1-adaptive-intelligence-and-future-social.md), [Learning/AI Boundary](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/product/v1-learning-context-and-ai-boundary.md), [Privacy/history](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/product/v1-data-history-and-privacy.md).
- [World Focus product contract](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/frontend/home/world-focus-product-contract.md), [current checkpoint](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/frontend/home/world-focus-current-checkpoint.md), [Goal/Program creation](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/product/v1-goal-and-program-creation.md), [Goal/Program lifecycle](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/product/v1-goal-and-program-lifecycle.md).
- [Temporal API catalog](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/architecture/temporal-api.md), [Session lifecycle](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/domain/decisions/activity-session-operational-lifecycle-v2.md), [Objective protection](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/domain/decisions/confirmed-objective-edit-and-recurring-protection-v1.md), [Search/Calendar/Solver/Observability](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/architecture/search-observability-calendar-solver-boundaries.md), [Confirmation/Reminders](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/product/v1-confirmation-and-reminders.md).
- [Agent operating manual](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/development/agent-operating-manual.md), [Branching and environments](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/development/branching-and-environments.md), [Testing standard](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/development/testing-standard.md), [Documentation lifecycle policy](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/development/documentation-lifecycle-policy.md).

**07 disposition:** comparative synthesis, preferred native-first hybrid hypothesis with alternatives and constraints, owner seams and proposed staging, 18 research decision dispositions; not approval/activation. **08 next:** reproducible bounded experiment plan from exactly this architecture and studies, evidence/stop/cost/time policy, decision register review and explicit run approvals. No source code, schema, test fixture, secrets, API calls, infrastructure changes or private record in this research step. No test/benchmark PASS or actual cost stated. Adoption begins from then-current protected main after owner's reviewed decisions, never merge orphan branch wholesale.
