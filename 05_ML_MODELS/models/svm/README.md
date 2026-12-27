# 05_ML_MODELS/models/svm

> **HISTORICAL / UNVERIFIED supplied model.** The current experimental SVM is under `../../data/training_runs/local_corrected_20261215T175528Z/models/svm/`; approval and training provenance remain `UNVERIFIED`.

## Purpose
Support-vector-machine model and result area.

## Contents
- `svm.joblib` — model artifact copied from the user's Downloads folder; it has not been loaded or runtime-verified.
- Folder: results/

## Review notes
Shared feature order and training metadata are in `../feature_columns.json` and `../training_metadata.json`. Metadata reports scikit-learn 1.6.1 and NumPy 2.4.6; confirm version compatibility before loading this pickle-based artifact.

## Historical results inventory

## Purpose
Saved SVM metrics, predictions, and confusion matrix.

## Contents
- svm_confusion_matrix.png
- svm_task_metrics.csv
- svm_task_predictions.csv

## Review notes
**HISTORICAL FIVE-CLASS RESULTS — NOT CURRENT FOUR-CLASS PERFORMANCE.** These saved outputs include the independent `target_selection` class. They were preserved unchanged; do not reinterpret their scores as four-class metrics. Regenerate only from verified canonical four-label inputs into a new run directory.
