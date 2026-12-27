# TremorShield ML Remediation and Desktop Compatibility Audit

Updated 2026-12-17. This is a task report for the four remediation issues. Experimental runs remain distinct from approved production artifacts. Model approval and provenance statuses remain `UNVERIFIED`.

## Repository baseline and preservation

- Repository: `[local path removed] (2)\tremorshield`
- Branch / HEAD at start: `integration/ml-adaptive-kalman` / `747464f1b9c3c0b606f60e418259ec56ee7c9586`; upstream matched and the branch was synchronized.
- The worktree already contained modified documentation, Phase 3 usage text, deletions of seven tracked historical feature CSVs, and untracked data, reports, and an earlier ML run. Those files were preserved and not staged as part of this issue.
- `06_ADAPTIVE_KALMAN_FILTER/` and `07_DESKTOP_APPLICATION/` were inspected read-only; no files in either folder were modified.

## Issue 1 — normalized tremor coordinate bounds

**Status: FIXED for the new experimental generation; historical outputs preserved.**

### Finding and root cause

`03_SYNTHETIC_TREMOR_GENERATION/src/injection.py` added a tremor displacement to normalized ground-truth coordinates and left clipping disabled. The historical `data/runs/run_20261216/` output had 510 out-of-range training tremor rows and 160 out-of-range test tremor rows. The extrema were:

| Split | x minimum | x maximum | y minimum | y maximum |
|---|---:|---:|---:|---:|
| Train | -0.0046962 | 1.0031591 | -0.0062640 | 1.0058511 |
| Test | -0.0046899 | 1.0030653 | -0.0061986 | 1.0035077 |

The largest normalized excursion was about 0.006264, or approximately 7.21 pixels at the source screen dimensions. The affected rows came from 34 train participants / 62 trials and 12 test participants / 26 trials. The original audit identified 507 train and all 160 test affected observations inside at least one feature window.

### Correction and measured effect

`src/injection.py` now scales each proposed 2D normalized tremor displacement by one common factor in `[0,1]` chosen to keep both coordinates in the unit square. It preserves displacement direction and attenuates only the portion that would cross a boundary; it neither reflects nor independently clips the coordinate axes. Ground-truth normalized inputs and screen dimensions must be finite and valid. The selected method is recorded as `radial_scale_to_normalized_bounds`.

The new run `03_SYNTHETIC_TREMOR_GENERATION/data/runs/run_20261217_boundary_safe_retry1/` was generated from the same input SHA-256 as the old run (`fd12f6bce777a5ef2b11fb3d6d6f570e733cf9ca0dda37a33c7be29dcd406cdc`) with seed 42 and the same participant/trial split configuration. Results:

| Evidence | Train | Test | Total |
|---|---:|---:|---:|
| Input rows to tremor pipeline | 568,812 | 141,037 | 709,849 |
| Generated rows in combined condition data | 568,812 | 282,074 | 850,886 |
| Rows whose boundary treatment reduced displacement | 510 | 160 | 670 |
| Participants with adjusted rows | 34 | 12 | 46 |
| Affected trials | 62 | 26 | 88 |
| Feature windows containing affected observations | 764 | 307 | 1,071 |
| Affected observation/window pairs | 2,464 | 777 | 3,241 |
| Median realized/requested tremor RMS on affected trials | 0.997341 | 0.997403 | — |
| 5th–95th percentile RMS retention on affected trials | 0.989211–0.999736 | 0.991917–0.999409 | — |

The output validation recorded zero out-of-bounds normalized ground-truth or observed coordinates, and clean observed coordinates equal ground truth exactly. It verified 53/13 participant separation and 465/115 train/test trial separation. The original task labels and the approved four-class mapping were unchanged. Frequency estimates were available for 410 of the 440 tremor trials; all 410 estimated peaks were unchanged after treatment at the FFT-bin resolution of approximately `1 / trial duration`. Thirty trials did not produce a usable estimate. This is evidence against a detected peak shift at that resolution, not proof of zero spectral distortion or a physiological validation of the generated signal.

The Phase 3 pipeline manifest is `03_SYNTHETIC_TREMOR_GENERATION/data/runs/run_20261217_boundary_safe_retry1/pipeline_manifest.json`. It records input/output sizes and hashes, hashes for `run_pipeline.py`, `add_idle_rows.py`, and every `src/*.py`, configuration and configuration hash, participant-set hashes, coordinate/split/frequency validation, Git revision, and the dirty-worktree flag/status entries. The worktree was dirty; the manifest does not claim a clean reproducible checkout. The initial attempted run at `data/runs/run_20261217_boundary_safe/` was interrupted before it produced data; its empty partial idle-fill file was left untouched and is not a valid generation.

