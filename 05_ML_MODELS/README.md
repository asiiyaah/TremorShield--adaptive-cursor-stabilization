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
The cleaned dataset and condition-separated four-class train/test feature CSVs are present locally but ignored by Git. They contain the approved `Navigation`, `Clicking`, `Dragging`, and `Idle` labels and have disjoint participants (53 train, 13 test); source/consent lineage remains unverified. Historical five-class results under `models/*/results` and `data/processed` retain `target_selection` independently and must not be presented as current four-class results. See `docs/LOCAL_DATASET_MANIFEST.md`.

## Supplied model artifacts
KNN, Logistic Regression, Random Forest, and SVM `.joblib` files plus `feature_columns.json` and `training_metadata.json` are present locally. The largest (Random Forest) is 219,421,010 bytes and is ignored by Git. All four files were inspected in the pinned ML environment and their sizes/hashes and diagnostic load/predict timings are recorded in `docs/LOCAL_DATASET_MANIFEST.md`. None has a trusted training manifest. The new inference service intentionally refuses to deserialize them until the owner supplies trustworthy run evidence and approval. See `models/README.md` and `docs/SECOND_REPOSITORY_AUDIT.md`.

Regenerate feature CSVs from an approved input and a fresh synthetic-generation run. The trainer requires explicit train/test feature paths and writes results to a fresh run directory.

## Path consistency issues
- scripts/train_all_4_models_task_classification.py requires explicit `--train` and `--test` CSV paths and accepts `--outdir`. It rejects overlapping participants, missing/non-numeric central-schema features, and data missing any of the four approved labels.
- diagnostics/analyze_window.py and diagnostics/diagnose.py read data/final/windows/...; the reviewed event files are under data/windows.
- experiments/try.py expects data/final/train_combined.csv; that input is not present under 05_ML_MODELS.
- experiments/train_fast_4_models.py reads data/robustpdx/*.csv; that directory is absent.
- The copied TremorShield notebook references 05_ML_MODELS/data/processed/... and expects to be run from the repository root.

Run the generator and windowing with fresh output folders; both now refuse to overwrite non-empty outputs. See the root README for the current PowerShell sequence. Training results, fitted pipelines, and a run manifest are stored in a new output folder. Training is not automatically run merely by producing windows.

`scripts/predict_from_windows.py` and `scripts/predict_record.py` use `common/inference.py`, which checks an approved manifest, exact schema/classes, artifact hash/size, and runtime compatibility before loading a model. It returns a versioned prediction response. Estimator probabilities are optional and explicitly uncalibrated; probability/confidence use by a future application remains an owner decision. The current supplied models have no qualifying manifests and are rejected.

## Current status
Full-size condition-separated window features were generated and independently verified (105,219 train / 53,692 test; 46 features; four approved classes). Existing model evaluations/screenshot-matching metrics refer to a separate 28,404-row test file and are not transferable to the full-size windows. Source/consent lineage and the supplied model training provenance remain unresolved, so ML integration is **not ready**. See `docs/SECOND_REPOSITORY_AUDIT.md`.

## Reproducible ML environment

For the tested Windows/Python 3.12.10 ML environment, create and install the exact lock:

```powershell
python -B -m venv 05_ML_MODELS/.venv
05_ML_MODELS/.venv/Scripts/python.exe -B -m pip install -r 05_ML_MODELS/requirements-lock.txt
```

The ML lock uses scikit-learn 1.6.1 and NumPy 2.4.6 to match the supplied model metadata. Collector and cleaner requirements are separate; a single environment for every phase has not been validated.

For an inference-only environment, install `05_ML_MODELS/requirements-runtime.txt`. Current local models cannot be used through the verified service until trusted, approved run manifests are provided. This repository has not tested a packaged Windows executable.
