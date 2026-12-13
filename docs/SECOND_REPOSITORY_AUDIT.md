# TREMORSHIELD Second Repository Audit

Audit date: 2026-12-13
Scope: implementation through ML training and prediction. No Adaptive Kalman Filter, EMA, ICS, cursor stabilization, or desktop integration work was performed.

## Overall result

**Readiness: NOT READY** for the Adaptive Kalman Filter or desktop phase under the supplied acceptance criteria.

Substantial remediation code is now present: idle reconstruction accepts explicit paths and timestamp units; the generator and windowing/trainer CLIs use safer output handling; ML preflight checks participant overlap, labels, features, and leakage; the trainer can serialize fitted pipelines; a hard-label prediction script exists; collector validation and admin token handling were hardened; schema and run-documentation files were added. The prior remediation report records successful focused fixture checks and a full synthetic-generation run in the prior workspace.

The raw collection and cleaned dataset are absent. Several window-feature CSVs are present and show four labels, but no trusted source/run manifest establishes them as canonical. `data/processed` CSVs and saved model result artifacts still show the older five-class task. The owner-provided Random Forest `.joblib` is present locally at the requested path, but ignored by Git and missing an adjacent training-run manifest. Its integrity, loading, model type, preprocessing, labels, feature count/order, and one current-format fixture prediction are verified below. Its training data, run hash, and four-class metric provenance remain unverified. The full pipeline and current four-class performance therefore cannot be reproduced from verified canonical data now. The final context mapping remains a project-owner decision.

No Python command was initially discoverable on PATH. At the user's direction, an isolated `05_ML_MODELS/.venv` was created and dependencies were installed from the updated ML requirements. The model was loaded and a current-feature fixture prediction was run there. Broader project tests and full pipeline evaluation remain blocked by missing datasets. Prior test results below are clearly identified as **recorded in the preceding remediation report**, not rerun in this audit. No fresh performance metrics are claimed.

## Changes detected since the first audit

Git was clean before this audit (`main...origin/main`). Recent commits include `2aa56a7` (remediation code, tests, schemas, docs, and three supplied model files), `5cfde17` (documentation says Random Forest was uploaded), and `6fb0686` (adds `05_ML_MODELS/models/random_forest/random_forest.joblib` to `.gitignore`). The owner-supplied RF file is now present locally but remains ignored and untracked; the earlier inventory did not see it. The three smaller KNN/Logistic/SVM binaries and metadata also exist.

Added/updated since first audit also include `tests/test_data_ml_contracts.py`, `scripts/predict_from_windows.py`, `docs/DATA_AND_ML_SCHEMA_CONTRACT.md`, `docs/LOCAL_DATASET_MANIFEST.md`, and `docs/ML_PHASE_REMEDIATION_REPORT.md`.

### Newly detected inconsistencies

1. **Dataset availability docs were stale.** The prior local manifest records a cleaned CSV and a prior full run, but `03_SYNTHETIC_TREMOR_GENERATION/data/` and that file are absent now. The manifest has been corrected to identify historical workspace metadata, not a current file.
2. **Random Forest artifact docs were stale.** The prior audit found the binary absent then. The owner has since supplied it at the exact ignored path. Its integrity and model interface have now been inspected; documentation now reflects local presence, Git exclusion, and unverified provenance.
3. **`PROJECT_STRUCTURE.md` described a nonexistent `05_ML_MODALS` folder and obsolete data layout.** Rewritten to reflect the current inventory and link current reports.
4. **Run manifests may silently lose the Git revision in this sandbox.** Plain `git` reports dubious repository ownership here, while the audit command works with a repository-scoped forward-slash `safe.directory` value. The pipeline and training manifest code previously caught this failure and recorded null source revision/dirty status. Both now pass `REPO_ROOT.as_posix()` to Git. A backslash-valued safe-directory argument was tested and failed; the forward-slash command passed. Python manifest execution could not be rerun.

## Current evidence and limitations

### Data and cleaning

