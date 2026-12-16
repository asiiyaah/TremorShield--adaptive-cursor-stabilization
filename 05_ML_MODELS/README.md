# 05_ML_MODELS

## Purpose
Offline feature windows, task classification, schema validation, training/evaluation tools and guarded inference support.

## Current checkout status
The repository contains offline windowing/schema/training/inference source, a four-label schema and 46 ordered feature names. Some older documentation refers to a corrected generation at data/windows/window_generation_corrected_20261215T161742Z and a run at data/training_runs/local_corrected_20261215T175528Z. Those paths are absent from this integration checkout. This checkout also does not contain 03_SYNTHETIC_TREMOR_GENERATION/data or combined data/windows/train_ml_features.csv. Tracked historical processed feature tables and a subset of window CSVs are present. The exact training inputs/results described by the absent local paths cannot be reproduced from this checkout alone.

Three joblib artifacts are present here (KNN, Logistic Regression, SVM); no Random Forest joblib artifact is present. Local presence is not trust or provenance. The inference service refuses to deserialize unless approved provenance, immutable manifest, hashes, exact feature schema/class order and runtime compatibility pass. No supplied artifact was loaded in the repository audit.

## Feature contract
models/ml_schema.json and models/feature_columns.json define four display labels Navigation, Clicking, Dragging, Idle and an ordered 46-feature schema. The offline windowing code/schema specify 500 ms windows, 100 ms stride, at least five events and at least 200 ms observed span. Treat these as current contract values only after the ML owner confirms the intended deployed model version.

Browser collection records clientX/clientY viewport coordinates; cleaning normalizes by browser width/height and calculates movement features on normalized coordinates. Windows input uses signed desktop pixel coordinates. Feature magnitudes are scale-sensitive and positions depend on origin. No desktop conversion is approved. Do not silently rescale. A desktop builder must reuse canonical formulas and prove parity with identical fixture trajectories.

## Workflows and requirements
Run with the repository-root shared .venv, not a phase-specific environment. Before running dataset validation, verify the exact input files exist. The older command that defaults to the absent corrected generation cannot validate this checkout's available CSVs without explicit approved inputs.

Relevant source:
- common/windowing.py: window creation and feature formulas.
- common/schema.py: model/schema validation.
- common/training.py and scripts: training workflow.
- common/inference.py: versioned, guarded inference.
- common/model_artifacts.py: trusted bundle verification.
- experiments/historical_training_provenance_audit.md: provenance limitations.

The desktop asynchronous model manager and prediction services are interfaces tested with fake backends. There is no production desktop feature-window builder, configured trusted deployment or live app wiring. Returned estimator probabilities are uncalibrated. No real model integration is claimed. See ../07_DESKTOP_APPLICATION/ML_INTEGRATION_CONTRACT.md and ../AUDIT/PROJECT_AUDIT.md.
