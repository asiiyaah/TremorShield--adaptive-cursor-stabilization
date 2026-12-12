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

See the repository root README for the generation → windowing → training commands.
