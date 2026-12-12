# Serving LLMs with vLLM (Layer 6)

Read 2026-12-12 from the vLLM "latest" developer-preview docs. Pin a released version and re-read the matching
stable pages before deploying: names below can change between releases.

## What it gives you

PagedAttention memory management, continuous batching, chunked prefill (on by default in V1), prefix caching,
CUDA graphs, speculative decoding, quantisation, tool calling and an OpenAI-compatible HTTP server. The offline
`LLM` class offers `generate`, `chat`, `embed`, `classify`, `score` and `get_metrics`.

## Size the deployment first

Use the memory estimate from `12` (weights plus KV cache plus overhead), then set:

| Setting | Note |
|---|---|
| `--max-model-len` | the largest context you will actually serve; a large default dominates KV memory. `auto` or `-1` picks the maximum that fits |
| `--tensor-parallel-size` | when one GPU cannot hold the model; pipeline parallel only when tensor parallel is exhausted or across nodes |
| `--gpu-memory-utilization` | the docs advise leaving it unset with the default extensible KV cache; lower it only when memory is shared with other processes |
| `--max-num-batched-tokens` | smaller favours inter-token latency, larger favours time to first token and throughput (the docs mention above 8192 for throughput) |
| `--quantization` | unset uses the checkpoint's own config; verify hardware support in the quantisation table |

**If requests are preempted:** first stop limiting memory utilisation, then reduce `max_num_seqs` or
`max_num_batched_tokens`, then add tensor or pipeline parallelism. Provide at least `2 + N` physical CPU cores for
`N` GPUs. `--enforce-eager` helps debugging; `VLLM_CACHE_ROOT` keeps the compile cache across restarts.

## Quantisation

Supported paths include AWQ, GPTQ, bitsandbytes, FP8 and others; the page names LLM Compressor as the starting
point. Support depends on GPU generation (for example FP8 W8A8 only on newer GPUs). Set
`VLLM_STRICT_QUANT_SCHEME=1` so startup **fails** instead of silently falling back to a different scheme. A
quantised model must be re-evaluated on your tasks, not assumed equal (`shadow-eval`).

## Container

Image `vllm/vllm-openai`; engine arguments follow the image tag. Use `--ipc=host` or `--shm-size` for tensor
parallelism. Run as non-root with `--user 2000:0` and mount the Hugging Face cache under the image user's home, not under
root, writable by group 0 (the Docker page gives the exact path). Mount a volume at `VLLM_CACHE_ROOT` to reuse compile artifacts.

## Security checklist

- Do not expose the server directly to the internet: put it behind a gateway that authenticates, rate-limits and
  logs. The docs mention an `--api-key` option and that health endpoints are unauthenticated; the exact flag and
  the host and port options were **not confirmed** in the pages read, so check the installed version's `--help`.
- Keep `--trust-remote-code` off (default). If a model needs it, read the code first and pin `--code-revision`.
- `--allowed-local-media-path` and `--enable-prompt-embeds` are for trusted environments only.
- Development endpoints enabled by `VLLM_SERVER_DEV_MODE=1` (pause, update weights, collective RPC) are documented as
  not for production. Never set it in production. LoRA load and unload endpoints are for local use.
- In multi-tenant setups, prefix caching shares state: keep the default `sha256` hash rather than a faster hash that
  can collide.
- Model weights and tokenizers are third-party artifacts: pin revisions and verify digests (`shadow-supplychain`).

## Release and cost

Load-test with realistic prompts (length distribution, concurrency) before launch, record tokens per second and
p95 latency, and set an autoscaling or cost ceiling. Paid GPU capacity needs approval (`L3`/`L4`).

## Sources

- [vLLM docs](https://docs.vllm.ai/en/latest/): [optimization](https://docs.vllm.ai/en/latest/configuration/optimization/),
  [engine arguments](https://docs.vllm.ai/en/latest/configuration/engine_args/) (part read as a summary),
  [quantization](https://docs.vllm.ai/en/latest/features/quantization/index.html),
  [Docker](https://docs.vllm.ai/en/latest/deployment/docker/), [online serving](https://docs.vllm.ai/en/latest/serving/online_serving/)
- Adapted in part from `vllm` in [Orchestra-Research](https://github.com/Orchestra-Research/AI-Research-SKILLs) (MIT).
  The `sglang` skill of that repository was excluded after the security scan flagged it.
