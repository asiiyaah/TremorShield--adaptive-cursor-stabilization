# 05_ML_MODELS/data/windows

## Purpose
Local ignored generated-window files. Four-label feature CSVs are candidates for ML input; their source/run lineage has not been verified.

## Contents
- test_clean_ml_features.csv
- test_ml_features.csv
- test_tremor_ml_features.csv
- test_window_index.csv
- test_windowed_events.csv
- train_clean_ml_features.csv
- train_ml_features.csv
- train_tremor_ml_features.csv
- train_window_index.csv
- train_windowed_events.csv

## Review notes
These local files are ignored by Git. `train_ml_features.csv` (103,778 rows) and `test_ml_features.csv` (28,404 rows) contain the four provisional labels and have no participant overlap (53/13 participants). Their hashes and current row/label counts are in `docs/LOCAL_DATASET_MANIFEST.md`; source hashes, exact generation configuration, mapping approval, and canonical provenance remain unknown. Other clean/tremor-separated tables and large event-window CSVs are also present. Preserve the event files; do not treat any of these candidates as canonical until lineage is established.
