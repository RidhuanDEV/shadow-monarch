---
name: shadow-ai-eng
description: "Use when building ML or deep learning pipelines, training models, LLM runtimes, RAG agents, tool calling, or MCP servers. Not for eval (/shadow-eval)."
---

# Shadow AI Engineering (`/shadow-ai-eng`) — ML, Deep Learning, LLM, Agents & MCP

Use this skill whenever the **Monarch** builds or troubleshoots production LLM features, multi-provider AI gateways, structured outputs, tool-calling agents, context compaction, hybrid RAG runtimes, streaming SSE chat UX, or hardened MCP servers.

## 0. Pick the layer first

| Layer | When | References |
| :--- | :--- | :--- |
| 1. Data and classical ML | tabular or labelled data, a measurable target, scikit-learn style work | `07`, `08`, `09` |
| 2. Deep learning | PyTorch training, GPU memory, distributed runs | `10`, `11`, `12` |
| 3. Model adaptation | fine-tuning LoRA/QLoRA, preference tuning, datasets, embedding and reranker training | `13`, `14`, `15` |
| 4. AI engineering | LLM gateway, structured output, agent state, hybrid RAG runtime, streaming, MCP | `01` to `06` |
| 5. Advanced RAG | agentic retrieval loops, document parsing and contextual chunking, GraphRAG | `16`, `17`, `18` |
| 6. Serving and MLOps | vLLM serving, experiment tracking and registry, monitoring, drift, safe release | `19`, `20`, `21` |

Load the layer the task touches, then only the modules it needs. A RAG chatbot usually needs layers 4 and 5;
training an embedding or reranker adds layer 3. Do not train a model when a prompt, retrieval or a simple baseline
meets the target.

## 1. Core Production AI Engineering Non-Negotiables

1. **Zero-Trust Structured Outputs & Tool Boundaries:** Use provider native Structured Outputs + runtime `Zod`/`Pydantic` validation (zero regex JSON parsing or `as Type` casts). **NEVER** expose `tenantId`, `userId`, `rawSql`, or `shellCommand` as LLM tool args — inject `session.tenantId` server-side, wrap untrusted RAG/tool outputs as passive data, and require **server-verified approval covering the actual intent** + `idempotency_key` on mutating/financial tools.
2. **Bounded Gateways, Loops & Token Caps:** Pin immutable model snapshots behind an `AiGatewayPort` with explicit timeouts, bounded Full-Jitter retries, circuit breakers, eval-verified fallbacks, `MAX_STEPS <= 8–10` loop guards, and hard `max_output_tokens` + `thinking_budget` ceilings.
3. **Static Prefix Prompt Caching & Context Compaction:** Keep `[Static System + Tool Schemas]` strictly byte-identical at the prefix (never inject timestamps/UUIDs at line 1!), truncate giant tool outputs, compact long histories without dropping position 0, and scope memory strictly by `(tenantId, userId)`.
4. **Cancellable SSE Streaming & Stdio-Clean MCP:** Emit `X-Accel-Buffering: no` + `Cache-Control: no-cache, no-transform` + `AbortController` linked to client disconnect. For `stdio` MCP servers: keep `stdout` 100% JSON-RPC only (redacted logs strictly to `stderr`), enforce canonical `realpathSync` path jails, and exit cleanly on `stdin` EOF (`Rule #29`).
5. **Cross-Skill Ownership:** Delegate retrieval indexing/ranking to `/shadow-search`, RAG/agent evals & OWASP LLM red-teaming to `/shadow-eval`, and FOCUS token-cost governance to `/shadow-finops`.

## 2. Deterministic Verification CLI & Scenario Benchmarks

Run offline checks (`L0`/`L1`, zero LLM API calls) before claiming `VERIFIED-LOCAL`:
Paths in these commands start at the skills folder. From a project, put that folder in front, for example `python "<skills>/shadow-ai-eng/scripts/..."`, and keep data paths relative to the project.

```powershell
python "shadow-ai-eng/scripts/ai_runtime_verifier.py" --self-test
python "shadow-ai-eng/scripts/ai_runtime_verifier.py" --check-tool-spec path/to/tools.json
python "shadow-ai-eng/scripts/ai_runtime_verifier.py" --check-prompt-layout path/to/prompt_cfg.json
python "shadow-ai-eng/scripts/ai_runtime_verifier.py" --check-mcp-config path/to/mcp_cfg.json
python -m unittest discover -s "shadow-ai-eng/tests" -v
```
Graded specialist scenarios live in [evaluations.md](evaluations.md) (14 scenarios covering slow RAG TTFT + indirect tool injection, LLM-supplied `tenantId`/`rawSql`, broken prefix caching, uncancelled SSE streams, context compaction, stdio MCP stdout corruption, data leakage, a failing training loop, an untrusted model file, an unbounded agentic loop, a leaking retrieval hop and an exposed inference server).

