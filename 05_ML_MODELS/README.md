# 05_ML_MODELS

## Purpose
This phase builds mouse-interaction windows and features, trains task classifiers, and stores model comparison outputs. It contains shared feature logic, training and diagnostic scripts, experiments, historical results, and per-model artifact folders.

## Current structure
- common: window creation and feature extraction.
- data/processed: contains historical five-class feature CSVs; data/windows contains local four-class feature CSVs and window event files. These generated datasets are ignored by Git.
- scripts: canonical dataset validation, local experimental training, and reevaluation entrypoints; the older task-classification trainer is retained for historical use.
- diagnostics and experiments: exploratory analysis.
- models and comparison: saved metrics, predictions, plots, and summaries.

## Data review
The corrected candidate generation is `data/windows/window_generation_corrected_20261215T161742Z/`. Its 103,991 training windows and 52,754 testing windows use the approved `Navigation`, `Clicking`, `Dragging`, and `Idle` labels; testing is split into 26,377 clean and 26,377 tremor windows. The 46-feature order and participant/condition separation are validated against its generation manifest. Dataset integrity is **VERIFIED** for these generated files; upstream raw-to-clean lineage remains **UNVERIFIED**. The local experimental run is recorded under `data/training_runs/local_corrected_20261215T175528Z/`. Historical five-class results under `models/*/results` and `data/processed`, and the earlier mixed-condition 28,404-window results, remain historical diagnostics. See `docs/LOCAL_DATASET_MANIFEST.md` and the run's `experiment_report.md`.

## Supplied model artifacts
KNN, Logistic Regression, Random Forest, and SVM `.joblib` files plus `feature_columns.json` and `training_metadata.json` are present locally. The largest (Random Forest) is 219,421,010 bytes and is ignored by Git. All four files were inspected in the pinned ML environment and their sizes/hashes and diagnostic load/predict timings are recorded in `docs/LOCAL_DATASET_MANIFEST.md`. None has a trusted training manifest. The new inference service intentionally refuses to deserialize them until the owner supplies trustworthy run evidence and approval. See `models/README.md` and `docs/SECOND_REPOSITORY_AUDIT.md`.

The active dataset and results are the corrected generation and local run named above. Do not use the old 103,778/28,404 mixed-condition files as the current baseline. To create a future experiment, validate first and use `scripts/train_models.py`, whose default input is the corrected generation and whose output must be a new run directory.

## Path consistency issues
- scripts/train_all_4_models_task_classification.py requires explicit `--train` and `--test` CSV paths and accepts `--outdir`. It rejects overlapping participants, missing/non-numeric central-schema features, and data missing any of the four approved labels.
- diagnostics/analyze_window.py and diagnostics/diagnose.py are legacy event-level diagnostics; their `data/final/windows` defaults are stale and they are not part of the canonical workflow.
- experiments/try.py expects data/final/train_combined.csv; that input is not present under 05_ML_MODELS.
- experiments/train_fast_4_models.py reads data/robustpdx/*.csv; that directory is absent.
- `experiments/TremorShield (1).ipynb` references historical `data/processed/` inputs. It is preserved as historical evidence; use `experiments/canonical_four_model_training.ipynb` for the corrected generation.

The canonical workflow is validation → (optional new experimental training) → evaluation. See the root README and `experiments/README.md`. Generation of windows is a separate upstream process and is not needed to validate or inspect the current persisted canonical candidate.

`scripts/predict_from_windows.py` and `scripts/predict_record.py` use `common/inference.py`, which checks an approved manifest, exact schema/classes, artifact hash/size, and runtime compatibility before loading a model. It returns a versioned prediction response. Estimator probabilities are optional and explicitly uncalibrated; probability/confidence use by a future application remains an owner decision. The current supplied models have no qualifying manifests and are rejected.

## Current status
The corrected 2026-12-15 generation passed hash, schema, class, participant-split, condition-separation and window/event validation. Four model pipelines were trained locally and evaluated separately on clean, tremor and combined test sets. Their outputs are experimental, with `dataset_integrity_status=VERIFIED`, `upstream_provenance_status=UNVERIFIED`, `approval_status=UNVERIFIED`, and `provenance_status=UNVERIFIED`. The original raw-to-clean lineage remains unresolved, so production inference remains blocked. The earlier 28,404-window metrics and five-class result files are retained as historical diagnostics and are not the corrected-generation scores.

The corrected generation manifest SHA-256 is `8ec4c2c62d7602e8f240d83b94025deb3ebbb39bd4c0b7cb988f8a9564aba14e`. Use `data/training_runs/local_corrected_20261215T175528Z/metrics_summary.csv` and `experiment_report.md` for the current experimental result reference; older files in `comparison/results/`, `models/*/results/`, and historical notebooks are not the current baseline.

Run from the repository root in PowerShell with the ML virtual environment:

```powershell
05_ML_MODELS/.venv/Scripts/python.exe -B 05_ML_MODELS/scripts/validate_dataset.py
05_ML_MODELS/.venv/Scripts/python.exe -B 05_ML_MODELS/scripts/train_models.py --notebook 05_ML_MODELS/experiments/canonical_four_model_training.ipynb
```

Training chooses a UTC run ID and refuses to overwrite an existing run. To reevaluate saved artifacts, use a new output directory:

```powershell
05_ML_MODELS/.venv/Scripts/python.exe -B 05_ML_MODELS/scripts/evaluate_models.py --run-dir 05_ML_MODELS/data/training_runs/<run_id> --output-dir 05_ML_MODELS/data/training_runs/<new_evaluation_id>
```

The completed run's metrics and plots are under `data/training_runs/local_corrected_20261215T175528Z/`. Its four model manifests remain unverified and are intentionally rejected by the unchanged inference trust gate. Model selection is pending owner review.

## Shared Python environment

Use the repository-root `.venv` for ML and all other project phases. Module dependency groups are maintained under root `requirements/`, and the repository-wide `requirements-lock.txt` is canonical. Create the root environment and install the lock as described in the root README. The phase-level requirements files remain compatibility entry points; do not create a phase-specific virtual environment.

For a minimal inference-only install in the active environment, use `05_ML_MODELS/requirements-runtime.txt`. The verified inference service checks approved provenance, artifact checksum and size, exact feature schema/classes, and runtime compatibility before deserializing a model. The currently supplied model files lack qualifying trusted manifests and remain rejected; this integration does not claim live model use.