- `Test-Path 03_SYNTHETIC_TREMOR_GENERATION/data/all_participants_cleaned.csv` → `False`; the directory is absent. `02_DATA_CLEANING/data` contains only `.gitkeep`.
- `Test-Path 05_ML_MODELS/data/windows/train_ml_features.csv` → `False`; the trainer's conventional train file is absent. Other window feature CSVs exist (see the ML inventory below), but are not accepted as canonical because their source hashes, split lineage, and generation configuration are unverified.
- No raw collection CSVs are present. Therefore provenance, actual collector-to-cleaner schema agreement, real cleaning row-removal counts, repeatability, duplicate examples, participant/task counts, and preservation of original raw files cannot be rechecked.
- The cleaner still assigns pseudonyms from sorted filenames on each invocation. Adding/removing a participant file can renumber IDs. A secure stable mapping is unresolved.
- Source inspection shows the cleaner uses full-row `drop_duplicates()`, not coordinate-only deduplication, and prints removed counts. It sorts by session/trial/timestamp and drops missing essential fields, nonfinite core time/coordinate/screen values, invalid screen dimensions and out-of-bounds coordinates. There is no real input on which to verify those rules or duplicate behavior. No synthetic data was substituted for missing participant data.
- `docs/LOCAL_DATASET_MANIFEST.md` now accurately says its size/hash/counts were recorded during the prior workspace state and that the file is absent in this checkout. These metadata are not revalidated measurements for the current filesystem.

### Paths and timestamp handling

- `add_idle_rows.py` now has `--input`/`--output`, rejects identical paths and existing outputs, and preserves the source timestamp unit. `run_pipeline.py` passes resolved paths to the idle script; relative CLI paths are resolved from the repository; output folders refuse nonempty reuse. The prior remediation report records successful seconds/milliseconds fixture checks and a full pipeline from a different CWD.
- Those runtime results were not repeated in this audit because Python and the source file are now unavailable. Current code inspection confirms argument propagation.
- `windowing.add_elapsed_seconds()` still guesses timestamp scale from median positive intervals (`>1` treated as milliseconds). Idle reconstruction has a timestamp/elapsed relationship check, but no schema-enforced declared unit exists and real inputs are absent. Therefore timestamps are **partially addressed**, not a resolved, explicit cross-stage time contract.
- Cleaner pseudonym stability and data lineage remain unresolved. The previous successful generator run is historical evidence and cannot make the current checkout reproducible without the missing input.

### Four-class mapping and ML

#### Owner-provided Random Forest disposition: **REQUIRES ADAPTATION**

The model itself is technically compatible with the current 46-feature/four-output inference contract: it loaded in the artifact-matching environment, its feature order matches the current extractor, its four class labels match the current four-label names, and a feature row from the current extractor produced an in-class prediction. The project prediction CLI still requires a sibling `run_manifest.json`, which is not present beside this supplied model. Training provenance and evaluation lineage are also unverified, so this classification does **not** approve it as a scientifically validated production model. Add/verify its provenance and an appropriate manifest before using it through the repo CLI.

