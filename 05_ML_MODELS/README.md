# 05_ML_MODELS

## Purpose
Offline feature windows, task classification, schema validation, training/evaluation tools and guarded inference support.

## Current checkout status
The repository contains offline windowing/schema/training/inference source, a four-label schema and 46 ordered feature names. In this local integration checkout, Phase 3 outputs are present under `03_SYNTHETIC_TREMOR_GENERATION/data/runs/run_20261216/`; Phase 4 feature outputs and a generation manifest are under `data/windows/actual_final_windows/`; the Phase 5 four-model experiment and its run manifest are under `runs/actual_final_windows_4model_actualFinalML/`. These are local workspace artifacts and are not evidence that the data or models are approved canonical inputs. See [`docs/PHASE_5_ML_MODELS_AUDIT.md`](../docs/PHASE_5_ML_MODELS_AUDIT.md) for exact hashes and limitations. Earlier corrected-generation paths named in historical documentation may be absent and should not be substituted for this run.

Phase 5 aggregate scores are experimental. The generation has an upstream synthetic-coordinate bounds issue, Logistic Regression did not converge at the logged iteration limit, and model approval/provenance remain `UNVERIFIED`. Do not use these models for production inference; the existing inference gate must reject them until requirements are met.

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

## Boundary-safe remediation experiment — 2026-12-17

Phase 3 boundary handling has been corrected in a separate experimental run at `03_SYNTHETIC_TREMOR_GENERATION/data/runs/run_20261217_boundary_safe_retry1/`; its Phase 4 windows are under `data/windows/window_generation_boundary_safe_20261217/`. The train/test participants, class mapping, 46-feature schema, and window configuration remain unchanged. Do not treat this candidate generation or any resulting models as canonical or production-approved.

The experimental trainer now scales KNN and Logistic Regression features inside training-only pipelines. Logistic Regression uses `lbfgs`, a 5,000 iteration cap, and recorded convergence warnings/iteration counts. Each model run writes clean, tremor, and combined predictions, metrics, confusion matrices, and hashes. Run manifests record source/data/configuration hashes and the dirty worktree state. The previous executed canonical notebook was preserved as `experiments/canonical_four_model_training_historical_20261215.ipynb`; the active notebook targets the boundary-safe experimental generation. Approval and provenance remain `UNVERIFIED`. See [`../docs/ML_REMEDIATION_AND_DESKTOP_COMPATIBILITY_AUDIT.md`](../docs/ML_REMEDIATION_AND_DESKTOP_COMPATIBILITY_AUDIT.md).
