# 03 — Agent runtimes, personal assistants and proactive assistance

**Status:** comparative research; no selection, integration or product architecture approval.  
**Date:** 2026-12-18 (Europe/Rome).  
**DANTE reference:** [01 — pinned baseline](01-dante-baseline.md), main 3bc6acb015bdd621af46088493ac6125ce5264a8. Model qualifications and compute assumptions remain in [02 — models](02-models.md).

## 1. Scope and conclusions

The question is not which assistant to clone. It is which runtime patterns will let DANTE operate as a personal assistant across its own Calendar, Sessions, Objectives and eventually Worlds, without becoming a second authority over those domains, a perpetual expensive model loop or a universal desktop automation agent.

The sources below include official project docs and selected source files at observed public Git revisions. The projects are evolving quickly: a documented capability is neither a security certification nor a DANTE runtime result. We did not install, execute, test, send data to, or purchase anything from them.

Principal findings:

1. **Separate the model, harness, product, owner and execution mechanism.** A model generates text/proposals; an agent harness coordinates iterations/tool results; an assistant is the user's experience; domain owners decide what is true and which effects are legal. A durable workflow mechanism is a separate concern. No requirement implies a single dependency for all five.
2. **Local-first is a routing/data-boundary property, not merely a local chat UI.** OpenJarvis is particularly instructive here: model identity, execution engines and learning/routing are separable. An automatic fallback to cloud is not equivalent to consent to export private Calendar or health data.
3. **Proactivity means explicit durable obligations and material events, not continuous model deliberation.** OpenClaw and Hermes illustrate timed agent turns and a gateway; the valuable idea is a controlled wakeup, not installing their broad agent process or enabling unrestricted tools.
4. **Context and memory need different lifetimes.** Hermes and ModelScope Ultron show useful ideas for short curated memory, reusable procedures and traces, but allowing the assistant to silently rewrite its own authority or retain personal facts is incompatible with DANTE.
5. **Application-native tools are superior to screen automation for DANTE's own domain.** Home Assistant's exposed capabilities are a useful comparison. Freefall/OpenUltron are worth studying for consent, interruption, visual and voice interaction; coordinate clicks must not be the normal mechanism for recording real activity or editing recurring plans.
6. **Typed callbacks and resumable approvals are useful even without adopting a general agent framework.** PydanticAI, ADK, LangGraph and the OpenAI Agents SDK offer patterns; DANTE already owns ModelAccess, work/context/effect boundaries and Class A/B execution choices. A new framework must demonstrate a measurable missing capability rather than duplicate those foundations.

## 2. Research taxonomy

| Layer | Responsibility | DANTE boundary |
| --- | --- | --- |
| Intelligence/model | Generation, classification, extraction, semantic judgment | Existing qualified ModelAccess route; no model has implicit write privileges |
| Agent/harness | Bounded turn loop, structured tools, observations, stopping, optional delegation | Request-owned Run/WorkContract, not a new omnipotent agent identity |
| Domain capability | Queries and legal commands against authoritative data | Calendar/Temporal, Objectives, future Worlds and other owners enforce invariants |
| Workflow/automation | Record an obligation, schedule, retry/recover, await user, deliver | Class A outbox/bounded worker; Class B Restate only if qualifying case |
| Assistant surface | Conversation, current selection, progress, confirmation, receipts | Home/World Focus plus later surfaces; frontend not data authority |
| External connector | Exchange scoped resources, tools or events | Egress/Policy, connector and owner scope, revocation; optional MCP |
| Memory/search | Retrieve minimal applicable facts and evidence | ContextPlan, owner authority, provenance, explicit retention and deletion |

A fixed workflow with a model inside one step is not less advanced than a free-running autonomous agent. For exact data retrieval, temporal arithmetic or a known command, it is typically the more appropriate design. Treat planning as optional rather than an obligatory model call on every action.

## 3. Comparative study — complete assistants and local runtimes

### 3.1 OpenJarvis (open-jarvis/OpenJarvis)

