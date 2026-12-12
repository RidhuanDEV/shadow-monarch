# Deep learning training loop and debugging (Layer 2)

PyTorch. Read 2026-12-11; check the installed version before using an API.

## Order of work

1. Look at the data and labels, including what the data loader actually yields.
2. Run end to end on a tiny case.
3. **Overfit one batch.** If the loss will not approach zero, there is a bug; do not tune.
4. Only then add regularisation, augmentation and scale.
5. Tune learning rate first, then batch size (as large as fits), weight decay and warm-up.

## Mixed precision

```python
scaler = torch.amp.GradScaler("cuda")            # needed for float16, not for bfloat16
with torch.amp.autocast("cuda", dtype=dtype):    # forward and loss only
    loss = criterion(model(x), y) / accum_steps
scaler.scale(loss).backward()                    # outside autocast
# at the accumulation boundary only:
scaler.unscale_(optimizer)                       # once per optimizer per step
torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm)
scaler.step(optimizer); scaler.update()
optimizer.zero_grad(set_to_none=True)
```

- Do not call `.half()` or `.bfloat16()` on the model. Use `torch.amp.*`; the `torch.cuda.amp` forms are
  deprecated. Use `BCEWithLogitsLoss`, since `BCELoss` raises under autocast.
- NaNs with a model pretrained in bf16 and trained in fp16: check dtype compatibility first.

## Speed without wrong results

`DataLoader(num_workers>0, pin_memory=True)`; create tensors on the device; wrap validation in `torch.no_grad()`;
avoid `.item()`, `.cpu()` and printing tensors inside the hot loop, since each forces a synchronisation; time with
`torch.cuda.synchronize()`. `cudnn.benchmark=True` helps fixed input sizes only.

## Reproducibility

Seed `random`, NumPy and `torch.manual_seed`; pass `generator` and `worker_init_fn` to the DataLoader;
`torch.use_deterministic_algorithms(True)` raises on nondeterministic operations and is slower. Results are not
guaranteed across releases or platforms, so keep the environment record.

## Symptoms

| Symptom | Check first |
|---|---|
| Loss flat from the start | labels, loss inputs, learning rate, frozen parameters |
| Loss explodes or NaN | learning rate, precision, clipping, bad batch |
| Train good, validation bad | leakage in reverse (distribution shift), augmentation, overfitting |
| Validation noisy | `model.eval()` missing, small validation set |

## Sources

- [AMP](https://docs.pytorch.org/docs/2.15/amp.html),
  [AMP examples](https://docs.pytorch.org/docs/2.15/notes/amp_examples.html),
  [tuning guide](https://docs.pytorch.org/tutorials/recipes/recipes/tuning_guide.html),
  [randomness](https://docs.pytorch.org/docs/2.15/notes/randomness.html)
- Order of work adapted from `ml-training-recipes` in
  [Orchestra-Research/AI-Research-SKILLs](https://github.com/Orchestra-Research/AI-Research-SKILLs) (MIT).
