# TREMORSHIELD repository audit

Audit date: 2026-12-12  
Scope: existing implementation through ML task classification. Phases 06–08 were inspected for inventory only; no stabilization work was performed.

## Executive summary

The repository contains code for browser data collection, CSV cleaning, synthetic tremor generation, generation/data validation, overlapping-window feature extraction, and four classifier comparisons (including Random Forest). The main intended workflow is documented, and the synthetic generator uses participant-level splitting before it creates overlapping windows.

This checkout is **not currently reproducible end to end**. The source collection CSVs and the cleaned input required by the generator are absent; `02_DATA_CLEANING/data` contains only a placeholder. The ML trainer expects freshly generated files under `05_ML_MODELS/data/final/windows`, while the tracked window artifacts are under `data/windows`; the trainer also writes results relative to its current working directory. No serialized classifier or inference entry point exists. The checked-in evaluation artifacts represent an older five-label run (including `target_selection`) and do not validate the current four-label mapping.

No data, model, result, or source file was deleted. No model was retrained because canonical input data is unavailable, and the host has no discoverable `py`, `python`, or `python3` command. Existing documented metrics are reproduced here only as stored artifacts, not newly verified results.

## Repository map and implementation trace

| Path | Actual role / status |
|---|---|
| `01_DATA_COLLECTION/` | FastAPI/WebSocket collector and browser task interface. Writes session CSVs to `01_DATA_COLLECTION/data/raw` at runtime; no collected participant CSVs are tracked. Collector task protocol has nine tasks, later grouped to four ML labels. |
| `02_DATA_CLEANING/` | `scripts/final_clean.py` reads `data/raw/*.csv`, filters invalid coordinates/times, removes exact duplicate rows, derives trajectory fields and writes per-participant and combined CSVs. The raw folder is absent in this checkout. |
| `03_SYNTHETIC_TREMOR_GENERATION/` | Loads the cleaned 37-column contract, fills idle intervals, anonymizes IDs, splits participants, injects synthetic tremor into trial trajectories, recalculates observed kinematics, validates, and writes clean/tremor data. |
| `04_DATA_VALIDATION/` | Signal, spatial, statistical and RobustPDX validation code plus committed data/reports/plots. The report describes checks of the generated synthetic signal, not clinical validity. |
| `05_ML_MODELS/common/windowing.py` | Creates overlapping windows per participant/session/trial; extracts movement and button-state aggregates; maps source tasks to navigation/clicking/dragging/idle. |
| `05_ML_MODELS/scripts/train_all_4_models_task_classification.py` | Trains Logistic Regression, KNN, Linear SVM and Random Forest; median-imputes numeric features, scales SVM features, and reports multi-class metrics. It neither serializes a model nor supplies a prediction/load script. |
| `05_ML_MODELS/experiments`, `diagnostics`, `comparison`, `models/*/results` | Exploratory scripts/notebook and saved CSV/plot results. No serialized model artifact was found. |
| `06_ADAPTIVE_KALMAN_FILTER/`, `07_DESKTOP_APPLICATION/`, `08_WEBSITE/` | Placeholders, README files and empty marker files; no implementation code in this snapshot. |
| `src/`, `docs/` | `src/README.md`; docs now include this audit. No shared Python implementation was found in root `src/`. |

Intended order: collector CSVs → cleaning → cleaned combined CSV → synthetic generator (idle reconstruction, anonymization, participant split, tremor/clean assignment and injection) → windowing → four-model training/evaluation.

## Findings by severity

### High

1. **Canonical upstream data is missing.** The collector's output folder has no checked-in raw dataset; `02_DATA_CLEANING/data` is a placeholder; and the generator input shown in the run guide is not present. Thus collection-to-ML cannot be executed or independently revalidated from this checkout. Evidence: tracked-file inventory; `02_DATA_CLEANING/scripts/final_clean.py` expects `02_DATA_CLEANING/data/raw/*.csv`; `03_SYNTHETIC_TREMOR_GENERATION/scripts/run_pipeline.py` defaults to a relative `data/raw/all_participants_cleaned.csv`.
2. **Saved ML results are stale for the current four-label task.** `05_ML_MODELS/comparison/results/task_distribution_train_test.csv` and the summary include `target_selection` as its own class, whereas `common/windowing.py` maps it to `clicking` and defines four final labels. Therefore the checked-in RF score (accuracy 0.7651, balanced accuracy 0.7304, macro F1 0.7305) is historical evidence only, not a valid current four-class evaluation. Do not compare it as if it were produced by the current mapping.
3. **No saved model or prediction workflow.** The repository has RF result tables and plots, but no `.pkl`, `.joblib`, or other model object and no inference module. Training script only fits and predicts on its test split in one run. Model persistence/loading and standalone prediction requested for audit are not implemented.