## Reference Guide

Load **only** the modules matching the active subtask, usually 1 to 3 (never load all of them at once):

| Task / Scenario | Tier | Load Reference |
| :--- | :--- | :--- |
| Multi-provider AI gateways, pinned models, circuit breakers, eval-verified fallbacks & quotas | CORE | [references/01-llm-app-architecture-and-gateways.md](references/01-llm-app-architecture-and-gateways.md) |
| Structured Outputs, Zod/Pydantic validation, server-injected `tenantId`, HITL & untrusted tool outputs | CORE | [references/02-structured-outputs-and-tool-trust-boundaries.md](references/02-structured-outputs-and-tool-trust-boundaries.md) |
| Bounded agent step loops (`MAX_STEPS`), context compaction, tool truncation & tenant memory privacy | CORE | [references/03-agent-state-compaction-and-memory-privacy.md](references/03-agent-state-compaction-and-memory-privacy.md) |
| Hybrid RAG runtime, static prefix prompt caching, `<retrieved_context>` delimiters & 5-stage TTFT | ADVANCED | [references/04-hybrid-rag-runtime-and-prompt-caching.md](references/04-hybrid-rag-runtime-and-prompt-caching.md) |
| Cancellable SSE streaming (`AbortController`), Nginx zero-buffering headers & typed stream frames | ADVANCED | [references/05-streaming-sse-ux-and-cancellation.md](references/05-streaming-sse-ux-and-cancellation.md) |
| Hardened stdio/HTTP MCP servers (`stderr` logs, `realpathSync` jail, EOF exit) & incident triage | SPECIALIST | [references/06-mcp-server-engineering-and-troubleshooting.md](references/06-mcp-server-engineering-and-troubleshooting.md) |
| Prediction question, leakage checks, split and pipeline discipline | ML | [references/07-ml-data-leakage-and-splits.md](references/07-ml-data-leakage-and-splits.md) |
| Model choice, cross-validation, metrics, thresholds and probability calibration | ML | [references/08-ml-validation-metrics-and-calibration.md](references/08-ml-validation-metrics-and-calibration.md) |
| Reproducibility, safe model files, versioning and the serving contract | ML | [references/09-ml-reproducibility-persistence-and-serving.md](references/09-ml-reproducibility-persistence-and-serving.md) |
| PyTorch training loop, mixed precision, speed and debugging a bad loss | DL | [references/10-dl-training-loop-and-debugging.md](references/10-dl-training-loop-and-debugging.md) |
| Pretrained model choice, fine-tune ladder and checkpoint handling | DL | [references/11-dl-pretrained-models-and-checkpoints.md](references/11-dl-pretrained-models-and-checkpoints.md) |
| GPU memory estimates, out-of-memory order, DDP and FSDP2 | DL | [references/12-dl-gpu-memory-and-distributed.md](references/12-dl-gpu-memory-and-distributed.md) |
| Fine-tuning an LLM with SFT, LoRA and QLoRA; fine-tune versus retrieval | ADAPT | [references/13-adapt-llm-fine-tuning-lora-qlora.md](references/13-adapt-llm-fine-tuning-lora-qlora.md) |
| DPO, KTO, reward models and GRPO; preference data pitfalls | ADAPT | [references/14-adapt-preference-tuning-and-post-training.md](references/14-adapt-preference-tuning-and-post-training.md) |
| Datasets, streaming, dataset cards, embedding and reranker training | ADAPT | [references/15-adapt-datasets-embeddings-and-rerankers.md](references/15-adapt-datasets-embeddings-and-rerankers.md) |
| Agentic RAG: workflows, bounded retrieve-grade-rewrite loops, per-hop access control | RAG+ | [references/16-rag-agentic-retrieval-patterns.md](references/16-rag-agentic-retrieval-patterns.md) |
| Parsing, structure-aware and contextual chunking, freshness and deletion | RAG+ | [references/17-rag-ingestion-parsing-and-contextual-chunking.md](references/17-rag-ingestion-parsing-and-contextual-chunking.md) |
| GraphRAG for corpus-wide questions: when, cost, access control | RAG+ | [references/18-rag-graphrag-and-global-questions.md](references/18-rag-graphrag-and-global-questions.md) |
| vLLM sizing, quantisation, container and security checklist | SERVE | [references/19-serving-llm-inference-with-vllm.md](references/19-serving-llm-inference-with-vllm.md) |
| Experiment tracking, model registry, model cards and release gates | OPS | [references/20-mlops-experiment-tracking-and-registry.md](references/20-mlops-experiment-tracking-and-registry.md) |
| Monitoring, drift tests, alerts, shadow and canary release, retraining | OPS | [references/21-mlops-monitoring-drift-and-release.md](references/21-mlops-monitoring-drift-and-release.md) |