- The collector uses nine source task names. Current windowing maps those into the four provisional labels: navigation, clicking, dragging, idle. `target_selection` and `precision` are grouped into clicking; idle is a class. The trainer asserts exactly those four labels. Metadata also lists four labels.
- Owner approval remains required for the scientific target semantics. Historical result CSVs include a fifth `target_selection` category, so their scores are not current four-class results.
- Current trainer source accepts explicit train/test paths and output directory; rejects participant overlap, absent four-label classes, empty data, mismatched numeric feature schemas and forbidden target/provenance columns; imputes missing numeric values; sets reproducibility parameters; saves per-class reports/confusion matrices, fitted pipelines, and a run manifest. A separate prediction script loads a model and sibling manifest, selects manifest feature order and emits hard labels. The preceding report records fixture smoke checks, including eight-row RF in-memory/reloaded prediction parity.
- Feature tables are present, but their roles/provenance conflict: `data/windows/train_clean_ml_features.csv` (31,739 rows) and `train_tremor_ml_features.csv` (72,039 rows) each show four labels; `data/windows/test_ml_features.csv` (28,404 rows) shows four labels. Their source hashes/configuration/canonical status are not established; `test_tremor_ml_features.csv` is empty. In contrast, `data/processed/train_ml_features.csv` (103,778 rows) and `test_ml_features.csv` (28,404 rows) show five labels. No full current-data training run with traceable canonical inputs was produced. The owner-provided RF artifact is present locally and ignored by Git. KNN/Logistic/SVM supplied binaries were not deserialized in this audit.
- The RF binary loaded successfully under Python 3.12.14, NumPy 2.4.6, scikit-learn 1.6.1, and joblib 1.6.0 with no warnings. Its exact size is 219,421,010 bytes (about 209.1 MiB); SHA-256 is `493efeb421e786e3c6900f6aebbcf25e0c971a0ec3e12f2e5754a2a03b07ad377`. The hash was recorded before loading and the model file was not modified.
- That SHA-256 is a stable identity checksum for this local artifact; no trusted source checksum was supplied for authenticity comparison. A post-inspection hash matched the recorded value.
- Loaded type is `sklearn.pipeline.Pipeline`: `SimpleImputer(strategy='median')` then `RandomForestClassifier`. Pipeline/classifier feature count is 46. Model classes are `clicking`, `dragging`, `idle`, `navigation`, matching the **current four-class** vocabulary rather than the historical five-class vocabulary.
- All 46 names and their order match `feature_columns.json`, the pipeline's `feature_names_in_`, and the ordered keys emitted by current `windowing.extract_window_features()`. RF parameters inspected: 300 trees, `max_depth=None`, split 2, leaf 1, `class_weight='balanced_subsample'`, seed 42; these match the current trainer's RF configuration. A one-row fixture generated by the current feature extractor passed through `model.predict()` and returned `navigation`, a valid class, without warnings. This verifies load and feature interface only; it is not an evaluation result.
- `predict_from_windows.py` requires `run_manifest.json` adjacent to the model. That file is absent from the supplied model folder, so the project's prediction CLI cannot use this artifact as-is. Direct pipeline prediction works. Training dataset provenance, data hash, original run configuration/evaluation, and the link between this binary and the supplied metadata remain unverified.
- The supplied binary is ignored by Git. Its recorded SHA-256 (`493efeb421e786e3c6900f6aebbcf25e0c971a0ec3e12f2e5754a2a03b07ad377`) is an identity checksum for this local file; there is no trusted upstream checksum/signature or training provenance. Keep large binaries out of Git. Before use, bind the exact checksum to a verified model manifest containing artifact version, source/training-data hashes, code revision, class mapping, feature schema/order, dependencies, parameters, and evaluation; add the required sibling `run_manifest.json` and verify the CLI round trip. Do not overwrite or commit this owner-provided artifact.
- There are no fresh canonical four-class accuracy, balanced accuracy, precision/recall, macro/per-class F1, support, or confusion-matrix results. Do not use the historical five-class RF accuracy 0.7651 / balanced accuracy 0.7304 / macro F1 0.7305 as current evidence.
- No model probabilities/calibration, confidence policy, fallback behavior, or target desktop latency is established. These remain owner/target-machine decisions.

#### Five-class saved evaluation inventory and disposition

The current four-class vocabulary is **Navigation, Clicking, Dragging, Idle** (`navigation`, `clicking`, `dragging`, `idle` in code); `precision` and `target_selection` map to `clicking`. The following saved artifacts contain the old fifth class `target_selection`, and their existing results are **HISTORICAL — FIVE-CLASS; NOT CURRENT FOUR-CLASS PERFORMANCE**:

- Feature CSVs: `data/processed/train_ml_features.csv` (103,778 rows) and `data/processed/test_ml_features.csv` (28,404 rows). Both have labels `navigation`, `clicking`, `dragging`, `target_selection`, `idle`.
- Prediction CSVs (each 28,404 rows; both actual and predicted outputs use the five-label vocabulary): `models/random_forest/results/random_forest_task_predictions.csv`; `models/knn/results/knn_task_predictions.csv`; `models/logistic_regression/results/linear_regression_logistic_task_predictions.csv`; `models/svm/results/svm_task_predictions.csv`.
- Aggregate metric CSVs: `models/random_forest/results/random_forest_task_metrics.csv`; `models/knn/results/knn_task_metrics.csv`; `models/logistic_regression/results/linear_regression_logistic_task_metrics.csv`; `models/svm/results/svm_task_metrics.csv`. These belong to the same legacy five-class outputs; they must not be mathematically converted or presented as current four-class metrics.
- Confusion-matrix images: `models/random_forest/results/random_forest_confusion_matrix.png`; `models/knn/results/knn_confusion_matrix.png`; `models/logistic_regression/results/linear_regression_logistic_confusion_matrix.png`; `models/svm/results/svm_confusion_matrix.png`. Each displays five classes including `target_selection`.
- Comparison outputs: `comparison/results/task_distribution_train_test.csv` and `comparison/results/task_distribution.png` display five labels; `comparison/results/all_models_task_classification_summary.csv` compares the legacy five-class model runs and is historical.
- Run-associated feature-importance outputs: `models/random_forest/results/random_forest_feature_importance.csv` / `.png` and `models/logistic_regression/results/linear_regression_logistic_feature_importance.csv` / `.png`. These do not themselves list five class axes, but belong to legacy five-class run outputs and must be labeled historical pending regeneration with the current run.
- Notebook `experiments/TremorShield (1).ipynb` has saved outputs for four labels (both code cells show 103,778 train and 28,404 test rows). It does not display `target_selection` in the inspected outputs, but the notebook repeats the old table dimensions and has no verified canonical-data/run lineage; treat its saved evaluation as **UNVERIFIED/HISTORICAL**, not current evidence. Its outputs need a reproducible rerun or explicit historical labeling.

Four-label CSVs under `data/windows` are evidence of four-label content only, not verified canonical provenance: train clean/tremor files have 31,739/72,039 rows, the test feature file has 28,404 rows, and `test_tremor_ml_features.csv` has zero rows. Until source dataset hashes, split lineage, and generation configuration are supplied, regeneration of current evaluation outputs is **BLOCKED**. Preserve all old artifacts. Do not overwrite or delete them, and do not derive four-class metrics by regrouping old five-class scores.

#### Model storage / offline desktop packaging target

Recommended lifecycle: store source code and small manifests/metadata in GitHub; store large model binaries during development in a controlled, versioned external artifact store, referenced by immutable version and checksum; bundle the approved model pack inside the eventual Windows desktop installer so prediction works offline and does not require a network download. The external store is not selected or configured, and installer packaging/offline loading is not implemented or tested. Before handover, verify the manifest/checksum, provenance, license, expected feature schema and four labels, safe local model loading, offline prediction, and version upgrade/rollback behavior. Treat this as a future acceptance requirement, not completed functionality.

Current ML phase acceptance requires a manifest-backed canonical four-class train/test dataset and fresh evaluation of **Random Forest, KNN, Logistic Regression, and SVM**. For each classifier, verify the labels/order are exactly four (Navigation, Clicking, Dragging, Idle), all classes have test support, confusion matrices are 4×4 with matching labels, per-class precision/recall/F1/support and aggregate metrics come from the fresh run, and prediction CSVs, graphs, classification reports, feature importance where applicable, and comparison tables use the same four-class mapping. Record run/data hashes and versions; label legacy artifacts historical; retain them unchanged. No historical metric conversion is accepted.

### Collector security

