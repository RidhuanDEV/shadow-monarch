# MLOps: experiment tracking, registry and model documentation (Layer 6)

Read 2026-12-12 (MLflow 3 documentation). Tools are examples: follow the project's existing tracker if it has one.

## Track every run

Record, for each run: code revision, data snapshot or version, parameters, metrics **per step**, environment
(library and driver versions), seed, hardware and the resulting artifact. MLflow shapes this as runs inside
experiments:

```python
mlflow.set_experiment("churn")
with mlflow.start_run():
    mlflow.log_params(params)
    mlflow.log_metric("val_loss", value, step=step)      # per step, links to the model checkpoint
    mlflow.<flavor>.log_model(model, registered_model_name="churn")
```

- `mlflow.autolog()` captures common libraries; check what it recorded instead of assuming.
- Find the best run with `MlflowClient().search_runs(..., order_by=["metrics.val_loss ASC"])`.
- The default store is a local `mlruns` folder. For a team use `mlflow server` with a database backend (for example
  PostgreSQL) and an artifact store (S3, Azure Blob or local). The Model Registry requires a database-backed store.
- Do not log secrets or raw personal data into parameters, tags or artifacts. Treat the tracking server as a system
  with access control, backups and an owner.

## Registry and promotion

- A registered model has versions (1, 2, ...) and **aliases** such as `champion`; load with
  `models:/<name>@champion` or `models:/<name>/<version>`. The docs recommend aliases over stage names for
  production deployment.
- Promotion is a decision with a record: who, when, which evaluation, which data, and the version it replaces.
- Add a model signature (input and output schema) so serving can validate requests.
- Keep the previous champion available for rollback until the new one has run for an agreed period.

## Model card

A model card (Mitchell et al., FAT* 2019) documents performance characteristics. Sections: model details
(developer, date, version, type, licence, contact), intended use and out-of-scope use, factors (groups,
environment), metrics (including threshold and uncertainty), evaluation data, training data, quantitative analyses
by group, ethical considerations, caveats. Keep it with the registered version and update it on every release.

## Production readiness

Google's "ML Test Score" paper proposes 28 tests and monitoring needs for production ML (the rubric items were not
read here). As a minimum gate, verify: reproducible training from a clean checkout, data and feature validation,
evaluation on slices, a baseline comparison, a rollback path, monitoring in place (`21`), and a named owner.

## CI for models

Run unit tests on feature code, a small training run on a fixed sample, and an evaluation gate that fails the
pipeline when quality drops below the baseline or a slice regresses. Reproduce serving behaviour with the same
packaged artifact (`09`).

## Sources

- [MLflow Tracking](https://mlflow.org/docs/latest/ml/tracking/), [Model Registry](https://mlflow.org/docs/latest/ml/model-registry/)
- Mitchell et al., [Model Cards for Model Reporting](https://arxiv.org/abs/1810.03993) (FAT* 2019; the later
  sections were read as a summary); Breck et al., The ML Test Score (IEEE Big Data 2017), landing page only.
- The readiness gate and CI advice are engineering practice. Adapted in part from `mlflow` material in
  [Orchestra-Research](https://github.com/Orchestra-Research/AI-Research-SKILLs) (MIT).
