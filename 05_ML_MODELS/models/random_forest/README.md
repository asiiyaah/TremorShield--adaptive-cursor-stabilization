# 05_ML_MODELS/models/random_forest

## Purpose
Random-forest model and result area.

## Contents
- `results/` — historical result files.
- `random_forest.joblib` — owner-provided local model at this path. It is ignored by Git and is not tracked; do not overwrite it. See the second audit for size/hash and compatibility findings.

## Review notes
The model loads as a 46-feature `SimpleImputer(median)` + `RandomForestClassifier` pipeline and exposes four classes (`clicking`, `dragging`, `idle`, `navigation`). Current extractor feature names/order match. The project prediction CLI still requires an adjacent `run_manifest.json`, which is not present here. Training-data provenance and performance lineage remain unverified. Historical files in `results/` include a fifth `target_selection` distribution and are not metrics for this supplied estimator.
