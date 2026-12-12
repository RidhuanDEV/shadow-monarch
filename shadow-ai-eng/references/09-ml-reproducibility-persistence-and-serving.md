# Reproducibility, saving models and serving (Layer 1)

Read 2026-12-11.

## Reproducibility

- Pass one integer seed or one `rng` to every object that takes `random_state`; do not leave it `None`.
- Record code revision, dependency versions, data snapshot, parameters and cross-validation score with the model.
- scikit-learn does not support loading a model with a different library version. Pin versions in training and
  serving, and retrain on upgrade.

## Loading a model file is running code

`pickle`, `joblib` and `cloudpickle` can execute arbitrary code on load. Load only files you built or can verify.

| Format | Use | Limit |
|---|---|---|
| `skops.io` | scikit-learn models from a less trusted place: inspect with `get_untrusted_types` before `load` | review every listed type |
| ONNX | serving without Python objects; the safest option listed | not every estimator converts |
| `safetensors` | tensor weights without pickle | weights only |
| pickle, joblib | your own artifacts inside one trust boundary | never from users or unknown downloads |

Verify the artifact digest before loading it in production, and treat a model downloaded from a public hub as
third-party code (`shadow-sec`, `shadow-supplychain`).

## Serving contract

- Ship preprocessing and model as **one** artifact, so training and serving cannot drift apart.
- Validate the input schema at the boundary: types, ranges, categories never seen in training, missing values.
- Return the model version with each prediction, and log enough to recompute it without storing raw personal data.
- Define the fallback when the model fails or times out (previous version, rule, or an honest "unavailable").

## Sources

- [Model persistence](https://scikit-learn.org/stable/model_persistence.html),
  [common pitfalls](https://scikit-learn.org/stable/common_pitfalls.html),
  [safetensors](https://huggingface.co/docs/safetensors/index)
- The serving contract is engineering practice.
