# 05_ML_MODELS/models/random_forest

> **HISTORICAL / UNVERIFIED supplied model.** The current experimental Random Forest is under `../../data/training_runs/local_corrected_20261215T175528Z/models/random_forest/`; approval and training provenance remain `UNVERIFIED`.

## Purpose
Random-forest model and result area.

## Contents
- `results/` — historical result files.
- `random_forest.joblib` — owner-provided local model at this path. It is ignored by Git and is not tracked; do not overwrite it. See the second audit for size/hash and compatibility findings.

## Review notes
The local copy is 219,421,010 bytes and has SHA-256 `493efeb421e786e3c6900f6aebcf25e0c971a0ec3e12f2e5754a2a03b07ad377`, matching the user-supplied Downloads file. A preceding audit loaded that exact hash as a 46-feature `SimpleImputer(median)` + `RandomForestClassifier` pipeline, verified feature order/classes, and made one valid-class fixture prediction using its recorded scikit-learn 1.6.1 / NumPy 2.4.6 environment. This is interface evidence only. A genuine training `run_manifest.json`, raw training-data provenance, and performance lineage remain unavailable. The root `.gitignore` excludes this binary, so the file is local and not part of Git history. Historical files in `results/` include a fifth `target_selection` distribution and are not metrics for this supplied estimator.
