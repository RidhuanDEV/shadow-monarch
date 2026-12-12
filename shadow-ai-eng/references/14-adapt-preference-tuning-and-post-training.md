# Preference tuning and post-training (Layer 3)

Read 2026-12-12. Use after supervised fine-tuning works and there is a measurable behaviour to push.

## Which method

| Method (TRL class) | Data | Use when |
|---|---|---|
| `DPOTrainer` | `prompt`, `chosen`, `rejected` pairs | you can rank two answers and have no reward model |
| `KTOTrainer` | one answer with a good/bad label | only unpaired feedback exists |
| `RewardTrainer` | preference pairs | you need a scalar reward model, not a policy |
| `GRPOTrainer` | prompts plus reward function(s) | a checkable reward exists (tests pass, format valid, answer correct) |

Many other trainers live in `trl.experimental` with unstable APIs: avoid them in production.

## DPO details that cause real failures

- The explicit-prompt format (`prompt`, `chosen`, `rejected`) is recommended.
- `ref_model=None` uses the initial policy as reference. A `PeftModel` cannot be passed as `ref_model`.
- The tokenizer's padding side must be `"left"`.
- `beta` (default `0.1`) controls deviation from the reference: higher means closer to it.
- `learning_rate` default is `1e-6` for full tuning; the docs suggest about `1e-5` with adapters.
- With adapters, do not target `lm_head` directly; use `modules_to_save=["lm_head"]`.
- `precompute_ref_log_probs=True` does not work with an `IterableDataset`, nor with `sync_ref_model=True`.
- Preference data decides behaviour: check that `chosen` is better on the property you care about and not merely
  longer. Length and style bias in the data become length and style bias in the model.

## GRPO and other reward-based training

Reward functions receive `prompts`, `completions`, `completion_ids`, `trainer_state` and every extra dataset
column: accept `**kwargs`. The generation batch must be divisible by `num_generations`. A reward that can be
gamed will be, so test the reward function on adversarial outputs first.

## Safety and evaluation

- Re-run safety and regression checks after tuning, since tuning can remove refusals or degrade skills
  (`shadow-eval`, OWASP LLM red-team reference).
- Keep the previous checkpoint and a one-step rollback. Training runs on paid GPUs need approval (`L3`).
- Record data provenance, dates and who rated the pairs.

## Sources

- [TRL DPOTrainer](https://huggingface.co/docs/trl/dpo_trainer) (the last part of the page was read as a summary),
  [TRL SFTTrainer](https://huggingface.co/docs/trl/sft_trainer); DPO paper arXiv:2305.18290 is a `[PREPRINT]`.
- Method table adapted from `trl-training` in [huggingface/skills](https://github.com/huggingface/skills)
  (Apache-2.0). Safety advice is engineering practice.
