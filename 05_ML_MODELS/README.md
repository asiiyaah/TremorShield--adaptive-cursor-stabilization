# 05_ML_MODELS

## Purpose
This phase builds mouse-interaction windows and features, trains task classifiers, and stores model comparison outputs. It contains shared feature logic, training and diagnostic scripts, experiments, historical results, and per-model artifact folders.

## Current structure
- common: window creation and feature extraction.
- data/processed: contains historical five-class feature CSVs; data/windows contains local four-class feature CSVs and window event files. These generated datasets are ignored by Git.
- scripts: primary four-model training script.
- diagnostics and experiments: exploratory analysis.
- models and comparison: saved metrics, predictions, plots, and summaries.

## Data review
The cleaned dataset and current four-label train/test feature CSVs are present locally but ignored by Git. The feature tables contain all four provisional labels and their participant IDs are disjoint (53 train participants, 13 test participants); their source/run lineage and canonical status are unverified. Historical evaluation CSVs under `models/*/results` and `data/processed` include a fifth `target_selection` label; do not use those scores as current four-label results. See `docs/LOCAL_DATASET_MANIFEST.md`.

## Supplied model artifacts
KNN, Logistic Regression, Random Forest, and SVM `.joblib` files plus `feature_columns.json` and `training_metadata.json` are present locally. The 219,421,010-byte Random Forest file is ignored by Git; its hash matches the owner-supplied file. It was interface-checked in the preceding audit, but no trusted training provenance or genuine adjacent run manifest is available. The three other supplied binaries have not been loaded in this audit. See `models/README.md` and `docs/SECOND_REPOSITORY_AUDIT.md`.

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

## Shared Python environment

Use the repository-root `.venv` for ML and all other project phases. The shared dependency groups retain model-compatible NumPy 2.4.6 and scikit-learn 1.6.1 pins. Create the root environment and install `requirements-lock.txt` as described in the root README. These legacy phase files remain compatibility entry points:

```powershell
.\.venv\Scripts\python.exe -B -m pip install -r 05_ML_MODELS\requirements.txt
```

The repository-wide lock is canonical. `05_ML_MODELS/requirements-lock.txt` forwards to it; do not create a phase-local virtual environment.