- Source now uses server-generated UUID folder names, finite/range/type checks for events, task/event/button allowlists, event/message/session limits, nondecreasing timestamps, no default admin token, constant-time comparison and a custom admin header; download names are constrained to a basename and a data-root resolved path. Prior remediation records direct checks with temporary paths and a fake WebSocket.
- No live browser/deployment test was run, and no Python route tests were rerun in this environment. `session_uuid` is a bearer capability: possession allows a WebSocket connection; no separate participant authentication/session ownership mechanism was found. The endpoint also does not reject a reconnect solely because `sess.finished` is already true. Concurrent connections, repeated finish/task save, ZIP lifecycle, production HTTPS/rate-limiting and resource cleanup remain unverified. Treat protections as materially improved, but not a complete deployment security review.
- `user_id` is no longer used in storage paths, which addresses traversal there; it remains submitted into CSV/email content. Data minimization, consent, retention and email policy still require owner approval.

### Documentation and project state

- README, schema contract, and remediation report distinguish planned later-phase work from current source. Some model README claims and `PROJECT_STRUCTURE.md` were stale; corrected in this audit. Later-phase directories remain scaffolds/static preview only.
- Requirements remain separate per phase, with no unified tested lockfile. The isolated ML venv now uses the artifact's recorded NumPy/scikit-learn versions; other phases were not installed or tested.
- `docs/ML_PHASE_REMEDIATION_REPORT.md` remains useful as a record of the preceding runtime checks, but its statement that the local cleaned CSV was available describes that prior workspace state only. This report supersedes it for current artifact inventory/readiness.

## Regression tests and actions performed in this audit

- Inspected current tracked file inventory, Git status/log/stat for recent commits, prior audit/checklist, remediation report, schema contract, local data manifest, test source, ML trainer/prediction code, pipeline/idle scripts, cleaner, collector, and relevant phase READMEs.
- Confirmed the tree was clean before audit edits; cleaned input and current feature CSV paths are absent; the exact RF artifact exists locally, is ignored/untracked, and its size/hash were recorded. Three other model files and JSON metadata are present.
- Confirmed plain Git provenance calls and a backslash-valued safe-directory setting fail under this repository ownership context; the repository-scoped forward-slash safe-directory command returns the current revision. Updated the pipeline and trainer to pass `Path.as_posix()`.
- Corrected stale dataset/model inventory claims in `LOCAL_DATASET_MANIFEST.md`, ML model READMEs, root README, and `PROJECT_STRUCTURE.md`.
- `git diff --check` passed. The isolated venv loaded the exact RF binary, checked type/steps/parameters/features/classes, and predicted one fixture row using features generated by current windowing code. This was a schema/interface smoke test, not performance validation.
- `05_ML_MODELS/.venv/Scripts/python.exe -m pip check` → `No broken requirements found.` Installed versions: Python 3.12.14, NumPy 2.4.6, scikit-learn 1.6.1, joblib 1.6.0.
- Broader Python syntax/import suite, unit tests, dataset loading, full pipeline, full training/evaluation, and live collector checks were **not rerun**. The required datasets are absent; this audit focused on the owner-provided model.
- The preceding report records 3 unit tests passing, 33 Python files AST-parsed, synthetic pipeline and fixtures passing, and an interrupted full-data training attempt. Those are prior-run records, not tests rerun now.

## Checklist status register

The master fix list is [PRE_NEXT_PHASE_FIX_LIST.md](PRE_NEXT_PHASE_FIX_LIST.md). Each item is assigned exactly one requested status below. “Fixed and verified” relies on current source inspection plus the specific test evidence recorded in the preceding remediation report; the test was not rerun in this audit unless stated above. The register now covers 45 checklist items.

