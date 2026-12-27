# 05_ML_MODELS/common

## Purpose
Shared window creation, task label mapping, and feature extraction logic.

## Contents
- `windowing.py` creates condition-aware windows and extracts the offline 46-feature rows.
- `feature_extraction.py` exposes the canonical prepared-trial feature API used by the offline windower.
- `schema.py` validates the feature and label schemas.
- `training.py` validates generation inputs, trains experimental pipelines, evaluates condition subsets, and records run evidence.
- `inference.py` and `model_artifacts.py` enforce model artifact and manifest trust checks for approved inference workflows.

## Training preprocessing

The experimental KNN and Logistic Regression pipelines apply median imputation followed by `StandardScaler`; both steps are fitted only by `Pipeline.fit(X_train, y_train)`. Logistic Regression uses `lbfgs` with a 5,000 iteration limit and records convergence warnings and iteration counts. Random Forest keeps median imputation without scaling. LinearSVC keeps its existing median imputation and scaling. Tremor condition and all lineage metadata stay outside the model feature matrix.

Before training, `training.validate_generation()` verifies manifest hashes and schema, then reconciles each saved window index with the source participant/session/trial/condition timestamps and the current hash-identified windowing implementation. It checks source-derived window counts and durations without writing or regenerating dataset files.
