# TREMORSHIELD Phase 5 ML Models Audit

Audit date: 2026-12-17 (Asia/Kolkata)  
Repository revision inspected: `747464f1b9c3c0b606f60e418259ec56ee7c9586` on `integration/ml-adaptive-kalman`  
Overall verdict: **BLOCKED for model approval or production inference; READY WITH LIMITATIONS as a local experimental training/evaluation run.** The inputs, schema, metrics and artifact hashes are internally traceable. The Phase 3 coordinate defect remains unresolved, Logistic Regression did not converge, clean/tremor scores were not part of the original report, and provenance/approval remain UNVERIFIED.

This audit did not retrain, load, alter, approve, or export any model. The original console transcript was checked against the persisted feature-generation manifest, training run manifest, saved metrics, predictions and artifacts.

## Execution and input identity

Owner-provided command:

```powershell
.\venv\Scripts\python.exe -B "05_ML_MODELS\scripts\train_all_4_models_task_classification.py" `
  --train "05_ML_MODELS\data\windows\actual_final_windows\train_ml_features.csv" `
  --test "05_ML_MODELS\data\windows\actual_final_windows\test_ml_features.csv" `
  --outdir "05_ML_MODELS\runs\actual_final_windows_4model_actualFinalML"
```

The window generation manifest is `05_ML_MODELS/data/windows/actual_final_windows/generation_manifest.json`, SHA-256 `50b08d79032b976ea5324fc1bb80bbb4645a5b9590839cf73504ba3a9efa262a`. All output hashes listed in that generation manifest matched the files on disk. Its recorded windowing source hash (`6d51de58790f22927a277fd05f33c8b8876d654752b4cbde09db8b73aed9211d`) also matches current `common/windowing.py`.

| Training input | Rows × columns | SHA-256 |
| --- | ---: | --- |
| `train_ml_features.csv` | 104,791 × 56 | `fd8f705748c55ec6e717bcfba5880eef68ed68efe3bd625c2e5dd198624c5b27` |
| `test_ml_features.csv` | 54,542 × 56 | `0914b69afdaa5aaf49c9faeec5e06ab6365d483c0831f96e4397ec93c6be7527` |

The Phase 5 `run_manifest.json` independently records these exact paths, hashes and row counts. The window manifest records 46 ordered features plus label/condition and provenance metadata; its feature schema hash is `e32473b077d5da4967593098503e23c211ee485e61369b09bf9c0ccb825eee94`. The four classes are Navigation, Clicking, Dragging, Idle. Original task labels are retained in metadata and mapped according to the approved mapping. `tremor_status` is metadata, not a feature or target.

Training class counts: Navigation 45,427; Clicking 34,539; Dragging 12,607; Idle 12,218. Testing counts: Navigation 22,690; Clicking 18,684; Dragging 6,612; Idle 6,556. Test condition counts are 27,271 clean and 27,271 tremor windows; each condition has the same per-class counts (Navigation 11,345; Clicking 9,342; Dragging 3,306; Idle 3,278). Train/test participant overlap is zero (53 train, 13 test). The manifests also report zero mixed-condition windows and disjoint clean/tremor test window IDs.

Feature missingness was independently checked: only `path_straightness` is missing, for 13,738 training rows and 8,016 test rows. There are no infinite feature values. Each model pipeline uses median imputation fitted as part of `.fit(X_train, y_train)`; therefore the imputer statistics are fitted from training rows only. The SVM pipeline additionally fits `StandardScaler` on training rows.

## Aggregate test results

These are the combined test metrics in the persisted run manifest and summary CSV, not historical screenshot values.

| Model | Accuracy | Balanced accuracy | Macro F1 | Weighted F1 | MCC | Kappa |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Random Forest | 0.949763 | 0.930992 | 0.942587 | 0.948941 | 0.926013 | 0.925599 |
| SVM (`LinearSVC`) | 0.939129 | 0.913476 | 0.927096 | 0.937477 | 0.910395 | 0.909665 |
| Logistic Regression | 0.936929 | 0.916810 | 0.927433 | 0.935772 | 0.907028 | 0.906607 |
| KNN | 0.863005 | 0.803746 | 0.813628 | 0.854597 | 0.797602 | 0.795343 |

Random Forest has the strongest aggregate scores in this run. Dragging remains the weakest class: dragging recall is 0.7992 for Random Forest, 0.7582 for Logistic Regression, 0.7320 for SVM and 0.3959 for KNN on the combined test.

### Clean/tremor split scoring from saved predictions

The original trainer reports aggregate test metrics. As an audit-only check, saved prediction files were aligned to `test_ml_features.csv`; all 54,542 saved `Actual_Task` values matched the test labels row-by-row. The predictions were then rescored by the existing `tremor_status` metadata. No model was loaded or trained, and the run's saved metrics were not changed.

| Model | Condition | Windows | Accuracy | Balanced accuracy | Macro F1 | Dragging recall |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Logistic Regression | Clean | 27,271 | 0.936269 | 0.916105 | 0.926746 | 0.757411 |
| Logistic Regression | Tremor | 27,271 | 0.937589 | 0.917515 | 0.928123 | 0.758923 |
| KNN | Clean | 27,271 | 0.867148 | 0.809285 | 0.819943 | 0.412281 |
| KNN | Tremor | 27,271 | 0.858861 | 0.798208 | 0.807290 | 0.379613 |
| SVM (`LinearSVC`) | Clean | 27,271 | 0.938689 | 0.912832 | 0.926411 | 0.727768 |
| SVM (`LinearSVC`) | Tremor | 27,271 | 0.939570 | 0.914121 | 0.927780 | 0.732002 |
| Random Forest | Clean | 27,271 | 0.950277 | 0.930749 | 0.942397 | 0.794616 |
| Random Forest | Tremor | 27,271 | 0.949250 | 0.931235 | 0.942775 | 0.803690 |

These condition-specific scores are a secondary analysis of the saved predictions. They are not separate training runs or a fresh model evaluation. The paired condition setup shares test trials by design; the two halves are not independent participant samples.

## Model training implementation

The inspected command uses `scripts/train_all_4_models_task_classification.py`, SHA-256 `fcfc5a58f28f59de9c991f7e5807bff83992aae303787f4b25092aaaf007b9c1`. It reads explicit input paths, validates all four labels and the ordered 46 numeric schema features, rejects participant overlap, and excludes metadata including `tremor_status` from `X`.

| Model | Training configuration from source |
| --- | --- |
| Logistic Regression | Median imputer; `max_iter=1000`, `random_state=42`, balanced class weights |
| KNN | Median imputer; 5 neighbors; **no feature scaler** |
| SVM | Median imputer, `StandardScaler`, `LinearSVC(C=0.5, class_weight="balanced", random_state=42, max_iter=5000)` |
| Random Forest | Median imputer; 300 trees, balanced-subsample weights, `random_state=42`, no max depth |

The supplied transcript records an sklearn convergence warning for Logistic Regression: LBFGS reached 1,000 iterations without convergence. Its scores describe the fitted estimator as saved, but should not be treated as a converged Logistic Regression result. KNN uses unscaled features with different numeric scales; its measured scores are reproducible for this configuration, but its distance behavior should be reviewed before interpreting it as a fair baseline. The `n_jobs=-1` Logistic Regression option also generated a deprecation/future warning and has no effect in the installed sklearn version.

The generation manifest identifies a Phase 3 run whose tremor rows include 510 train and 160 test rows with at least one normalized coordinate outside `[0,1]` (see [Phase 3 audit](PHASE_3_SYNTHETIC_GENERATION_AUDIT.md)). This Phase 5 training set derives from that generation. The window manifest did not reject those values, so the extent to which they affect individual windows is not established. This remains an upstream data-quality blocker for canonical model approval. These offline features also derive from normalized trajectory coordinates, while the Windows runtime consumes signed physical pixels; this run does not establish live feature parity or an approved coordinate conversion.

## Run artifacts and trust status

Run directory: `05_ML_MODELS/runs/actual_final_windows_4model_actualFinalML/`. Its `run_manifest.json` SHA-256 is `0e466214f14f1c64a514eab853ba6761eb3721bc7babb000f37a87207507dbb8`. The manifest reports Git revision `747464f1b9c3c0b606f60e418259ec56ee7c9586`, `working_tree_dirty: true`, and both top-level statuses `approval_status: UNVERIFIED` and `provenance_status: UNVERIFIED`.

| Artifact | SHA-256 | Size (bytes) |
| --- | --- | ---: |
| `random_forest.joblib` | `072a70b25278044b60437ac13327b2f2c42679ba50f6ffe0b19ccdcd3d89fed8` | 221,854,034 |
| `knn.joblib` | `3356fa57920f91a048c882df2924aa797c0fd16416f50d1a7cdad3ef50f0727a` | 39,404,160 |
| `logistic_regression.joblib` | `fb22c44ce5b8562d42b8769e0d5625a81809e0da01e317ccb7b8319698483870` | 4,265 |
| `svm.joblib` | `680df8170f4e5f44278beea3b50f915220e645d43f55b2445f22b50ef11f21d8` | 5,605 |

All four actual artifact hashes and sizes match the manifest. The run manifest records environment versions, seeds, hyperparameters, data hashes, class order, feature order, split counts, aggregate evaluation and artifact hashes. It does not record the training script hash, a clean source snapshot, or the dirty diff. The output directory is a multi-model experiment directory, not a deployable bundle: it has no per-model `model_metadata.json`, `feature_columns.json`, or `SHA256SUMS.txt` package. The existing inference service requires verified provenance and explicit approval before deserialization; this run's UNVERIFIED status correctly fails that gate. No inference gate was bypassed or tested by loading these artifacts.

## Status matrix

| Area | Status | Evidence / limitation |
| --- | --- | --- |
| Window input identity and schema | VERIFIED | Exact CSV hashes, 46 ordered features, four labels, condition metadata excluded from model inputs |
| Participant separation | VERIFIED | Manifest records 53/13 participants and zero overlap; trainer independently checks participant IDs |
| Training execution and aggregate metrics | VERIFIED for this experiment | Persisted manifest/summary/metric files agree with the supplied output |
| Condition-specific test behavior | PARTIALLY VERIFIED | Scored from saved predictions with verified row alignment; not emitted by original trainer |
| Training procedure/configuration | PARTIALLY VERIFIED | Hyperparameters and package versions recorded; Logistic Regression convergence warning; no source hash/clean snapshot |
| Model artifact identity | VERIFIED | All four SHA-256 hashes and sizes match run manifest |
| Upstream data quality | BLOCKED | Phase 3 tremor coordinates exceed normalized bounds; extent of effect on windows unresolved |
| Model approval and provenance | BLOCKED / UNVERIFIED | Run explicitly says UNVERIFIED; inference gate must continue rejecting them |
| Production inference readiness | BLOCKED | No approved per-model bundle; no validated live feature parity or model approval |

## Tests and changes

Executed with Python `-B`:

- `python -B -m unittest discover -s tests -p 'test_ml_experiment_contracts.py' -v` — 5 passed.
- `python -B -m unittest discover -s tests -p 'test_inference_service.py' -v` — 6 passed.
- `python -B -m unittest discover -s tests -p 'test_model_artifacts.py' -v` — 8 passed.
- `git diff --check` — no whitespace errors attributable to this audit.

No training, retraining, dataset generation, artifact modification, inference loading, staging, commit, or push occurred. Documentation changes are limited to this audit, the ML README's current-checkout status, and a Phase 5 addendum to the dataset manifest. Existing uncommitted changes remain preserved.

## Next actions before approval

1. Resolve the Phase 3 out-of-range synthetic coordinates and rerun only as a new generation if the owner approves the data policy.
2. Run a controlled Logistic Regression experiment after deciding an appropriate convergence/scaling configuration; preserve this run as historical experimental evidence.
3. Record condition-specific metrics as first-class outputs in a future evaluation report; current saved-prediction scores are secondary and row-order dependent.
4. For approval, produce clean-tree training provenance with exact source identities and per-model metadata/bundle files. Preserve `UNVERIFIED` until provenance and data approval are independently established.
5. Obtain offline/live feature parity and coordinate-contract evidence before desktop inference integration.
