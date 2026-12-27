> **Current approved model** The separately supplied prototype artifact is 221854034 bytes, SHA-256 `072a70b25278044b60437ac13327b2f2c42679ba50f6ffe0b19ccdcd3d89fed8`. See the [developer setup guide](../../../07_DESKTOP_APPLICATION/DEVELOPER_SETUP.md). The older artifact notes below describe a historical review.

# 05_ML_MODELS/models/random_forest

> **HISTORICAL / UNVERIFIED supplied model.** The current experimental Random Forest is under `../../data/training_runs/local_corrected_20261215T175528Z/models/random_forest/`; approval and training provenance remain `UNVERIFIED`.

## Purpose
Random-forest model and result area.

## Contents
- `results/` — historical result files.
- `random_forest.joblib` — owner-provided local model at this path. It is ignored by Git and is not tracked; do not overwrite it. See the second audit for size/hash and compatibility findings.

## Review notes
The local copy is 219,421,010 bytes and has SHA-256 `493efeb421e786e3c6900f6aebcf25e0c971a0ec3e12f2e5754a2a03b07ad377`, matching the user-supplied Downloads file. A preceding audit loaded that exact hash as a 46-feature `SimpleImputer(median)` + `RandomForestClassifier` pipeline, verified feature order/classes, and made one valid-class fixture prediction using its recorded scikit-learn 1.6.1 / NumPy 2.4.6 environment. This is interface evidence only. A genuine training `run_manifest.json`, raw training-data provenance, and performance lineage remain unavailable. The root `.gitignore` excludes this binary, so the file is local and not part of Git history. Historical files in `results/` include a fifth `target_selection` distribution and are not metrics for this supplied estimator.

## Historical results inventory

## Purpose
Saved random-forest metrics, predictions, confusion matrix, and feature importance.

## Contents
- random_forest_confusion_matrix.png
- random_forest_feature_importance.csv
- random_forest_feature_importance.png
- random_forest_task_metrics.csv
- random_forest_task_predictions.csv

## Review notes
**HISTORICAL FIVE-CLASS RESULTS — NOT CURRENT FOUR-CLASS PERFORMANCE.** These saved outputs include the independent `target_selection` class and belong to an older training run, not the locally supplied Random Forest binary. They were preserved unchanged; do not reinterpret their scores as four-class metrics. Regenerate only from verified canonical four-label inputs into a new run directory.
