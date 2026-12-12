# Pretrained models and checkpoints (Layer 2)

Read 2026-12-11.

## Start from pretrained

| Data | First choice | Train from scratch only when |
|---|---|---|
| Images | fine-tune a pretrained CNN or ViT | large labelled set and no suitable weights |
| Text generation or understanding | prompting, then retrieval, then fine-tuning a pretrained model | research on pretraining itself |
| Tabular | gradient-boosted trees (see Layer 1) | trees are measurably beaten |
| Audio | a pretrained speech or audio model | domain far from any pretrained one |

Check the model licence, the data it was trained on where stated, and that its tokenizer or preprocessing is the
one you serve with. A tokenizer change is a model change.

## Fine-tune ladder

1. Frozen backbone plus a new head (cheapest baseline).
2. Unfreeze the last blocks with a lower learning rate.
3. Parameter-efficient adapters or full fine-tuning, only if the earlier steps miss the target.

For knowledge that changes often, use retrieval instead of fine-tuning (see the RAG reference).

## Checkpoints

- Save `model.state_dict()`, not the whole object. Load with `torch.load(path, weights_only=True)` then
  `load_state_dict`, and call `model.eval()` for inference.
- A resumable checkpoint holds model, optimizer, epoch or step and loss; add scheduler, scaler and seeds if used.
- Use `map_location="cpu"` to avoid a GPU memory spike on load.
- Keep the best weights with `deepcopy(model.state_dict())`; a plain reference keeps changing.
- `weights_only=False` unpickles arbitrary code: never for a file you did not create. Prefer `safetensors` for
  sharing weights.

## Sources

- [Saving and loading](https://docs.pytorch.org/tutorials/beginner/saving_loading_models.html),
  [torch.load](https://docs.pytorch.org/docs/2.15/generated/torch.load.html),
  [safetensors](https://huggingface.co/docs/safetensors/index)
- The choice table is adapted from `ml-training-recipes`
  ([Orchestra-Research](https://github.com/Orchestra-Research/AI-Research-SKILLs), MIT); the ladder is engineering
  practice.
