# 05_ML_MODELS/models/svm

> **HISTORICAL / UNVERIFIED supplied model.** The current experimental SVM is under `../../data/training_runs/local_corrected_20261215T175528Z/models/svm/`; approval and training provenance remain `UNVERIFIED`.

## Purpose
Support-vector-machine model and result area.

## Contents
- `svm.joblib` — model artifact copied from the user's Downloads folder; it has not been loaded or runtime-verified.
- Folder: results/

## Review notes
Shared feature order and training metadata are in `../feature_columns.json` and `../training_metadata.json`. Metadata reports scikit-learn 1.6.1 and NumPy 2.4.6; confirm version compatibility before loading this pickle-based artifact.
