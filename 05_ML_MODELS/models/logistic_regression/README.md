# 05_ML_MODELS/models/logistic_regression

> **HISTORICAL / UNVERIFIED supplied model.** The current experimental Logistic Regression is under `../../data/training_runs/local_corrected_20261215T175528Z/models/logistic_regression/`; approval and training provenance remain `UNVERIFIED`.

## Purpose
Logistic-regression model and result area.

## Contents
- `linear_regression_(logistic).joblib` — supplied model artifact; the filename is retained as received. It has not been loaded or runtime-verified.
- Folder: results/

## Review notes
Shared feature order and training metadata are in `../feature_columns.json` and `../training_metadata.json`. Metadata reports scikit-learn 1.6.1 and NumPy 2.4.6; confirm version compatibility before loading this pickle-based artifact.

## Historical results inventory

## Purpose
Saved logistic-regression metrics, predictions, confusion matrix, and feature importance.

## Contents
- linear_regression_logistic_confusion_matrix.png
- linear_regression_logistic_feature_importance.csv
- linear_regression_logistic_feature_importance.png
- linear_regression_logistic_task_metrics.csv
- linear_regression_logistic_task_predictions.csv

## Review notes
**HISTORICAL FIVE-CLASS RESULTS — NOT CURRENT FOUR-CLASS PERFORMANCE.** These saved outputs include the independent `target_selection` class. They were preserved unchanged; do not reinterpret their scores as four-class metrics. Regenerate only from verified canonical four-label inputs into a new run directory.