| # | Checklist item | Status | Current evidence / remaining work |
|---:|---|---|---|
| 1 | Canonical raw data, provenance and manifest | BLOCKED – MISSING DATA OR ENVIRONMENT | Raw CSVs absent; local cleaned CSV absent; prior manifest lacks source/consent/version. |
| 2 | Run cleaner and record row counts/hashes | BLOCKED – MISSING DATA OR ENVIRONMENT | Cleaner input folder has no raw CSVs; actual counts cannot be computed. |
| 3 | Collector-to-cleaner schema reconciliation | BLOCKED – MISSING DATA OR ENVIRONMENT | Code contracts can be read, but no real collector export to compare. |
| 4 | Stable pseudonyms as participants change | NOT FIXED | Cleaner still numbers sorted files; adding/removing a file changes IDs. |
| 5 | Idle reconstruction honors input/output and preserves source | FIXED AND VERIFIED | Current CLI/caller propagation inspected; prior seconds/ms temp fixtures and source-preservation test recorded as passing. |
| 6 | Paths independent of CWD | FIXED AND VERIFIED | Pipeline, idle, windowing, and trainer use resolved/explicit paths; prior unrelated-CWD pipeline/test evidence recorded. Manifest Git lookup was additionally hardened in this audit; Python rerun blocked. |
| 7 | Canonical four-label window dataset | DECISION REQUIRED | Four-label mapping implemented, but owner approval and canonical input files are missing. |
| 8 | Fresh current four-class model metrics | BLOCKED – MISSING DATA OR ENVIRONMENT | Four-label window tables exist but canonical provenance is unverified; processed tables and all four prediction sets remain five-class. No model fixture prediction is a performance evaluation. |
| 9 | Final task/context mapping and idle class | DECISION REQUIRED | Current mapping remains explicitly provisional. |
| 10 | Versioned schema at every stage | PARTIALLY FIXED | Documentation contract added; CSV schema version is not embedded and raw-to-cleaned schema is unverified. |
| 11 | Explicit timestamp units | PARTIALLY FIXED | Idle reconstruction supports seconds/ms; windowing still infers unit heuristically and there is no embedded declaration. |
| 12 | Duplicate policy verified on real data | BLOCKED – MISSING DATA OR ENVIRONMENT | Full-row exact dedup is visible and preserves repeated coordinates with different rows; no dataset exists to quantify/approve observed duplicate cases. |
| 13 | Invalid-value and outlier policy | PARTIALLY FIXED | Existing essential/finite/bounds filtering is documented; no agreed thresholds for outliers, impossible motion, or long gaps and no raw data counts. |
| 14 | Synthetic vs observed data distinction | FIXED AND VERIFIED | Source marks synthetic condition and idle generated rows; prior full pipeline and preservation checks recorded. |
| 15 | Train/test participant separation | FIXED AND VERIFIED | Trainer preflight rejects participant overlap; prior smoke test recorded. No current full data files to inspect. |
| 16 | Overlap handling/evaluation independence | PARTIALLY FIXED | Window overlap and participant grouping documented/test fixture recorded; no participant-level uncertainty analysis. |
| 17 | Target/provenance leakage checks | FIXED AND VERIFIED | Trainer excludes specified metadata and checks features; previous smoke evidence recorded. |
| 18 | Explicit trainer paths and validation | FIXED AND VERIFIED | Required train/test arguments, output protection, label/schema checks present; prior fixture run recorded. |
| 19 | Run protocol/provenance manifest | PARTIALLY FIXED | Manifest implementation and prior helper smoke documented; missing current input and source lineage. Git safe-directory handling corrected here but not runtime-tested through Python. |
| 20 | Persist fitted pipeline/model | PARTIALLY FIXED | Trainer saves pipelines; the supplied RF now loads, but source run/input hash/evaluation provenance is missing and no canonical model was trained in this checkout. |
| 21 | Standalone load/predict round trip | PARTIALLY FIXED | Current extractor's 46-feature fixture predicted successfully through the loaded model. Project predictor requires a sibling run manifest, absent for this artifact; no full CLI round trip was run. |
| 22 | Clear classifier naming | FIXED AND VERIFIED | Current trainer uses “Logistic Regression”; old historical filenames/metadata retain old name. |
| 23 | Per-class evaluation artifacts | PARTIALLY FIXED | Trainer writes per-class report/confusion data; prior smoke tested; no fresh canonical full-data results. |
| 24 | Probability/confidence/fallback contract | DECISION REQUIRED | Current predictor gives hard labels only; probability/ICS/fallback behavior needs owner decision. |
| 25 | Inference latency and window contract | DECISION REQUIRED | No target desktop/hardware latency bound or measurement. |
| 26 | Collection ID path traversal | FIXED AND VERIFIED | Server-generated UUID paths inspected; prior traversal check recorded. User ID remains content requiring privacy policy. |
| 27 | Admin default secret and auth | FIXED AND VERIFIED | No default token; fail-closed configuration and constant-time comparison visible; prior direct route tests recorded. |
| 28 | WebSocket validation, limits, ownership | PARTIALLY FIXED | Validation and limits present; prior fake-socket checks recorded. Session UUID is bearer access, no separate ownership auth; no live/browser tests. |
| 29 | Lifecycle/concurrency/overwrite tests | NOT FIXED | Full lifecycle, parallel clients and multi-process behavior not tested; finished sessions can reconnect based on source inspection. |
| 30 | Consent, retention and transfer policy | DECISION REQUIRED | No data-owner policy supplied. |
| 31 | Phase status accuracy across docs | PARTIALLY FIXED | Root README and `PROJECT_STRUCTURE.md` corrected; some detailed module/experiment docs remain historical and need a full consistency pass. |
| 32 | Implemented versus planned architecture | FIXED AND VERIFIED | Root README and schema/report state explicitly that filtering/desktop are not implemented; source inventory confirms no code there. |
| 33 | Unified tested environment/dependency lock | NOT FIXED | Per-phase requirements remain; no unified lock/constraints verified. |
| 34 | Generated artifact provenance/inventory | PARTIALLY FIXED | Cleaned input absent; window CSVs exist but lack trusted source/run lineage; legacy five-class results are inventoried; RF binary has no adjacent run manifest. |
| 35 | Archive and cleanup decision | PARTIALLY FIXED | No files were removed; historical outputs were preserved. No complete archival/provenance index exists. |
| 36 | Model/data licensing review | DECISION REQUIRED | Redistribution and packaging rights for participant and RobustPDX data are not established. |
| 37 | Python environment available and recorded | PARTIALLY FIXED | Created `05_ML_MODELS/.venv`; installed artifact-matching NumPy/scikit-learn and ML requirements. No unified cross-phase lock exists. |
| 38 | Non-destructive test suite rerun | PARTIALLY FIXED | RF load and one current-feature fixture prediction passed. Full suite was not rerun; data-dependent tests remain blocked. |
| 39 | Fresh end-to-end current-data pipeline | BLOCKED – MISSING DATA OR ENVIRONMENT | Cleaned input absent; current pipeline cannot run in this checkout. |
| 40 | ML phase acceptance gates met | NOT FIXED | Missing dataset provenance/fresh metrics, RF run manifest, and owner decisions prevent acceptance. |
| 41 | Stable desktop/inference interface definition | PARTIALLY FIXED | Schema and hard-label prediction described; confidence, safe fallback, timing and runtime interface remain open. |
| 42 | Start future stabilization/desktop only after gates | NOT APPLICABLE | Future phase work is explicitly out of scope and was not started. |
| 43 | Mark legacy five-class results historical and regenerate a consistent four-class evaluation suite | BLOCKED – MISSING DATA OR ENVIRONMENT | Five-class processed tables, four model prediction/metric sets, four confusion images, and comparison distribution/summary are identified above. Four-label window files/notebook outputs lack canonical provenance. Need verified canonical data before rerunning RF, KNN, Logistic Regression, and SVM and validating every output. |
| 44 | Define verified model artifact storage and offline desktop model-pack delivery | PARTIALLY FIXED | The target split (GitHub for code/metadata, external versioned storage for large development artifacts, local model bundle in the eventual Windows installer) is recorded above. The artifact store is not selected/configured; RF provenance/manifest and installer checksum, offline inference, licensing, and version-update checks remain outstanding. |
| 45 | Verify the owner-provided RF checksum, training provenance, and prediction manifest | PARTIALLY FIXED | Local artifact size/hash/type/features/classes and fixture prediction are verified; no trusted upstream checksum/source lineage or sibling `run_manifest.json` is present. Preserve the binary and complete provenance/manifest verification before using it as a released model. |