### Downstream windows

Windowing completed separately at `05_ML_MODELS/data/windows/window_generation_boundary_safe_20261217/` from the new Phase 3 `train_combined.csv` and `test_combined.csv`. The run used `elapsed_sec`, seconds, 500 ms duration, 100 ms stride, at least 5 events and at least 200 ms observed duration. It produced 104,791 train and 54,542 test windows with the same 46 ordered features and four approved classes; test clean/tremor each have 27,271 windows. Train condition counts are 31,353 clean / 73,438 tremor. The window manifest records the exact input hashes and `windowing.py` SHA-256 `6d51de58790f22927a277fd05f33c8b8876d654752b4cbde09db8b73aed9211d`. This dataset is an experimental candidate, not promoted as canonical.

### Files changed for this issue

- `03_SYNTHETIC_TREMOR_GENERATION/src/injection.py`
- `03_SYNTHETIC_TREMOR_GENERATION/src/config.py`
- `03_SYNTHETIC_TREMOR_GENERATION/src/pipeline.py`
- `03_SYNTHETIC_TREMOR_GENERATION/src/validation.py`
- `03_SYNTHETIC_TREMOR_GENERATION/scripts/run_pipeline.py`
- `03_SYNTHETIC_TREMOR_GENERATION/tests/test_tremor_boundaries.py`
- `03_SYNTHETIC_TREMOR_GENERATION/README.md`
- this report

Focused tests: 3 standard-library `unittest` checks passed for bounds, direction preservation, clean-observation preservation, and peak estimation. The environment does not have `pytest`; no claim is made that pytest tests ran. Issue 1 was committed as `6185cc1bb7a9b7a3f8565ca6f66904b2fd8e3d88` (`fix(data): enforce tremor coordinate boundaries`). No push occurred.

## Issue 2 — Logistic Regression convergence and KNN scaling

**Status: COMPLETE for experimental remediation; approval remains UNVERIFIED.** The historical training code and run record identify Logistic Regression as unscaled with `max_iter=1000`, and KNN as unscaled. KNN and Logistic Regression now use training-fitted `StandardScaler` pipelines; Logistic Regression uses `lbfgs`, `max_iter=5000`, and records convergence diagnostics. Random Forest and SVM configuration were preserved.

The fresh run is `05_ML_MODELS/data/training_runs/remediation_boundary_safe_20261217T01/`. It used the new window generation and did not overwrite older model artifacts. It trained all four models and separately evaluated clean, tremor, and combined tests (27,271 / 27,271 / 54,542 rows). Combined accuracy / macro-F1 were: Random Forest 0.949635 / 0.942767; KNN 0.933354 / 0.921881; Logistic Regression 0.942998 / 0.934162; SVM 0.939184 / 0.927169. Exact values and per-class metrics are in `metrics.json` and `metrics_summary.csv` in the run directory. Logistic Regression converged at 107 iterations, no warning, iteration limit not reached; each model-specific manifest records settings and diagnostics. A separate saved-model reevaluation completed at `05_ML_MODELS/data/training_runs/reevaluation_remediation_boundary_safe_20261217T01/` and reproduced the run metrics from stored artifacts/predictions.

The manifest records dataset and schema hashes, generation/source hashes, Git revision and dirty-worktree entries, configurations, package versions, model/preprocessing artifacts, per-condition predictions, metrics and artifact inventory. `approval_status`, `upstream_provenance_status`, and `provenance_status` remain `UNVERIFIED`; experimental results do not establish production approval. Training-fitted imputation and scaling are preserved in each serialized pipeline. Historical model files remain unchanged.

## Issue 3 — offline feature and desktop compatibility

**Status: BLOCKED for live feature integration; interface groundwork is present.** Read-only review covered `07_DESKTOP_APPLICATION/ML_INTEGRATION_CONTRACT.md`, `DEVELOPER_SETUP.md`, `src/tremorshield_desktop/services/ml_contract.py`, `inference_service.py`, `prediction_adapter.py`, and Phase 6 Windows IO event/coordinate code.

