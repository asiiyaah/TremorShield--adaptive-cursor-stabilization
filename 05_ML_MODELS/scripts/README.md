# 05_ML_MODELS/scripts

## Purpose
Canonical corrected-generation validation, experimental training, and saved-run evaluation entrypoints.

## Current workflow
- `validate_dataset.py` verifies the corrected generation at `data/windows/window_generation_corrected_20261215T161742Z/` by default.
- `train_models.py` trains an explicitly experimental new run from that same generation by default; existing run folders are not overwritten.
- `evaluate_models.py` reevaluates an existing run into a new output directory.
- `train_all_4_models_task_classification.py` is retained as a legacy flexible-path trainer and is not the current baseline workflow.

Use `python -B` or the project venv executable with `-B` when invoking these scripts. The canonical notebook is `../experiments/canonical_four_model_training.ipynb`. The current completed experimental run is `../data/training_runs/local_corrected_20261215T175528Z/`; approval and upstream provenance remain `UNVERIFIED`.
# Other ML scripts

- `train_all_4_models_task_classification.py` is a legacy flexible-path trainer; do not use it as the current baseline entrypoint.
- `predict_from_windows.py` loads a saved model pipeline and its run manifest to produce hard-label predictions from feature rows. It does not produce probability or confidence scores.
- `upload_model_bundle.py` uploads only provenance-verified, owner-approved model bundles to a private Hugging Face Model repository; it refuses public repos and existing version paths.
- `download_model_bundle.py` downloads a model bundle from an immutable 40-character Hub commit revision, verifies metadata/schema/checksums, and supports cache-only offline mode.

The Hub helpers share `common/model_artifacts.py`. Live Hub use is not configured or tested until the project-owned repository and developer credentials are available. The supplied model files are not upload-approved because their training provenance is unresolved.

Prediction and model-bundle helpers are separate from the experimental local training workflow. Inference continues to require a trusted, approved manifest and matching artifact/schema checks.

## Boundary-safe remediation experiment

The active experimental notebook is `../experiments/canonical_four_model_training.ipynb`. It uses `data/windows/window_generation_boundary_safe_20261217/`, after revalidating source/event window indexes and manifest hashes. The preserved executed notebook for the prior experiment is `../experiments/canonical_four_model_training_historical_20261215.ipynb`.

To run the same CLI workflow explicitly:

```powershell
.\venv\Scripts\python.exe -B "05_ML_MODELS\scripts\train_models.py" `
  --generation-dir "05_ML_MODELS\data\windows\window_generation_boundary_safe_20261217" `
  --run-id "boundary_scaled_<unique-run-id>" `
  --output-root "05_ML_MODELS\data\training_runs"
```

Do not reuse an existing run ID. This produces experimental artifacts only; model approval and training provenance remain `UNVERIFIED`. The saved training pipelines include preprocessing, and clean/tremor/combined metrics and predictions are generated in the same run. To repeat evaluation, pass the same `--generation-dir` to `evaluate_models.py`.
