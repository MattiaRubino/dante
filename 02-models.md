# 02 — Model landscape and candidate workloads

**Research checkpoint:** 2026-12-18; first comparative pass, no benchmarks executed.  
**Dependency:** [DANTE baseline](01-dante-baseline.md), pinned main `3bc6acb015bdd621af46088493ac6125ce5264a8`.  
**Scope:** identify realistic hosted, open-weight, local and specialized candidates and a rational comparison order. No provider, model, license acceptance, hardware purchase, deployment or application implementation is selected. External documentation is a dated observation; confirm current model/price/terms/region/revision at experiment time.

## 1. Start with roles, not a single universal model

DANTE's existing architecture distinguishes deterministic compute, solver and ModelAccess, with `structured_interpretation`, `general_reasoning` and dormant `deep_reasoning` targets. Expand the research by workload, not by making each row a new internal ModelTarget or an active route.

| Workload | What the model may contribute | What must remain deterministic/owner-controlled |
| --- | --- | --- |
| Simple Calendar intent | Parse a natural-language request into bounded typed intent; ask clarifying question | Identity, timezone, query scope, actual records |
| Structured extraction | Extract proposed title, time, interval, unit, constraint, draft preference or document fields | Semantic validation, source provenance, permitted mutations |
| General answer | Explain verified facts and trade-offs, uncertainty | Actual time calculations, eligibility, owner result |
| Planning/proposals | Generate alternatives, recognize constraints, explain why a plan may work | Constraint solver/owner validation, confirmation and effects |
| Deep reasoning | Rare complex multi-step comparison or synthesis | Same boundaries, explicit cost and deadline limits |
| Local routing/classification | Identify likely task/context or determine ambiguity without network | Authorization cannot be delegated to classifier; deterministic fast path remains preferred where possible |
| Semantic retrieval | Embedding/index search or reranking for real unstructured content | Scope, source lifecycle, exact/coverage guarantees, context validation |
| Speech/image | Modality-specific transcription, parsing, document/visual assistance | User control, provenance, permission, actual state; not an inferred personal fact |
| Proactivity | Evidence-bound wording/interpretation only where useful | Triggers, quiet time, suppression, dedupe, scheduling, user authority |

A very small model can be excellent for a constrained extraction task and poor at broad planning; a large model can be the wrong choice for a deterministic date calculation. Do not equate fluent response, supported function calling, constrained JSON decoding, valid semantic intent, authorization or safe execution.

## 2. Hosted models: preserve baseline, research alternatives

### Google/Gemini

