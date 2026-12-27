# Window Generation and ML Call Order — 2026-12-16

## Scope and safeguards

This report documents the requested run from `03_SYNTHETIC_TREMOR_GENERATION/data/runs/run_20261216/`. It does not claim that model training occurred. Existing user changes were preserved. Python was invoked with `-B`.

## Inputs and preflight

The pipeline manifest records `timestamp_unit: seconds`, split sizes of 568,812 train rows and 282,074 test rows, and the following combined-file hashes. Both file hashes were recomputed before windowing and matched the manifest:

| Input | SHA-256 | Rows × columns | Timestamp checks |
| --- | --- | ---: | --- |
| `03_SYNTHETIC_TREMOR_GENERATION/data/runs/run_20261216/train_combined.csv` | `ca0e23cead7929441eee9683b21ea6eb1fdb160229576662f6d35d2836cc54f2` | 568,812 × 52 | `timestamp` and `elapsed_sec` had no missing or non-finite values; elapsed range 0–30.054 seconds |
| `03_SYNTHETIC_TREMOR_GENERATION/data/runs/run_20261216/test_combined.csv` | `ff5f6a515b6fb2b81d0ab7d9483b36e67e5338735447cc733fddc616862499f2` | 282,074 × 52 | `timestamp` and `elapsed_sec` had no missing or non-finite values; elapsed range 0–30.0004 seconds |

The run-level `pipeline_manifest.json` also reports `working_tree_dirty: true`, source revision `2c70d0f8d190b3b8836bed7796324dca02b3a01f`, and timestamp unit seconds. Windowing was configured to use `elapsed_sec` for boundaries because its own manifest documents known timestamp/elapsed-scale inconsistencies in some generated Idle rows. The required per-input timestamp-unit arguments were still set to `seconds`.

## Window generation performed

Command, from the repository root:

```powershell
.\venv\Scripts\python.exe -B 05_ML_MODELS/common/windowing.py `
  --train 03_SYNTHETIC_TREMOR_GENERATION/data/runs/run_20261216/train_combined.csv `
  --test 03_SYNTHETIC_TREMOR_GENERATION/data/runs/run_20261216/test_combined.csv `
  --train-timestamp-unit seconds `
  --test-timestamp-unit seconds `
  --time-column elapsed_sec `
  --skip-event-windows `
  --outdir 05_ML_MODELS/data/windows/window_generation_run_20261216T223000Z
```

The expanded per-window event tables were omitted using the documented optional flag. Feature tables and window indexes are unaffected by this flag. No existing output directory was overwritten.

| Split | Input rows | Windows | Participants | Label counts |
| --- | ---: | ---: | ---: | --- |
| Train | 568,812 | 104,791 | 53 | Navigation 45,427; Clicking 34,539; Dragging 12,607; Idle 12,218 |
| Test, combined | 282,074 | 54,542 | 13 | Navigation 22,690; Clicking 18,684; Dragging 6,612; Idle 6,556 |
| Test, clean | — | 27,271 | 13 | Navigation 11,345; Clicking 9,342; Dragging 3,306; Idle 3,278 |
| Test, tremor | — | 27,271 | 13 | Navigation 11,345; Clicking 9,342; Dragging 3,306; Idle 3,278 |

Windowing reported 465 train trials and 230 test trials, each with accepted windows. Processing times reported were 238.53 seconds for train and 124.48 seconds for test. The generation used 500 ms windows, 100 ms stride, minimum 5 events, and minimum 200 ms observed duration.

## Output verification

The output folder is `05_ML_MODELS/data/windows/window_generation_run_20261216T223000Z/`. The generated manifest SHA-256 is `358af9cdc8c66482e308bd58f6dc3e5adb0acd7d8cc4d33af15262efe311496d` and records input/output hashes, ordered features, mapping, parameters, participant split, and validation summaries.

Direct checks confirmed:

- All four feature CSVs contain 56 columns: 10 metadata columns followed by the exact ordered 46-feature schema.
- Only the approved labels occur: Navigation, Clicking, Dragging, Idle.
- Train/test participant overlap is zero (53 train participants; 13 test participants).
- Clean and tremor test outputs each contain only their respective status and form a disjoint, complete partition of combined test windows.
- Infinite feature cells: zero. Missing feature cells: 13,738 train; 8,016 combined test (5,187 clean, 2,829 tremor). These are reported, not imputed here.
- Every CSV output hash matched the generation manifest.

Feature CSV hashes:

| Output | SHA-256 |
| --- | --- |
| `train_ml_features.csv` | `fd8f705748c55ec6e717bcfba5880eef68ed68efe3bd625c2e5dd198624c5b27` |
| `test_ml_features.csv` | `0914b69afdaa5a5af49c9faeec5e06ab6365d483c0831f96e4397ec93c6be7527` |
| `test_clean_ml_features.csv` | `516d4d7d2c28bfc74735dc5d7dc9ad94547ea3283008e659cd3029fe83d0230c` |
| `test_tremor_ml_features.csv` | `c415a2ecb6bd9e349bc4853385ad5dda08b13d5aef474aa6784608ad7a8f354f` |

The manifest lists hashes for all CSV indexes as well. The optional expanded-event CSVs were not produced.

## Code call order and roles

`common/` modules are shared implementation modules, not a sequence of standalone scripts:

1. `schema.py` loads the approved 46-feature order, four labels, task mapping, and window settings.
2. `feature_extraction.py` provides the shared feature-extraction API and delegates offline calculations to `windowing.py`.
3. `windowing.py` reads the split event CSVs, groups by participant/session/trial and tremor condition, creates windows and features, and writes feature tables, indexes, and a generation manifest. It does not train models.
4. `training.py` is called by `scripts/train_models.py` for the manifest-gated experimental workflow. It validates a generation, fits four models, and writes artifacts and metrics to a new run directory. `scripts/validate_dataset.py` calls its validation function without training.
5. `inference.py` and `model_artifacts.py` serve guarded prediction and artifact trust workflows; they are not part of offline dataset generation or a required post-windowing step.

Other scripts in `05_ML_MODELS/scripts/` have separate purposes: `train_all_4_models_task_classification.py` is documented as a legacy flexible-path trainer; `evaluate_models.py` reevaluates saved experimental runs; prediction and upload/download scripts are separate operational workflows.

## Downstream training gate

`python -B 05_ML_MODELS/scripts/validate_dataset.py --generation-dir 05_ML_MODELS/data/windows/window_generation_run_20261216T223000Z` was run read-only and **failed** with:

```text
ValueError: Manifest does not record a passing expanded-event/window validation.
```

The current windower writes a manifest without the `validation.expanded_event_window_metadata.result == "PASSED"` field required by `common/training.py::validate_generation`. Therefore the current canonical `scripts/train_models.py` workflow cannot consume this generated folder as-is. The legacy explicit-path trainer could read feature CSVs, but using it would select a different training/evaluation and provenance path. No trainer was run pending owner direction; no models or metrics were created.

## Current decision

The input order and windowing call are verified for this run. The correct downstream production-style sequence is blocked by the manifest contract mismatch. Do not bypass the gate or train through the legacy entrypoint without an explicit decision about which workflow and result scope are intended.
