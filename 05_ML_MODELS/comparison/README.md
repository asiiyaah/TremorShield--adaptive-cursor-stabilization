# 05_ML_MODELS/comparison

## Purpose
Cross-model comparison outputs.

## Active comparison reference

The current four-model experimental comparison is in `../data/training_runs/local_corrected_20261215T175528Z/metrics_summary.csv` and `experiment_report.md`. It evaluates the corrected generation under `../data/windows/window_generation_corrected_20261215T161742Z/`. These are experimental results; approval and upstream provenance remain `UNVERIFIED`.

`results/` contains preserved historical comparison artifacts. Their 28,404-row metrics and five-class files are not current results. See the historical results inventory below.

## Historical results inventory

> **HISTORICAL / SUPERSEDED:** Files in this directory are retained evidence and are not the active current ML baseline. The current experimental metrics are in `../../data/training_runs/local_corrected_20261215T175528Z/` and use `../../data/windows/window_generation_corrected_20261215T161742Z/`.

## Purpose
Preserved cross-model comparison outputs from earlier evaluations.

## Contents
- all_models_task_classification_summary.csv
- task_distribution_train_test.csv
- task_distribution.png
- latest_fresh_model_comparison.png

## Historical files

The pre-refresh five-class comparison was preserved without conversion:

- `all_models_task_classification_summary_historical_five_class_20261213.csv`
- `task_distribution_train_test_historical_five_class_20261213.csv`
- `task_distribution_historical_five_class_20261213.png`

Those historical files include `target_selection` as a separate class. Do not interpret them as current corrected-generation results. The historical 28,404-row mixed-condition metrics are superseded. Do not overwrite these files; consult the current run directory for the latest experimental evaluation.
