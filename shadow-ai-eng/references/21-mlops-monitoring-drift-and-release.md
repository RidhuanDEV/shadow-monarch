# MLOps: monitoring, drift and safe release (Layer 6)

Read 2026-12-12. Evidently is shown because its defaults are documented; the ideas apply to any drift tool.

## What to watch

| Signal | Why | Needs labels? |
|---|---|---|
| Input data quality (nulls, ranges, new categories, schema) | most incidents start here | no |
| Feature and prediction drift | the world or the pipeline changed | no |
| Business and model quality (accuracy, calibration, error by slice) | the actual outcome | usually delayed |
| Latency, errors, cost per request, GPU use | service health | no |
| For LLM and RAG systems: retrieval hit rate, refusals, faithfulness samples, token cost | answer quality | sampled review |

Without ground truth, drift on features and predictions is a **proxy**: it says something changed, not that quality
fell. Pair it with delayed labels and periodic human review.

## Drift tests (Evidently defaults)

- Reference of up to 1000 rows: for numeric columns with more than 5 unique values a two-sample Kolmogorov-Smirnov
  test; for categorical columns and numeric ones with 5 or fewer values chi-squared; for binary columns a
  proportion test. Drift when the p-value is 0.05 or lower.
- Reference above 1000 rows: Wasserstein distance (numeric) or Jensen-Shannon divergence (categorical), with drift at
  0.1 or higher by default. Text uses a domain classifier (ROC AUC above 0.55 for large references).
- Dataset-level drift is declared by default when at least 50% of columns drift. `DataDriftPreset` also covers target
  and prediction columns; add a separate check for the prediction if needed.
- **Nulls are not drift-tested by default.** Monitor null share separately.
- With large samples even tiny, harmless shifts become significant. Choose thresholds from business impact and tune
  them on past data, then document them. Other methods (PSI, KL divergence, custom) are available.
- Parameter names beyond these were not confirmed: read the installed version's docs.

## Alerts

Alert on symptoms people can act on, with an owner, a severity and a runbook. Route alerts to a human; do not
auto-retrain on a drift alarm without checks. Keep dashboards for trends, and alerts for decisions (`shadow-observe`).

## Safe release

1. Offline evaluation on the frozen set, including slices and the regression set.
2. **Shadow mode**: run the new model on live traffic, store its outputs, compare, and do not act on them.
3. **Canary**: a small share of real traffic or a small group of users, with a kill switch.
4. Gradual rollout while watching quality, latency and cost.
5. Rollback to the previous champion, rehearsed and timed.

Define the stop conditions before the rollout, not during it. For releases and flags see `shadow-release`.

## Retraining

Retrain on a schedule or on evidence (quality drop, confirmed drift), never silently. Every retrain is a new run in
the tracker (`20`), must pass the same gates, and must not use the evaluation set. Check that new training data has
not been shaped by the model's own earlier decisions (feedback loops).

## Privacy and cost

Logging predictions can capture personal data: minimise, redact, set retention (`shadow-privacy`). Set budgets for
monitoring and GPU spend (`shadow-finops`).

## Sources

- Evidently, [data drift explainer](https://docs.evidentlyai.com/metrics/explainer_drift.md) and
  [preset](https://docs.evidentlyai.com/metrics/preset_data_drift.md); the customisation pages were not read.
- Release sequence, alerting and retraining advice are engineering practice.