| Area | Evidence | Finding |
|---|---|---|
| Feature contract | `services/ml_contract.py` defines 46 ordered values and four canonical labels; `FeatureVector` validates numeric/non-infinite values and nonnegative `window_end_s`. | Envelope exists; desktop does not produce this vector. |
| Offline extraction | `05_ML_MODELS/common/feature_extraction.py` delegates to canonical `windowing.py`; windows use trial-relative elapsed seconds, 500 ms / 100 ms, start-inclusive/end-exclusive, minimum 5 events and 200 ms observed span. | Formula source is shared with offline windowing; no desktop event-to-window builder or approved golden parity fixtures exist. |
| Coordinates | `ML_INTEGRATION_CONTRACT.md` records training browser `clientX/clientY` and Windows hook physical pixels; `06_ADAPTIVE_KALMAN_FILTER/src/tremorshield_filter/windows_io/events.py` types event coordinates as integer screen pixels; `windows_io/README.md` describes signed virtual desktop bounds and per-monitor DPI context. | Scale/origin conversion, browser viewport vs virtual-screen metadata, display changes, mixed DPI, rotation, and screen dimension semantics remain unresolved. Do not normalize by guess. |
| Events | Windows `MouseIoEvent` covers move and button down/up; queue coalesces adjacent moves but preserves transitions. Browser collection also has release and heuristic double-click events. | Different event semantics and move coalescing can change counts, path statistics, button transitions and derived drag/double-click features. |
| Time | Desktop feature vector uses monotonic `window_end_s`; prediction carries observed/expiry times. Offline features use trial-relative seconds. | Clock origin and trial reset mapping, sequence IDs, window start and cadence must be agreed; `FeatureVector` currently carries no start time/sequence. |
| Missing/preprocessing | Feature vector permits NaN, rejects infinity; model pipelines impute and scale as trained. | Runtime must use the same serialized fitted preprocessing, and upstream availability/meaning of each feature must be tested. |
| Class probability / ICS | `InferencePrediction` carries a hard label and timing/version fields only. The contract explicitly asks whether probabilities exist and states there is no confidence field or threshold. | Probability output, calibration, class order, confidence policy and ICS-to-filter mapping are not implemented or agreed. No class-specific filtering can safely depend on ICS yet. |
| Runtime | Async inference service has a bounded one-window queue and adapter validates labels/version/expiry. | This is an integration boundary only; model deployment trust/approval and a compatible approved artifact remain separate gates. |

Do not modify 06/07 as part of this remediation. Live ML integration requires a signed-off coordinate/event/time contract, a desktop feature-window producer backed by the shared extractor, fixtures with approved numerical tolerances, model probability semantics if ICS is used, and approved inference artifact provenance.

## Issue 4 — training provenance and condition-specific evidence

**Status: COMPLETE for new experimental evidence; historical provenance and production approval remain UNVERIFIED.** The fresh run contains per-model manifests, exact input/output and source hashes, training-only preprocessing objects within the model pipelines, clean/tremor/combined predictions, per-condition confusion matrices and per-class metrics. Independent reevaluation from saved models completed successfully. A legacy `experiments/test_temporal_context.py` invocation could not run because it is an executable analysis script expecting the absent old path `05_ML_MODELS/data/final/windows/train_ml_features.csv`; this was not counted as a passing test and no training was started by that attempt.

## Verification summary

- ML tests: 19 passed using the repository `unittest` suite, including canonical feature extraction and the added training-remediation tests.
- Phase 3 tests: 3 passed.
- Desktop test discovery ran 66 tests; 61 passed and 5 widget test modules could not import because `PySide6` is unavailable in the active venv. The desktop test sources and application were not modified.
- `git diff --check`: passed.
- New-generation validation: 104,791 train windows, 54,542 test windows, 53/13 disjoint participants, 27,271 clean and 27,271 tremor test windows, four approved classes, 46 ordered features, no participant/window ID overlap. `path_straightness` is missing in 13,738 train, 5,187 clean-test, and 2,829 tremor-test values; no infinite feature values were found.
- Source event-to-window reconciliation passed for train, clean test, tremor test, and combined test.
- No tests were run against or files changed in 06/07. `pytest` is not installed in the project environment.
- No push occurred. Existing unrelated user modifications, historical CSV deletions, raw data and prior untracked files were preserved. The only created commit is Issue 1 above; Issue 2/4 working changes remain uncommitted for review.

## Overall readiness

Phase 3 boundary handling and the new experimental four-model run are complete. The run is technically reproducible from its recorded dirty source state and exact local inputs, but it is not an approved production baseline because upstream data lineage/model provenance remain unresolved and approval remains `UNVERIFIED`. Desktop ML integration is not ready: the live event-to-feature contract, coordinate semantics, window clock/cadence, probability/ICS behavior and trusted model release need decisions and fixtures first. Adaptive Kalman, desktop, real-time and ICS implementation were not changed.
