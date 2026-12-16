# 05_ML_MODELS/models

> **Supplied artifacts here are HISTORICAL / UNVERIFIED, not the current experimental model set.** Current experimental pipelines are in `../data/training_runs/local_corrected_20261215T175528Z/models/` and are tied to the corrected generation, but their `approval_status` and `provenance_status` remain `UNVERIFIED`. The inference trust gate continues to reject unverified artifacts.

## Purpose
Per-model artifacts and result directories for KNN, logistic regression, random forest, and SVM.

## Contents
- `feature_columns.json` — shared 46-feature input order from the supplied training bundle.
- `training_metadata.json` — labels, target, selected model, feature order, and training package versions from the supplied bundle.
- `knn/knn.joblib`, `logistic_regression/linear_regression_(logistic).joblib`, `random_forest/random_forest.joblib`, and `svm/svm.joblib` — older supplied artifacts retained locally; not the current experimental run artifacts.
- `random_forest/random_forest.joblib` — owner-provided local artifact, present but ignored by the root `.gitignore` and not tracked in Git. See the second audit for its measured hash and compatibility findings.
- Folder: knn/
- Folder: logistic_regression/
- Folder: random_forest/
- Folder: svm/

## Review notes
The shared metadata reports four classes (`clicking`, `dragging`, `idle`, `navigation`), 46 features, scikit-learn 1.6.1, and NumPy 2.4.6. The Random Forest local copy matches the user-supplied 219,421,010-byte file by SHA-256; all four artifacts were loaded without warnings in the pinned environment and each produced a valid prediction for one current 46-feature row. This smoke check confirms interface compatibility only, not accuracy. Its training provenance and genuine run manifest remain unverified. KNN, Logistic Regression, and SVM were checked the same way; none has verified training provenance. Historical result tables do not establish performance of these supplied estimators.

## Versioned external artifact storage

`common/model_artifacts.py` validates checksums, feature order, four labels, approval status, and provenance assertions before upload or use. `scripts/upload_model_bundle.py` accepts only a verified bundle with `model_metadata.json`, `feature_columns.json`, `run_manifest.json`, `SHA256SUMS.txt`, and the model file. It refuses public repositories and an existing version path. It returns the immutable Hub commit hash.

`scripts/download_model_bundle.py` requires that 40-character commit hash, downloads into the Hugging Face cache, and validates all files. Add `--offline` to require a cached copy. Use the downloaded local `.joblib` path with `scripts/predict_from_windows.py`; user inference does not need Hub access. The actual owner/repository and credentials have not been supplied, no live upload/download has been performed, and none of the currently supplied models has verified provenance/approval; do not upload them as approved models.

Example download after an owner-approved release:

```powershell
python -B "05_ML_MODELS/scripts/download_model_bundle.py" `
  --repo-id "<owner>/tremorshield-models" `
  --model random_forest `
  --version "<approved-version>" `
  --revision "<40-character-commit-hash>" `
  --offline
```