## Files changed during this second audit

- `03_SYNTHETIC_TREMOR_GENERATION/scripts/run_pipeline.py` — repository-scoped safe-directory option for manifest Git commands.
- `05_ML_MODELS/scripts/train_all_4_models_task_classification.py` — same manifest Git provenance correction.
- `docs/LOCAL_DATASET_MANIFEST.md` — now labels the data facts as prior-workspace metadata and records current absence.
- `docs/ML_PHASE_REMEDIATION_REPORT.md` — marked as the historical execution record and corrected current artifact claims.
- `docs/DATA_AND_ML_SCHEMA_CONTRACT.md` — timestamp statement now reflects the cleaned file's current absence.
- `05_ML_MODELS/models/README.md`, `05_ML_MODELS/models/random_forest/README.md`, `05_ML_MODELS/README.md`, `05_ML_MODELS/data/windows/README.md` — corrected absent dataset/RF binary and obsolete folder claims.
- `PROJECT_STRUCTURE.md` and `README.md` — corrected current inventory/status and report links.
- `05_ML_MODELS/requirements.txt` — pins NumPy/scikit-learn to the model's recorded versions and retains the ML/runtime dependencies; `.venv` was created under the ML phase and is ignored there.
- `docs/SECOND_REPOSITORY_AUDIT.md` and `docs/PRE_NEXT_PHASE_FIX_LIST.md` — current evidence/status tracking.