DANTE has historically qualified `gemini-3.8-flash` through native Interactions and immutable development binding `gemini-flash-dev-v2`. [Google AI Studio model documentation](https://aistudio.google.com/docs/models/gemini-3.8-flash) lists stable model ID, text output from multiple modalities, function calling, structured outputs and thinking (minimal effort unsupported). Published capabilities exceed what DANTE actually activated. [Gemini API Interactions getting started](https://ai.google.dev/gemini-api/docs/get-started) is the external protocol reference; current account/model availability still must be checked before execution.

Google's newer cloud [model selection documentation](https://docs.cloud.google.com/gemini/platform/models/gemini/choosing-a-model) names Gemini 4 Hydrogen for everyday work and Neon for more complex reasoning, including the native Interactions path. [Neon docs](https://docs.cloud.google.com/gemini/platform/models/gemini/4-neon) describe different long-decode/unified context behavior and cloud service-specific conditions. This is challenger research evidence; it does not establish access to a particular model with the existing Developer API key, parity on identical protocol modes or DANTE qualification. The existing adapter must not be bypassed to get a new model.

Retain the historic baseline; compare a current exact revision only after a real compatibility/value question. Even if published capacities are enormous, do not send whole-life context or use provider memory by default.

### OpenAI

The existing OpenAI Responses adapter/candidate is a pre-existing starting point, not an active product route. At the research date [OpenAI's official standard pricing](https://developers.openai.com/api/docs/pricing) lists the following IDs and short-context USD rates (per 1 million billable tokens; standard service; listed short threshold up to 272,000 input tokens). [Structured Outputs documentation](https://developers.openai.com/api/docs/guides/structured-outputs?api-mode=chat) documents schema-constrained output and function calling. Confirm exact endpoint, model availability, supported schema/effort controls, retention and region with the actual platform and selected revision before testing.

| Model ID | Input $/M | Output $/M | Cached input $/M | Proposed research role |
| --- | ---: | ---: | ---: | --- |
| gpt-6-luna | 0.10 | 0.50 | 0.01 | Cheap structured/intent challenger |
| gpt-6.1-terra | 1.00 | 5.00 | 0.05 | General reasoning/value challenger |
| gpt-6.2-sol | 2.00 | 10.00 | 0.10 | Harder reasoning/planning comparison |
| gpt-6.3-astra | 8.00 | 40.00 | 0.40 | Selective difficult-case judge/challenger; not default |

These are only candidate workload assignments. The cheapest model could become adequate or fail hard on ambiguity/privacy; the most expensive is not automatically a reliable oracle. No model judge may override owner-based truth or deterministic validators. Use a stronger model for difficult-case evaluation selectively with human/deterministic gold references, not as the only grader.

### Price implications (illustrative, not a bill or usage prediction)

For uncached one-call examples, with 1,500 input and 300 **billable** output tokens or 5,000 input and 1,000 billable output tokens respectively:

| Candidate (OpenAI standard short) | Short request USD | Richer request USD | 1,000 richer requests USD |
| --- | ---: | ---: | ---: |
| Luna | 0.00030 | 0.001 | 1 |
| Terra | 0.003 | 0.010 | 10 |
| Sol | 0.006 | 0.020 | 20 |
| Astra | 0.024 | 0.080 | 80 |

Source formula: `(input_tokens * input_rate + billable_output_tokens * output_rate) / 1e6`. No tool fees, cache writes, retry, tax, residency premium, background discounts, currency conversion or extra model calls included. Reasoning may consume output budget even if invisible to user; measure actual provider usage. Multi-step agents multiply per-request cost. Ten calls at a cheap nominal rate may cost more than one adequate call at a higher rate.

Google Cloud's [Gemini platform pricing](https://cloud.google.com/model-garden/pricing) lists global Gemini 3.8 Flash introductory rates through 2026-12-31 (standard $0.75 input / $3.75 output, separate service and region tiers) and from 2027-01-01 ($1.50 / $7.50). For illustration, the richer uncached 5k/1k example is $0.0075 or $0.015 respectively for that **Cloud** pricing context. Do not substitute these rates as the Developer API bill; exact current Developer API pricing, tier, regional/data terms and project entitlement must be checked separately. Do not assume a free tier is private-data eligible, or that provider `store=false` alone proves no retention or acceptable contracts. [Google Developer API pricing documentation](https://ai.google.dev/gemini-api/docs/pricing?authuser=9&hl=it) differentiates free and paid data-use conditions. Monetary/account checks and any paid invocation remain future owner-approved work.

### Other hosted challengers

GLM-5.4, Qwen hosted models and DeepSeek are worth tracking for competition and efficiency, but no additional paid provider setup should be assumed. Start with the existing Gemini path and bounded OpenAI challenger study; each additional provider adds protocol, egress, regional/terms, reliability and maintenance burden. A routing aggregator is not considered automatically trustworthy just because it has an OpenAI-compatible API.

## 3. Open-weight landscape — candidates with practical sizing

Open weights are not necessarily fully open-source training pipelines, and availability does not grant blanket license for a use case. Below are exact model IDs and first-pass screening, not verified installation or benchmark. License details recorded as model-card/developer statements; legal review/terms applicability before real deployment. For derived conversions/fine-tunes, check upstream license and exact provenance, not just uploader name.

### High-interest small models

| Candidate, source | Parameters and capabilities (publisher documentation) | DANTE research role / caveat |
| --- | --- | --- |
| [LiquidAI/LFM3-1.7B](https://huggingface.co/LiquidAI/LFM3-1.7B?library=transformers), [family announcement 2026-10-27](https://huggingface.co/blog/LiquidAI/lfm3) | 1.73B text, hybrid convolutions/local/global attention, 256K max context, Italian included; structured and tool-use training; GGUF/ONNX among listed variants. LFM Open License v1.0, not Apache. | Priority local bounded extraction, intent/clarification and typed tool proposal. Publisher warns against heavy agentic coding or complex multistep reasoning. Its advertised ~1 GB 4-bit weight memory is not measured full runtime memory. |
| [Qwen/Qwen3.5-2B](https://huggingface.co/Qwen/Qwen3.5-2B?local-app=sglang), [Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B/tree/main) | Small multimodal checkpoints, Apache-2.0; 2B card explicitly emphasizes research/prototyping and task-specific tuning. | Priority 4B general local comparison and 2B low-resource comparison. Measure Italian, ambiguity and schema adherence; use a constrained text-only workload first. |
| [google/gemma-4-E2B-it](https://huggingface.co/google/gemma-4-E2B-it), [E4B-it card](https://huggingface.co/google/gemma-4-E4B-it?library=transformers), [E4B license metadata](https://huggingface.co/google/gemma-4-E4B-it/blob/74cdce6d7964027b46551724db394ab6aa3143d6/README.md) | Effective 2.3B / 4.5B; roughly 5.1B / 8B with per-layer embeddings. Smaller variants accept text/image/audio; Apache-2.0 E4B source. | Priority alternate architecture and future modality study. Do not size only from effective count; inspect actual quantized weight layout and encoders. Confirm license of exact checkpoint. |
| [Ministral 3 family](https://mistral.ai/news/mistral-3/), [release notes](https://docs.mistral.ai/resources/release-notes/2025-12-02-mistral-large-3-and-ministral-3-release) | 3B/8B/14B dense edge family, Apache-2.0, text/image per publisher. | 3B alternative, 8B if justified by quality/resource comparison. Older release is not a reason to exclude a useful measured candidate. Verify current exact instructed model. |
| [HuggingFaceTB/SmolLM3-3B](https://huggingface.co/HuggingFaceTB/SmolLM3-3B?hardware=b200) | 3B, Apache-2.0, dual reasoning, documented tool-call formats. | Lower-priority lightweight control comparison. Verify Italian performance explicitly rather than infer from multilingual marketing. |
| [FunctionGemma](https://gemma.ai/models/functiongemma/model-card/) | 270M, specialized text function-calling starting point, designed for domain-specific fine-tuning, not an out-of-box dialogue model. Model terms must be reviewed. | Later if a tiny stable intent/tool schema yields measurable benefit vs rules or 1.7B. Requires task-specific dataset/eval, not just install. |
| [Qwen3-Embedding-0.6B](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B?library=sentence-transformers) and [Qwen3-Reranker-0.6B](https://huggingface.co/Qwen/Qwen3-Reranker-0.6B?hardware=pro-w7800-32gb) | Dedicated multilingual embedding and ranking family, 0.6B size, embedding metadata Apache-2.0, reranker separate task. | Retrieval study only; not a chat model, not required for structured Calendar queries. Compare against exact/lexical first. |

Liquid's [pricing/license overview](https://www.liquid.ai/pricing) describes no production model-license charge for qualifying developers/organizations below its stated revenue threshold, with separate enterprise licensing. Verify the actual LFM Open License and distribution/usage conditions before adoption; do not treat this as Apache-comparable or a universally free commercial license. The LFM3 architecture is especially interesting for low-resource workloads, but it does not by itself prove a better outcome or lower end-to-end latency than standard dense models on the intended CPU/GPU.

### Larger models, specialized capabilities and false assumptions

| Candidate | Verified evidence | Initial disposition |
| --- | --- | --- |
| [Qwen3.6-35B-A3B](https://huggingface.co/Qwen/Qwen3.6-35B-A3B?local-app=sglang) / [Qwen3.5-35B-A3B](https://huggingface.co/Qwen/Qwen3.5-35B-A3B/blob/main/README.md) | 35B total, 3B active in 3.6; 3.5 card Apache-2.0 with successor link. | Larger local CPU/GPU split or external inference comparison; verify artifact, quantization and actual speed before considering routine use. |
| [Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B?trk=public_post_comment-text), [Hugging Face collaboration post 2026-12-04](https://huggingface.co/blog/qwen4) | New hybrid MoE, ~35B main plus ~20.5B per-layer n-gram embeddings (~56B total), ~3.8B active/token; multimodal, Apache-2.0 according to collaboration post, new MTP update noted 2026-12-07. | High research interest in embedding/offload architecture and inference optimization. Not an ordinary 3B model. Evaluate only when small-model baseline established. |
| [OpenAI gpt-oss-20b](https://developers.openai.com/api/docs/models/gpt-oss-20b), [open weight availability](https://help.openai.com/en/articles/11870455-openai-open-weight-models-gpt-oss) | 21B total / 3.6B active text model, adjustable reasoning, Apache-2.0 subject to usage policy, not served by ordinary OpenAI API. | Larger local or hosted challenger, not initial 8-GB GPU-only baseline. |
| [Gemma 4 family](https://deepmind.google/models/gemma/gemma-4/) | Larger 12B, 26B and 31B versions. | Defer until small-model and hosted comparison justifies hardware/resource cost. |
| [MedGemma 2 model card](https://developers.google.com/health-ai-developer-foundations/medgemma/model-card), [DeepMind limitations](https://deepmind.google/models/gemma/medgemma/) | Specialized medical multimodal models: 4B effective edge and 26B MoE (~4B active), HAI-DEF terms, task-specific validation needs. | Research possible future document extraction/organization only in a clearly authorized health-context use case. Not a general assistant candidate, not qualified for patient diagnosis or treatment. DANTE's health/wellness scope and safety rules override model abilities. No medical/inferred facts promoted by the model. |
| GLM-5.4 | [Alibaba Cloud Model Studio model info, updated 2026-12-02](https://help.aliyun.com/en/model-studio/glm-5-4-by-zhipu) verifies hosted model, function calling and structured outputs. Current primary downloadable weights/license not verified; [secondary availability review 2026-12-16](https://limitdigest.com/guides/glm-5-4/) reports release of weights pending. | Hosted research challenger only; do not treat an unverified "Unsloth GLM-5.4" name as available artifact. Re-check the publisher catalog and license when needed. |
| [DeepSeek-V4](https://huggingface.co/deepseek-ai/DeepSeek-V4-Flash?local-app=sglang), [Flash-0731 card](https://huggingface.co/deepseek-ai/DeepSeek-V4-Flash-0731?hardware=b200) | Published V4 original Flash 284B total/13B active, Pro 1.6T/49B active; Flash-0731 MIT metadata. | Interesting long-context/efficiency architecture and potential managed inference, not inexpensive local hardware baseline. Different revisions are not interchangeable. |

The older name "unsloth" refers to an inference/fine-tuning/quantization project, not a base language model. [Unsloth docs](https://unsloth.ai/docs), [model catalog](https://unsloth.ai/docs/get-started/unsloth-model-catalog), and [release notes](https://github.com/unslothai/unsloth/releases) provide concrete techniques/derived artifacts; their Qwen4 release advertises variants starting around 9.3 GB RAM/VRAM. That is a publisher claim for a particular compression/placement configuration, not general full-quality VRAM use or proven acceptable DANTE performance. Verify model provenance, exact GGUF variant, quantization, side files/engram setup and runtime compatibility. A copied model name does not prove upstream release, license or quality.

## 4. Hardware and quantization — avoid the "active parameters" trap

A reference low-budget target for comparison is a single consumer PC with roughly 8 GB GPU VRAM and 32 GB installed system RAM, and a separate CPU VPS with constrained memory shared by application/database. These are comparison profiles, not guaranteed measured hardware capacities. No new hardware is assumed.

Idealized raw weight budget = total stored parameters × bits / 8. Illustrative decimal GB at uniform 4 bits:

| Total weights | Idealized GB (not actual file/RAM) |
| --- | ---: |
| 1.73B | 0.865 |
| 2B | 1 |
| 4B | 2 |
| 5.1B (Gemma E2B with PLE) | 2.55 |
| 8B (Gemma E4B with PLE, approximately) | 4 |
| 21B | 10.5 |
| 35B | 17.5 |
| 56B | 28 |
| 284B | 142 |

Mixed quantization, scaling metadata, embeddings, nonquantized tensors, model-specific compressed/offloaded embeddings, tokenizer, runtime scratch buffers, context/KV cache, simultaneous sequences and modality encoders change actual memory considerably. Some modern hybrid designs allow specialized compression/placement more efficiently than this uniform arithmetic; the table neither proves nor refutes a published smaller configuration. Always measure actual file bytes, peak GPU allocation, peak host RSS, cold start and latency at usable context. The 8-GB device may have less free VRAM after display/other apps. 32 GB installed host memory is not 32 GB available to one model.

MoE reduces per-token computation by routing among experts; expert weights still need to be accessible in some storage/memory tier. CPU/GPU split and expert/embedding offloading, mmap and optimized quantization can enable a larger model but may cost latency and bandwidth. A longer advertised context cap is not a target for daily interaction; start with 2K–8K useful tokens, bounded output and one active request, and vary based on actual workload. Test cold and warm runs, memory at different context sizes and cancellation/restart. Avoid running multiple models resident without measured justification.

### Inference runners (research, not chosen dependencies)

- [llama.cpp project README/history](https://github.com/ggml-org/llama.cpp/diffs/4?commit=554c247caffed64465f372661f2826640cb10430&name=master&qualified_name=refs%2Fheads%2Fmaster&sha1=0cd6bd3483fa66124b76a8a8ac794d9ee18c70c1&sha2=554c247caffed64465f372661f2826640cb10430&short_path=b335630&unchanged=expanded&w=false) documents quantized CPU/GPU hybrid inference. It is an initial low-resource technical candidate: local C++ runtime, GGUF, constrained grammar/schema and host/accelerator split. Verify current release and actual chat template/structured tool support per exact model.
- Ollama / LM Studio and Unsloth can simplify experiments and model management (model cards name compatible GGUF runtimes); research UX is not automatically an acceptable headless deployment service. Keep the inference process isolated from DANTE business ownership. Avoid arbitrary model repository Python with `trust_remote_code=True` unless reviewed/pinned in isolated environment; weights and runtime artifacts are also supply-chain inputs.
- vLLM/SGLang/TensorRT-LLM are previous DANTE research challenges for high-throughput/accelerator serving. Continuous batching, prefix caching and optimized kernels are useful where concurrency warrants them, not reasons to rent a persistent GPU. Exact support and practical memory need independent proof; more detailed hosting/inference comparison belongs in 06.
- Small-model ONNX/OpenVINO and specialized mobile inference can be investigated for bounded text/embedding tasks where host applications or CPU VPS benefit. The model's exported graph, backend and behavior under quantization must match evaluated artifact; no mobile integration selected.

Potential low-cost deployment topology: deterministic DANTE application plus cloud ModelAccess for occasional heavier reasoning; optional local small inference for designated tasks when reachable, with explicit privacy/capacity eligibility; avoid a local machine being an always-required server. A small CPU VPS could theoretically host an efficient small model, but shared application/DB capacity, cold load, CPU contention and memory pressure may be more expensive in latency than using a low-cost external request. Assess under real concurrent calendar load before making an architectural decision.

## 5. Techniques worth comparing, mapped to DANTE

| Technique | Appropriate evaluation | Guard against |
| --- | --- | --- |
| Deterministic-first / selective routing | No-call E01, short typed intent and complex escalation | A costly router LLM for every request; silent escalation of private context |
| Schema-constrained decoding | Schema validation, missing/extra fields, wrong typed IDs, refused/partial output | Valid JSON that is semantically false or unauthorized |
| Low vs high reasoning / bounded output | Task-level correctness, output-token distribution, deadlines, refusal | Endless hidden reasoning, cost spikes, clipping structured results |
| Quantization and model-specific formats | BF16 reference where feasible, 4-bit vs lower bit, same oracle and prompt | Assuming lower bit always improves useful throughput; degradation in tool arguments/Italian |
| CPU/GPU offloading, paged context and hybrid architecture | First-token/total latency, peak VRAM/RAM, useful context throughput | Benchmarking only tokens/s under tiny prompt; swap and interference |
| Multi-token/speculative decoding (future candidate) | End-to-end quality parity and latency under exact runtime/model pairing | More components or draft model memory without measurable gain |
| Prefix/prompt caching | Warm/cold benchmarks; cache hits vs privacy and invalidation | Sharing protected content across principals or using stale cache as truth |
| Distillation / task fine-tuning / LoRA | Only after repeated bounded error patterns with synthetic gold data | Training large models or private corpus solely to compensate for missing context/owner seam |
| Embedding and reranking | Recall, precision, coverage, permission non-interference, real query workload | Top-K as complete data; vector-only canonical memory |
| Compact context / source-linked evidence | Measure useful token counts, answer grounding, omission and clarification | Long-context as universal retrieval, lossy summary overwriting authoritative facts |

These are candidates for comparative experiments, not approved feature work. Distinguish model, quantization artifact, inference engine, API protocol and harness; two services with the same model name may not expose identical behavior.

## 6. Proposed evaluation order and stopping rules

1. **Control:** DANTE existing deterministic E01 and current Gemini native qualification lineage. Reuse unchanged historical pass where appropriate; new live smoke only for new compatibility questions. Review old fixture oracle corrections and incomplete outcomes first.
2. **Hosted challengers:** compare exact affordable OpenAI Luna/Terra candidate bindings to the qualified Gemini task family on synthetic representative E02/E03/E05/E10/E11/E12. Use costly Sol/Astra only where ambiguous/hard cases add information; initial per-model small subset and delta expansion. No claims of real E04/E08 owner integration in model-only tests.
3. **Small local challengers:** LFM3-1.7B, Qwen3.5-4B and Gemma 4 E-family as contrasting architectures; choose exact executable artifacts after runtime/VRAM/license checks. Add Qwen2B/Ministral/SmolLM only if useful. Start constrained intent/structured extraction with minimal context; evaluate quality and overload before local background use.
4. **Larger challenger(s):** Qwen3.6/4 35B-A3B or gpt-oss-20b only if needed for a quality gap and measured resource budget, not because they have more parameters. Could compare hosted inference instead of hardware. Avoid buying hardware on model specs.
5. **Specialists:** separately qualify retrieval embeddings/rerank, speech text and later document/image if real use cases earn activation. Do not use MedGemma as a general or healthcare decision engine.

Each candidate record must include model ID/revision/hash where available, license, dependency/engine build, quantization and template, exact route/API/mode, reasoning/sampling/max tokens, host hardware/OS/CPU/GPU, context size, data class (synthetic only), fixture suite/revision, per-trial verdict, actual usage and cost, latency/cold-warm/tails and resource peaks, supported/unsupported features and limitations.

Use identical semantic oracle and scenario inputs where compatible. A smaller/faster model is acceptable only if it meets applicable hard semantic, privacy and authority constraints. Clarifying/abstaining correctly is a success on ambiguous tasks. Compare zero-model baseline, no blind fallbacks, report incomplete, invalid fixture, invalid grader, unsupported and infrastructure failures instead of averaging all into a score. The existing lab's 30-call cap, dry-run default and no-data/private-data rule remain; an actual execution budget/changes require separate review. No execution commands or real model calls made here.

## 7. Checkpoint, source caveats and next

The above is an initial source-backed candidate shortlist, not a final selection or comprehensive global benchmark. Sources were checked 2026-12-18 using provider/model-author documentation, official model repositories and named collaboration/release notes; provider pages update and some crawled material is older. No third-party benchmark scores are treated as directly comparable. No exact local quantized artifact has been downloaded, hash-pinned, license-audited or tested. No actual provider account entitlement, Developer API tariff, private-data residency/retention, service limits, hardware capacity or measured latency was verified. The cited secondary GLM review is used only to justify caution, not to assert an authoritative absence of weights.

Next research: agents and personal-assistant frameworks (03). Compare control-plane patterns, local first, capability/tool contracts, context/continuity, proactivity, scheduling, permissions/side effects and actual open-source implementation rather than model size. Later 04–06 deepen memory/voice/infrastructure and cost; 07–08 consolidate decisions and experiment plan. This study must return to the DANTE baseline before recommending adoption.
