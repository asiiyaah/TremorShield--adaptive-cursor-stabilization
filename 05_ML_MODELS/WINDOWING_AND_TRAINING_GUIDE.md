# Windowing and ML Training Guide

> **Current reference:** Use `../data/windows/window_generation_corrected_20261215T161742Z/` and the experimental results under `../data/training_runs/local_corrected_20261215T175528Z/`. The 103,778/28,404 files and command sequence in the historical notes below describe earlier generations only; do not use them as the current baseline. The active notebook is `experiments/canonical_four_model_training.ipynb`.

The feature and window descriptions below explain the shared window contract. The old trainer-specific details and command sequence are retained as historical workflow notes; current training is documented in `scripts/README.md` and uses the corrected generation via `scripts/train_models.py` or `experiments/canonical_four_model_training.ipynb`.

## What a window means

The data is grouped by participant, session, and trial. Within each trial, rows are sorted by timestamp and split into short, overlapping time sections:

- **Window length:** 500 milliseconds (0.5 seconds).
- **Step between window starts:** 100 milliseconds (0.1 seconds), so neighboring windows overlap by 400 milliseconds.
- **Minimum events:** 5 rows in a window.
- **Minimum observed time span:** 200 milliseconds. Trials shorter than that can still form one window if they have at least 5 rows.

The window starts are based on elapsed time within each trial. The caller must explicitly declare whether timestamps are seconds or milliseconds; windowing does not guess from sample intervals. A window is skipped if it has too few rows or too short an observed span. These settings are loaded from `models/ml_schema.json`.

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

The task names are combined into the four approved model labels:

| Source task names | ML label |
| --- | --- |
| `normal`, `fast`, `slow` | `Navigation` |
| `click`, `double_click`, `precision`, `target_selection` | `Clicking` |
| `drag` | `Dragging` |
| `idle` | `Idle` |

Unknown task names stop windowing with an error. For each input split, windowing writes:

- `<split>_ml_features.csv` — one feature row per window; this is the file used for model training.
- `<split>_windowed_events.csv` — the original event rows grouped into windows.
- `<split>_window_index.csv` — window IDs, labels, participant/trial IDs, time bounds, and tremor status.
- `<split>_tremor_ml_features.csv` and `<split>_clean_ml_features.csv` — feature rows separated by tremor status.

The historical workflow wrote files to `05_ML_MODELS/data/final/windows/`. The current corrected files live in the timestamped generation directory above. The model trainer/validator defaults now target that corrected generation, which has separate clean, tremor, and combined test feature files.

## Training and reported measures

The trainer fits four classifiers: Logistic Regression (the output label currently calls it “Linear Regression (Logistic)”), K-Nearest Neighbors (KNN), Linear Support Vector Machine (SVM), and Random Forest. It uses the `label` column as the answer to predict. IDs, split names, original task, tremor status, and window time bounds are excluded from the model inputs; numeric extracted features are used.

Before fitting, missing feature values are filled with the training-set median. The SVM also standardizes feature scales. Logistic Regression and SVM use class weighting to reduce the effect of uneven class counts; Random Forest uses balanced subsampling. KNN uses 5 neighbors. These choices can help the models learn when classes are uneven or features have different scales, but they do not guarantee higher accuracy. The code does not currently run a hyperparameter search.

The trainer prints accuracy, balanced accuracy, precision, recall, F1, Matthews correlation coefficient, Cohen's kappa, a per-class report, and a confusion matrix. Accuracy alone can hide weak performance on a smaller class, so compare it with balanced accuracy, per-class recall/F1, and the confusion matrix. It checks that train/test participants do not overlap, uses the exact ordered features in the central schema, and requires the four approved labels in both splits. Result files and fitted model pipelines are saved in a new timestamped folder under `05_ML_MODELS/runs/`, with a run manifest marked unverified until reviewed. A non-empty output folder is never overwritten.

## Why the pipeline may help model quality

The data pipeline separates participants into train and test groups before creating the train and test datasets. This means a participant should not appear in both groups, making the test a better check of performance on people the model did not train on. It also uses a fixed seed for repeatable splits and distributes synthetic tremor trials across tasks rather than assigning tremor to just one task. Window summaries capture patterns across multiple events instead of asking the model to classify each raw row on its own.

These are sound steps for a more useful evaluation; they are not proof that accuracy increased. Actual improvement must be established by comparing metrics on the same held-out test participants against a defined baseline. Overlapping windows are related examples, so they must remain within their original participant split; the current pipeline's participant-level split is designed to preserve that boundary. Feature definitions and order, labels/mapping, and window settings are versioned in `models/ml_schema.json`.

## Historical run order — not the current baseline

The following run order documents the earlier end-to-end generation workflow. It is retained as historical operational guidance; its output folders and data paths must not be mistaken for the canonical corrected-generation dataset.

From the repository root, use fresh output folders so prior generated data and results are preserved:

```powershell
$runId = Get-Date -Format 'yyyyMMdd_HHmmss'
$generated = "03_SYNTHETIC_TREMOR_GENERATION/data/runs/$runId"
$windows = "05_ML_MODELS/runs/windowing_$runId"
$results = "05_ML_MODELS/runs/models_$runId"

python -B "03_SYNTHETIC_TREMOR_GENERATION/scripts/run_pipeline.py" `
  --input "03_SYNTHETIC_TREMOR_GENERATION/data/all_participants_cleaned.csv" `
  --timestamp-unit seconds `
  --outdir $generated
if ($LASTEXITCODE -ne 0) { throw 'Synthetic data pipeline failed' }

python -B "05_ML_MODELS/common/windowing.py" `
  --train "$generated/train_combined.csv" `
  --test "$generated/test_combined.csv" `
  --train-timestamp-unit seconds `
  --test-timestamp-unit seconds `
  --outdir $windows
if ($LASTEXITCODE -ne 0) { throw 'Windowing failed' }

python -B "05_ML_MODELS/scripts/train_all_4_models_task_classification.py" `
  --train "$windows/train_ml_features.csv" `
  --test "$windows/test_ml_features.csv" `
  --outdir $results
if ($LASTEXITCODE -ne 0) { throw 'ML training failed' }
```

The pipeline and windowing stages can take several minutes on the full dataset. Windowing creates CSV features and does not train models. The final command trains the classifiers and prints metrics. The mapping is approved; dataset lineage and supplied-model training provenance remain unresolved, so existing metrics apply only to their recorded evaluation dataset and are not canonical results for another test file.

Windowing requires a timestamp unit for each input. The pipeline currently emits seconds, so pass `seconds` for both generated train and test files. If using files with millisecond timestamps, declare `milliseconds`; windowing will not guess the unit from sample spacing.