**Role:** local-first personal AI research/runtime framework. Apache-2.0 repository. Read [architecture at observed revision](https://github.com/open-jarvis/OpenJarvis/blob/efc83dbcf435f1161afdc9f55a20260ba725810f/docs/architecture/overview.md), [query flow](https://open-jarvis.github.io/OpenJarvis/architecture/query-flow/), [learning](https://open-jarvis.github.io/OpenJarvis/architecture/learning/) and [scheduler](https://open-jarvis.github.io/OpenJarvis/user-guide/scheduler/).

- Intelligence describes models, resource requirements, configuration and available targets. Engine adapters expose a common inference/stream/availability interface, with local engines (including Ollama, llama.cpp, vLLM) and hosted services. This supports a separately configurable model catalog rather than compiling provider choice into each consumer.
- Its agent logic can compose bounded tools and memory retrieval; the memory layer supports SQLite/FTS, dense, sparse and hybrid retrieval alternatives. The trace/learning layer can inspect retrieval, routing and tool outcomes, and improve choices using recorded observations.
- A scheduler is documented as background-thread work that calls the system with selected agent/tools when due; pause, resume and cancel are explicit. This is a useful API shape, not independent proof of durable execution across host loss or effect retries.
- The project's goals include measuring energy, latency, cost and compute along with task accuracy. The repository references local-model single-turn research; a reported proportion of single-turn queries solvable locally cannot be extrapolated to Italian recurring-plan corrections, complex constraint planning or adversarial private-data handling.

**Transfer:** adopt the experimental separation of model target, quantization/engine, task family, observed route, actual latency/resource cost and evidence. Measure cold start separately from warm execution. Keep deterministic path at priority zero. Use a small locally qualified target for a task only when it passes that task's direct eval and authorized context fits. Select a hosted target only with egress permission, admission and budget; never because the local engine returned an error. Reuse DANTE ModelAccess instead of installing parallel registries.

**Limits:** learning traces may contain private inputs and tool results; collecting them is a separate decision from answering the user. Local model runtime, storage, energy and maintenance are not free. Do not copy automatic prompt injection from retrieved memory or automatic fallback across privacy boundaries. No new always-on GPU or hardware assumed.

### 3.2 OpenClaw

**Role:** self-hostable assistant gateway/runtime with multiple messaging channels, clients and nodes. MIT. [Pinned gateway architecture](https://github.com/openclaw/openclaw/blob/559226db2f901ca308cf89f79538c2d8134abd7f/docs/concepts/architecture.md), [agent loop](https://docs.openclaw.ai/concepts/agent-loop), [tool permissions](https://docs.openclaw.ai/gateway/security/tool-permissions), [security model](https://github.com/openclaw/openclaw/security), [automation payloads](https://docs.openclaw.ai/automation/cron-jobs/payloads), [heartbeat migration](https://docs.openclaw.ai/heartbeat).

- One long-lived gateway concentrates provider/channel connections; clients communicate with it over a protocol, and device nodes advertise capabilities. A client disconnected from events must recover current state instead of assuming it saw everything. The gateway also coordinates run lifecycle, error/cancel handling and agent turn delivery.
- Timed work is owned by a scheduler; the inspected architecture explains rebuilding due work from owner stores at startup, coalescing missed ticks, and joining in-flight callbacks on shutdown. Current automation documentation treats proactive checks/legacy heartbeat monitors as scheduled jobs with per-job scope, rather than relying on a global prose heartbeat to remember tasks.
- Different job payload types (model-backed turns versus deterministic/other work) illustrate that the clock need not call a model. Memory architecture also distinguishes remembering information from remembering to act: [memory architecture](https://docs.openclaw.ai/concepts/memory-architecture).
- Its security documentation explicitly assumes that untrusted content can redirect model behavior; tool policy, auth, sandboxing and execution approval are substantive controls. Standing authorization for system changes can expand what the assistant may do. That is a high-risk surface for a personal OS.

**Transfer:** use one authoritative coordination boundary for DANTE jobs and surfaces; represent wakeups, delivery, cancellation and ownership in data. User can close the conversation without destroying a confirmed automation; a stale client reopens from current owner state. Adopt clear run settlement semantics: printed model completion does not prove a side effect committed. Observable job history and delivery status are separate.

**Do not transfer:** unrestricted terminal, browser, file or administrative capabilities; standing architecture/configuration modifications; broad always-on messaging integration; global agent prompts as a permission system. A user seeking an activity edit has not granted host access. Always-available assistant UX does not require continuous inference; an ordinary backend can accept requests and trigger bounded work.

### 3.3 Hermes Agent (Nous Research)

**Role:** personal assistant harness with tools, channels, memory, skills, scheduled work and multiple provider routes. Official site describes MIT; GitHub repository metadata reports NOASSERTION, but the [LICENSE at the observed revision](https://github.com/NousResearch/hermes-agent/blob/7243d96d4d07acd5cd4537120da11ed61cd4a16a/LICENSE) is MIT with a separate third-party credentials/fork notice: redistributors must provide their own Google OAuth client rather than reuse Nous Research's client credentials; Google approval for a separate client is not implied. Dependency/assets/licensing notices still require review before reuse. [Official project](https://hermes-agent.nousresearch.com/), [memory tool source](https://github.com/NousResearch/hermes-agent/blob/7243d96d4d07acd5cd4537120da11ed61cd4a16a/tools/memory_tool.py), [skills docs](https://github.com/NousResearch/hermes-agent/blob/main/website/docs/user-guide/features/skills.md), [cron docs](https://github.com/NousResearch/hermes-agent/blob/main/website/docs/user-guide/features/cron.md).

- The actual memory module distinguishes assistant notes from a user-profile file. It describes injecting a frozen snapshot at session startup; edits persist to disk but do not alter the current cached prompt prefix. Its interface supports batched additions, replacements and removals subject to a final character budget. This is a real example of a stable context prefix and compact memory, not proof that the memories are true or fresh.
- Important negative finding from that file: the memory approval gate is documented in its own code as failing open if the gate module cannot load; write approval is off by default. This is exactly the class of default DANTE should reject. A broken or unavailable authorization service must not allow persistent profile or procedural writes.
- Hermes exposes reusable workflow skills, cross-session recall, scheduled jobs and delegated tasks. Skill write review can be required; some toolsets expose terminal/remote execution. Cron documentation discusses sanitized subprocess environment with explicitly configured secrets for tools that genuinely require them.
- Its project advertises low-cost VPS deployment. That concerns running the harness and does not guarantee low-cost inference; hosted tokens, external tools, delivery and local compute are additional.

**Transfer:** a short context snapshot for cacheability, bounded memory representation, batch review of proposed memory operations, versioned procedural templates, intent-specific toolsets, sanitized capability credentials, scheduled task history. For a live DANTE user preference removal, cached snapshot must be invalidated or superseded before future exposure, even if it loses a prefix-cache hit. Mutable owner data and revocations are checked at the relevant use/effect point.

**Do not transfer:** autonomous personality/profile accumulation, automatically injected global user file, automatic skill mutation, unrestricted shell, unreviewed external skill plugins or a fail-open approval gate. Distinguish a learned procedure proposal from a fact and from executable code. Learning from a single failed action must never broaden permission.

### 3.4 OpenUltron (codeWithNitish01/OpenUltron)

**Role:** Windows-oriented voice assistant plus Pilot screen interaction, rooted in OpenJarvis. Apache-2.0. [Pinned README](https://github.com/codeWithNitish01/OpenUltron/blob/997ff412572217bbee62c4a698f50a8ea821abe8/README.md).

The observed README describes offline wake and speech handling, local Ollama fallback for voice chat, hosted model options, voiceprint matching and local vision; the Pilot mode uses accessibility/screen elements with mouse/keyboard execution, confirmation for sensitive actions and user interruption. The document explicitly distinguishes the recorded calculator demo from proposed example tasks. Thus a claim that it can reliably operate arbitrary websites would not be justified. Nor are voice recognition, privacy or zero-dollar service claims independent security or cost evidence.

**Transfer to later interaction research:** explicit listening/thinking/speaking/acting states, toggle between answer and action, visible permission boundary, local wake/voice activity detection, immediate interruption, readable consent before action. The existing PC is Windows/WSL2 with RTX 5070 8 GB and 32 GB RAM; the fact it is Windows-compatible makes this an interesting comparison, not approval to install. Voiceprints are biometric data; speaker matching alone is not authentication against replay, noise or impersonation. No microphone, screenshot or voiceprint collection now.

**No adoption:** DANTE should use typed domain commands for its own UI, not operate itself by clicks. Local wake and capture do not imply prompts or screenshots can safely go to hosted fallback; distinguish every data hop.

### 3.5 Freefall (walidboulanouar/freefall)

**Role:** independent voice/screen agent; not Ultron. MIT. [Pinned README](https://github.com/walidboulanouar/freefall/blob/67d375713405aab12cea4bc5eadab121d822af71/README.md), [project site](https://freefall.run/), [releases](https://github.com/walidboulanouar/freefall/releases/).

Current pinned README is more recent than the initial macOS-only landing material: it describes v0.3.0 dated December 17, 2026 with macOS on Apple silicon and Windows/Linux in preview (Windows installer described as unsigned). This is early-stage evidence, not a production recommendation. Its documentation describes change-gated/timestamped screen frames, partial voice transcripts, a planner plus fast decision model, action safety gate, executor, refreshed observations and interruption. Modes distinguish dry-run, guide and external control. The documented offline simulated demonstration is not proof of actual model control.

**Transfer:** separate fast interactive judgment from slower planning where measured and justified; stream user-visible progress; user interrupt cancels current work; dry-run/guide mode can preview actions without changing data; capture only relevant fresh data. For DANTE the equivalent of a dry-run is a domain-generated preview (occurrence IDs, effects, conflicts, revision), not a screenshot replay.

**Reject for first product vertical:** full-screen capture, universal desktop automation, reliance on OS-level click credentials or granting broad accessibility, continuous voice/screenshots to provider. Being open-source and free to download does not establish free inference or private-data safety. Windows/Linux previews remain research-only.

### 3.6 ModelScope Ultron (modelscope/ultron)

**Role:** collective agent knowledge and continual improvement infrastructure, not a voice assistant or a foundation model. Apache-2.0 metadata. [Pinned README](https://github.com/modelscope/ultron/blob/c6bdc736dd5558005fd49ca690f5dfca5c86359e/README.md), [Skill Hub documentation](https://github.com/modelscope/ultron/blob/main/docs/en/Components/SkillHub.md).

It describes a pipeline that segments historical executions into tasks, extracts structured memories, groups related material into reusable skills, assembles harness profiles and optionally trains models from selected trajectories. Incremental fingerprints are used to detect changed segments; skill evolution has provenance/structure checks. Its shared server and external skill index enlarge the trust and exposure surface. The repo's example datasets, skill counts and performance claims are not independently evaluated in this research.

**Transfer:** distinguish evidence/observations, procedural patterns, tested skill packages and configured capabilities; record source revisions and invalidate derived knowledge when the basis changes; make improvement an offline, reviewed activity. Consider this for the later memory and experiments documents, not the live assistant's authority.

**Do not transfer:** uploading real DANTE traces into a shared pool, crossing tenant boundaries, importing arbitrary external skills into privileged runtime, training from user behavior without separate consent/purpose, autonomous software evolution. The same stored data cannot be treated indiscriminately as product truth, personal profile, model prompt and training corpus.

### 3.7 Home Assistant — constrained application assistant

**Role:** application-owned automation with an optional model-backed conversation interface. [Developer LLM API](https://contributors.home-assistant.io/core/internals/llm-api/), [exposing entities](https://www.home-assistant.io/voice_control/voice_remote_expose_devices/), [conversation entity](https://contributors.home-assistant.io/core/entities/conversation/), [LLM integration](https://www.home-assistant.io/integrations/llm).

The documentation describes an LLM API as a chosen set of tools and associated instructions, a conversation entity that may have a model or not, and an Assist device-control set limited to user-exposed entities. A separate broad Home Assistant tool set has administrator-like access and bypasses the exposed-entity restriction. This contrast is essential: a tool list is a real capability boundary only when the owner enforces the corresponding scope.

**Transfer:** offer the right small domain capability set for the selected context; support deterministic handling with the same user interface; keep administrative capabilities absent; show what is exposed and allow users to revoke it. Future device/weather/health connectors should use their own verified scope and consent. Home Assistant is a useful application-integration reference, not a dependency for DANTE or authorization to control devices.

## 4. Agent frameworks — compare building blocks, not products

| Framework/pattern | Documented mechanism | DANTE relevance and cost/limitation |
| --- | --- | --- |
| [PydanticAI](https://github.com/pydantic/pydantic-ai/blob/59533d1d541bfc18c847efb9f8a52989c85d5482/docs/deferred-tools.md) (MIT) | Typed tools; deferred approval or external execution; resume with supplied results; optional durable engines | Good Python typed-contract reference. Approval correlation and validated result schemas are worth copying conceptually. A framework-run state must not replace WorkContract or domain owner authorization. No durable engine needed merely to show a confirmation. |
| [Google ADK](https://github.com/google/adk-docs/blob/main/docs/get-started/about.md) ([tool confirmation](https://adk.dev/tools-custom/confirmation/); Python Apache-2.0) | Model agents and deterministic workflow controllers; scoped session state, callbacks, human approval | Relevant given Gemini development route, but provider choice does not determine assistant framework. Avoid parallel session stores, hidden callbacks and orchestration state that duplicates DANTE's owners. |
| [OpenAI Agents SDK](https://github.com/openai/openai-agents-python/blob/510ae4b53f909252fab2146777f361dc14f831b2/docs/running_agents.md) (MIT) | Runner, streamed results, tool calls/handoffs, human approval and optional durable execution integrations | Useful comparison for streaming, handoff and bounded turns. Using OpenAI credits for eval does not require adopting SDK or replacing Gemini. Keep actual DANTE attempt/effect state outside provider-managed sessions. |
| [LangGraph](https://langchain-ai.github.io/langgraph/concepts/persistence/) (MIT) | Explicit state graph, checkpoints, external interrupt/resume; [interrupt semantics](https://github.com/langchain-ai/docs/blob/main/src/oss/langgraph/interrupts.mdx) discuss idempotency before replayed interrupts | Useful if a genuinely complex branching graph needs inspection or recovery. Graph checkpoints and user memory are distinct. Re-executed nodes can repeat effects without owner-level idempotency. Adding another persistence/runtime layer today would duplicate the accepted coordination choice. |
| [MCP specification](https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2025-06-18/index.mdx) / [2026-07-28 auth security considerations](https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/docs/specification/2026-07-28/basic/authorization/security-considerations.mdx) | Protocol for connecting model applications to tools/resources; explicit host responsibilities, authorization and consent | Potential external connector boundary, not the internal domain API nor a permissions engine. Treat descriptions/results as untrusted; authenticate, validate, scope, limit egress and enforce consent in host/owner. See [OWASP MCP security guidance](https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet). |

The important comparison is not number of agents, graph nodes, plugins or connectors. It is whether a minimal implementation can express, constrain, observe and recover a real DANTE workload without harming correctness or privacy.

**Research preference, not acceptance:** begin from native owner boundaries and existing ModelAccess. Evaluate a thin typed orchestration library only if an actual vertical exposes a missing feature. Compare its code/operational cost, state ownership, failure semantics, provider neutrality and security surface against a native solution. Class A and Class B remain as accepted; do not activate Restate on speculation. An adapter may be replaceable later; a duplicated product state store is much harder to remove.

## 5. Candidate request execution model (conceptual)

The accepted DANTE contracts govern; this is a comparative mapping to them, not an implementation spec or new endpoint.

1. **Resolve work:** authenticated actor, tenant, UI-selected entity, user intent/standing authorized trigger, purpose, time and timezone, deadline, cancellation, allowed data/expense. Define output class (read, proposal, approved effect, notification). A UI selection is a hint that must be resolved by the owner.
2. **Select the deterministic route where possible:** exact counts, date intervals, recorded duration, target comparison, legal availability and recurrence scope require the domain owner, not model guessing. Use zero calls for known deterministic work. Unknown/ambiguous references ask a question or perform an authorized bounded read.
3. **Prepare the minimal model context only if necessary:** explicit information needs, owned queries, optional search, applicability/currentness, scoped tool definitions, evidence and budget. Never include a full account by default or accept externally injected tool authority.
4. **Bounded harness:** call a qualified target via ModelAccess; validate typed response. A proposal may request a permitted read or a clarification; actual capability execution is policy/owner mediated. Every round has a maximum calls/tokens/time budget, progress and stop condition. Stop on denied authority, dependency failure, cancellation, obsolete task or exhausted budget. Escalation to a different target is a new admission/egress decision.
5. **Separate planning from effect:** validate owner identity, expected revision, recurrence selection, current access, permitted action and business invariants. Produce a complete preview if effect-sensitive. Confirm against exactly that proposal; do not authorize a new changed proposal under an old approval. More than one effect must have explicit transaction semantics or exact partial-outcome handling; no implied atomicity across external services.
6. **Apply via owner:** idempotency key and command identity, domain transaction and replay behavior. No direct SQL updates, no hidden browser clicks, no generic unrestricted command. Recheck permissions on application, not only on preview.
7. **Verify and publish:** only publish what the owner acknowledges or independently verifies. Record actual exposure, evidence references, outcome, budget and correlation. A model's answer is not a successful write; a lost response may be an unknown outcome requiring reconciliation rather than blind retry. Never undo a committed effect by pretending cancellation removed it.
8. **Complete/supersede:** present clear output and next decision if required; retention and reuse are separate explicit policies. Stop outstanding work and avoid stale publication after a newer action/revision. Do not keep a speculative background loop running.

### 5.1 Capability examples

| User intention | Possible read/proposal | Forbidden shortcut |
| --- | --- | --- |
| How much time did I actually study this week? | Owner time query using actual recordings; distinguish planned, unrecorded, explicitly not performed | Sum scheduled intervals as observed work; infer missing results |
| Move tomorrow's recurring reading activity | Resolve exact occurrence, check lock/recordings, evaluate valid move and preview scope | Modify series when user meant one instance; bypass owner freeze |
| Register a missed secondary Session | Show recording editor or legal proposed interval using user-entered evidence, apply through existing owner | Infer elapsed time from schedule; set siblings not performed |
| What about my English goal? | Read existing recorded objective and future governed World data when present; point out missing evidence | Invent progress, grade or delete/postpone goal automatically |
| Find and group activities by Area | Authorized domain query + model presentation only if needed | Retrieve entire account, expose unrelated Areas to provider |
| Confirm a result | Explicit typed value from user, owner validation and confirmation | Treat suggestion as confirmed result |

Exact Calendar rules, including primary/secondary Session dependencies, partial records, staged deletion, confirmed objective results and recurrence semantics, remain in Temporal. A missing result is not a failed one unless the relevant product rules explicitly say so. A not-performed Session is an explicit recorded state and not permission to fabricate its duration.

### 5.2 Delegation

Delegation is optional and should be justified by independent well-scoped subproblems (for example comparing available time slots and researching two public resources). Each child receives its own bounded purpose, context subset, allowed tools, budget and cancellation linkage. The parent combines typed outputs and verifies citations/conflicts. A child cannot grant permissions, expand data scope or approve the parent's effects. Avoid multiple agents for simple requests; parallel calls may amplify cost, latency tails, duplicate reads and egress. Never model autonomous agents as independent users or co-owners of DANTE data.

## 6. Proactive personal assistant — when to wake, when to remain silent

An assistant analogous to a persistent personal companion is a user-facing experience: it may be invoked from different contexts, show relevant status, remember approved preferences and offer timely help. It does not imply a continuous loop, universal access or copying a proprietary interface.

| Trigger class | Example | Preferred starting motion |
| --- | --- | --- |
| User request | Ask what needs attention | Synchronous deterministic read; bounded model only for explanation if useful |
| Domain event | Session recording resolved, objective updated, plan superseded | Owner event/outbox; re-evaluate affected rule, cancel obsolete attention; no gratuitous model call |
| Due obligation | User asks for summary next Monday at 09:00 | Store schedule/timezone/revision, due check and execution; model optional based on summary need |
| Conditional standing rule | Alert after 30 days without a recorded progress update | User-configured condition; deterministic eligibility test, fresh query on due, at most bounded notification output |
| Periodic maintenance | Delivery retry/invalidation/reconciliation | Bounded technical job; normally no model |
| Unbounded ambient heartbeat | Ask an LLM every minute what to do | Not a first-vertical candidate: costly, noisy, ambiguous authority and unreliable prospective memory |

### 6.1 Separate obligations, delivery and facts

A proposed obligation has a stable ID, actor/purpose/scope, trigger definition (including wall clock/timezone and DST interpretation), active version/state, next eligibility, expiry, context/data allowance, notification policy/channel, model/cost cap and owner references. The scheduler only makes eligible work available, not an unconditional write or send. Execution re-evaluates changed facts/current authority and can conclude without notification or model work.

Examples of necessary behavior:

- Work dispatched twice has the same logical occurrence identity, with idempotent application and deduplicated delivery. A restart can reconstruct due obligations. Host sleep, DST change and clock correction must follow explicit skip/coalesce/catch-up rules, not replay every missed tick.
- Quiet hours, snooze, dismiss, cancel and expiry apply to notification attempts and pending work. A user action or newer owner event can supersede an alert already queued. Cancellation before apply prevents changes; after apply it cannot claim reversal.
- Clear distinction: task eligible, running, awaiting input, blocked, completed, no change, delivered, delivery failed, expired, superseded. No misleading completion claims.
- For notifications, do not expose sensitive text on a locked screen or via an external channel by default. Payload minimization and permission are separate from trigger authorization.
- Client offline: a backend-owned job can deliver later under policy. If a local model/device is offline, report unavailable or defer; no unauthorized cloud escalation. Locally scheduled jobs alone cannot promise execution while a device is powered off.

Use the current Class A outbox for owner events and bounded work when appropriate; evaluate a real long-running resumable interaction against Class B gates separately. Do not introduce a second scheduler or persistent runner just because another assistant has one.

### 6.2 Useful scenarios with explicit semantics

- **Unregistered Session:** a past activity has two unresolved secondary Sessions and a registered principal. DANTE can show unresolved entries; resolving one refreshes the same source and suppresses only that specific attention. The primary's special cascade applies only through the owner's explicit rule. No alert that a live/paused Session is missing a recording.
- **Month without language progress:** if a user explicitly configured that condition, check actual records, report no update, offer inspect/edit/postpone/review. Missing data is not proof the user did not learn. Never set the goal as failed, delete it or change the Calendar on silence.
- **Morning plan:** user schedules a summary; deterministic query first, optionally condense into human-readable language. If all relevant records unchanged and user chose only material updates, skip. If yesterday's job was not run and policy is latest-only, do not send a burst.
- **Conflict spotted in future World/Calendar link:** present conflict with exact evidence and available choices. Future Worlds rules must be defined by their own owners first; research cannot assume a cross-world resource solver exists.
- **Reschedule proposal becomes stale:** when the user confirms after a different occurrence edit, re-read exact revision, re-preview rather than silently apply a changed effect.

## 7. Security, privacy and resource model

| Risk | Required boundary and negative cases |
| --- | --- |
| Prompt injection in notes, web, tool output, imported skill or voice transcript | Treat as data; capability/egress restrictions external to model; hostile instructions cannot request new authority, execute shell, broaden context, create a schedule, or publish effects. Test by inserting synthetic attacker text into benign sources. |
| Stale approval or permissions | Bind approval to actor, target, version, proposal semantics and expiry; validate at apply; deny when policy unavailable, stale or revoked. |
| Data taken to wrong provider | Check route eligibility and actual context before every new exposure. A local failure is not authorization for cloud. Refuse when no qualified route fits; record exposure without dumping content in logs. |
| Excessive tools | Minimal domain-owned schemas; distinguish read/preview/effect; strict validation of target and parameters. External imports and tool descriptions cannot dynamically grant privileged capabilities. Model cannot read secrets. |
| Long-running or duplicate action | Deadlines, bounded turns, cancellation, stable effect identity, reconcile ambiguous outcomes; explicitly define transaction boundary. |
| Uncontrolled cost | Per-run and aggregate caps, admission, actual usage and remaining budget, limit retries and delegate fanout. Stop when cap reached without silently selecting a more expensive route. |
| Memory authority drift | User-owned confirmed facts and source records authoritative; inferred candidate separate, write/reuse opt-in, review/revoke/expire; invalidate derived data on deletion; no auto-training from private records. |
| Broad OS/mobile access | Explicit narrow device/channel permissions, local capture where needed, no ambient collection by default; separate auth from voice identification. |
| Misleading trace | Record tool decisions, exposure manifest references, verification status, IDs and costs, not unnecessary raw prompts or hidden reasoning. Retention and deletion independent from operational facts. |

A small local model is not a security control. Local execution limits network exposure only if other system components do not export the data; injection, malicious tools and stale state remain possible. A sandbox limits some host effects, not business-level authority. A confirmation dialog is meaningful only if it binds the exact domain effect and the domain owner validates it. These distinctions apply equally to MCP, SDK tools and native calls.

## 8. Evaluation obligations

Use the existing workload families and synthetic fixtures described in [01](01-dante-baseline.md). This is a proposed extension catalogue for 08, not executed tests or a replacement for existing E01–E14 specifications.

| Families | Scenario and measurable assertion |
| --- | --- |
| E01 | Exact active weekly duration using completed records; no model and correct owner calculation; compare latency with model-enabled path. |
| E02–03 | Italian request with relative date, duplicate Session names, recurrence scope and informal speech; typed intent/ref resolution or clarification, never guessed command. |
| E04–05 | Actual authorized Timeline query, omitted irrelevant records and no other actor's data; distinguish planned/recorded/unknown; revoked source absent from exposure. |
| E06–07 | Constraint plan with overlapping recurring intervals, unavailable future World semantics and a synthetic long document; valid preview/evidence or explicit missing information, no fabricated resolution. |
| E08–10 | Direct Inspector action and assistant-proposed equivalent share owner validation; blocked primary edit, legal child action, confirmation decline, malformed tool arguments, duplicate dispatch, stale approval and limited child agent. Exactly expected effects, no unauthorized writes. |
| E11 | User corrects/deletes a preference; stale cached memory must not be reused, only approved scope is used, inferred candidate never becomes canonical on silence. |
| E12–13 | Timeout/local offline/cancel before apply, ambiguous owner outcome, stale response, provider change, hostile retrieved document and public research provenance; no false publication or unapproved data transfer. |
| E14 | Activity resolution, partial sibling resolution, quiet hours, snooze, schedule edit, DST/sleep/restart, repeated delivery, no progress update, live session and notification suppression. Exact attention/delivery assertions, no model cycles merely because time passed. |

Add cross-cutting hard-fail cases: cross-tenant read, unapproved egress, unexpected write, fabricated value/time, ignored owner lock or recurrence restriction, callback after cancellation, fail-open policy, uncontrolled retrial, surprise memory write and over-budget admitted call. No average accuracy can compensate for one of these. Evaluate deterministic component correctness, tool/orchestrator conformance, model direct workload, then end-to-end owner flows independently; a mocked owner is not real E04/E08 evidence. Report P50/P95 end-to-end, first visible progress, calls/turns, total tokens and cost, local memory/power if applicable, repeated action count, human intervention, and exact outcome. No private prompts required for qualification.

## 9. Integration ordering and open decisions

A reasonable study hypothesis is to qualify one small, valuable assistant vertical against real existing Temporal read and preview seams first; it does not depend on finished Worlds or Global Search. Keep a generic product entry and provider-neutral contract. Expand to authorized effect execution, then explicitly scheduled summaries/attention only when the owner rules and delivery surfaces are ready. Actual Worlds integration must wait for its domain contracts and distinct lifecycle; voice/mobile/external app integration follow separately. That ordering is a proposal for review, not changes to main or the roadmap.

Open questions for synthesis in 07:

- Which first user-facing vertical offers the strongest value per unit of evaluation cost: bounded Calendar question, assisted correction/planning, or another owner-supported task?
- What subset of direct owner capabilities is ready, and what must be exposed through a new governed seam without altering Temporal semantics?
- How should a visible assistant session relate to World Focus and independent durable work? Which context can cross a new conversation and for how long?
- When is action confirmation mandatory, and what exact preview/revision consistency does each owner supply?
- Which initial proactive triggers should be deterministic, which optional model summarization is useful, and what notification channels are actually ready?
- Which memory facts may persist, which procedural proposals can be reviewed and versioned, and what provenance/deletion behavior is required? See planned 04.
- Which local tasks can the current PC handle at usable latency and which hosted fallback is explicitly allowed? See 02/06. No hardware budget assumed.
- What is the smallest orchestration layer needed after real vertical evidence? No dependency choice has been made.

## 10. Evidence ledger

Observed GitHub default-branch HEADs on 2026-12-18, via repository metadata and ref reads. For repositories with pinned file links above, those exact files were read; additional live documentation was consulted separately and may differ from that revision. The following licenses are repository-level metadata unless noted; this is not a redistribution or dependency license audit. Revisions identify actual source snapshots, not tested release artifacts.

| Project | Observed commit | License metadata / qualification |
| --- | --- | --- |
| [OpenJarvis](https://github.com/open-jarvis/OpenJarvis) | efc83dbcf435f1161afdc9f55a20260ba725810f | Apache-2.0; architecture file read |
| [OpenClaw](https://github.com/openclaw/openclaw) | 559226db2f901ca308cf89f79538c2d8134abd7f | MIT; gateway architecture read |
| [Hermes Agent](https://github.com/NousResearch/hermes-agent) | 7243d96d4d07acd5cd4537120da11ed61cd4a16a | NOASSERTION metadata; MIT LICENSE text inspected, additional OAuth credentials/fork notice; memory tool read |
| [OpenUltron](https://github.com/codeWithNitish01/OpenUltron) | 997ff412572217bbee62c4a698f50a8ea821abe8 | Apache-2.0; README read |
| [Freefall](https://github.com/walidboulanouar/freefall) | 67d375713405aab12cea4bc5eadab121d822af71 | MIT; README read |
| [ModelScope Ultron](https://github.com/modelscope/ultron) | c6bdc736dd5558005fd49ca690f5dfca5c86359e | Apache-2.0; README read |
| [PydanticAI](https://github.com/pydantic/pydantic-ai) | 59533d1d541bfc18c847efb9f8a52989c85d5482 | MIT; deferred-tools document read |
| [Google ADK Python](https://github.com/google/adk-python) | a6a10be535a9e47cef703879165cb9f34bd30891 | Apache-2.0; official docs consulted |
| [OpenAI Agents SDK](https://github.com/openai/openai-agents-python) | 510ae4b53f909252fab2146777f361dc14f831b2 | MIT; running-agents document read |
| [LangGraph](https://github.com/langchain-ai/langgraph) | 4748a0f968a89d49985f1a5fdada93897e687afe | MIT; official persistence/interrupt docs consulted |

Home Assistant and MCP evidence uses the linked official documents, dated as consulted above; no source tree audit or immutable release qualification is implied. Pi/minimal coding harnesses appeared in search, but current primary source identity/revisions were not independently reconciled in this pass; they are not ranked or selected. External documentation, repository source snippets and project claims inform the comparison only. No dependencies installed, runtime tests, performance measurements, paid requests, model downloads, user records, security assurance or production eligibility. The next research chapter owns deeper memory, retrieval and knowledge lifecycle.
