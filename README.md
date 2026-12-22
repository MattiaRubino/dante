# DANTE — AI Research

**Status** · Independent research since 2026-12-18. Product and logical architecture choices agreed on 2026-12-22. Paired HLD and LLD design started. Technical qualification remains open.  
**Branch:** `docs/ai-research`, orphan root `aa32f0fdcd3ef5f9b62194cb1e86a94509cc3e02`.  
**Project:** DANTE — LifeOS Personal Operating System.

**Design entry point** · [42 · High-Level Design](42-high-level-design/README.md) · [43 · Low-Level Design and specifications](43-low-level-design/README.md) · [Study 41 · Agreed architecture](41-architettura-ai-dante.md#architettura-concordata)

## 1. Purpose and boundaries

Study the next Intelligence and personal-assistant phases while the separate product/infrastructure work proceeds. The purpose is to understand contemporary techniques, identify realistic alternatives and prepare a coherent, testable proposal grounded in DANTE's existing architecture — not to build an unrelated chatbot or install a collection of AI projects.

This branch contains research documentation only. It has no application source, deployment configuration, model weights, downloaded datasets, credentials, actual user records, test execution or paid API usage. It is intentionally not a descendant of `main` and must not be merged as a normal implementation branch. If a proposal is approved later, start implementation from the then-current protected main, adopt only the reviewed decisions and follow DANTE's normal governance.

The phases discussed with the owner are a research orientation, not a renumbering of the official roadmap:

- Infrastructure/online availability and account/profile foundations are separate work.
- Intelligence foundations, model qualification and a first bounded product vertical are research targets.
- Worlds, goals, programs and their connections to Calendar are a separate major product/domain effort; research must prepare to integrate with their actual contracts rather than invent them.
- Personal assistant, context/memory, proactive support and possible voice/visual interactions are research targets.
- Mobile, external integrations and device signals are later subjects; study their interfaces only where necessary to avoid an architectural dead end.

## 2. Research questions

1. **Existing DANTE:** What already exists in architecture, contracts, implementation, tests and documented evidence? Which seams are still missing? Reuse the qualified foundation instead of duplicating it.
2. **Models:** Which hosted, open-weight and local models can handle Italian, structured output, tool selection and reasoning within realistic latency/cost limits? Separate generation, embedding, reranking, speech and vision workloads. Licensing and actual availability must be checked.
3. **Assistant:** What can be learned from open implementations of local-first assistants, tool orchestration, context-aware interaction, background work and user-controlled proactivity? Compare architectures and implementation techniques, not superficial feature lists.
4. **Context and memory:** How to preserve canonical data, explicit user-confirmed preferences and source provenance while retrieving only relevant context? Compare structured queries, lexical retrieval, vectors, graphs and memory frameworks only against a real DANTE need.
   **Progressive user modeling:** How can DANTE learn verified preferences, changing routines, feedback and useful predictive patterns without confusing observation with truth, autonomous authority or training model weights? See 04B.
5. **Interaction:** How to offer low-friction text, optional voice and a persistent assistant surface without conflating the UI with canonical state or the runtime with the provider?
6. **Infrastructure and cost:** Compare external APIs, existing local hardware, CPU VPS hosting and on-demand GPU inference. No assumed new hardware purchase or continuously running GPU. Include idle and active cost, peak memory, concurrency, latency, retention, support and operational burden.
7. **Architecture and experiments:** Identify incremental candidate designs compatible with native DANTE boundaries; design reproducible scenario tests, budget and stop conditions before using credits. A limited API experiment budget is an opportunity, not a dependency or authorization to spend.

## 3. Document ownership

Keep each topic in its owning document — no duplicate research dumps or cross-topic scattered notes. Create files only when substantive material is available.

| Document | Responsibility | State |
| --- | --- | --- |
| [01-dante-baseline.md](01-dante-baseline.md) | Pinned current-main inventory, architecture authorities, implementation/evidence gaps and research dependencies | Targeted baseline reconciled |
| [02-models.md](02-models.md) | Model families, capabilities, constraints, candidacy and benchmark evidence | Comparative first pass |
| [03-agents-and-assistants.md](03-agents-and-assistants.md) | Agent runtimes, tool orchestration, assistant patterns, proactivity | Comparative first pass |
| [04-memory-and-knowledge.md](04-memory-and-knowledge.md) | Context, memory, knowledge retrieval, provenance, privacy and data lifecycle | Comparative first pass |
| [04b-user-modeling-and-adaptive-learning.md](04b-user-modeling-and-adaptive-learning.md) | Progressive user modeling, adaptive learning, choice and drift, personalization, feedback and longitudinal evaluation | Deep comparative study |
| [05-voice-and-interaction.md](05-voice-and-interaction.md) | Voice pipeline, realtime, assistant interaction/UI patterns | Comparative first pass |
| [06-infrastructure-and-costs.md](06-infrastructure-and-costs.md) | Deployment options, existing infrastructure reconciliation, local/VPS/API/GPU cost and performance, credit envelope, 40 synthetic validation groups | Comparative study completed |
| [07-ai-architecture-proposals.md](07-ai-architecture-proposals.md) | Integrated architecture comparison, preferred native-first hybrid hypothesis, real owner/World/context/memory/learning/voice/model/infra dependencies, 18 research decision dispositions | Comparative synthesis completed |
| [08-experimentation-plan.md](08-experimentation-plan.md) | Reproducible, time/cost-bounded qualification plan: existing 28 direct model cases and E01, 24 new synthetic roots, U/V/INF reuse, paired roles, pre-dispatch reservation, comparative grading and promotion gates | Research plan complete; execution not authorized |
| [09-intelligent-orchestration.md](09-intelligent-orchestration.md) | Model routing, controlled comparisons, provider data flows and usage economics. |
| [10-fine-tuning-distillation-synthetic-data.md](10-fine-tuning-distillation-synthetic-data.md) | Synthetic evaluation data and portable specialization options. Vendor-managed fine-tuning excluded. AI-15 remains unchanged. |
| [11-actions-specialists-background-work.md](11-actions-specialists-background-work.md) | Calendar and World operations, approvals, delegated work, background processing and comparative tests. |
| [12-tool-selection-delegation-proactive-intelligence.md](12-tool-selection-delegation-proactive-intelligence.md) | Tool retrieval controls, bounded specialist assignments and timing or suppression of proactive suggestions. |
| [13-context-engineering.md](13-context-engineering.md) | Context selection, compression, retrieval diagnostics and provider cache semantics. |
| [14-personal-intelligence.md](14-personal-intelligence.md) | Longitudinal personalization, exceptions, negative controls and revocation tests. |
| [15-planning-intelligence.md](15-planning-intelligence.md) | Current joint planning path, scheduling evidence and independent small-grid comparison. |
| [16-ai-economics.md](16-ai-economics.md) | Workload arithmetic, usage tails, pricing alternatives and spend controls. |
| [17-research-review-map.md](17-research-review-map.md) | Review map across all studies, updated candidate evidence and the London scenario. |
| [18-structured-communication.md](18-structured-communication.md) | External study of assistant commands, constrained generation, tool exchanges, production validation and personal facts. |
| [19-mixed-utterances.md](19-mixed-utterances.md) | Mixed utterances, intent and parameter binding, references and clarification | Documentary review |
| [20-model-service-protocols.md](20-model-service-protocols.md) | Model messages, service calls, alternative payloads and receipts | Documentary review |
| [21-personal-facts.md](21-personal-facts.md) | Source grounding, identity, temporal relations and corrections | Documentary review |
| [22-memory-selection.md](22-memory-selection.md) | Memory admission, usefulness, user control and over-personalization | Documentary review |
| [23-open-source-traces.md](23-open-source-traces.md) | Pinned public source paths across assistant, memory and calendar projects | Documentary review |
| [24-background-consolidation.md](24-background-consolidation.md) | Immediate use, background consolidation and delayed corrections | Documentary review |
| [25-cross-system-consistency.md](25-cross-system-consistency.md) | Cross-service effects, partial results and reconciliation | Documentary review |
| [26-research-decisions.md](26-research-decisions.md) | Reading map, alternative architectures, limits and product questions | Documentary review |
| [27-memory-products.md](27-memory-products.md) | Memory controls and context boundaries in ChatGPT, Claude, Gemini, Copilot and Notion | Documentary review |
| [28-notion-knowledge.md](28-notion-knowledge.md) | Notion Memories, shared agents, incremental indexing and connector limits | Documentary review |
| [29-calendar-memory.md](29-calendar-memory.md) | Reclaim, Motion, Notion Calendar, Google Calendar, Microsoft Graph and Nextcloud | Documentary review |
| [30-retrieval-in-code.md](30-retrieval-in-code.md) | Pinned source review of retrieval, relevance, diversity, TTL and persistence | Documentary review |
| [31-memory-lifecycle-review.md](31-memory-lifecycle-review.md) | Memory lifecycle, evidence limits and remaining cross-product AI questions | Documentary review |
| [32-personal-adaptation.md](32-personal-adaptation.md) | Personal adaptation across calendars, ranking and learning applications | Documentary review |
| [33-preference-evidence.md](33-preference-evidence.md) | Evidence, changing preferences, corrections and feedback loops | Documentary review |
| [34-proactive-assistants.md](34-proactive-assistants.md) | Scheduled assistants, event monitoring, reviews and open-source automation | Documentary review |
| [35-attention-and-control.md](35-attention-and-control.md) | Attention, timing, silence, delivery and open design questions | Documentary review |
| [36-routing-decisions.md](36-routing-decisions.md) | Routing, allowed paths, mixed requests and cascade costs | Documentary review |
| [37-verification-escalation.md](37-verification-escalation.md) | Verification, calibration, escalation and abstention | Documentary review |
| [38-small-model-systems.md](38-small-model-systems.md) | Small models, context selection, bounded tasks and delegation | Documentary review |
| [39-multi-model-continuity.md](39-multi-model-continuity.md) | Multi-model continuity, corrections, handoffs and voice | Documentary review |
| [40-inference-economics.md](40-inference-economics.md) | Inference economics, caching, VRAM and serving tradeoffs | Documentary review |
| [41-architettura-ai-dante.md](41-architettura-ai-dante.md) | [Agreed logical architecture and remaining choices](41-architettura-ai-dante.md#architettura-concordata). [Migration costs](41-architettura-ai-dante.md#scelte-strutturali). [Product directions and research filter](41-architettura-ai-dante.md#decisioni-dopo-f). Groups 1–14 and R01–R10. [Joint review F](41-architettura-ai-dante.md#rev-f) covers all 45 decision pairs, cross-cutting cases, technology options and unresolved choices across A01–A20. [Unchanged historical appendix](41-riferimento-storico.md). | Research only |
| [42 · High-Level Design](42-high-level-design/README.md) | System scope, design map, work lifecycle, orchestration, memory, planning, permissions, execution, integrations, model selection, data, security, capacity, costs, diagnostics, recovery, qualification and evolution. | In design review |
| [43 · Low-Level Design and specifications](43-low-level-design/README.md) | Proposed contracts, state transitions and acceptance scenarios for H05–H26. | In design review |

The README is the research index/checkpoint, not another copy of the technical analysis. Maintain it at meaningful checkpoints.

## 4. Method and evidence policy

- Read repository authorities and current code on a pinned main revision; report exact provenance and distinguish historical evidence, proposed designs, file presence and executed validation.
- For external research prefer official repositories, model cards, licenses, technical papers, API/pricing documentation and independently reproducible benchmarks. Record URLs, retrieval date, release/revision, relevant configuration, applicable conditions and uncertainty. Marketing and leaderboard rank are not DANTE qualification.
- Compare candidates against concrete scenarios: factual Calendar answers, time arithmetic through deterministic owners, structured intent extraction, clarification, safe proposal/preview, malformed input, conflicting constraints, stale/revoked access, partial data, prompt injection, memory lifecycle, privacy and cancellation.
- Measure end-to-end usefulness, correctness, latency (including cold/first-token and tails), resource use and total per-task cost, not just model tokens or one demo. Examine small models only where they can be independently qualified; do not assume one model does everything.
- Do not use proprietary/personal data for research qualification. Do not copy secrets, provider credentials, private records, or raw user transcripts into this branch. Initial examples must be synthetic. No provider egress until independently approved with applicable privacy gates.
- Separate a candidate being interesting, interoperable, development-qualified, production-qualified and eligible for real private data. Do not infer the latter from the former.
- Record negative results and uncertainties as well as positive results. No paid calls, tests or deployment changes are reported or authorized by this branch initialization.

## 5. Working order and checkpoint

**22 December 2026 · Current design checkpoint.** [Convergence review across 41–43](42-high-level-design/convergenza.md) · [Code and external evidence](42-high-level-design/convergenza-fonti.md) · [Cross-contract rules](43-low-level-design/raccordi.md) · [30 linked acceptance variants](43-low-level-design/raccordi-casi.md). The design contains 180 numbered contracts and 484 distinct acceptance IDs. The review identifies unresolved delivery dependencies and product choices. No implementation, release or application tests. Plan 44 remains separate.

**22 December 2026 · First full design draft.** [H23](42-high-level-design/23-diagnosi.md) through [H26](42-high-level-design/26-evoluzione.md) cover diagnostics, recovery, evaluation and compatibility. See [research and code](42-high-level-design/23-26-evidenze.md), [80 new scenarios](43-low-level-design/23-26-accettazione.md), the [catalog of 484 proposed scenarios](43-low-level-design/25-qualificazione.md#c25-01) and the [H01–H26 review](43-low-level-design/23-26-revisione.md#insieme). First design draft in review. No implementation or test execution.

**22 December 2026 · Previous checkpoint.** [H19](42-high-level-design/19-dati.md) through [H22](42-high-level-design/22-economia.md) connect persistence, access, capacity and spending controls. See [research and code](42-high-level-design/19-22-evidenze.md), [80 new scenarios](43-low-level-design/19-22-accettazione.md) and the [H01–H22 design review](43-low-level-design/19-22-revisione.md). 404 proposed scenarios in total. Design only.

**22 December 2026 · Previous design checkpoint.** [H15](42-high-level-design/15-autorita.md) through [H18](42-high-level-design/18-modelli.md) connect authority, durable execution, integration guarantees and model routing. See [evidence and source code](42-high-level-design/15-18-evidenze.md), [80 new scenarios](43-low-level-design/15-18-accettazione.md) and the [H01–H18 design review](43-low-level-design/15-18-revisione.md). 324 proposed scenarios in total. Design only.

**22 December 2026 · Previous design checkpoint.** [H10](42-high-level-design/10-ricerca.md) through [H14](42-high-level-design/14-proattivita.md) connect retrieval, personal adaptation, decisions, scheduling and proactive contact. See [evidence and source code](42-high-level-design/10-14-evidenze.md), [100 new scenarios](43-low-level-design/10-14-accettazione.md) and the [H01–H14 design review](43-low-level-design/10-14-revisione.md). 244 proposed scenarios in total. No tests run or application changes.

**22 December 2026 · Previous design checkpoint.** [H09](42-high-level-design/09-memoria.md) covers personal memory, conditional preferences, adoption, corrections, forgetting and recovery. See [research and code](42-high-level-design/09-evidenze.md), [admission](43-low-level-design/09-ammissione.md), [field updates](43-low-level-design/09-regole.md), [consolidation](43-low-level-design/09-consolidamento.md), [user control](43-low-level-design/09-controllo.md) and [H01–H09 review](43-low-level-design/09-accettazione.md#insieme). 52 new scenarios bring the total to 144. Design only. No tests run or application changes.

**22 December 2026 · Earlier H08 checkpoint.** [H08](42-high-level-design/08-contesto.md) defines purpose-specific context for interpretation, correction, retrieval and publication. See [studies and code](42-high-level-design/08-evidenze.md), [contracts](43-low-level-design/08-contratti.md), [packing](43-low-level-design/08-composizione.md), [continuity and revocation](43-low-level-design/08-continuita.md) and [40 additional scenarios](43-low-level-design/08-accettazione.md). 92 acceptance scenarios specified across H05–H08. No tests run or application changes.

**22 December 2026 · Earlier H06–H07 checkpoint.** [H06](42-high-level-design/06-orchestrazione.md) and [H07](42-high-level-design/07-comunicazione.md) connect free-form requests to H05. Follow the [interpretation contract](43-low-level-design/07-contratti.md), [evidence and code review](42-high-level-design/06-07-fonti.md) and [32 additional acceptance scenarios](43-low-level-design/06-07-accettazione.md). The first structured profile covers one availability query and an optional private watch. Design only. No tests run, application changes or replacement of the current baseline.

**22 December 2026 · Earlier H05 checkpoint.** Begin with the [shared chapter index](42-high-level-design/README.md#indice), [system requirements](42-high-level-design/01-sistema.md) and [H05](42-high-level-design/05-lavoro.md). The [companion specifications](43-low-level-design/README.md) follow one conditional calendar watch through acceptance, restart, cancellation and one private panel publication. Twenty scenarios are specified, none executed. [Source reconciliation](42-high-level-design/fonti.md#passaggio) keeps main and the AI candidate distinct. Plan 44 follows design consolidation. No baseline replacement or application change.

**22 December 2026 · Agreed architecture checkpoint.** [41 · Agreed logical architecture](41-architettura-ai-dante.md#architettura-concordata) records the owner's confirmation of the structural choices and the rules for deletion, work beyond the conversation and learning from choices. Detailed contracts, operational limits and [three future technical comparisons](41-architettura-ai-dante.md#filtro-prove) remain open. This agreement guides design in the research branch. No changes to application code or main, no experiments.

**22 December 2026 · Earlier structural review.** [41 · Structural choices and migration costs](41-architettura-ai-dante.md#scelte-strutturali) cross-checks existing architecture decisions on main and the AI candidate against published migrations, product behavior and open-source projects. It distinguishes established boundaries from proposals on deletion, durable work, authorization, calendar ownership and learning. [The three initial comparisons remain unchanged](41-architettura-ai-dante.md#struttura-conseguenze). No new product decisions, experiments or application changes.

**22 December 2026 · Product checkpoint.** [41 · Product directions after F](41-architettura-ai-dante.md#decisioni-dopo-f) records the owner's choices on memory, autonomy, proactive support, planning, learning, hybrid inference and configurable service levels. Production runs on a future server. The current PC is for development. See [evidence and three proposed comparisons](41-architettura-ai-dante.md#filtro-prove), [conditional file scope](41-architettura-ai-dante.md#perimetro-file), [costly changes](41-architettura-ai-dante.md#costo-cambiamento) and [eleven conditional alternatives](41-architettura-ai-dante.md#alternative-condizionate). No experiments, product changes or final technology selections.

**21 December 2026 · Earlier research checkpoint.** [41 · Joint review F](41-architettura-ai-dante.md#rev-f) combines [R08 · Planning and horizons](41-architettura-ai-dante.md#r08), [R09 · Recovery and synchronization](41-architettura-ai-dante.md#r09) and [R10 · Placement, cost and release](41-architettura-ai-dante.md#r10) with R01–R07, [all fourteen groups](41-architettura-ai-dante.md#rev-f-mappa) and A01–A20. See the [combined cases](41-architettura-ai-dante.md#rev-f-casi), [compatible options](41-architettura-ai-dante.md#rev-f-scelte) and [product and technical choices](41-architettura-ai-dante.md#rev-f-esito). Research only. Historical measurements are distinguished from new illustrative calculations. No experiments, product changes or architecture approvals.

**21 December 2026 · Earlier R01–R07 checkpoint.** [41 · Joint review E](41-architettura-ai-dante.md#rev-e) integrates [R05 · Intent, scope and corrections](41-architettura-ai-dante.md#r05), [R06 · Reading, retrieval and evidence](41-architettura-ai-dante.md#r06) and [R07 · Discovery, adaptation and attention](41-architettura-ai-dante.md#r07) with R01–R04 and all fourteen groups. See the [combined design](41-architettura-ai-dante.md#rev-e-percorso), [cases](41-architettura-ai-dante.md#rev-e-casi) and [remaining choices for R08–R10](41-architettura-ai-dante.md#rev-e-esito). Research only. No product changes, experiments or architecture approvals.

**21 December 2026 · Earlier R01–R04 checkpoint.** [41 · Joint review D](41-architettura-ai-dante.md#rev-d) connects [R01](41-architettura-ai-dante.md#r01), [R02 · Authority](41-architettura-ai-dante.md#r02), [R03 · Timing](41-architettura-ai-dante.md#r03) and [R04 · Outcomes](41-architettura-ai-dante.md#r04) to groups 1–14 and A01–A20. [Residual choices](41-architettura-ai-dante.md#rev-d-esito) identify what could change the proposed architecture. The verbatim historical reference now lives in [41-riferimento-storico.md](41-riferimento-storico.md). Research only. No experiments, product changes or architecture approvals.

**21 December 2026 · Earlier R01 checkpoint.** [41 · R01](41-architettura-ai-dante.md#r01) examines Q2/Q4/Q5 against published comparisons, product contracts and pinned code. See [remaining decisions](41-architettura-ai-dante.md#r01-scelte) before R02. Proposals only. No experiments, application changes or approvals.

**21 December 2026 · Integrated review.** Start with [41 — Integrated architecture study](41-architettura-ai-dante.md#convergenza). Reading groups 1–14 update the same decision map (A01–A20). Chapters 01–40 and the preserved historical candidate remain available. Review [capabilities](41-architettura-ai-dante.md#rev-a), [authority and continuity](41-architettura-ai-dante.md#rev-b), [runtime and quality](41-architettura-ai-dante.md#rev-c), then the remaining choices. No stack approval, experiments or application changes.

**21 December 2026 · Earlier checkpoint.** [32 · Personal adaptation](32-personal-adaptation.md) and [33 · Evidence](33-preference-evidence.md) cover learning from behavior. [34 · Proactive assistants](34-proactive-assistants.md) and [35 · Attention and control](35-attention-and-control.md) cover initiative and the decision to stay silent. Documentary research only. No application changes, training or experiments.

**Earlier memory review.** Start with [31 · Memory lifecycle and open questions](31-memory-lifecycle-review.md). Chapters 27–30 compare external products, calendar semantics, retrieval implementations and user controls. Documentary research only. Model routing and optimization remain deferred.

**Earlier review, 21 December 2026.** Start with [26 · Research decisions](26-research-decisions.md) for the synthesis of 19–25 and [23 · Source traces](23-open-source-traces.md) for the pinned code. External documentary study only. No experiments or product changes. The earlier checkpoints retain their original scope.

**21 December 2026.** For chapters 01–17 use the [research review map](17-research-review-map.md). Chapters 09–17 extend the original study. Chapter 18 compares published external systems before the memory review. Compare frozen models, native operations and bounded specialist delegation on controlled synthetic scenarios. The owner excludes provider-managed fine-tuning. No training, spending or product changes are authorized by these documents. Chapters 13–17 reference phase-2 candidate 50c1f97b8 separately from main and the earlier snapshots in 11–12. Scenario calculations are illustrative. No live performance claims follow from these calculations. The earlier checkpoint below records the original scope and estimates only.

### Original checkpoint

1. Reconcile existing DANTE knowledge and code, using the baseline inventory; identify real product seams and already-qualified capabilities.
2. Research models and assistant frameworks, memory/retrieval, interaction and deployment comparatively with dated sources.
3. Synthesize concepts into a small number of architecture options — retain DANTE ownership and a provider-neutral interface; no new dependencies just because a project is popular.
4. Design an experiment matrix and an economical execution sequence. Review candidates and costs with the owner before running anything or starting code work.

**Historical checkpoint (2026-12-18):** targeted DANTE baseline (01), model landscape (02), agent/assistant comparison (03), context/memory/knowledge comparison (04), and voice/realtime/assistant interaction comparison (05) completed. The latter rechecks main's accepted context/runtime and World Focus boundaries, compares pinned Italian STT/TTS candidates and realtime/duplex provider protocols, distinguishes persistent availability from capture/inference, documents new pricing and deprecations, proposes local hardware profiles, privacy/interaction and interruption/effect gates, and specifies 28 synthetic voice scenarios. The supplementary 04B study reconciles DANTE's existing progressive profile/adaptation contracts, compares statistical learning, Honcho and contemporary personalization/agent-experience research, proposes a native hybrid with separate user and operational learning loops, and defines 45 synthetic longitudinal scenarios. No runtime tests, paid calls, private-data eligibility claim or provider/model/framework selection. The infrastructure and cost study (06) is also complete: it reconciles the post-Timeline main baseline, separates product CPU hosting from local and hosted inference, compares VPS, API and GPU tariffs, recovery and privacy boundaries, estimates three single-user cost profiles and a bounded temporary-credit envelope, and specifies 40 prospective validation groups. Pricing is dated and indicative; no infrastructure/model purchase, deployment, tests or paid calls. Architecture synthesis (07) is also complete: five candidate designs compared against native authority, privacy, affordability and extensibility; preferred native-first progressively hybrid hypothesis, bounded first Temporal read-only vertical, actual World/Goal/Program dependencies, two learning loops, governed model/effect/media paths, phased integration and E01–E14/PSV evidence matrix, 18 research decision dispositions. It retains existing accepted route and deferred scopes. No new architecture or product decision accepted, code, tests, provider calls, private-data qualification or spending. Experimental plan (08) is complete: pinned lab/fixture and route inventory (including the legacy OpenAI candidate restriction), 28 existing direct model cases plus E01, 24 proposed DANTE scenario roots, reuse and targeted subsets of U01–45, V01–28 and INF01–40, Italian/local/longitudinal comparative protocols, exact stage order and bounded attempts (up to 182 text and 12 optional short voice attempts before tighter limits), proposed $70 maximum subject to separate explicit approval with $29 of reported credit unassigned, indicative token arithmetic and fail-closed admission, manifest/metrics/qualification/real-product gaps. No actual current account eligibility, spend, provider/model selection, code, tests, private data, deployment or new product decisions. All research documents 01–08 are complete for owner review; next is to decide the separately authorized time-sensitive synthetic lab and independent product work from verified current main. Do not merge this orphan documentation branch.

## 6. Source of authority

`main` is read-only for this study. Its `AGENTS.md`, `docs/ROADMAP.md`, `docs/PROJECT-STATUS.md`, accepted architecture and executable implementation govern the product; this isolated branch may analyze or propose, never silently supersede them.
