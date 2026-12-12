# Windowing and ML Training Guide

This guide describes the current code in `common/windowing.py` and `scripts/train_all_4_models_task_classification.py` in simple terms. The windowing command prepares examples for the models; the training command is a separate step.

## What a window means

The data is grouped by participant, session, and trial. Within each trial, rows are sorted by timestamp and split into short, overlapping time sections:

- **Window length:** 500 milliseconds (0.5 seconds).
- **Step between window starts:** 100 milliseconds (0.1 seconds), so neighboring windows overlap by 400 milliseconds.
- **Minimum events:** 5 rows in a window.
- **Minimum observed time span:** 200 milliseconds. Trials shorter than that can still form one window if they have at least 5 rows.

The window starts are based on elapsed time within each trial. Timestamps that look like milliseconds are converted to seconds. A window is skipped if it has too few rows or too short an observed span.

## What information is extracted

Each accepted window becomes one row in the ML feature file. The code summarizes movement and button activity inside that window:

- **Window and event counts:** duration, total rows, and counts of move, press, release, and double-click events.
- **Movement speed:** mean, standard deviation, median, 10th and 90th percentiles, and maximum velocity.
- **Horizontal and vertical movement:** mean and standard deviation of `vx`, `vy`, `dx`, and `dy`.
- **Acceleration:** mean, standard deviation, median, 90th percentile, and maximum.
- **Direction changes:** mean, standard deviation, median, and 90th percentile.
- **Movement path:** total path length, net displacement, straightness (net displacement compared with path length), and pause ratio.
- **Position spread:** standard deviation and range of the observed X and Y coordinates.
- **Button state:** fraction of the window spent holding the button, held state at the beginning and end, number of button-state changes, hold duration, and time since the last press or release.
- **Movement while holding:** path length while held and the share of movement path completed while held.

Button state is rebuilt from press and release events separately for each trial. Times since a press or release are capped at 5 seconds. Missing or non-finite numeric measurements are left for the training pipeline to handle.

## Labels and output files

The task names are combined into four model labels:

| Source task names | ML label |
| --- | --- |
| `normal`, `fast`, `slow` | `navigation` |
| `click`, `double_click`, `precision`, `target_selection` | `clicking` |
| `drag` | `dragging` |
| `idle` | `idle` |

Unknown task names stop windowing with an error. For each input split, windowing writes:

- `<split>_ml_features.csv` — one feature row per window; this is the file used for model training.
- `<split>_windowed_events.csv` — the original event rows grouped into windows.
- `<split>_window_index.csv` — window IDs, labels, participant/trial IDs, time bounds, and tremor status.
- `<split>_tremor_ml_features.csv` and `<split>_clean_ml_features.csv` — feature rows separated by tremor status.

With the commands in the project workflow, these files go in `05_ML_MODELS/data/final/windows/`. The model trainer reads `train_ml_features.csv` and `test_ml_features.csv` from that folder.

## Training and reported measures

The trainer fits four classifiers: Logistic Regression (the output label currently calls it “Linear Regression (Logistic)”), K-Nearest Neighbors (KNN), Linear Support Vector Machine (SVM), and Random Forest. It uses the `label` column as the answer to predict. IDs, split names, original task, tremor status, and window time bounds are excluded from the model inputs; numeric extracted features are used.

Before fitting, missing feature values are filled with the training-set median. The SVM also standardizes feature scales. Logistic Regression and SVM use class weighting to reduce the effect of uneven class counts; Random Forest uses balanced subsampling. KNN uses 5 neighbors. These choices can help the models learn when classes are uneven or features have different scales, but they do not guarantee higher accuracy. The code does not currently run a hyperparameter search.

The trainer prints accuracy, balanced accuracy, precision, recall, F1, Matthews correlation coefficient, Cohen's kappa, a per-class report, and a confusion matrix. Accuracy alone can hide weak performance on a smaller class, so compare it with balanced accuracy, per-class recall/F1, and the confusion matrix. Result files and plots are saved in the current working directory; run the trainer from `05_ML_MODELS` as shown in the root README.

## Why the pipeline may help model quality

The data pipeline separates participants into train and test groups before creating the train and test datasets. This means a participant should not appear in both groups, making the test a better check of performance on people the model did not train on. It also uses a fixed seed for repeatable splits and distributes synthetic tremor trials across tasks rather than assigning tremor to just one task. Window summaries capture patterns across multiple events instead of asking the model to classify each raw row on its own.

These are sound steps for a more useful evaluation; they are not proof that accuracy increased. Actual improvement must be established by comparing metrics on the same held-out test participants against a defined baseline. Overlapping windows are related examples, so they must remain within their original participant split; the current pipeline's participant-level split is designed to preserve that boundary.

## Run order

From the repository root, first run the synthetic data pipeline, then windowing. After both complete, train from the ML folder:

```powershell
python -B "03_SYNTHETIC_TREMOR_GENERATION/scripts/run_pipeline.py" --input "03_SYNTHETIC_TREMOR_GENERATION/data/all_participants_cleaned.csv" --outdir "03_SYNTHETIC_TREMOR_GENERATION/data/final"
python -B "05_ML_MODELS/common/windowing.py" --train "03_SYNTHETIC_TREMOR_GENERATION/data/final/train_combined.csv" --test "03_SYNTHETIC_TREMOR_GENERATION/data/final/test_combined.csv" --outdir "05_ML_MODELS/data/final/windows"
Push-Location "05_ML_MODELS"
python -B "scripts/train_all_4_models_task_classification.py"
Pop-Location
```

The windowing command creates features and CSV files; it does not train models. The final two commands run training and print the evaluation metrics.
