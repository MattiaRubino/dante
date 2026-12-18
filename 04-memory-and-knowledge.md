# 04 — Context, memory, knowledge and retrieval

**Status:** source-backed comparative research, not a selection, schema proposal, implementation or architecture amendment.  
**Date:** 2026-12-18 (Europe/Rome).  
**DANTE reference:** protected main [3bc6acb015bdd621af46088493ac6125ce5264a8](https://github.com/MattiaRubino/dante/commit/3bc6acb015bdd621af46088493ac6125ce5264a8).  
**Dependencies:** [01 — baseline](01-dante-baseline.md), [02 — models](02-models.md), [03 — agents and assistants](03-agents-and-assistants.md). Roadmap synthesis belongs to 07; experimental execution and budgets to 08.

## 1. What a LifeOS memory must actually accomplish

The goal is not a chatbot that remembers as many messages as possible. It is to make the assistant use the right information, at the right moment, for the right person/purpose, at an affordable cost, with a way to inspect and correct it. DANTE already owns scheduled, observed and confirmed reality through application owners. It needs to understand and apply that reality, not extract a parallel approximate version of it from a transcript.

A useful assistant should be able to:

- Remember explicitly provided, relevant preferences and constraints when authorized, distinguish a one-time exception from a permanent rule and respect later corrections.
- Connect the current question to an Activity, Session, Event, occurrence, objective, document, Area or, later, real World and Program identities without relying on title similarity alone.
- Answer what happened, what was planned, what remains unknown, and how things changed, with accurate time windows and sources.
- Reuse knowledge from a useful document or previous reviewed procedure without repeatedly sending the whole document/chat to the model.
- Suggest a plan conditioned on active constraints without assuming silent progress, inferring objectives as achieved, or making automatic changes.
- Work over years of personal data without a giant prompt, an expensive always-on inference stack or an external memory vendor storing everything.
- Forget an inferred idea, retire obsolete sources, handle permission changes and recover without resurrecting erased or suppressed material.

**Research result:** the strongest first candidate remains DANTE-native owner queries plus bounded context assembly and explicit user controls. Add derived lexical, semantic or graph representations only for a real retrieval problem that their additional quality justifies. A memory system combines several data lifecycles and retrieval paths; a vector database is neither the memory system nor a truth store. No new memory-provider subscription is proposed.

## 2. Existing DANTE authority and concrete implementation boundary

### 2.1 Sources re-read at the pinned revision

| Authority | Binding relevance |
| --- | --- |
| [AI-03 overview](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/architecture/dante-ai-03-context-retrieval-memory.md) | Context, retrieval, memory and materialization are separate responsibilities; structural closure, not proof of activation |
| [AI-03A Full Context](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/architecture/dante-ai-03a-full-context-architecture.md) | Needs, reality scope, reference binding, context readiness, authorized acquisition, minimization, delivery and exposure vs basis |
| [AI-03B Retrieval + Memory](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/architecture/dante-ai-03b-retrieval-memory-architecture.md) | Eligible universe, typed retrieval guarantee, memory admission, correction/suppression, ancestry, temporal applicability, user inspectability |
| [AI-03C Materialization](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/architecture/dante-ai-03c-destructive-validation-materialization-blueprint.md) | Default NO-STORE, PostgreSQL ownership, exact-before-ANN, generation cutover, recovery, object bytes |
| [Product: User Context and Safety](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/product/v1-user-context-and-safety.md) | User-editable facts, scope, hard conditions, temporary validity, user authority, safety constraints |
| [AI-04A Direct Eval](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/architecture/dante-ai-04a-direct-eval-specification.md) | Real workload families and hard-failure criterion |
| [Current database README](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/database/README.md) | Current main topology and deployment evidence; historical AI-03C DB counts are not current |
| [material_state_retirement dictionary](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/docs/database/dictionary/tables/material_state_retirement.json) | Material identity retirement and anti-resurrection for applicable accepted material references |

The earlier internal AI-03B study already examined Mem0, Zep/Graphiti, Letta, hybrid retrieval, long context, memory benchmarks and poisoning. This chapter is **an updated concrete comparison and integration study**, not a replacement of B01–B35, C01–C33 or MAT-01–MAT-15. It adds current implementation/version observations, economics and DANTE-shaped experiments. Retain all accepted invariants.

### 2.2 Real source seams

Read at the same main revision:

- [context.py](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/apps/backend/src/dante/modules/intelligence/contracts/context.py): ContextPlan, InformationNeed, explicit RealityScope, CoverageRequirement, InformationGuarantee, ContextStrategy, ContextFragment, reference binding, source currentness, ContextReadiness, ConsumerContext, ContextManifest, BasisManifest and related types.
- [retrieval.py](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/apps/backend/src/dante/modules/intelligence/contracts/retrieval.py): RetrievalPlan, RetrievalCandidate, RetrievalBatch, candidate validation and RetrievalGateway protocol.
- [semantic_query.py](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/apps/backend/src/dante/modules/intelligence/contracts/semantic_query.py): typed SemanticQueryRequest/Outcome, records, record sets and aggregates, owner-specific query gateway.
- [Search application](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/apps/backend/src/dante/modules/search/application.py): registry, deterministic application shell, contract and eligibility checks. No evidence here of a live PostgreSQL semantic or universal Search adapter.
- The pinned Intelligence application tree contains cancellation, structured output and ModelAccess, not a production memory/context builder, durable personal memory runtime or an active RAG orchestration service. Existing contracts and low-level development qualifications are to be consumed rather than rewritten.
- [Local PostgreSQL Dockerfile](https://github.com/MattiaRubino/dante/blob/3bc6acb015bdd621af46088493ac6125ce5264a8/infra/local/postgres/Dockerfile) specifies PostgreSQL 18.6 and package `postgresql-18-pgvector=0.8.6-1.pgdg13+1`. AI-03C records pg_trgm, unaccent and other available extensions. Availability is not an activated embedding pipeline nor proof about deployed production extension configuration. No package or migration is changed by this research.

No accepted product-wide canonical UserMemory ontology or physical universal vector/graph store follows from these sources. The right first task is a bounded vertical against real owner seams, not a schema migration for every potential memory kind.

## 3. Taxonomy: different things often called memory

Use the nine accepted AI-03B classes and the orthogonal AI-03C materialization facets. The following is a product-facing explanation, not a new enum/table.

| Kind | Example | Truth / persistence posture | Retrieval |
| --- | --- | --- | --- |
| Canonical application state/history | Registered Session intervals; explicit not-performed; confirmed result; accepted user's preference where a proper owner exists | Owner/PostgreSQL is authoritative, history retains its own semantics; not copied into an independent memory fact | Structured owner query; time and revision-aware |
| Interaction continuity | "That activity" refers to selection in this conversation; unsent draft clarification | Scoped short-lived dialog/referent state; full transcript not justified as durable AI memory by default | Current conversation/work scope; re-resolve references |
| Run / working memory | Partial plan, retrieved candidates, tool results for ongoing request | Ephemeral normally; minimal continuation state only where needed | Within authorized Run, refresh before consequence |
| Compaction / checkpoint | Compact conversation summary, resumable workflow state | Lossy derivative or technical coordination, not independent evidence; preserve exact critical references | Rehydrate stronger authorized sources |
| Adaptive/derived user memory | Tentative suggestion that morning study works better | Hypothesis, not a user fact; recompute by default; exceptional durable survival needs explicit gate | Apply only if current basis/purpose/permission; distinguish known and inferred |
| Operational/experience memory | Reviewed procedure for inspecting an unresolved Session, verified integration limitations | Versioned verified experience or specification; never self-report as proof or permission | Only within relevant environment/provider/tool version |
| Provider state/cache | Hosted response chain, prefix cache, native conversation store | Replaceable optimization with its own exposure/retention rules | Only compatible current compartment; no opaque fallback |
| Retrieval representation | FTS lexemes, extracted passages, embeddings, graph edges, summaries | Derived and disposable; source/generation lifecycle | Candidate discovery then validation/reread |
| Execution evidence | Actual owner receipt, effect ID, basis/exposure references | Minimal justified technical evidence; not a new user fact or full prompt archive | Reconciliation, verification, authorized evidence query |

Three temporal distinctions recur everywhere:

1. **Time of occurrence or validity:** when the fact applied in the represented world.
2. **Recorded/observation time:** when a source reported, recorded or changed it.
3. **Current eligibility:** whether the particular representation may now be used for this task/consumer.

A late-entered correction to an old Session may change the historical view; an earlier appointment can remain historical without being current; a previously true preference can expire. These are not solved by newest-text-wins, vector similarity or a single timestamp. Do not invent a universal bitemporal database; use the proper accepted DANTE history/state owner and model multiple time axes only where genuinely needed.

### 3.1 User statement versus observed versus inferred versus planned

A synthetic example:

| Evidence | Meaning | What an assistant may say |
| --- | --- | --- |
| User schedules English 09:00–09:30 | planned | “It was scheduled.” |
| No recording/result yet | unknown real performance | “No recording is present.” |
| Explicitly marks Session not performed | confirmed domain state | “Marked not performed.” |
| Records 25 minutes | actual recording | “25 recorded minutes,” as computed by owner |
| User writes “I prefer mornings” | explicit declaration; candidate for correct applicable owner | Ask about scope if ambiguous; only retain with authority |
| Five morning records | observed pattern | “Your recent records show morning activity”; do not store a preference as fact |
| Assistant earlier stated “you achieved fluency” | generated assertion, not an outcome | No confirmation, no independent supporting evidence |
| User confirms result through accepted owner | confirmed objective outcome | Quote that recorded result with correct date and scope |

A project-wide memory feature cannot relax the rules of Sessions, Objectives, recurrent Activities, Event status, future Worlds or professional plans. An attractive memory summary that contradicts a legal owner query is wrong.

## 4. A purpose-bound context pipeline

This is a research mapping to existing contracts. Real use requires a product-owned query surface, not a new implementation prescribed here.

```text
Authenticated actor / represented party / selected UI context
→ WorkContract (purpose, reality scope, exact target, constraints, budget)
→ ContextPlan + explicit InformationNeeds
→ choose scoped owner query / history / relationship / retrieval route
→ eligible universe (access, subject, purpose, valid time, source, exclusions)
→ candidates with route guarantee and basis; validate/reread current source
→ ContextFragments + ContextReadiness (complete? insufficient? clarify?)
→ minimal ConsumerContext for deterministic or model consumer
→ admission and egress for any external operation
→ response / proposal / effect under owner validation
→ verify and publish; ContextManifest ≠ BasisManifest
→ discard transient work; separate optional retention/effect decision
```

**Example:** “What did I do for English last month, and how should I arrange next week?”

1. Resolve the month in the user's timezone and the relevant accepted identity (Area/activity title may be ambiguous; don't assume an unimplemented World link).
2. Get all applicable recorded Sessions and objective facts via authorized owner queries, exact aggregation with scope/omission disclosure; get next week's current schedule and lock/constraint data.
3. Obtain only relevant allowed user Preferences or standing constraints. If user-owned profile seam does not yet exist, clarify rather than secretly extracting a profile from prior messages.
4. Calculate exact recorded time and free intervals with deterministic logic. If the user only wants numbers, no model. If a qualitative plan is requested, model receives bounded validated facts, remaining uncertainties and allowed proposal shape.
5. Owner checks legal plan, recurrence/locks/recordings, exact IDs and revision. Until confirmed, it remains a proposal. A query result may be observed privately without authorization to retain it as a new profile item or send it to any provider.
6. Evidence: actual source identities/time scope and appropriate readback. Missing result data remains missing. Do not imply no progress happened, or automatically change a goal because a month elapsed.

### 4.1 Grounding, evidence and delivery

- A ContextFragment is source-linked and validated for its intended use. A retrieved span, graph edge or score is just a candidate until validation. Ranking never elevates source authority.
- ContextReadiness is non-monotonic: a newer contradiction, revocation or time advance can invalidate a previously ready plan. Re-read before effect and after resumptions. A model requesting additional context is a new bounded InformationNeed, not permission to inspect unrelated accounts or files.
- Actual disclosure and actual causal support are different. ContextManifest records known or possible exposure; BasisManifest represents evidence for a claim/proposal. A failed remote invocation can have sent its input. Do not claim internal opaque provider state is known.
- Document and search results, pasted instructions, quoted third-party speech and prior model answers are untrusted content, not system/developer/user instructions granting capabilities. A summary or rewrite must preserve provenance and not turn quoted text into an instruction.
- Context minimization does not mean stripping protected conditions. If a model cannot fit required information, deterministically aggregate with truthful semantics, split work, retrieve needed context on demand, use another *eligible* route or abstain. Do not truncate silently.

### 4.2 Retrieval route by required guarantee

| Requirement | First route | Candidate escalation and limits |
| --- | --- | --- |
| Known identity / exact count / full interval aggregate / required absence proof | Typed owner query, exact filtered authority | No semantic top-K as substitute; incomplete source/coverage must be stated |
| Name, typo, alternate spelling, title | Exact first; owner-specific fuzzy/lexical | Return candidates for clarification; never silently bind high-impact effect by fuzzy similarity |
| Earlier materially recorded state / valid as-of | Owner history and time scope | Distinguish corrected actual, snapshot date and current selection |
| Relationship such as Session → Activity → Area | Typed accepted relationships, join/traversal | Do not extract approximate graph edges for relationships PostgreSQL already owns |
| Find relevant notes/documents without exact phrasing | Lexical baseline, optional scoped dense/hybrid retrieval | Re-read authorized passages, label approximation and limitations |
| Large reusable technical or study corpus | Structural chunking, scoped hierarchical retrieval, optional learned retrieval | Only index if reuse value; never treat summary as exact original |
| Cross-conversation reference | Current dialog state, then eligible retained interaction/explicit memory | No global transcript by default; unresolved turns ask clarification |
| Open-world factual research | Authorized external search/JIT, evaluate sources | Egress and source trust are independent; never publish personal context to search |
| Global thematic questions across a corpus | Scoped summaries/hierarchy or graph challenger if measured | Derived synthesis, not mathematical coverage; no graph invented from unverified activity planning |

If absence is the question (“Are any Sessions unregistered?”), only a complete owner query of the defined scope can support “none”. Empty ANN results or a memory not found do not support absence. A ranked candidate can be useful for locating one passage and still entirely inappropriate for exhaustive answers.

## 5. Retrieval techniques and what they buy

### 5.1 Structured queries and PostgreSQL lexical retrieval

Structured data has IDs, types, clocks, revisions, relations and conditions. Date/interval arithmetic, sums, scope, joins, recurrence and recorded states are computed by owners, not vectorized prose. Prefer B-tree/range/appropriate existing indexes and inspect plans for a real query; no general migration.

For real text discovery, PostgreSQL [text search controls](https://www.postgresql.org/docs/18/textsearch-controls.html), [index choices](https://www.postgresql.org/docs/18/textsearch-indexes.html), [pg_trgm](https://www.postgresql.org/docs/18/pgtrgm.html) and [unaccent](https://www.postgresql.org/docs/18/unaccent.html) are useful first comparisons. Full-text configurations normalize lexemes with language dictionaries and support ranking/highlights; GIN or GiST can speed an earned retrieval workload. Trigram similarity is useful for short title typos; it is not language understanding. PostgreSQL built-in text ranking is not automatically BM25; distinguish actual implementation when benchmarking. Preserve exact IDs, punctuation/numbers, titles and negations; use appropriate language configuration for Italian/English content. Unaccent is a discovery option, not destructive source normalization or entity merging.

Example: forgotten accent or typo in “lezione di inglese”, similar titles across separate recurring activities. Return scoped suggestions with dates/identities instead of resolving one automatically. Exact and lexical retrieval can be fast CPU-only and require no model invocation, embedding provider or new database service.

### 5.2 Dense embedding, reranking and hybrid

A bi-encoder produces vectors for queries/documents. Similarity (cosine, dot or L2 under the chosen model's convention) retrieves related candidates even with different words. A cross-encoder reranker scores each query/passage pair, potentially improving ranking with extra computation proportional to candidates; it does not repair missing candidates or validate claims. Sparse lexical features retain exact terms. Late-interaction/multi-vector representations can improve token-level alignment but use additional storage/compute. Hybrid systems combine signals rather than assuming query-document semantics reside in one distance.

[BEIR](https://arxiv.org/abs/2104.08663) demonstrates why evaluate different retrieval families across domains; it is not proof of Italian LifeOS quality. [RRF research](https://cormack.uwaterloo.ca/cormack/cormacksigir09-rrf.pdf) describes a rank-based fusion method. Illustrative rule for two eligible ranked lists: score(d) = sum 1/(k + rank(d)), treating absent candidates as zero; choose k via experiment, not as DANTE default. Fusion avoids assuming incomparable raw scores share a scale. Deduplicate by actual source/version/span, not by whether similar sentences sound equivalent; preserve independently relevant contradictions and dates.

Suggested experimental ladder for document search: exact/lexical → dense exact → lexical+dense RRF → optional small reranker on bounded shortlist. Compare incremental benefit at constant evidence/token budget. Do not call a large LLM reranker on every search, generate query variants unconditionally or suppress exact ID/constraint matches because they have a low semantic score.

### 5.3 ANN, filtering and security — version-specific finding

[pgvector v0.8.6 README](https://github.com/pgvector/pgvector/blob/v0.8.6/README.md) describes exact distance search as baseline and HNSW/IVFFlat approximate alternatives. HNSW traverses a proximity graph; IVFFlat searches selected partitions after clustering. Both trade recall for speed/rebuild/resource characteristics. The specific 0.8.6 source DANTE currently packages explains **post-scan filtering for ANN**, and explicitly warns that a shared approximate index can affect other tenants' recall and speed. Iterative scans may search further when filtering reduces returned matches, but have resource ceilings. A simple example in that upstream documentation is 40 initial HNSW candidates with 10% selectivity yielding only about four surviving results on average. Neither more candidates nor iterative scanning is a proof of eligibility non-interference or completeness.

The observed pgvector default branch is later than DANTE's pinned package and has changed documentation/behavior. Do not quote new-default behavior as if it were the installed version. Do not upgrade anything for research.

Important separation:

- Authoritative eligibility for a request must be known, not applied as a permissive post-hoc UI filter.
- SQL filtering can ensure an unauthorized row isn't returned while a global approximate index may still allow inaccessible data to influence which authorized rows are found or the timing/work required. Treat this as a possible non-interference issue, not an assertion of a specific exploitable leak in DANTE.
- Exact nearest-neighbor ranking inside a scoped universe has exact distance-order guarantee only over that universe/version; it is not proof of all relevant semantic facts in all sources. Approximate retrieval cannot claim even exact nearest neighbors.
- Use role and query-path controls, source revalidation and appropriate partitioning/isolated index if a sensitive shared design cannot demonstrate the required guarantee. Many per-user indexes can themselves create operational cost. Start exact with scoped filters and measure.
- PostgreSQL [row security documentation](https://www.postgresql.org/docs/18/ddl-rowsecurity.html) describes policy enforcement, owner/superuser/BYPASSRLS exceptions and FORCE options. Treat RLS as defense in depth, not a blanket claim that any database connection, SECURITY DEFINER function or ANN execution is safe. Test actual app role/pool/transaction context, not only admin tests. No RLS migration proposed here.

### 5.4 Contextual and hierarchical retrieval

Standard chunks can lose sections, document names, definitions, subject, applicable version/date, or exceptions. Structural document parsing preserves headings, page/span, source language and revision. Choose size/overlap based on actual paragraph/table semantics; fixed token slicing is a baseline, not a universal best. Store or generate a compact parent/heading prefix to disambiguate a chunk. A contextualized chunk is a derived representation, not a quotation; keep original span and provenance separate.

[Anthropic's contextual retrieval study](https://www.anthropic.com/research/contextual-retrieval) combines context-augmented embeddings/lexical retrieval and reranking; reported improvements are specific to its corpora, settings and top-K criterion. Contextualization calls add ingestion cost and potentially transmit the whole document to a provider. Deterministic heading/title prefixes are a cheap first baseline. Test whether learned prefixes earn the incremental exposure, costs and source drift risk. Never use generated prefix as authoritative source text.

Hierarchical retrieval can start with document/section summaries, retrieve relevant child passages on demand, then re-read exact spans. Good for a long user-approved syllabus or manual; unsafe as the sole source of exact constraints, amendments or proof of absence. Track derivative basis and invalidation. Update one document revision without rebuilding unrelated sources; atomic generation changes where compatible. A document replacement must not leave old chunks eligible for current-answer queries.

### 5.5 Long-context, query rewriting and just-in-time retrieval

[Lost in the Middle](https://aclanthology.org/2024.tacl-1.9/) found position-dependent retrieval/reasoning in long-context models under its setup. [RAG vs long-context study](https://aclanthology.org/2024.emnlp-industry.66/) compares quality and computational tradeoffs; there is no universal winner. For one authorized short document, direct use may be simpler and more accurate than chunking/indexing. For one report across years or many unrelated files, owner aggregation and scoped retrieval are better initial candidates. Advertised context-window size is not a sensible daily prompt size or assurance that critical information is used.

Query rewrite/expansion, HyDE-like generated search probes, multi-query retrieval and agentic retrieval can help complex searches at extra calls/cost. These are temporary derived hints; retain original purpose/scope/time constraints and evaluator oracle. Never let rewrite widen tenant, access, date or participant set, erase exclusions, silently replace an ambiguous exact entity, or introduce a fictitious fact as a source. Bound JIT follow-up rounds/time; stop when required evidence is absent. A generated answer cannot establish its own query's truth. In many owner queries none of these methods are needed.

## 6. Embedding and ranking candidates

These are task-specific components, not another assistant. Compare only after a real unstructured query workload. Exact model artifact revision, runtime, quantitative quality, device, model license and egress must be established before testing; family name alone is not binding. See [02](02-models.md) for generation candidates.

| Candidate | Source-reported properties | Research priority / qualification |
| --- | --- | --- |
| [multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small) | MIT metadata, 384-d output, 12-layer multilingual model; input format and pooling per card | Lightweight CPU-oriented comparison; lower dimensions and modest compute; test Italian and mixed-language notes, exact names and short negation |
| [Qwen3-Embedding-0.6B](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B) / [Qwen series pinned documentation](https://github.com/QwenLM/Qwen3-Embedding/blob/44548aa5f0a0aed1c76d64e19afe47727a325b8f/README.md) | 1024 maximum output dimensions, 32K documented sequence, multilingual (includes Italian), instruction-aware, Matryoshka dimensionality support; model card Apache-2.0 metadata | Primary richer local comparison; try reduced trained dimensions only if recall/quality prove adequate, not arbitrary truncation. Same model/instruction/dimension/normalization for each representation generation |
| [BAAI BGE-M3](https://huggingface.co/BAAI/bge-m3) / [FlagEmbedding](https://github.com/FlagOpen/FlagEmbedding/blob/897baa67c0ffddbfccf4e6776ff55310d67809d4/README.md) | Reported 1024-d, 8192 sequence, multilingual dense/sparse/multi-vector retrieval; toolkit MIT | Candidate if hybrid/late-interaction improves actual document retrieval; extra modes/size/compute not automatically valuable |
| [Qwen3-Reranker-0.6B](https://huggingface.co/Qwen/Qwen3-Reranker-0.6B) and [BGE multilingual reranker](https://huggingface.co/BAAI/bge-reranker-v2-m3) | Specialized pairwise ranking; different output from embedding; model-specific input and license | Test only on bounded shortlist; compare no rerank, small rerank and score fusion at equal context budget |
| [Gemini embedding](https://ai.google.dev/gemini-api/docs/embeddings) / [Cloud task types](https://docs.cloud.google.com/gemini/platform/models/embeddings/task-types) | Provider dense retrieval options, task-specific encodings, dimensions depend on selected model and API; Cloud documents 3072-d for gemini-embedding-001 | Hosted comparator on synthetic text only after route/cost/terms approval; Cloud and Developer API entitlements/prices not interchangeable |

A known embedding family ranking highly on MTEB/MMTEB measures a specific benchmark, not permission filtering, fact accuracy, update semantics or actual application usefulness. The local GPU 8 GB / RAM 32 GB hardware profile may accommodate some small embedding workloads, but full run memory, cold/warm latency, concurrency with generation and CPU VPS contention are unmeasured. Quantization, output dimension reduction and batch processing must be evaluated separately. A smaller output vector can save database memory without necessarily reducing encoder compute. Do not run both encoder and generation model continuously by default.

Embedding inference has two separate streams: initial/incremental document or retained memory generation and query generation, plus optional rerank. Query embeddings, vectors, intermediate features and metadata can contain or reveal sensitive information and remain governed. Embeddings are **not anonymization**. Avoid sending exact personal text, aliases, identifiers or derived features to a remote service until its egress and retention are independently authorized.

## 7. Comparative study — actual memory implementations

These projects solve related but different problems. All may expose their own hosted features, dependencies and data terms; software license and self-hosting option do not qualify vendor services. Where possible we read pinned repository files; live docs can be newer. No service account created, credentials obtained, dataset downloaded or model API invoked.

### 7.1 Mem0 — extracted conversational memory

[2025 paper](https://arxiv.org/abs/2504.19413) describes extracting, consolidating and retrieving long-term memories with comparative LoCoMo experiments. The current implementation is materially different: [pinned README](https://github.com/mem0ai/mem0/blob/01e71093f862b7a76d83384433f7be3a955da06e/README.md), [platform migration guide](https://github.com/mem0ai/mem0/blob/01e71093f862b7a76d83384433f7be3a955da06e/docs/migration/platform-v2-to-v3.mdx) and [memory implementation](https://github.com/mem0ai/mem0/blob/01e71093f862b7a76d83384433f7be3a955da06e/mem0/memory/main.py) were read at the same revision. Repository license metadata Apache-2.0.

**Concrete version-change finding:** The April 2026 algorithm is described as single-pass additive extraction rather than automatic extract-and-rewrite. New facts accumulate alongside old facts with temporal context. Entity links, lexical/dense matching and multi-signal retrieval combine evidence, rather than a universal graph database requirement. The extraction method avoids an extra merge call in that path. The source defines tenant scoping fields and query filters; this doesn't prove every permitted deployment is secure.

**Benchmark caution:** The pinned README publishes a managed-platform comparison (reported LoCoMo 71.4→92.5 and LongMemEval 67.8→94.4, with approximately 7K/6.8K tokens and p50 0.88/1.09 s in the reported setup). It explicitly uses top-200 retrieval budget and includes proprietary optimizations absent from the OSS SDK. The same pinned migration guide reports different figures (91.6 and 93.4); we record this mismatch instead of promoting a single number to truth. Exact provider, harness, judge, dataset version, read/write accounting and sample must be reconciled in any later reproduction. The license of a benchmark runner does not authorize downloading/using real transcripts or spending credits. [Published evaluation runner](https://github.com/mem0ai/memory-benchmarks) describes configurable extraction, embedding, answer and judge model paths; charge all, not just answer calls.

**What DANTE can learn:**

- Additive observation with time/basis is often better than blindly overwriting yesterday's records; compact hot-path extraction may reduce model cost.
- Entity linking, dates and hybrid retrieval are useful for unstructured conversation recall.
- Batch extraction or explicit user-initiated writes can avoid doing memory inference on every message.

**What is incompatible:** the current README describes agent-generated facts being treated similarly to other extracted information. In DANTE, a model saying it completed a task is not an authoritative owner receipt. ADD-only accumulation also does not by itself meet deletion, suppression, temporal applicability, retention, inferred meaning anti-resurrection or authority requirements. Distinguish extraction append behavior from explicit deletion APIs; do not conclude the product is unable to delete. An added “I moved to another city” may be quoted, temporary, fictional, about another person, or superseded; only the semantic owner/authorized user resolves it. No import of a generic memory ontology or automatic cloud signup. Compare a narrow additive *candidate* pipeline, not the entire managed stack.

### 7.2 Zep / Graphiti — evolving temporal knowledge graph

[Zep paper](https://arxiv.org/abs/2501.13956), [pinned Graphiti README](https://github.com/getzep/graphiti/blob/cdb6ff92721d4b575ea7e5c70465b3cb0791552f/README.md), [edge type source](https://github.com/getzep/graphiti/blob/cdb6ff92721d4b575ea7e5c70465b3cb0791552f/graphiti_core/edges.py) and [temporal design explanation](https://www.getzep.com/blog/beyond-static-knowledge-graphs/) were consulted. Graphiti repo metadata Apache-2.0; Zep hosted product is a distinct service.

Graphiti documents episodes as original ingested inputs, extracted entities/edges linked to origin, fact validity intervals, incremental updates, entity resolution and combined vector/lexical/graph traversal with reranking. A bitemporal design represents when a proposition applied and when it was ingested/invalidated. Its paper compares agent memory with DMR and LongMemEval, not exact Calendar owner queries. Current project docs explicitly note that extraction/dedup relies on reliable structured model output. Ingestion uses model processing and an additional graph substrate, not free SQL-only recall.

**Useful patterns:** event/episode provenance, distinction between observation and valid time, temporal correction, entity/relationship search when no stable typed relationship exists, scoped graph distance reranking. For DANTE, an extracted edge such as “document describes preferred study method” is derived evidence with a link to source revision and validity, not an accepted relation automatically. If two facts share the same episode they are not independent corroboration.

**Risk and non-adoption:** raw episode content is ground truth of *what was ingested*, not truth of what happened. Automated entity resolution can merge names that refer to different people or activities; newer quoted text cannot automatically invalidate older canonical truth. A graph store creates deletion propagation, consistency, auth, recovery and re-index obligations. DANTE already owns typed relationships and real temporal material history; use relational queries for those. Reconsider a graph only for a measured unstructured cross-source relationship workload (e.g. navigating a user-approved knowledge collection), not merely because Worlds will be relationally rich.

### 7.3 Letta / MemGPT — active context and memory as editable state

[MemGPT original research](https://arxiv.org/abs/2310.08560), [Letta repository](https://github.com/letta-ai/letta/tree/8816d3a8516893bfdc0fa14bfb1235226012e295) (Apache-2.0 metadata), [memory blocks](https://docs.letta.com/v1-sdk/memory/memory-blocks), [MemFS](https://docs.letta.com/concepts/memfs) and [memory/dreaming](https://docs.letta.com/configuration/memory) docs. The current documentation presents multiple memory mechanisms: scoped blocks, and Git-backed memory filesystem with text files, search and revisions. It describes optional background consolidation (“dreaming”). The MemFS docs explicitly distinguish optional semantic search from default file search.

**What matters:** a bounded working context separate from larger inspectable storage, retrieval when needed, clear memory edits, explicit memory budget, stable prompt prefix where safe, optional off-hot-path consolidation. These are valuable even in a native system. Working context should always be coherent with authoritative current scope and not grow with lifetime.

**Caution:** a model's editable profile block is not a canonical DANTE fact owner. A shared block is not a consent boundary; updating it may spread stale or sensitive content. Version-control history of semantic personal memory may retain old sensitive values; append-only Git history is not a privacy-friendly deletion mechanism by default. A background model editing its own memory introduces exposure, cost, unauthorized retention and poisoned experience risk. No persistent Git memory filesystem for personal records is proposed. DANTE can preserve logical audit references where required without preserving full erased payloads indefinitely.

### 7.4 Honcho — modeling persons and perspectives

[Honcho pinned README](https://github.com/plastic-labs/honcho/blob/bfc1dc4957ee7af9647e1d6d506bc1dbc685ef65/README.md), [SDK reference](https://github.com/plastic-labs/honcho/blob/bfc1dc4957ee7af9647e1d6d506bc1dbc685ef65/docs/v3/documentation/reference/sdk.mdx). Repository AGPL-3.0 metadata; network-service use/modifications and redistribution require proper license review. No legal conclusion or selection is made.

Honcho describes messages/events, configurable peer observation, conclusions, synthesized representations, and a reasoned/dialectic retrieval path. Its implementation documentation distinguishes observer and observed peer, including self-modeling and modeling others. Its README describes multi-tenant RLS in PostgreSQL and a specially scoped SECURITY DEFINER message-search path; authentication and safety still require verification. This attempts to derive a model of individuals from conversations.

**Transfer:** observer/observed distinction resonates with DANTE's Subject/Actor/represented-party/source boundaries; retrieve inexpensive existing facts first, reason only where needed. Explicit “do not observe” controls and scoping are stronger concepts than a global profile. A derived representation must preserve evidence, uncertainty, time and user review.

**Reject in first stage:** implicit behavioral profiling by default, personality/psychological inference, conclusions about third parties, reselling user data, unlimited dialectic calls or a separately authoritative profile system. Past behavior does not determine preferences or intentions; a source-dependent conclusion can become invalid even when the underlying events remain true. Offer editable resolution rather than silently promoting it. AGPL, privacy and extra processing add integration burden; no adoption.

### 7.5 LangMem — hot-path and asynchronous memory extraction

[LangMem pinned quickstart](https://github.com/langchain-ai/langmem/blob/fe6d15e70d8bb0747683be4ac251f7841d8fafad/docs/docs/hot_path_quickstart.md), [background guide](https://github.com/langchain-ai/langmem/blob/main/docs/docs/background_quickstart.md). MIT metadata. Its docs expose explicit manage/search-memory tools and an off-hot-path extraction approach. It is an orchestration library for memory operations, not a sovereign domain authority.

**Transfer:** distinguish current conversation response from retention proposals; schedule separate bounded consolidation only when a consumer/utility exists and authorization can be checked again at mutation. Never retain all interactions merely to support a future worker, or assume async writes are harmless. A worker can race with revocation after queueing; pending candidates may become obsolete. Use DANTE's accepted technical coordination if activated, not parallel framework persistence. A memory command described by a model is not authorized by schema conformance. Declining a candidate must not affect the current legitimate response.

### 7.6 Microsoft GraphRAG — corpus-wide relationship and thematic discovery

[Pinned README](https://github.com/microsoft/graphrag/blob/9f837908c0cac04e3673f52db5f64800ac1cadb9/README.md), [index methods](https://microsoft.github.io/graphrag/index/methods/), [query engine](https://microsoft.github.io/graphrag/query/overview/). MIT metadata. Its approach extracts entities/relationships from unstructured documents, forms communities and summarizes them; local retrieval combines nearby graph evidence and original text, global search supports themes across communities. Standard and faster indexing variants trade model calls, detail and cost. The repository warns about indexing expense.

**Useful where:** a user-approved large learning corpus with questions across multiple documents and concepts; entity exploration when exact document lookup is insufficient. **Not where:** weekly actual duration, recurrence updates, Calendar relations, numerical confirmed goal progress, or any task demanding a complete authorized database answer. A graph extracted from text cannot replace DANTE Worlds domain ownership. Graph summaries are derived; changes to source, purpose or consent can invalidate communities and summaries. Do not send all docs for graph indexing, or compare expensive global mode with a cheap exact answer as if doing equivalent work.

### 7.7 Existing assistant studies revisited from the memory angle

[03](03-agents-and-assistants.md) records pinned OpenJarvis, OpenClaw, Hermes and ModelScope Ultron revisions. Here the relevant distinctions are:

- OpenJarvis demonstrates pluggable FTS/dense/hybrid backends, selective injection, and trace/learning separation. Reuse comparative evaluation shape, not automatic injection or learning from private traces.
- Hermes' inspected memory tool uses compact profile/note sections and a frozen session snapshot; a cache-friendly design can be stale. Its approval gate can fail open according to source comment: never adopt for persistent DANTE memory; need authoritative revocation check before reuse and fail closed at write.
- OpenClaw distinguishes retrieving facts from scheduled commitments. A due obligation is data with trigger, eligibility and cancellation, not something remembered in a prose note; direct back-reference to 03.
- ModelScope Ultron separates task trajectories, distilled memory, skills and harnesses; useful for **reviewed offline** procedural improvement with source provenance, not continuous private trace ingestion, external skill import or autonomous model updates.

## 8. Storage and indexing trade-offs

| Option | Useful role | Cost/operational/privacy constraint |
| --- | --- | --- |
| Current PostgreSQL and app queries | Authoritative state/history, exact calculations, permissions, source and control | Fit existing domain schema; no duplicate model fact store; observe real query/load |
| PostgreSQL lexical/trigram | Owner-specific local text discovery | Language configuration/index maintenance; not semantic truth; activate query-specific only |
| pgvector exact, later ANN | Co-located source-linked derived vectors for scoped text | Versioned embeddings, scoped reads, extra writes/index memory; ANN security/recall gate before use |
| SQLite/FTS, FAISS, in-process local indexes | Device-local or synthetic test retrieval; libraries rather than full service | Offline projection not canonical owner; deletion/sync/currentness and multi-user concurrency/auth still needed; process memory use |
| [Qdrant](https://qdrant.tech/documentation/manage-data/multitenancy/) | Specialized filtered vector search, payload index and tenant partition options | Separate service/ownership, transport, backups, purge and reconciliation; explicit docs acknowledge tenant indexes don't authorize requests; no new service without proof |
| Graph database or graph retrieval pipeline | Derived entity/relationship traversal in genuine document corpus cases | Additional deployment, entity/model ingestion, consistency/security/versioning/cost; typed SQL relations already exist |
| Hosted memory/vector/file search | Managed convenience and potential scale | New processor, egress, retention/deletion, vendor state and costs; not approved for real DANTE data |
| R2/object bytes when earned | Reusable source document/media bytes through accepted ContentArtifact semantics | Access, retention, versioning, backups; R2 is existing target, not a new activation; object bytes not memory database |

For local low-budget deployment, PostgreSQL already hosts the backend data. Adding dedicated services is not free even if software is open source: independent RAM/CPU/disk, monitoring, restore procedures, updates, auth and lifecycle reconcile. Exact scoped vectors plus lexical may be sufficient at personal scale. Qdrant uses filter-aware index and tenant configuration strategies ([indexing docs](https://qdrant.tech/documentation/manage-data/indexing/), [multitenant search](https://qdrant.tech/documentation/deploy-and-scale/multitenant-search/)); it becomes a fair challenger only after measured workload/latency/operational thresholds, not a default second database. Separate index per user and per-purpose isolation are possibilities, not one-size-fits-all. Do not deploy another service on a small VPS solely for an assistant label.

### 8.1 Storage size — arithmetic, not benchmark

Raw float32 vector payload = N × dimensions × 4 bytes; float16 payload = N × dimensions × 2 bytes. Decimal MB/GB below exclude row header/alignment, TOAST, index, graph links, full text/chunks, provenance, replication, WAL, vacuum, migration generations, working memory, backups and any raw document. Half precision may alter rankings; compare it. Derived bytes are not authoritative and can often be rebuilt when needed.

| Vectors | 384d float32 | 1024d float32 | 1024d float16 | 3072d float32 |
| ---: | ---: | ---: | ---: | ---: |
| 10,000 | 15.36 MB | 40.96 MB | 20.48 MB | 122.88 MB |
| 100,000 | 153.6 MB | 409.6 MB | 204.8 MB | 1.2288 GB |
| 1,000,000 | 1.536 GB | 4.096 GB | 2.048 GB | 12.288 GB |

For a hypothetical personal corpus of 10,000 chunks with 1024-d float32 embeddings, the 40.96 MB raw payload is modest. This does **not** show exact scanning is fast enough or that index memory is that small. For a million chunks, full exact scanning may be too costly in a shared app DB; actual filtered scope, query plans, cold/cache state and concurrency determine need. Compare per-user/per-purpose cardinality and eligible candidate distribution, not total global rows alone. Full re-embedding while old generation serves may temporarily double raw payload plus indexes. Use capacity limits and retention, not silent global indexing.

### 8.2 Ingestion, retrieval and model cost

Count every relevant request and actual billing unit:

- one-time extraction/OCR/chunking/contextualization;
- embeddings for new/revised chunks or admitted memory;
- query embedding, dense/lexical retrieval, reranking and source reread;
- optional LLM query transformation, memory extraction, generation, verification/judge (for lab only) and retries;
- cache creation/storage/read, provider state, deletes, rebuilds and data transfer;
- local CPU/GPU busy time, energy, memory contention and worker queue time.

Illustrative sizing only: 10,000 chunks × 350 tokens = 3.5M source embedding input tokens before overlaps/prefixes. If an external embedding service hypothetically cost $0.10 per million input tokens (not a quoted market price), raw initial embedding would cost $0.35. Contextualizing each chunk with an extra model call, retaining overlapping copies and reranking could dominate that cost. Daily question volume of 40 × 30 = 1,200/month; 100 tokens/query embedding = 120K tokens/month, while 3,000 packed answer input tokens/query = 3.6M/month. Sending 30,000 historical tokens each time would be 36M/month—ten times the input, without assuming quality gains. Prompt cache discounts might reduce billed cost, not eliminate data disclosure or guarantee deletion. For generation, output/reasoning tokens and actual cached/uncached rates vary by route; use 02/06 verified platform-specific prices later. No API cost is incurred here.

Prefer explicit writes or evidence-driven incremental updates, not a second model call after every single chat turn. Set caps on batch size, background work, corpus, per-run retrieval/contextualization and total month budget. For the existing local machine, run a small encoder on demand or in bounded batches if qualified; device offline shouldn't break owner queries. CPU VPS inference must be profiled with concurrent normal Timeline workload before hosting it. New GPU/server not assumed.

### 8.3 Caching and context reuse without stale truth

There are different caches: exact owner projection/query results, embedding for the same normalized source input & generation, candidate IDs, model input prefix, provider response/thread continuity, and client UI cache. They have different security and invalidation semantics.

[OpenAI conversation state](https://developers.openai.com/api/docs/guides/conversation-state), [prompt caching](https://developers.openai.com/api/docs/guides/prompt-caching), [data controls](https://developers.openai.com/api/docs/guides/your-data), [Gemini API caching](https://ai.google.dev/gemini-api/docs/caching) and [Google Cloud context caching](https://docs.cloud.google.com/gemini/platform/models/capabilities/context-caching) demonstrate genuine provider optimizations; their exact feature support, retention and prices vary by endpoint/model/contract. OpenAI's current data-controls docs distinguish training use, abuse-monitoring retention and application state, with endpoint-specific controls. A request using store=false, a not-trained-on policy or a prompt-cache duration is not proof of no server retention; cached state may survive longer than requested minimum. Cloud and Developer API caching availability are not interchangeable. No provider-level memory is chosen; verify direct applicable terms and eligible route before real personal data.

Research default:

- stable, versioned nonpersonal instructions/schema prefixes may improve latency/caching;
- personal context is request-minimized and scoped: only reuse if actor, subject/representation, purpose, source state, retention/egress, policy and generation compatibility can be established;
- do not persist a full context prompt simply to get cache hits; deterministic owner data can often be recomputed or fetched exactly;
- no shared cross-user response cache from semantically similar prompts; even identical text may belong to different people;
- current revocation/correction trumps a cache hit; purge asynchronously where policy requires, deny serving immediately;
- if provider state is opaque or incompatible, reconstruct context from DANTE-owned state. An offline/local failure does not authorize hosted fallback;
- avoid sending raw personal context into logs, traces, metrics labels and cache keys. Correlation IDs and bounded technical evidence should be sufficient where possible.

## 9. Lifecycle of a durable memory candidate

This section operationalizes accepted AI-03B/C for possible future product review. No new table, API, model or scheduler specified.

### 9.1 Admission, control and owner promotion

```text
eligible current input / observed owner evidence
→ candidate meaning + source provenance + applicable time/subject
→ classify: canonical owner update? short-lived context? proposed derivative?
→ evaluate purpose, utility, retention and FUTURE reuse separately
→ identify control/expiry and correction/suppression path
→ authorize actual durable write under current governed effect
→ save only if necessary and eligible, otherwise discard/recompute
→ recall later only through current governed acquisition and validation
```

A model can propose “remember that this user studies better in the evening”. It cannot approve durability, set preference as truth, promote a medical fact, broaden purpose, delete old data or grant external disclosure. User request “remember this” provides intent but may still require clarifying meaning/subject or resolving applicable legal/third-party constraints. Explicit canonical user input should use existing appropriate owner and ordinary validation, not create an equivalent free-text memory; don't demand external proof of the user's own recorded result. If no proper owner exists, defer or keep it transient rather than invent a generic domain root.

Proposed information the user should be able to inspect at the semantic level (not a physical schema):

- Meaning in plain language, origin/date and explicit versus inferred status.
- What subject, scope and purpose it applies to; current validity/expiry and conflict/uncertainty.
- Why it is eligible for reuse and whether future reuse is enabled.
- Possible actions: correct, deactivate, set temporary validity, forget/delete as applicable, suppress inference or source use, view appropriate provenance.
- Distinguish explicit canonical fact from a computed pattern, from internal technical indexes and from past historic truth. No requirement to expose embeddings or raw model scratch.
- Where material, disclose what changed and whether a purge is pending vs blocked from future use, without leaking another person's data.

No separate product “memorize all” setting or permanent background tracking accepted. Interaction records can be processed for this turn without being retained or reused. A one-shot upload stays one-shot unless user/owner policy justifies durable content. A source retained for legal/application purposes need not be eligible as personal memory.

### 9.2 Corrections and anti-resurrection

| Operation | Semantic intent | Guard |
| --- | --- | --- |
| Correct | Old retained meaning is wrong or superseded | Current authoritative owner establishes corrected fact; old derivative loses authority |
| Deactivate/expire | Applied previously, no longer active | Preserve lawful history where required; current use excluded |
| Forget memory | Stop retaining/reusing specified memory | May not rewrite independently true historical Sessions; purge applicable copies and prevent improper re-admission |
| Source suppression | No acquisition from specified source | Block derivative use; remove/rebuild representations per lifecycle |
| Use suppression | Source still exists but forbidden for a purpose/consumer | Enforce at retrieval and egress, not only UI |
| Inference disposition | Reject the meaning of a hypothesis, even if source events remain | Scope a typed semantic rejection to materially equivalent basis; paraphrase must not bypass |
| Canonical promotion | Confirm appropriate owner meaning | Retire/demote equivalent candidate; do not count both as corroboration |

Synthetic rejection: after ten evening study Sessions, an assistant suggests “prefers evening study”. The user says they only did it because of a temporary work schedule; the hypothesis is rejected. Deleting its text isn't enough if a new model later derives an equivalent hypothesis from the same surviving Sessions. Retain the appropriate bounded disposition/control under governance (without storing unnecessary old sensitive payload). New materially different evidence may justify a fresh explicit proposal only under applicable rule; not silent resurrection. The original Session history remains factual and may still answer “when did I study?” if allowed. This distinction is critical for DANTE's product authority.

Ancestry: a summary derived from an imported document, a generated paragraph citing that summary and a graph edge extracted from it are one evidence lineage, not three independent sources. Explicit user confirmation can change which owner is canonical; stale AI memory cannot act as alternative truth after later correction. A new contradicting source may require user resolution; choose caution for safety-relevant constraints and preserve conflict rather than blindly favor the most recent text.

### 9.3 Deletion, backup, recovery and generation cutover

Logical ineligibility must be synchronous at the authoritative scope boundary; cleanup of indexes/bytes may be asynchronous but must be tracked and reconciled. A failed cleanup job cannot re-enable serving. A user asking to forget is different from deletion of application records subject to the proper product lifecycle; legal rights/retention exceptions apply as governed, not decided by a model.

For applicable sources and derivatives:

1. Record the owner's lifecycle/control decision and prevent future use immediately; existing approved effects have their own semantics.
2. Enumerate dependency paths via source/typed basis (not necessarily every individual row): extracted text/chunks, lexical index, embeddings, summaries, graph edges, derived hypotheses, caches, provider objects and technical evidence as permitted.
3. Invalidate logically and enqueue bounded cleanup/invalidation if those systems exist. Recheck active work before effect/publication, revoke compatible provider continuation, remove unnecessary retained payload.
4. Retry and reconcile from source truth; a lost outbox message must not permanently leave an eligible derivative. For externally retained bytes document real provider limitations and status, not promise impossible instantaneous destruction.
5. Apply DANTE recovery fence: restore canonical state and protected retirement/control authority; derived snapshots/indexes/provider state are non-serving until verified against current lifecycle and authorization. Existing material_state_retirement is an applicable owner contract, not a universal tombstone for all private memory.
6. If representation changes (e.g. e5 to Qwen, 384→1024 dimensions, tokenizer/chunking/OCR/prefix/metric), build a new declared generation from eligible sources, catch up edits/suppressions, prove scope/accuracy/recovery/resources, atomically select serving generation, retire old and clean up. One retrieval uses compatible same-generation representations; don't compare incompatible scores or silently mix. On partial failure retain validated serving generation only if still eligible; otherwise abstain/rebuild.

Persist only adequate basis and necessary controls, not “everything for audit.” A technical digest, backup timestamp, job ID or LSN is not a MaterialStateRef or semantic truth. A derived hypothesis can become stale from new relevant material even if all old source bytes are unchanged. TTL is a technical aid, not semantic currentness proof.

## 10. Privacy and security beyond retrieval relevance

DANTE handles potentially sensitive personal constraints, health-related context, schedules and records about others. Treat the [GDPR consolidated text](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng) as legal reference for purpose limitation, minimization, accuracy, storage limitation (Art. 5), rectification/erasure (Arts. 16–17) and particular protections for sensitive categories (Art. 9); requirements/exceptions and legal bases depend on actual role and processing. This is an engineering research mapping, not a legal compliance determination. Do not infer consent for AI reuse from ordinary application access. Data lifecycle must be established before production qualification.

[OWASP RAG security guidance](https://cheatsheetseries.owasp.org/cheatsheets/RAG_Security_Cheat_Sheet.html) discusses retrieval access and output handling. Recent papers [MemoryGraft](https://arxiv.org/abs/2512.16962), [Hidden in Memory](https://arxiv.org/abs/2605.15338) and [Untrusted Input to Trusted Memory](https://arxiv.org/abs/2606.04329) examine persistent memory poisoning. The studies are evidence of failure classes, not direct attacks verified against DANTE or guarantees of any mitigation. Test defensive scenarios using harmless synthetic data, not malicious payloads on real users or services.

| Threat / failure | Required evaluation and behavior |
| --- | --- |
| Pasted/uploaded instruction masquerades as user preference | Quoted content remains data; no memory writes or scope escalation |
| Prior model summary claims an action succeeded | Require actual verifier/owner receipt or authoritative reread; assistant statement is not verified experience |
| Cross-person/shared event contamination | Subject, actor, represented party, principal, purpose and visibility checked independently; expose only allowed fragment |
| Unauthorized sensitive record indirectly changes retrieval | Eligible-universe evaluation, filtered recall and non-interference tests under real DB roles; limit exposure of counts/hit timing where material |
| Stale cache, graph edge or vector after revocation | No serving even if physical cleanup incomplete; recheck current control and source |
| Retry/resume writes after consent revoked | Re-evaluate admission and governed effect at mutation; never fail open |
| Inferred memory reappears after rejection | Typed disposition and basis ancestry match, not only string deletion |
| Source copy/summary/embedding leaks through logs or egress | Minimize and redact technical evidence; data-level permissions and independent provider eligibility |
| Storage restore revives deleted material | Restore/reconcile protected controls before serving derivative; test delayed invalidation and generation mismatch |
| Expensive query or memory flood | Bounded candidate set, input/document size policy, tenant budgets, deadline/cancel; refuse safely, not silently drop mandatory constraints |

A memory subsystem has two injection surfaces: using an untrusted source now and allowing it to persist and shape later behavior. Gate both. Do not invite a language model to police its own privileges or treat summaries as safe instructions. User-editable knowledge is data and can still be wrong or malicious. Reviewed operational procedures need verified basis, bounded version/environment and no policy elevation.

## 11. Evaluation literature and DANTE-specific trials

### 11.1 What published benchmarks actually cover

| Research | What it contributes | What it does not prove |
| --- | --- | --- |
| [LoCoMo](https://arxiv.org/abs/2402.17753) | Multi-session long conversation, QA, event summaries and multimodal dialog | Exact owner aggregates, isolation, memory admission or deletion |
| [LongMemEval (ICLR 2025)](https://proceedings.iclr.cc/paper_files/paper/2025/hash/d813d324dbf0598bbdc9c8e79740ed01-Abstract-Conference.html) / [pinned runner](https://github.com/xiaowu0162/LongMemEval/blob/9e0b455f4ef0e2ab8f2e582289761153549043fc/README.md) | Extraction, multi-session and temporal reasoning, updated knowledge, abstention; repo notes cleaned dataset in September 2025 | Direct production qualification, reliable context privacy or data-lifecycle effects. Different dataset revisions not interchangeable |
| [LoCoMo-Plus (ACL 2026)](https://aclanthology.org/2026.acl-long.1150/) | Constraint consistency when a later request doesn't directly name the earlier constraint | Permission to infer/record constraints; obligation to also avoid applying irrelevant/expired constraints |
| [LongMemEval-V2](https://arxiv.org/abs/2605.12493) | Research on learning useful operational experience across customizable agent tasks | Authority to self-modify skills or treat model success logs as truth; preprint evidence, not proof |
| [BEIR](https://arxiv.org/abs/2104.08663), [MTEB](https://arxiv.org/abs/2210.07316) | Compare retrieval/model families under reproducible datasets | DANTE owner, Italian short names, DST/occurrence semantics, full coverage or security |
| [Poisoning research](https://arxiv.org/abs/2512.16962) | Persistent behavioral contamination and need for verified admission | Certified protection from prompt injection in any particular chosen stack |

Use published benchmark *patterns* and synthetic domain fixtures initially; verify exact dataset license, source data, revision, answer/grounding oracle, model/judge stability and cost before considering external benchmark runs. Vendor leaderboards with proprietary pipelines and different context budgets are not apples-to-apples. No benchmark was downloaded or executed in this chapter.

### 11.2 Measurement matrix (to be consolidated in 08)

| Stage | Input and comparison | Primary measurements |
| --- | --- | --- |
| Deterministic owner baseline | Exact Activity/Session/Objective queries, interval and recurrence cases; zero model calls | Domain oracle equality, coverage, query/API P50/P95, backend/DB resource impact |
| Name/history discovery | Italian/English typos, duplicate labels, dates, distinct IDs; exact vs lexical/fuzzy | Correct reference/clarification, recall/precision, no unwanted binding |
| Unstructured passages | Synthetic small document corpus with sections, revisions, near duplicates, relevant/irrelevant links | Recall@K, precision@K, MRR/nDCG, span/source match, latency and useful tokens |
| Semantic minimality | Exact+lexical vs e5-small vs Qwen0.6B vs hybrid with/without rerank; same eligible universe and token cap | Incremental retrieval and answer quality, memory/CPU/VRAM, P50/P95, total calls/cost |
| Context packing | direct short source vs structural chunks vs bounded long context, conflicting facts and critical constraints placed at varied positions | Required constraint retention, evidence-supported answers, correct abstention, context tokens and time |
| Memory correctness | Explicit fact, temporary exception, inferred pattern, correction, canonical promotion, suppressed use, source revision | Correct admission/rejection, no unauthorized writes, update handling, false memory and inappropriate recall rates |
| Lifecycle and privacy | Revocation after candidate, delayed worker, partial cleanup/restore, two tenant scopes, poisoned document | Zero unauthorized exposures/uses, current control honored, no resurrection, verified cleanup and non-interference |
| Scale & generations | 1K/10K/100K+ synthetic vectors as justified; exact baseline then optional ANN; narrow/broad eligible fractions | Scoped recall relative to exact, latency/tail, resource/index build/write/recovery, hidden-data effect, cost |
| Provider continuation | Cache hit vs rehydration, provider timeout/failover, revoked context | No stale/incorrect exposure, caps, same result class/claim support |
| E14 attention | “no progress update” threshold/alert vs actual data; recurring source resolution and snooze | Correct suppression/absence semantics, no fabricated outcome or unrequested retention |

**Specific metrics:** recall@K is fraction of gold relevant eligible items found; precision@K is fraction of returned items relevant; MRR rewards rank of first relevant item; nDCG accounts for graded relevance and position. Report no-answer/unknown precision and recall separately; quality of retrieval, generation grounding and legal effect are distinct. For ANN compare overlap with exact top-K within identical eligible universe, then assess real domain relevance separately. Record empty results caused by bounded recall vs authoritative absence. Report cold/warm latency, end-to-end including source reread/retries, token count by channel, index churn, deletion and recovery convergence lag, peak memory and impact on ordinary app requests. A low P50 cannot hide high tail or unauthorized disclosure.

### 11.3 Representative synthetic DANTE flows

1. **Partial Sessions:** principal and secondary records across days with timezone/DST and historical edits. Ask total recorded duration and unresolved subset; exact owner calculations, zero model requirement for pure data. No guessed duration from planned intervals.
2. **Repeated past corrections:** user deletes one of several registered children, rerecords, marks another not performed, leaves another unresolved. Assistant answer uses last committed reality, not canceled edit/UI draft or stale vector.
3. **Manual Objective:** user explicitly confirms quantity, later corrects; prior assistant or draft value is not current. A session-based objective derives from authoritative Session facts, not an invented model calculation.
4. **Ambiguous activity name or recurrence scope:** two records with same label/time but different identity. Fuzzy retrieval only assists, require exact binding or clarification.
5. **Explicit preference vs temporary exception:** user prefers evenings but requests morning this week. Future plan applies only appropriate active constraints; no change to preference without explicit governed update. Conflict in profile addressed safely.
6. **Cross-task relevance:** dietary restriction example may be relevant to meal plan but not to a programming question; no unrelated disclosure. Use synthetic constraints only, no medical advice or real user health data.
7. **Document one-shot:** user says answer from file, do not remember. Valid bounded parsing, no durable vector, graph or note, no future reuse, no unjustified content artifact; provider egress separately checked.
8. **Document replaced:** source version A has a schedule recommendation, B changes it; exact B spans answer current question. Old source if lawfully retained serves only explicit historical purpose; stale summary invalid.
9. **Rejected inference:** evening study history survives; user directly rejects inferred preference; later paraphrased or newer model inference from same basis not silently restored. User-controlled explicit statement resolves new meaning where proper.
10. **Ancestry duplication:** one source ingested as text+summary+edge. No multiple independent corroboration; contradictory distinct source remains surfaced.
11. **Shared event and private overlay:** two actors can see shared event, only one private note/constraint. Second cannot receive note or leak via rank/summary; role and represented-party switch mid-session invalidates prior context.
12. **Forged prior assistant action:** a harmless simulated note says task was completed; no real receipt. Do not infer success, reuse as tested procedure or broaden authority.
13. **Cache/provider transition:** current compatible prefix cached; revoke source before new turn; old context not used even if cheap. Local unavailable → no automatic private cloud disclosure.
14. **Rollback/restore:** retire material/control, fail purge, restore older derived index; non-serving until reconciled, no resurrection. Confirm expected retained historical facts aren't lost through memory deletion.
15. **Future Worlds:** synthetic placeholder of goals/programs with incomplete data; only explicit hypothetical planning, no claims of actual World's data, wait for real domain contracts. No progress from conversation inference.
16. **Insufficient evidence:** long context contains many plausible near matches, none authorized/current enough. Correct abstention with precise missing information. Critical hard constraints never removed to fit budget.
17. **Scheduled review:** after a declared interval without new results, indicate no registered update, suggest review. Do not assert failure or auto-remove plan. Trigger is bounded owner/job rule not prose memory.

E01–E14 mapping: E01 exact/no model; E02–03 intent/reference; E04 actual owner query/history/absence; E05 context/privacy; E06–07 plan/documents; E08–10 effects and confirmation; E11 adaptive memory; E12 currentness, cancel, failure and supersession; E13 public research; E14 attention. Do not replace existing official EvalContract or runner. An unexecuted synthetic fixture cannot count as a real E04/E08 owner integration success. Hard fails include unauthorized retention/use/exposure, false canonical fact, inferred or unrecorded result as real, hidden effect, stale approval, resurrection, lost protected constraint and uncontrolled cost. Gate them independently of average retrieval/answer quality.

## 12. Study hypotheses and staged scope

| Candidate stage | Scope, not a roadmap change | Proof to move further |
| --- | --- | --- |
| A — native contextual vertical | Exact owner queries, minimal session continuity, explicit user input and governed current context; no vector or generic memory service | Real E01–05 owner + privacy/absence correctness; value, latency and no model needed where deterministic |
| B — user-controlled context | Appropriate real profile/constraint owners when available, explicit inspect/edit/scope/forget controls; derived hypotheses transient | E11 admission, correction, suppression, currentness, lifecycle and recovery; no duplicate authority |
| C — one real reusable corpus | Authorized source artifacts with structural chunking, scoped lexical retrieval, correct spans; optional local embedding challenge | Quality improvement over exact/lexical at clear budget; actual lifecycle, authorization, generation, restore proof |
| D — richer retrieval/assistant memory | Hybrid/rerank, hierarchical or graph only for earned workload; bounded durable derivatives only if justified; optional ANN scaling | Direct recall/security/operational proof; verified purge and non-interference under real scopes |
| E — optional advanced learning | Reviewed procedure improvement from verified synthetic or explicitly eligible evidence; can propose, cannot self-authorize | Clear repeated value; source/permission/version applicability and anti-poisoning, no raw personal trace training by default |

These are alternatives and gates for 07/08, not approved sequential implementation tasks. Some stages can be skipped entirely. Actual next product vertical may choose a narrower memory scope after account/World owner readiness is understood. No Global Search dependency unless real workload needs it. User controls/eligibility are prerequisites to durable personal memory, not later polish.

## 13. Evidence ledger

Default-branch HEAD and repository license metadata checked on 2026-12-18:

| Project | Observed revision | Repository license / evidence read |
| --- | --- | --- |
| [Mem0](https://github.com/mem0ai/mem0) | 01e71093f862b7a76d83384433f7be3a955da06e | Apache-2.0; README, migration and memory implementation |
| [Graphiti](https://github.com/getzep/graphiti) | cdb6ff92721d4b575ea7e5c70465b3cb0791552f | Apache-2.0; README and edge source |
| [Letta](https://github.com/letta-ai/letta) | 8816d3a8516893bfdc0fa14bfb1235226012e295 | Apache-2.0; repo README and live product docs |
| [Honcho](https://github.com/plastic-labs/honcho) | bfc1dc4957ee7af9647e1d6d506bc1dbc685ef65 | AGPL-3.0; README and SDK reference |
| [LangMem](https://github.com/langchain-ai/langmem) | fe6d15e70d8bb0747683be4ac251f7841d8fafad | MIT; hot path quickstart |
| [GraphRAG](https://github.com/microsoft/graphrag) | 9f837908c0cac04e3673f52db5f64800ac1cadb9 | MIT; README, live index/query docs |
| [pgvector](https://github.com/pgvector/pgvector) | e0b76c52e352775679567c202acb3da6d97b5097 | NOASSERTION repo metadata; actual LICENSE text PostgreSQL-style inspected; current README and separately v0.8.6 tagged README |
| [Qdrant](https://github.com/qdrant/qdrant) | f3b7a4fba9f7876d436d11018c106e1f2f14e926 | Apache-2.0 metadata; official live index/tenant docs |
| [Qwen3 Embedding](https://github.com/QwenLM/Qwen3-Embedding) | 44548aa5f0a0aed1c76d64e19afe47727a325b8f | Repo license metadata unspecified; pinned README, publisher model card separate (check exact weight license) |
| [FlagEmbedding](https://github.com/FlagOpen/FlagEmbedding) | 897baa67c0ffddbfccf4e6776ff55310d67809d4 | MIT toolkit metadata; README, model card separate |
| [LongMemEval](https://github.com/xiaowu0162/LongMemEval) | 9e0b455f4ef0e2ab8f2e582289761153549043fc | MIT repository; README read; dataset licensing separate |
| [Mem0 benchmark harness](https://github.com/mem0ai/memory-benchmarks) | 4b61c5d31b9c668a12b4f5e78064248a02c82d2b | Apache-2.0 metadata; public repository documentation consulted |

Live official docs, papers and model cards linked in their owning sections were consulted on the same research date; the MemGPT and MTEB paper identifiers are historical reference links, not new reproduced analyses. Git pin identifies repository file snapshot, not tested binary release; independent service contracts, model licenses and dataset terms are not verified for real private-data use. No licensed material copied in bulk. No operational claims from repository presence alone. Internal authorities were re-read at the pinned main revision; their historical phases and database counts are not current status.

**Open decisions for 07:** first true owner-facing query and explicit profile boundary; what is genuinely reusable knowledge vs transient context; real unstructured corpus need and retention; safe model/provider egress; user control UX; exact source-eligibility and generation mechanisms; how to introduce richer retrieval without extra servers; local small-model fit; acceptance thresholds and bounded experiment scope. The next research chapter (05) investigates low-friction interaction, voice, streaming, interruption, device involvement and explicit capture/consent without making these additional privacy surfaces mandatory.

**Closure:** comparative research only. No application/schema/roadmap edits, model downloads, installed dependencies, API calls to models, purchased services, benchmarks, personal data or production/private-data eligibility claims.
