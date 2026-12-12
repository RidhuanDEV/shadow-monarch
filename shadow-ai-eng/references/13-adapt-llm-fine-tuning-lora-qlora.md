# Fine-tuning an LLM with SFT, LoRA and QLoRA (Layer 3)

Read 2026-12-12. Library defaults change: pin TRL and PEFT versions and re-read the page before quoting a default
(pages read were TRL v1.20.0 and PEFT `main`).

## First decide whether to fine-tune

| Need | Prefer |
|---|---|
| Facts that change, or must be cited | retrieval (layer 4 and 5), not fine-tuning |
| Output format, tone, domain vocabulary, a narrow skill | fine-tuning |
| One-off behaviour | a better prompt and examples |

Fine-tune only after a baseline (prompt plus retrieval) is measured on a held-out set, so there is something to beat.
Keep the evaluation set out of training and out of prompt design (`shadow-eval` grades it).

## Data

- TRL's `SFTTrainer` accepts plain text, conversational `messages`, and prompt-completion pairs. Use one format
  consistently; the chat template is applied by the trainer, so do not apply it by hand.
- With prompt-completion data the loss covers the completion only by default (`completion_only_loss`). For chat data
  use `assistant_only_loss=True`; the chat template must mark assistant spans with `{% generation %}` blocks.
- `max_length` defaults to 1024 and truncates from the right: check how many examples exceed it, since a cut answer
  teaches a cut answer. `packing=True` and `padding_free` raise throughput; check the strategy you use.
- Remove duplicates and near duplicates, check labels by sampling, and record the licence and personal data in the
  source (hand personal data to `shadow-privacy`).

## LoRA and QLoRA

```python
peft_config = LoraConfig(r=16, lora_alpha=32, target_modules="all-linear", lora_dropout=0.05,
                         bias="none", task_type="CAUSAL_LM")
trainer = SFTTrainer(model="org/base-model", args=SFTConfig(output_dir="out", learning_rate=1e-4),
                     train_dataset=ds, peft_config=peft_config)
```

- Only the low-rank adapters train; `r` is the rank and the update is scaled by `lora_alpha / r`
  (`use_rslora=True` scales by `lora_alpha / sqrt(r)`). PEFT's own example uses `r=16`; treat any rank as a
  starting point and tune on validation data.
- `target_modules="all-linear"` is the documented choice for QLoRA-style runs.
- Adapters usually need a higher learning rate than full fine-tuning (TRL suggests about `1e-4`; its full
  fine-tuning default is `2e-5`).
- QLoRA: load the base model 4-bit (`BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
  bnb_4bit_use_double_quant=True, bnb_4bit_compute_dtype=torch.bfloat16)`), call `prepare_model_for_kbit_training`,
  then `get_peft_model`. The QLoRA authors report fine-tuning a 65B model on one 48 GB GPU (abstract; preprint).
- Streaming data (`IterableDataset`) needs `max_steps`, since the length is unknown.
- Merging an adapter into a quantised model dequantises, adds and requantises; repeated merges accumulate error.
  Keep the adapter separate until the final export, and keep the base model for rollback.

## Before and after

Report the same metrics on the same held-out set for base, prompted base and tuned model, plus a regression set of
behaviours that must not change. Check for memorised training text in outputs. Model files from a hub are third-party
code (`shadow-sec`); load with `weights_only=True` or `safetensors`.

## Sources

- [PEFT LoRA guide](https://huggingface.co/docs/peft/main/en/conceptual_guides/lora),
  [PEFT quantization](https://huggingface.co/docs/peft/main/en/developer_guides/quantization),
  [TRL SFTTrainer](https://huggingface.co/docs/trl/sft_trainer)
- LoRA [arXiv:2106.09685] and QLoRA [arXiv:2305.14314] are `[PREPRINT]`; only abstracts were read.
- Decision table and evaluation advice are engineering practice. Starting points adapted from
  `peft` and `trl-fine-tuning` in [Orchestra-Research](https://github.com/Orchestra-Research/AI-Research-SKILLs) (MIT)
  and `trl-training` in [huggingface/skills](https://github.com/huggingface/skills) (Apache-2.0).
