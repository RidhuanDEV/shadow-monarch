# Validation, metrics and calibration (Layer 1)

Read 2026-12-11.

## Model choice

- Tabular data: start with a linear model and gradient-boosted trees. Move to a neural network only when they are
  measurably beaten on the held-out split.
- Report the spread across folds, not one number. A difference smaller than the spread is not a win.
- Tune inside cross-validation. When the same folds both tune and report, use nested cross-validation or a separate
  test set for the claim.
- `cross_validate` gives several metrics and timings; `cross_val_predict` is for plots and stacking, **not** for
  estimating generalisation error.

## Metrics

| Situation | Look at |
|---|---|
| Rare positive class | precision, recall, average precision; not accuracy |
| Classes should count equally | macro average or balanced accuracy |
| A probability drives a decision | calibration curve plus Brier or log loss |
| Ranking only | ROC AUC or average precision |

- Scorers are "higher is better": losses appear as `neg_...`. List valid names with `get_scorer_names()`.
- Choose the decision threshold from error costs on validation data, never on test data.
- Break results down by segment that matters (region, device, class, language); an average hides a failing group.

## Calibration

- `CalibratedClassifierCV(method="sigmoid" | "isotonic" | "temperature")`, fitted on data the classifier did not
  train on. Outputs from training data give a biased calibrator.
- `sigmoid` suits small samples. `isotonic` needs roughly more than 1000 samples and creates ties that can change
  ROC AUC.
- To calibrate an already fitted model, wrap it in `FrozenEstimator` and keep calibration data disjoint.
- Brier score and log loss mix calibration with discrimination: a lower value alone does not prove better
  calibration.

## Before claiming a result

State dataset version, split method, metric, baseline, number of runs or folds with spread, and what was not
tested. Grading of LLM or RAG answers belongs to `shadow-eval`.

## Sources

- [Cross-validation](https://scikit-learn.org/stable/modules/cross_validation.html),
  [model evaluation](https://scikit-learn.org/stable/modules/model_evaluation.html) (only partly read),
  [calibration](https://scikit-learn.org/stable/modules/calibration.html)
- Model choice and reporting lines are engineering practice.
