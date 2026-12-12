# GPU memory and distributed training (Layer 2)

Read 2026-12-11.

## Estimate before renting

Memory = weights + optimizer state (training) or KV cache (inference) + activations + framework overhead. For a
Hugging Face model, `hf-mem` estimates inference memory without downloading weights
(`uvx hf-mem <org/model> -o json --gpu-memory 24 --max-model-len 8192`); it contacts the Hub and runs a third-party
tool, so ask first. Context length often dominates the total, so state the one you need.

## Out of memory: try in this order

1. Smaller per-device batch with gradient accumulation.
2. `PYTORCH_ALLOC_CONF=expandable_segments:True` (set before importing torch) when fragmentation is the issue.
3. `zero_grad(set_to_none=True)` and drop references to tensors you log (log `loss.item()` sparingly).
4. Gradient (activation) checkpointing: less memory, more compute.
5. A smaller or quantised model, or more devices.

`torch.cuda.empty_cache()` only releases unused cache; it does not make a too-large step fit.

## DistributedDataParallel

- One process per GPU, launched with `torchrun`; wrap with `DistributedDataParallel(model, device_ids=[rank])` and
  prefer it over `DataParallel`.
- Rank 0 saves, then `dist.barrier()`; others load with `map_location`. Call `dist.destroy_process_group()` at the end.
- With gradient accumulation, wrap all but the last backward in `no_sync()`.
- Keep `find_unused_parameters=False` unless needed. Balance sequence batches by token count.
- On Windows the tutorial lists the Gloo backend only.

## When one model does not fit one device: FSDP2

- `torch.distributed.fsdp.fully_shard` on each layer, then the root; build the optimizer **after** sharding.
  `FullyShardedDataParallel` (FSDP1) is deprecated.
- Checkpoint with `torch.distributed.checkpoint.state_dict` helpers (`get_model_state_dict`,
  `set_model_state_dict`).

## Cost guard

Set a wall-clock limit, checkpoint on a schedule, and prove the job resumes from a checkpoint **before** a long run.
Paid GPU jobs need explicit approval (`L3`/`L4`).

## Sources

- [CUDA semantics](https://docs.pytorch.org/docs/2.15/notes/cuda.html) (partly read),
  [DDP tutorial](https://docs.pytorch.org/tutorials/intermediate/ddp_tutorial.html),
  [FSDP tutorial](https://docs.pytorch.org/tutorials/intermediate/FSDP_tutorial.html),
  [tuning guide](https://docs.pytorch.org/tutorials/recipes/recipes/tuning_guide.html)
- Memory estimator: `hf-mem` skill in [huggingface/skills](https://github.com/huggingface/skills) (Apache-2.0).
- Out-of-memory order adapted from `ml-training-recipes` (Orchestra-Research, MIT).
