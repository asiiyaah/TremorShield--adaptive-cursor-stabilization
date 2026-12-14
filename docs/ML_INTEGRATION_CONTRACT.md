# TREMORSHIELD local ML integration contract

**Contract version:** 1.0.0
**Status:** Interface implemented; current owner-provided artifacts remain blocked because their run manifests and provenance are missing.

## Runtime boundary

Inference is local and does not read training data, notebooks, or call a network service. The runtime requires Python 3.12 and the pinned packages in `05_ML_MODELS/requirements-runtime.txt`. The tested host is Windows 11 / Python 3.12.10. No EXE or PyInstaller compatibility is claimed.

The future application should import `common.inference` from `05_ML_MODELS` (or package that module and its schema module). Use `load_approved_model()` to validate and load an approved artifact, and `predict_record()` for one feature record. The CLI `scripts/predict_record.py` uses the same service. `scripts/predict_from_windows.py` uses `predict_frame()` to avoid expanding large tables into Python dictionaries; `predict_batch()` is also available for a list of records.

## Model trust and compatibility

Every `.joblib` model is executable pickle data. Never deserialize an arbitrary user-supplied artifact. Before `joblib.load`, the service requires a sibling `run_manifest.json` with:

- `approval_status: APPROVED` and `provenance_status: VERIFIED`;
- matching `feature_schema_version`, `label_schema_version`, and `feature_schema_sha256`;
- the exact ordered feature list and exact four canonical labels;
- a model artifact entry keyed by filename with its model name/version and matching SHA-256 and byte size;
- a supported manifest version, training run and dataset identities/hashes, training configuration, evaluation metadata, creation timestamp, dependency versions, a full Git revision, and a clean training worktree;
- exact NumPy, scikit-learn, and Joblib versions matching the runtime.

The current four locally supplied artifacts have no sibling run manifest. Their hashes are recorded in the audit, but a computed hash only identifies bytes; it does not prove origin, training history, or approval. They are therefore rejected by the inference service. Do not create an approval manifest from guesses.

## Feature and label contract

The single schema source is `05_ML_MODELS/models/ml_schema.json`; its feature-list reference is `feature_columns.json`. The loader verifies the referenced file hash. Schema versions are currently feature `1.0.0`, labels `1.0.0`, and manifest `1.0.0`.

The model receives exactly the 46 ordered numeric features in that file. Extra record fields are ignored; any missing feature, nonnumeric value, or infinity is rejected. NaN is passed to the fitted pipeline only when the verified approved model's recorded preprocessing handles missing values (the current training pipeline uses median imputation). The caller should provide the feature row for one completed window. Window extraction remains in the existing windowing pipeline; inference does not calculate or reorder features.

Canonical outputs are exactly `Navigation`, `Clicking`, `Dragging`, `Idle`. Source task labels remain separate from the `drag` Boolean attribute. The approved source-task mapping and 500 ms window / 100 ms stride configuration live in the same central schema manifest. NaN is accepted only when the verified manifest records imputation preprocessing; infinity is always rejected.

## Prediction response

`predict_record(model_path, record, include_probabilities=False)` returns a JSON-compatible object:

| Field | Type | Meaning |
| --- | --- | --- |
| `schema_version` | string | Response format version (`1.0.0`) |
| `prediction_id` | string | Unique UUID for this response |
| `timestamp` | string | UTC ISO-8601 time when prediction was made |
| `predicted_class` | string | One approved canonical class |
| `class_probabilities` | object, optional | Estimator `predict_proba` output, keyed by class |
| `model_name` | string | Model name from the verified manifest |
| `model_version` | string | Immutable model/run version from the manifest |
| `feature_schema_version` | string | Feature contract version used by the model |
| `label_schema_version` | string | Label contract version used by the model |
| `inference_status` | string | `PREDICTION_RETURNED` on success |
| `warnings` | string array | Nonfatal limitations, such as probabilities unavailable |
| `probability_status` | string, when requested | `UNCALIBRATED_ESTIMATOR_OUTPUT` or `NOT_AVAILABLE` |

Probabilities are emitted only if the estimator supports `predict_proba`; they are not calibrated confidence and are not the future Interaction Confidence Score. The current LinearSVC does not expose probability outputs. The interface defines no low-confidence action or cursor behavior.

## Errors and compatibility

Missing manifests, unapproved/unverified provenance, hash/size mismatch, incompatible schema versions, feature order or classes, missing fields, nonnumeric values, and infinite values raise `InferenceContractError` (or `FileNotFoundError` for a missing artifact). The application must surface the error and avoid silently substituting another model. Inference has no remote fallback. Model/package compatibility must be verified before publishing each approved bundle.

The CSV CLI refuses to overwrite output. It writes window identity columns when available and adds prediction/schema/model metadata. It does not currently establish a real-time latency guarantee.

## Example

```python
from pathlib import Path
from common.inference import predict_record
from common.schema import load_ml_schema

schema = load_ml_schema()
feature_record = {name: 0.0 for name in schema.feature_columns}
result = predict_record(Path("approved_model.joblib"), feature_record)
print(result["predicted_class"])
```

This example is structural only; the placeholder values are not meaningful model input. A real call must use one row produced by the verified feature/window pipeline.

## Distribution and phase boundary

The largest local artifact is the Random Forest at 219,421,010 bytes (about 209.2 MiB). A separate model package is preferable to embedding that file in the installer: bundling adds roughly 209 MiB to every installer/update, while a separate package lets model updates be distributed separately and verified locally.

| Option | Fit for this repository | Limitation / decision |
| --- | --- | --- |
| Bundle in installer | Simplest first install and offline setup | Adds at least 209 MiB per installer and couples model updates to app releases; not recommended for this artifact size. |
| GitHub Release asset | Low operational overhead for a small project already using GitHub; release notes/tags can identify versions; public downloads need no runtime credential | Public release exposes the artifact; repository/release access may not fit private distribution. Still require a signed/approved manifest and SHA-256 check. Preferred only if owner confirms public redistribution rights and access policy. |
| Private object storage | Access controls and lifecycle policies suit restricted participant-derived artifacts | Requires account, cost review, credentials/signed-download design and operational ownership; no project bucket or policy exists. Prefer if redistribution must be restricted. |
| Hugging Face Hub | Existing optional upload/download code includes revision and integrity checks | No approved project repository, license decision, credentials or live transfer test exists. Not a runtime dependency and not selected as primary host. |

No host can yet be selected conclusively because the model/data redistribution license and access policy are unknown. Conditional recommendation: use GitHub Release assets if public redistribution is approved; otherwise use owner-approved private object storage. Do not distribute until permission and hosting are decided. Normal local inference must remain independent of all hosting providers.

No Adaptive Kalman, EMA, ICS, cursor stabilization, real-time processing, desktop UI, or installer behavior is part of this contract.