### Medium

4. **Training paths and output location depend on working directory.** The trainer reads `data/final/windows/train_ml_features.csv` and `test_ml_features.csv` relative to CWD and writes plots/CSVs to CWD. Fresh tracked window data lives in `05_ML_MODELS/data/windows`; documented generation writes to `05_ML_MODELS/data/final/windows`. Running from the wrong directory fails or scatters outputs. Resolve paths from the script/repository or pass explicit arguments before treating the command as robust.
5. **Generator idle-reconstruction path is separately hardcoded and CWD-relative.** `run_pipeline.py` accepts `--input` and `--outdir`, but invokes `add_idle_rows.py` with its own fixed input/output paths and does not pass either argument. Supplying custom paths therefore does not consistently affect that step; running outside repository root can also fail. This is a reproducibility defect, not a data corruption demonstrated in this audit.
6. **Cleaning assumes one file per participant and uses full-row exact deduplication.** It removes only rows identical across all fields, so repeated coordinates with different timestamps/events survive (appropriate for time samples). However, participant IDs are assigned from sorted filenames on each run and can shift when files are added/removed. It requires `screen_width`/`screen_height` and bounds-checks coordinates. No upstream data was present to quantify removed rows or verify schema consistency across collection sessions.
7. **Four labels are not the collector's raw task names.** The mapping deliberately collapses normal/fast/slow to navigation and click/double_click/precision/target_selection to clicking. It does not provide a separate precision-selection output class. This should be explicit in experiment claims and user-facing descriptions.
8. **Tracked datasets/results are not authoritative inputs.** `05_ML_MODELS/data/processed` is an older feature table and its docs note schema/label mismatch. `data/windows` contains copied window artifacts, while no manifest ties their provenance, source revision, generator config, or seed to the saved results. Files were preserved.
9. **Collector trusts session identifiers in filesystem paths.** `start_session` builds `out_dir` using the client-supplied `user_id` without format validation, and `write_csv` also uses it in a filename. Crafted separators/path components may escape the intended session directory. The admin token also defaults to the public literal `changeme`. These should be hardened before exposing the collector publicly; no live service was started or probed during this audit.

### Low

9. **Terminology and dependency clarity.** The model is correctly a classifier, but the display label “Linear Regression (Logistic)” is misleading; it is Logistic Regression. Requirements files contain broad/unpinned versions in some phases and a very large exact pin set in ML, so a single tested environment is not recorded.
10. **Scope labels in top-level docs overstate completion.** Root overview describes the full adaptive system, although phases 06–08 are placeholders here. This audit makes current implementation boundary explicit; no planned stabilization algorithm was implemented.

## Technical checks

### Data and preprocessing

- Raw collection session files were not available; no cross-session schema/timestamp/label audit or row-level invalid/duplicate counts can be substantiated.
- Collector computes `dt` with a 0.1 ms floor for non-first events and velocity/acceleration from event deltas. These are pixel units per second and pixel units per second squared when event timestamps are seconds. First event values are zero. Timing is based on incoming event timestamps; frontend source and real-device timing behavior were not exercised.
- Cleaner drops missing essential time/position/screen/trial fields, infinities in those core numeric fields, nonpositive screen sizes, and out-of-bounds/negative coordinates. It sorts within session/trial and applies `drop_duplicates()` to the full row. Exact repeated stationary records with different timestamps remain; this is not a blanket coordinate deduplication.
- Cleaner records elapsed time and derives raw differences/velocities/acceleration. First sample per trial and nonpositive intervals yield NaN for derived rates, avoiding division by zero. It does not document or implement general outlier removal.

### Synthetic data and feature extraction

