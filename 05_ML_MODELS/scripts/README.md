# 05_ML_MODELS/scripts

## Purpose
Primary task-classification training entrypoint.

## Contents
- train_all_4_models_task_classification.py

## Review notes
The inventory above reflects the current folder contents. Existing code and data were not changed during this documentation review.
# ML scripts

- `train_all_4_models_task_classification.py` trains the four provisional task classifiers from explicit train/test window-feature CSVs. It validates participant disjointness and feature/label consistency, prints evaluation metrics, and writes models and run provenance to a new output folder.
- `predict_from_windows.py` loads a saved model pipeline and its run manifest to produce hard-label predictions from feature rows. It does not produce probability or confidence scores.
- `upload_model_bundle.py` uploads only provenance-verified, owner-approved model bundles to a private Hugging Face Model repository; it refuses public repos and existing version paths.
- `download_model_bundle.py` downloads a model bundle from an immutable 40-character Hub commit revision, verifies metadata/schema/checksums, and supports cache-only offline mode.

The Hub helpers share `common/model_artifacts.py`. Live Hub use is not configured or tested until the project-owned repository and developer credentials are available. The supplied model files are not upload-approved because their training provenance is unresolved.

See the repository root README for the generation → windowing → training commands.