No datasets, historical model results, notebooks, or binaries were deleted. No new data or metrics were created.

## Remaining owner decisions and prerequisites

1. Supply raw collection files or an auditable source package, consent/privacy policy, source version/date, and cleaning lineage; re-establish the canonical cleaned input locally.
2. Approve the four-class semantics, specifically `precision`/`target_selection` grouped with clicking and idle as a separate class.
3. Decide secure stable participant pseudonym handling without putting an identity mapping in Git.
4. Reconcile collector and cleaner schemas against actual exported raw files and run cleaning with row/hash accounting.
5. Regenerate canonical train/test windows and train/evaluate a current four-class model; review per-class support and metrics.
   - First establish source hashes, split lineage and window-generation configuration for canonical data. Then regenerate fresh results for Random Forest, KNN, Logistic Regression and SVM in a new run directory; verify all reports, prediction CSVs, 4×4 confusion matrices, plots and comparison tables show only Navigation/Clicking/Dragging/Idle. Mark legacy outputs historical and preserve them. Do not convert historical metrics.
6. Attach verified training provenance (data hash, class mapping, feature extraction version, evaluation results) to the owner-supplied RF artifact. Add or supply a sibling run manifest that the project prediction CLI requires, then test that exact CLI path against the artifact.
   - Retain source code and small model metadata/manifests in GitHub; keep large versioned model binaries in external artifact storage during development. Bundle the approved model and metadata locally with the eventual Windows installer for offline inference. Verify checksums, license, schema compatibility, offline loading/prediction, and upgrade/rollback behavior before release.
7. Decide hard-label versus probability/confidence behavior, uncertainty fallback, and target desktop latency/window timing.
8. Complete browser/session/concurrency/deployment security checks and document HTTPS/rate limiting, retention, email transfer and dataset licensing.

## Final readiness classification

**NOT READY.** The supplied RF artifact is loadable and interface-compatible with the current four-class feature schema, but its verified provenance and required adjacent run manifest are missing. Raw and cleaned datasets are absent; canonical train/test window data and split lineage are not established. Existing evaluation artifacts still include five-class outputs. Full fresh evaluation of Random Forest, KNN, Logistic Regression, and SVM across all output types is blocked until canonical data are supplied and verified. External model storage, eventual offline installer packaging, and broader tests/security/privacy/dependency handoff remain unverified. Preserve historical results and do not treat them as current performance. Phase 06/07 implementation remains out of scope until all ML acceptance gates are genuinely satisfied.