- Split logic is participant-wise (`split_participants`) before windows are formed, preventing participant overlap in a generated run. Inference/test windows overlap by construction (500 ms window, 100 ms stride) but remain within participant split. The model trainer itself does not verify participant disjointness in supplied train/test CSVs.
- Synthetic signal uses the configured sinusoid multiplied by a clipped OU-like envelope and applied perpendicular to movement in normalized coordinates after pixel amplitude conversion. Frequency/amplitude are synthetic parameters, not clinical calibration. Idle interpolation and generated rows must be considered synthetic protocol choices, not observed mouse events.
- `recalculate_features` uses current row `dt`, substitutes epsilon for too-small values, and sets first-row displacement/rates to NaN. This avoids divide-by-zero, although the code does not reject negative/invalid dt at this point; input quality is expected upstream.
- Window feature extraction uses finite numeric values, summary speed/velocity/acceleration/direction/path/position and event/button state features. It does not implement an explicit frequency-domain tremor feature; tremor is a source condition field, excluded from model features by the trainer.
- Potential target leakage via `tremor_status` is avoided in the trainer's exclusion list. IDs, task source, split, window bounds, and label are likewise excluded. The code chooses numeric features present in both splits, preserving train column order; it does not explicitly fail if an expected feature is missing from both.

### Model/evaluation evidence

- Stored `random_forest_task_metrics.csv`: accuracy 0.7651; balanced accuracy 0.7304; macro precision 0.7801; macro recall 0.7304; macro F1 0.7305; weighted F1 0.7441; MCC 0.6872; kappa 0.6774. Stored comparison table gives RF the highest scores among its four recorded models. These values are not rerun and are tied to an older target distribution containing five labels.
- Evaluation script computes accuracy, balanced accuracy, macro/weighted precision, recall and F1, MCC, kappa, per-class classification report, and raw/row-normalized confusion matrices. This is a reasonable metric set, but saved result provenance is insufficient to establish that the current four-class model was evaluated.
- Test participant holdout is methodologically preferable to randomly splitting overlapping windows, provided upstream split files are authentic and the trainer receives those files. The ML script does not check session/user overlap itself. A fresh four-class evaluation should report participant IDs/split manifest and per-class metrics/confusion matrix.
- No calibrated probability output, model serialization or load-and-predict code was found.

## Cleanup decisions

No deletion/archive was warranted. Raw source data is absent, outputs and window CSVs may be required evidence or inputs, validation plots and notebook have plausible research value, and later-phase directories are documented placeholders. Cache files are ignored by `.gitignore`; no tracked cache/log/temp artifacts were identified. The suspiciously named `TremorShield (1).ipynb` was preserved because it may contain unique experiment history.

## Validation executed and limits

- Repository/file inventory and source/document inspection completed, including all tracked Python modules and available CSV/model/result inventory.
- Git worktree reported clean on `main` (`main...origin/main`) before this report was added.
- Runtime syntax/import/data/pipeline/model tests **not run**: no Python executable is available in the environment. ML retraining is additionally blocked by absent canonical inputs. No output was overwritten.
- No claims are made that scripts pass runtime tests. Windows-specific collector/UI behavior and actual hardware mouse acquisition were not exercised.

## Recommended work before the next phase

1. Restore/provide the raw collection CSVs and cleaned combined input, with a versioned data manifest and schema contract.
2. Make idle reconstruction honor explicit input/output arguments; make pipeline paths anchored to the repository/script or pass absolute resolved paths.
3. Make trainer input/output paths explicit, validate the exact four expected labels/features and participant disjointness, and write a run manifest (source data hashes, split IDs, seeds, parameters, dependency versions).
4. Regenerate evaluation only from canonical current four-label window files; retain per-class results and provenance. Do not reuse the current five-label scores as current evidence.
5. Add model persistence and a separately testable inference loader only when that is part of the approved ML-phase completion scope; ensure the artifact carries feature order and preprocessing.
6. Install/record a supported environment and run syntax/import, cleaning, windowing, model train/save/load/predict and evaluation checks with temporary outputs.

Phase 06 (Adaptive Kalman Filter), EMA stabilization, and final cursor integration remain unimplemented and outside this audit.
