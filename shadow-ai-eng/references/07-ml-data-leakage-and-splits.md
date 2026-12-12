# ML data, leakage and splits (Layer 1)

Use before modelling anything: tabular, text or signal data with a measurable target. Read 2026-12-11.

## Decide before touching data

1. Write the prediction question: what is predicted, for whom, **at what moment**, and what action follows.
2. List every column with the time it becomes known. A column known only after the prediction moment is leakage,
   however predictive it looks.
3. Pick the metric from the cost of each error, then a baseline (majority class, mean, last value, current rule).
   A model that does not beat the baseline is not a result.

## Split first, then preprocess

| Data shape | Splitter | Why |
|---|---|---|
| Independent rows, classification | stratified K-fold | keeps class ratios; fold spread can understate real uncertainty |
| Repeated entities (user, patient, document, device) | group K-fold | the same entity must not sit in train and test |
| Time ordered | time series split | training must precede testing |

- Call `fit` on training data only; `transform` the test data with that fitted object. Never `fit` or
  `fit_transform` on test data, including scaling, imputation, encoding, vocabulary and feature selection.
- Put every learned step in a `Pipeline` and cross-validate the pipeline, so each fold refits it. Selecting features
  on the full dataset can report high accuracy on random labels.
- Give splitters an integer `random_state` when two models are compared fold by fold. A `RandomState` instance
  produces different folds on every call.

## Leakage checks to run

- Remove each top feature and look at the drop: one feature carrying everything is suspect.
- Search for duplicates and near duplicates across splits (same text, same image, same record re-saved).
- Compare train and test distributions; a classifier that can tell them apart signals shift or a bad split.
- Target-derived aggregates (mean target per category) must be computed inside the fold.
- Keep one final test set untouched until the choice is made. Looking at it and tuning again spends it.

## Data record

Store source, extraction query or snapshot hash, row counts at each filter, label definition and who labelled,
known gaps, and personal data involved (hand that to `shadow-privacy`).

## Sources

- [scikit-learn: common pitfalls](https://scikit-learn.org/stable/common_pitfalls.html)
- [scikit-learn: cross-validation](https://scikit-learn.org/stable/modules/cross_validation.html) (group and
  time-series splitters were read as a summary; confirm signatures on the page)
- The checks and data record are engineering practice, not quoted from a source.
