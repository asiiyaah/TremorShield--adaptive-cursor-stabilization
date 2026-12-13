# 05_ML_MODELS/comparison/results

## Purpose
Current model comparison and train/test class-distribution artifacts. Current evaluation files are labeled **Latest Fresh Evaluation — No Retraining** and use the approved classes Navigation, Clicking, Dragging, Idle.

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

Those historical files include `target_selection` as a separate class. Do not interpret them as current four-class results. Current summary values come from the latest verified test-set evaluation of the existing fitted artifacts; no model was retrained. The metric comparison chart plots accuracy, macro F1, and weighted F1 on a shared 0–1 scale. The distribution CSV and chart use the current four-class train/test feature tables.
