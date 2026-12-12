# 05_ML_MODELS

## Purpose
This phase builds mouse-interaction windows and features, trains task classifiers, and stores model comparison outputs. It contains shared feature logic, training and diagnostic scripts, processed CSVs, window data, experiment notebooks, and per-model result folders.

## Current structure
- common: window creation and feature extraction.
- data/processed: current train/test feature tables.
- data/windows: copied window-level feature and event tables.
- scripts: primary four-model training script.
- diagnostics and experiments: exploratory analysis.
- models and comparison: saved metrics, predictions, plots, and summaries.

## Data review
The older tables in data/processed have shapes 103,778 × 47 (train) and 28,404 × 47 (test), with identical columns. Their observed labels include target_selection, and the nine held/button fields expected in the earlier preflight are absent. Do not use those old tables for the current four-label training flow.

## Supplied model artifacts
Four supplied pickle-based artifacts are copied into their matching `models/` folders: KNN, Logistic Regression, Random Forest, and SVM. The shared `models/feature_columns.json` and `models/training_metadata.json` are also present. The metadata's 46 feature names exactly match the current windowing feature set. It reports scikit-learn 1.6.1 and NumPy 2.4.6, while the current project venv has scikit-learn 1.9.1 and NumPy 2.5.3; the artifacts have not been loaded or tested across this version difference. The metadata says Random Forest was selected, and its supplied `.joblib` is now present in `models/random_forest/`. See `models/README.md`.

The copied data/windows folder contains 10 CSVs totaling about 2.87 GiB. The canonical windowing command writes fresh train/test ML features to data/final/windows; this is the trainer's input directory.

## Path consistency issues
- scripts/train_all_4_models_task_classification.py requires explicit `--train` and `--test` CSV paths and accepts `--outdir`. It rejects overlapping participants, mismatched numeric feature schemas, and data missing any of the four provisional labels.
- diagnostics/analyze_window.py and diagnostics/diagnose.py read data/final/windows/...; the reviewed event files are under data/windows.
- experiments/try.py expects data/final/train_combined.csv; that input is not present under 05_ML_MODELS.
- experiments/train_fast_4_models.py reads data/robustpdx/*.csv; that directory is absent.
- The copied TremorShield notebook references 05_ML_MODELS/data/processed/... and expects to be run from the repository root.

Run the generator and windowing with fresh output folders; both now refuse to overwrite non-empty outputs. See the root README for the current PowerShell sequence. Training results, fitted pipelines, and a run manifest are stored in a new output folder. Training is not automatically run merely by producing windows.

`scripts/predict_from_windows.py` loads one saved pipeline and the adjacent run manifest, checks that the required numeric features are present, and writes hard-label predictions to a new CSV. It does not return calibrated probabilities or confidence values; downstream confidence behavior remains an owner decision.

## Current status
Feature processing and historical model results exist. Fresh windowing outputs are the trainer inputs. The older data/processed pair has a different five-label schema. The current four-label mapping remains provisional pending owner approval.
