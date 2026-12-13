# 05_ML_MODELS

## Purpose
This phase builds mouse-interaction windows and features, trains task classifiers, and stores model comparison outputs. It contains shared feature logic, training and diagnostic scripts, experiments, historical results, and per-model artifact folders.

## Current structure
- common: window creation and feature extraction.
- data/processed and data/windows: currently contain documentation/placeholders only; feature CSVs are absent.
- scripts: primary four-model training script.
- diagnostics and experiments: exploratory analysis.
- models and comparison: saved metrics, predictions, plots, and summaries.

## Data review
No train/test ML feature CSVs are present in the current checkout. Previously observed `data/processed` and `data/windows` tables are absent. Historical evaluation CSVs under `models/*/results` include a five-label distribution with `target_selection`; do not use those scores as current four-label results. The cleaned data recorded in `docs/LOCAL_DATASET_MANIFEST.md` is also absent from the current checkout.

## Supplied model artifacts
KNN, Logistic Regression, and SVM `.joblib` files plus `feature_columns.json` and `training_metadata.json` are present. The owner-provided Random Forest `.joblib` is present locally but ignored by Git. It loads and matches the current 46-feature/four-class interface; its training provenance is unverified and the repo prediction CLI requires a missing adjacent run manifest. See `models/README.md` and `docs/SECOND_REPOSITORY_AUDIT.md`.

Regenerate feature CSVs from an approved input and a fresh synthetic-generation run. The trainer requires explicit train/test feature paths and writes results to a fresh run directory.

## Path consistency issues
- scripts/train_all_4_models_task_classification.py requires explicit `--train` and `--test` CSV paths and accepts `--outdir`. It rejects overlapping participants, mismatched numeric feature schemas, and data missing any of the four provisional labels.
- diagnostics/analyze_window.py and diagnostics/diagnose.py read data/final/windows/...; the reviewed event files are under data/windows.
- experiments/try.py expects data/final/train_combined.csv; that input is not present under 05_ML_MODELS.
- experiments/train_fast_4_models.py reads data/robustpdx/*.csv; that directory is absent.
- The copied TremorShield notebook references 05_ML_MODELS/data/processed/... and expects to be run from the repository root.

Run the generator and windowing with fresh output folders; both now refuse to overwrite non-empty outputs. See the root README for the current PowerShell sequence. Training results, fitted pipelines, and a run manifest are stored in a new output folder. Training is not automatically run merely by producing windows.

`scripts/predict_from_windows.py` loads one saved pipeline and the adjacent run manifest, checks that the required numeric features are present, and writes hard-label predictions to a new CSV. It does not return calibrated probabilities or confidence values; downstream confidence behavior remains an owner decision.

## Current status
Windowing, training, model serialization, and hard-label prediction code exist. Focused fixture results are recorded in `docs/ML_PHASE_REMEDIATION_REPORT.md`; no full real-data four-class evaluation is available. Data provenance, final class semantics, and several model artifacts remain unresolved. See `docs/SECOND_REPOSITORY_AUDIT.md`.
