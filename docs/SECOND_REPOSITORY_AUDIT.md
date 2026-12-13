# TREMORSHIELD Second Repository Audit

Audit date: 2026-12-13
Scope: implementation through ML training and prediction. No Adaptive Kalman Filter, EMA, ICS, cursor stabilization, or desktop integration work was performed.

## Overall result

**Readiness: NOT READY** for the Adaptive Kalman Filter or desktop phase under the supplied acceptance criteria.

Substantial remediation code is now present: idle reconstruction accepts explicit paths and timestamp units; the generator and windowing/trainer CLIs use safer output handling; ML preflight checks participant overlap, labels, features, and leakage; the trainer can serialize fitted pipelines; a hard-label prediction script exists; collector validation and admin token handling were hardened; schema and run-documentation files were added. The prior remediation report records successful focused fixture checks and a full synthetic-generation run in the prior workspace.

**Independent final verification of current checkout (2026-12-13): NOT READY.** The branch is `main`, HEAD equals `origin/main` at `5e2c30d46c57e8570e1db4e1fce1c4724efdb8f1` (`made all consistent,checked dataset schema,entire pipeline till ml`), and the tracked working tree is clean. However, the current filesystem does not contain the imported ZIP/archive directory, the cleaned candidate CSV, or the claimed condition-separated generated-window run directory/manifest. Earlier addenda below preserve evidence from a prior workspace state; they are not proof those ignored files are present in this checkout. Some older flat four-label window candidate CSVs remain, but they do not have accepted canonical lineage. Four supplied model files load and predict a single test-row fixture, but none has the required sibling `run_manifest.json`; the actual prediction CLI therefore fails for all four. Five-class result artifacts remain. The latest four-class summary and graph are screenshot-derived/unlinked and labeled “Latest Fresh Evaluation — No Retraining”; they are not accepted as current performance. The owner-approved four-class mapping is verified from the conversation and current code/tests.

The isolated `05_ML_MODELS/.venv` is available with pinned ML requirements. All four supplied model pipelines load and predict a valid class for a current 46-feature row. Four screenshots are described in prior documentation, but their referenced `C:\Users\HP\Pictures\Screenshots\` files are not part of this checkout and no run manifest links screenshot/model/data/code/metrics. Screenshot-transcribed values are not treated as fresh evaluation evidence.

## Changes detected since the first audit

Git was clean before this audit (`main...origin/main`). Recent commits include `2aa56a7` (remediation code, tests, schemas, docs, and three supplied model files), `5cfde17` (documentation says Random Forest was uploaded), and `6fb0686` (adds `05_ML_MODELS/models/random_forest/random_forest.joblib` to `.gitignore`). The owner-supplied RF file is now present locally but remains ignored and untracked; the earlier inventory did not see it. The three smaller KNN/Logistic/SVM binaries and metadata also exist.

Added/updated since first audit also include `tests/test_data_ml_contracts.py`, `scripts/predict_from_windows.py`, `docs/DATA_AND_ML_SCHEMA_CONTRACT.md`, `docs/LOCAL_DATASET_MANIFEST.md`, and `docs/ML_PHASE_REMEDIATION_REPORT.md`.

### Newly detected inconsistencies

1. **Dataset availability docs were stale.** The supplied ZIP and members have been imported under `01_DATA_COLLECTION/data/imported_combined/`; it is cleaned combined evidence, not original raw data. The core source-observation rows match the local cleaned candidate, but original collection provenance and consent remain unverified.
2. **Random Forest artifact docs were stale.** The prior audit found the binary absent then. The owner has since supplied it at the exact ignored path. Its integrity and model interface have now been inspected; documentation now reflects local presence, Git exclusion, and unverified provenance.
3. **`PROJECT_STRUCTURE.md` described a nonexistent `05_ML_MODALS` folder and obsolete data layout.** Rewritten to reflect the current inventory and link current reports.
4. **Run manifests may silently lose the Git revision in this sandbox.** Plain `git` reports dubious repository ownership here, while the audit command works with a repository-scoped forward-slash `safe.directory` value. The pipeline and training manifest code previously caught this failure and recorded null source revision/dirty status. Both now pass `REPO_ROOT.as_posix()` to Git. A backslash-valued safe-directory argument was tested and failed; the forward-slash command passed. The updated manifest logic was exercised by a successful full pipeline run; its generated `pipeline_manifest.json` recorded the declared seconds unit and source/input row counts.

## Current evidence and limitations

### Data and cleaning

- **Current paths:** `Test-Path 01_DATA_COLLECTION/data/imported_combined` → false; `Test-Path 02_DATA_CLEANING/data/raw` → false; `Test-Path 03_SYNTHETIC_TREMOR_GENERATION/data/all_participants_cleaned.csv` → false. The `01_DATA_COLLECTION/data` and `03_SYNTHETIC_TREMOR_GENERATION/data` directories are absent. The ignored ZIP, extracted members, and cleaned candidate described in the prior import addendum are not in this current checkout.
- **Current window candidates (not canonical):** `data/windows/train_clean_ml_features.csv` (31,739 rows, 50 participants, `tremor_status=0`), `train_tremor_ml_features.csv` (72,039 rows, 53 participants, `tremor_status=1`), `test_clean_ml_features.csv` and `test_ml_features.csv` (28,404 rows, 13 participants; identical bytes/hash), and `test_tremor_ml_features.csv` (zero rows) are present. Each non-empty table has 56 columns and the four code labels. `train_window_index.csv` (103,778 rows, 12 columns) and `test_window_index.csv` (28,404 rows, 12 columns) are present; current participant intersection is zero (53/13). The conventional `data/windows/train_ml_features.csv` is absent. No generation manifest, condition-separated run directory, or verified source/split lineage is present in the current tree.
- The current processed CSVs are the old five-class feature tables: `data/processed/train_ml_features.csv` (103,778 rows; SHA-256 `ad59e7ae1ea103d7fbf8ee3137ceaebf21676a5ecb5e11e0aa04dd0e1006a133`) and `test_ml_features.csv` (28,404 rows; SHA-256 `a20837fd2bde869a23b5cefdb9c090a00f5fc39a58ef8c2d4dbc3763e56f13f7`). Labels include `target_selection` independently.
- No original per-participant raw collection CSVs are present. The prior archive inspection is historical evidence; archive provenance, consent, raw cleaning row-removal counts, and an actual collector-to-cleaner run cannot be reproduced from this checkout. `drag` is not an ML feature. The nullable Boolean fix is covered by a currently passing round-trip test, but no full real-data cleaner run is possible.
- The cleaner still assigns pseudonyms from sorted filenames on each invocation. Adding/removing a participant file can renumber IDs. A secure stable mapping is unresolved.
- Source inspection shows the cleaner uses full-row `drop_duplicates()`, not coordinate-only deduplication, and prints removed counts. It sorts by session/trial/timestamp and drops missing essential fields, nonfinite core time/coordinate/screen values, invalid screen dimensions and out-of-bounds coordinates. There is no real input on which to verify those rules or duplicate behavior. No synthetic data was substituted for missing participant data.
- `docs/LOCAL_DATASET_MANIFEST.md` contains prior-workspace measurements and archive details. In this independent checkout, its claims that the archive and cleaned candidate are currently present are stale; the corresponding paths are absent. Preserve those older hashes as historical identifiers, not current measurements.
- The combined ZIP summary says 66 source participant files were joined; only the 555,321-row master, a 66-row audit index, and a summary are actually in the archive. No per-participant raw CSVs are included.
- Archive task counts and the local cleaned candidate task counts match exactly. After pseudonym normalization and stable sorting, all 555,321 rows matched on the compared original observation fields. This is strong evidence of data identity, but does not prove collection/consent provenance or when the derived columns were made.
- The archive has 43 columns; the local cleaner candidate has 37. It includes `master_row_id`, `source_file`, and `*_original` / `*_recalculated` audit fields. The embedded summary says its combining script only concatenated files and did not calculate movement features; that does not establish how the supplied pre-existing derived columns were created.
- No direct names/emails appear in the reviewed fields; IDs and filenames are pseudonymous. Mouse trajectories remain sensitive behavioral data. The import folder is ignored by Git.

### Paths and timestamp handling

- `add_idle_rows.py` now has `--input`/`--output`, rejects identical paths and existing outputs, and preserves the source timestamp unit. `run_pipeline.py` passes resolved paths to the idle script; relative CLI paths are resolved from the repository; output folders refuse nonempty reuse. The prior remediation report records successful seconds/milliseconds fixture checks and a full pipeline from a different CWD.
- A fresh full-data candidate run succeeded from an unrelated CWD into a temporary output directory; the manifest recorded `timestamp_unit=seconds`. The source file remained unchanged.
- `windowing.add_elapsed_seconds()` and idle reconstruction require explicit seconds/milliseconds. The archive timestamps/elapsed values agree with seconds; original collection clock and source-unit history are not documented.
- Cleaner pseudonym stability and data lineage remain unresolved. A current local cleaned candidate allowed a full generation pass into a temporary output directory. Original raw input and provenance remain unavailable.

### Four-class mapping and ML

#### Owner-provided Random Forest disposition: **REQUIRES ADAPTATION**

The model itself is technically compatible with the current 46-feature/four-output inference contract: it loaded in the artifact-matching environment, its feature order matches the current extractor, its four class labels match the current four-label names, and a feature row from the current extractor produced an in-class prediction. The project prediction CLI still requires a sibling `run_manifest.json`, which is not present beside this supplied model. Training provenance and evaluation lineage are also unverified, so this classification does **not** approve it as a scientifically validated production model. Add/verify its provenance and an appropriate manifest before using it through the repo CLI.

- The collector uses nine source task names. Current windowing maps those into the four approved classes: Navigation, Clicking, Dragging, Idle. `target_selection` and `precision` are grouped into clicking; idle is a class. The trainer asserts exactly those four labels. Metadata also lists four labels.
- The project owner approved the target semantics in the current task. Historical result CSVs include a fifth `target_selection` category, so their scores are not current four-class results.
- Current trainer source accepts explicit train/test paths and output directory; rejects participant overlap, absent four-label classes, empty data, mismatched numeric feature schemas and forbidden target/provenance columns; imputes missing numeric values; sets reproducibility parameters; saves per-class reports/confusion matrices, fitted pipelines, and a run manifest. A separate prediction script loads a model and sibling manifest, selects manifest feature order and emits hard labels. Synthetic fixture smoke checks included in-memory/reloaded prediction parity; the current 18-test suite also covers timestamp, collector lifecycle, and artifact bundle contracts.
- The conventional `data/windows/train_ml_features.csv` (103,778 rows) and `test_ml_features.csv` (28,404 rows) are present, hash-recorded, contain the four approved classes as lowercase historical strings, and have disjoint participant sets (53 vs 13). Their source lineage and canonical approval remain unverified. Additional historical `train_clean`/`train_tremor` variants exist, and `test_tremor_ml_features.csv` is empty. `data/processed` files still contain the historical five-label set. No full current-data training run with traceable canonical inputs was produced.
- All four supplied model binaries loaded in the isolated Python 3.12.10, NumPy 2.4.6, scikit-learn 1.6.1, joblib 1.6.0 environment without warnings. Each exposed 46 features and the same four classes and returned a valid class for one row generated in the current feature order. The Random Forest file is 219,421,010 bytes; SHA-256 is `493efeb421e786e3c6900f6aebcf25e0c971a0ec3e12f2e5754a2a03b07ad377`. This is a compatibility check, not an accuracy or provenance check.
- That SHA-256 is a stable identity checksum for this local artifact; no trusted source checksum was supplied for authenticity comparison. A post-inspection hash matched the recorded value.
- Loaded type is `sklearn.pipeline.Pipeline`: `SimpleImputer(strategy='median')` then `RandomForestClassifier`. Pipeline/classifier feature count is 46. Model classes are `clicking`, `dragging`, `idle`, `navigation`, matching the **current four-class** vocabulary rather than the historical five-class vocabulary.
- All 46 names and their order match `feature_columns.json`, the pipeline's `feature_names_in_`, and the ordered keys emitted by current `windowing.extract_window_features()`. RF parameters inspected: 300 trees, `max_depth=None`, split 2, leaf 1, `class_weight='balanced_subsample'`, seed 42; these match the current trainer's RF configuration. A one-row fixture generated by the current feature extractor passed through `model.predict()` and returned `navigation`, a valid class, without warnings. This verifies load and feature interface only; it is not an evaluation result.
- `predict_from_windows.py` requires a genuine `run_manifest.json` adjacent to the model. It is absent from the supplied model folder, so the project CLI cannot use these artifacts as-is. Separate synthetic-fixture CLI smoke tests passed; do not fabricate a manifest for the supplied models. Training dataset provenance, data hash, original run configuration/evaluation, and the link between this binary and the supplied metadata remain unverified.
- The supplied binary is ignored by Git. Its recorded SHA-256 (`493efeb421e786e3c6900f6aebcf25e0c971a0ec3e12f2e5754a2a03b07ad377`) is an identity checksum for this local file; there is no trusted upstream checksum/signature or training provenance. Keep large binaries out of Git. Before use, bind the exact checksum to a verified model manifest containing artifact version, source/training-data hashes, code revision, class mapping, feature schema/order, dependencies, parameters, and evaluation; add the required sibling `run_manifest.json` and verify the CLI round trip. Do not overwrite or commit this owner-provided artifact.
- There are no fresh canonical four-class accuracy, balanced accuracy, precision/recall, macro/per-class F1, support, or confusion-matrix results. Do not use the historical five-class RF accuracy 0.7651 / balanced accuracy 0.7304 / macro F1 0.7305 as current evidence.
- No model probabilities/calibration, confidence policy, fallback behavior, or target desktop latency is established. These remain owner/target-machine decisions.

#### Supplied screenshot training evidence — historical and not independently reproducible

Screenshot files are unchanged in `C:\Users\HP\Pictures\Screenshots\`. The metric numbers below are copied exactly from the displayed summaries. All four clearly show four classes (`clicking`, `dragging`, `idle`, `navigation`) and test support totaling 28,404; this exactly matches the local four-class test feature label counts (10,631 / 3,461 / 3,025 / 11,287). Dataset/split identity is not displayed, so the matching support does not prove that these screenshots came from those feature files or the four supplied binaries.

| Screenshot | Model | Bytes | SHA-256 | Accuracy | Balanced acc. | Macro precision | Macro recall | Macro F1 | Weighted precision | Weighted recall | Weighted F1 | MCC | Cohen kappa |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `Screenshot 2026-12-13 004537.png` | Random Forest | 50,802 | `b3da4de7942d8567dfb98a6b861ed2699a31acec2ddc4ff43175a1ca6fd2dcb0` | 0.9418 | 0.9154 | 0.9547 | 0.9154 | 0.9310 | 0.9424 | 0.9418 | 0.9400 | 0.9138 | 0.9129 |
| `Screenshot 2026-12-13 004557.png` | KNN | 48,561 | `3204e9bc5354cfcfe5463b1e00042e298c325991a7ed3e3b94854086b97eb5bd` | 0.8006 | 0.7329 | 0.7632 | 0.7329 | 0.7361 | 0.7817 | 0.8006 | 0.7822 | 0.7047 | 0.6969 |
| `Screenshot 2026-12-13 004617.png` | Logistic Regression (screen says “Linear Regression (Logistic)”) | 48,934 | `c69892788dfb03012732be7557aa9e9dc65ff8e8b8b5f46e7996cd02fb7d95d0` | 0.9280 | 0.8937 | 0.9425 | 0.8937 | 0.9116 | 0.9287 | 0.9280 | 0.9249 | 0.8934 | 0.8919 |
| `Screenshot 2026-12-13 004509.png` | SVM | 50,858 | `b1472b1988545b2c33532c2095f0779ffd31e10bd2260b030a2640a6b3c9f616` | 0.9041 | 0.8354 | 0.9331 | 0.8354 | 0.8546 | 0.9092 | 0.9041 | 0.8913 | 0.8594 | 0.8540 |

Per-class classification reports shown in the screenshots:

| Class | Support | RF P/R/F1 | KNN P/R/F1 | Logistic P/R/F1 | SVM P/R/F1 |
| --- | ---: | --- | --- | --- | --- |
| clicking | 10,631 | 0.93 / 0.95 / 0.94 | 0.83 / 0.76 / 0.79 | 0.91 / 0.96 / 0.93 | 0.87 / 0.96 / 0.91 |
| dragging | 3,461 | 0.95 / 0.73 / 0.82 | 0.44 / 0.22 / 0.29 | 0.93 / 0.65 / 0.77 | 0.96 / 0.40 / 0.57 |
| idle | 3,025 | 1.00 / 1.00 / 1.00 | 1.00 / 0.98 / 0.99 | 1.00 / 1.00 / 1.00 | 0.99 / 1.00 / 1.00 |
| navigation | 11,287 | 0.94 / 0.98 / 0.96 | 0.78 / 0.97 / 0.87 | 0.93 / 0.97 / 0.95 | 0.90 / 0.98 / 0.94 |

No confusion matrix is visible. Training row count, feature count, exact dataset filename, split seed, training date, model hash, and run manifest are not shown. The screenshot filename date is not proof of training date. The displayed dragging recall is notably lower than other classes for every model (RF .73, KNN .22, Logistic .65, SVM .40). These are useful historical results, not proof of current performance and not a substitute for a provenance-backed rerun.

#### Supplied artifact verification matrix

All four local artifacts were re-hashed, loaded in the pinned ML venv without warnings, checked against the ordered 46-feature JSON and four class names, and predicted `navigation` for one row from the current local test feature table. This confirms basic interface compatibility only. There is no adjacent `run_manifest.json` for any artifact.

| Model | Local artifact | Bytes | SHA-256 | Pipeline steps / key parameters | Training linkage |
| --- | --- | ---: | --- | --- | --- |
| KNN | `05_ML_MODELS/models/knn/knn.joblib` | 39,023,248 | `3f66f4e4cd978a65212959e1c76d8ebbd2f020dd8c65da98f66ff3d56407a316` | Median imputer → KNeighbors, k=5, uniform, Euclidean (p=2) | Current script parameters match; actual training run/data not identified |
| Logistic Regression | `05_ML_MODELS/models/logistic_regression/linear_regression_(logistic).joblib` | 4,281 | `b8658d8a50b06ce79dab797e715d3e6067dee93d51140f39d4db19bb179fc06b` | Median imputer → LogisticRegression, C=1, balanced, lbfgs, max_iter=1000, seed=42 | Current script parameters match; actual training run/data not identified |
| Random Forest | `05_ML_MODELS/models/random_forest/random_forest.joblib` | 219,421,010 | `493efeb421e786e3c6900f6aebcf25e0c971a0ec3e12f2e5754a2a03b07ad377` | Median imputer → RF, 300 trees, balanced_subsample, seed=42 | Current script parameters match; actual training run/data not identified |
| SVM | `05_ML_MODELS/models/svm/svm.joblib` | 5,621 | `30148f432d990688ee2be892ef3a7dbe2523667b53ddfe44d1afb69090e87890` | Median imputer → StandardScaler → LinearSVC, C=.5, balanced, max_iter=5000, seed=42 | Current script parameters match; actual training run/data not identified |

Artifact-level status for each model: **found — yes; loads — yes; input interface compatible — yes; procedure visible in current code/parameters — yes; training dataset identified — no; screenshot evaluation evidence available — yes but not linked; provenance verified — no; fresh evaluation completed — no.** `training_metadata.json` reports 46 features, the same four classes, scikit-learn 1.6.1, NumPy 2.4.6, and Random Forest as selected by macro F1, but contains no data hash, source revision, split, or per-model run linkage. The checked-in per-model result CSVs remain the older five-class results and do not match the screenshot values. Do not infer these screenshots belong to these model files solely because labels/support/parameters align.

#### Five-class saved evaluation inventory and disposition

The current four-class vocabulary is **Navigation, Clicking, Dragging, Idle** (`navigation`, `clicking`, `dragging`, `idle` in code); `precision` and `target_selection` map to `clicking`. The following saved artifacts contain the old fifth class `target_selection`, and their existing results are **HISTORICAL — FIVE-CLASS; NOT CURRENT FOUR-CLASS PERFORMANCE**:

- Feature CSVs: `data/processed/train_ml_features.csv` (103,778 rows) and `data/processed/test_ml_features.csv` (28,404 rows). Both have labels `navigation`, `clicking`, `dragging`, `target_selection`, `idle`.
- Prediction CSVs (each 28,404 rows; both actual and predicted outputs use the five-label vocabulary): `models/random_forest/results/random_forest_task_predictions.csv`; `models/knn/results/knn_task_predictions.csv`; `models/logistic_regression/results/linear_regression_logistic_task_predictions.csv`; `models/svm/results/svm_task_predictions.csv`.
- Aggregate metric CSVs: `models/random_forest/results/random_forest_task_metrics.csv`; `models/knn/results/knn_task_metrics.csv`; `models/logistic_regression/results/linear_regression_logistic_task_metrics.csv`; `models/svm/results/svm_task_metrics.csv`. These belong to the same legacy five-class outputs; they must not be mathematically converted or presented as current four-class metrics.
- Confusion-matrix images: `models/random_forest/results/random_forest_confusion_matrix.png`; `models/knn/results/knn_confusion_matrix.png`; `models/logistic_regression/results/linear_regression_logistic_confusion_matrix.png`; `models/svm/results/svm_confusion_matrix.png`. Each displays five classes including `target_selection`.
- Comparison outputs: `comparison/results/task_distribution_train_test.csv` and `comparison/results/task_distribution.png` display five labels; `comparison/results/all_models_task_classification_summary.csv` compares the legacy five-class model runs and is historical.
- Run-associated feature-importance outputs: `models/random_forest/results/random_forest_feature_importance.csv` / `.png` and `models/logistic_regression/results/linear_regression_logistic_feature_importance.csv` / `.png`. These do not themselves list five class axes, but belong to legacy five-class run outputs and must be labeled historical pending regeneration with the current run.
- Notebook `experiments/TremorShield (1).ipynb` has saved outputs for four labels (both code cells show 103,778 train and 28,404 test rows). It does not display `target_selection` in the inspected outputs, but the notebook repeats the old table dimensions and has no verified canonical-data/run lineage; treat its saved evaluation as **UNVERIFIED/HISTORICAL**, not current evidence. Its outputs need a reproducible rerun or explicit historical labeling.

The current conventional four-label `train_ml_features.csv` and `test_ml_features.csv` are present and their hashes, row counts, and disjoint participant sets are recorded in `LOCAL_DATASET_MANIFEST.md`; their original source lineage, split configuration, and approval remain unverified. Other variants remain in the folder, including an empty `test_tremor_ml_features.csv`. Until lineage is supplied, regeneration of current evaluation outputs is **BLOCKED**. Preserve all old artifacts. Do not overwrite or delete them, and do not derive four-class metrics by regrouping old five-class scores.

#### Model storage / offline desktop packaging target

Recommended lifecycle: store source code and small manifests/metadata in GitHub; store large model binaries during development in a controlled, versioned external artifact store, referenced by immutable version and checksum; bundle the approved model pack inside the eventual Windows desktop installer so prediction works offline and does not require a network download. The external store is not selected or configured, and installer packaging/offline loading is not implemented or tested. Before handover, verify the manifest/checksum, provenance, license, expected feature schema and four labels, safe local model loading, offline prediction, and version upgrade/rollback behavior. Treat this as a future acceptance requirement, not completed functionality.

Current ML phase acceptance requires a manifest-backed canonical four-class train/test dataset and fresh evaluation of **Random Forest, KNN, Logistic Regression, and SVM**. For each classifier, verify the labels/order are exactly four (Navigation, Clicking, Dragging, Idle), all classes have test support, confusion matrices are 4×4 with matching labels, per-class precision/recall/F1/support and aggregate metrics come from the fresh run, and prediction CSVs, graphs, classification reports, feature importance where applicable, and comparison tables use the same four-class mapping. Record run/data hashes and versions; label legacy artifacts historical; retain them unchanged. No historical metric conversion is accepted.

### Collector security

- Source now uses server-generated UUID folder names, finite/range/type checks for events, task/event/button allowlists, event/message/session limits, nondecreasing timestamps, no default admin token, constant-time comparison and a custom admin header; download names are constrained to a basename and a data-root resolved path. Prior remediation records direct checks with temporary paths and a fake WebSocket.
- Direct lifecycle tests now verify one active socket per session, rejection after finish, finish/archive behavior, safe UUID paths, and auth/traversal guards. No live browser/deployment or multi-process test was run. `session_uuid` remains a bearer capability without separate participant authentication. HTTPS/rate-limiting and production resource behavior remain unverified. Treat protections as materially improved, but not a complete deployment security review.
- `user_id` is no longer used in storage paths, which addresses traversal there; it remains submitted into CSV/email content. Data minimization, consent, retention and email policy still require owner approval.

### Documentation and project state

- README, schema contract, and remediation report distinguish planned later-phase work from current source. Model result READMEs now mark existing five-class artifacts historical; `PROJECT_STRUCTURE.md` and phase READMEs were reviewed and corrected. Later-phase directories remain scaffolds/static preview only.
- Requirements remain separate per phase, with no unified tested lockfile. The isolated ML venv now uses the artifact's recorded NumPy/scikit-learn versions; other phases were not installed or tested.
- `docs/ML_PHASE_REMEDIATION_REPORT.md` contains the latest dated execution addendum and is synchronized with the current local inventory.

## Regression tests and actions performed in this audit

- Inspected current tracked file inventory, Git status/log/stat for recent commits, prior audit/checklist, remediation report, schema contract, local data manifest, test source, ML trainer/prediction code, pipeline/idle scripts, cleaner, collector, and relevant phase READMEs.
- Confirmed the tree was clean before audit edits. The cleaned candidate, train/test feature tables, and four model binaries exist locally and are ignored as configured; model files match the user-supplied copies by hash.
- Confirmed plain Git provenance calls and a backslash-valued safe-directory setting fail under this repository ownership context; the repository-scoped forward-slash safe-directory command returns the current revision. Updated the pipeline and trainer to pass `Path.as_posix()`.
- Corrected stale dataset/model inventory claims in `LOCAL_DATASET_MANIFEST.md`, ML model READMEs, root README, and `PROJECT_STRUCTURE.md`.
- `python -B -m unittest discover -s tests -v` using repository `venv` → **18 tests passed**. The initial system-Python attempt lacked pandas/FastAPI; the correct repository environment passed.
- Python AST parsing with `-B` → 38 files parsed. `git diff --check` passed. The pinned ML `.venv` `pip check` → no broken requirements.
- All four supplied models loaded without warnings in the pinned runtime and each predicted one valid class for a current 46-feature row. The four-model synthetic train/predict CLI smoke and mocked bundle tests passed; no accuracy metrics are claimed.
- Full candidate generation succeeded with 555,321 source rows and 154,528 generated idle rows. The source CSV parses `drag` as bool without warning; the pipeline warning is caused when idle reconstruction introduces blanks into that bool field and default pandas chunk inference reloads it.
- No new four-model evaluation was run because canonical dataset provenance and run lineage are unavailable. The screenshots are recorded as historical evidence only. Live Hub transfer, browser testing, and multi-process collector tests were not performed.

## Checklist status register

The master fix list is [PRE_NEXT_PHASE_FIX_LIST.md](PRE_NEXT_PHASE_FIX_LIST.md). The table assigns one requested final-audit status to each of its 49 checkboxes, including the three handover actions in the final full-pipeline update. Historical runtime evidence is retained in dated addenda; the final independent verification at the end of this report records what exists and passes in the current checkout.

| # | Checklist item | Status | Current evidence / remaining work |
|---:|---|---|---|
| 1 | Canonical raw data, provenance and manifest | BLOCKED | Current `01_DATA_COLLECTION/data/imported_combined/` and the source archive are absent. Prior archive inspection is historical evidence only; original participant CSVs, consent and chain of custody remain unavailable. |
| 2 | Run cleaner and record row counts/hashes | BLOCKED | No raw files or archive are present at the current paths; the required 66 individual participant CSVs and a clean run cannot be produced. |
| 3 | Collector-to-cleaner schema reconciliation | BLOCKED | Source inspection identifies stage-schema differences, but no raw collector exports are present for direct reconciliation or an actual collector-to-cleaner run. |
| 4 | Stable pseudonyms as participants change | NOT FIXED | Cleaner still numbers sorted files; adding/removing a file changes IDs. |
| 5 | Idle reconstruction honors input/output and preserves source | FIXED AND VERIFIED | Current explicit CLI path/unit checks pass in `test_data_ml_contracts.py`; prior successful candidate run is retained as historical evidence. A fresh full-data run is blocked because its input is absent. |
| 6 | Paths independent of CWD | FIXED AND VERIFIED | Source inspection confirms explicit/repository-anchored paths and safe manifest Git lookup; prior unrelated-CWD runtime evidence is documented. Current full-data rerun is blocked by missing data. |
| 7 | Canonical four-label window dataset | BLOCKED | Mapping is owner-approved and flat four-label candidate tables exist, but raw/clean inputs, the expected combined training table and a current generation manifest are absent/unverified. |
| 8 | Fresh current four-class model metrics | BLOCKED | Screenshot-transcribed values and a summary CSV exist, but screenshot files are unavailable here and no model/data/run linkage exists. Dataset/run provenance is unverified; model result CSVs remain five-class. No fresh evaluation is verified. |
| 9 | Final task/context mapping and idle class | FIXED AND VERIFIED | Owner approval is recorded in the conversation; code maps the nine original labels to the four approved display classes, and the current mapping unit test passes. |
| 10 | Versioned schema at every stage | PARTIALLY FIXED | Documentation contract exists; CSV schema version is not embedded and raw-to-cleaned schema cannot be checked without raw samples. |
| 11 | Explicit timestamp units | PARTIALLY FIXED | Windowing/idle code requires seconds or milliseconds and unit tests pass; original source-unit provenance and embedded schema declaration remain unverified. |
| 12 | Duplicate policy verified on real data | BLOCKED | Prior supplied-archive measurements are historical; raw/candidate data are absent now. Cleaner uses full-row exact de-duplication; policy/counts on source records cannot be revalidated in this checkout. |
| 13 | Invalid-value and outlier policy | PARTIALLY FIXED | Essential/finite/bounds filtering is in code; no agreed thresholds for outliers, impossible motion, long gaps, or raw-data count validation. |
| 14 | Synthetic vs observed data distinction | FIXED AND VERIFIED | Code distinguishes synthetic condition/idle rows; historical full-run checks are retained. The current missing-data state prevents a new end-to-end check. |
| 15 | Train/test participant separation | FIXED AND VERIFIED | Trainer preflight checks participant overlap; current `train_window_index.csv` / `test_window_index.csv` show 53/13 participants and zero participant intersection. Data lineage is still unverified. |
| 16 | Overlap handling/evaluation independence | PARTIALLY FIXED | Window contract and split grouping are documented; windows overlap 400 ms and are correlated. Participant-level uncertainty/generalization analysis is absent. |
| 17 | Target/provenance leakage checks | FIXED AND VERIFIED | Trainer denylist/feature checks and `feature_columns.json` exclude direct target/provenance fields; feature contract tests pass. Historical data lineage remains unknown. |
| 18 | Explicit trainer paths and validation | FIXED AND VERIFIED | Current trainer requires explicit paths and validates labels, classes, features and output location. No canonical full training run is available. |
| 19 | Run protocol/provenance manifest | PARTIALLY FIXED | Code can emit manifests and prior successful pipeline manifest evidence is historical. The manifest and fresh generated run directory are absent now; model artifacts have no sibling run manifests. |
| 20 | Persist fitted pipeline/model | PARTIALLY FIXED | Trainer saves pipelines; supplied artifacts load, but no canonical model run or genuine training manifest is available in the current checkout. |
| 21 | Standalone load/predict round trip | PARTIALLY FIXED | Direct one-row predictions pass for all four loaded pipelines. Actual repository CLI was run for all four and each exits with missing sibling `run_manifest.json`; fixture manifest does not exist and was not fabricated. |
| 22 | Clear classifier naming | FIXED AND VERIFIED | Trainer names the estimator Logistic Regression; legacy result filenames remain historical names. |
| 23 | Per-class evaluation artifacts | PARTIALLY FIXED | Trainer supports class-level reports/confusion outputs, but current prediction CSVs/confusion images are historical five-class and fresh canonical four-class reports are unavailable. |
| 24 | Probability/confidence/fallback contract | DECISION REQUIRED | Current predictor gives hard labels only; probability/ICS/fallback behavior needs owner decision. |
| 25 | Inference latency and window contract | DECISION REQUIRED | No target desktop/hardware latency bound or measurement. |
| 26 | Collection ID path traversal | PARTIALLY FIXED | Source uses generated UUID directories and constrains downloads; lifecycle tests could not import FastAPI in this environment. Re-run collector tests in the backend environment. |
| 27 | Admin default secret and auth | PARTIALLY FIXED | Source fails closed if `ADMIN_TOKEN` is absent and uses constant-time comparison; collector tests are blocked by missing FastAPI in the active environment. Deployment secret/TLS/rate-limit verification remains open. |
| 28 | WebSocket validation, limits, ownership | PARTIALLY FIXED | Validation and limits are present; session UUID is bearer access, with no separate ownership auth. Current lifecycle tests are blocked by missing FastAPI; no live/browser tests. |
| 29 | Lifecycle/concurrency/overwrite tests | PARTIALLY FIXED | Test source covers finished-session rejection, finish/archive flow and one-active-socket logic, but current collector tests did not run because FastAPI is missing. Live browser, multi-process and production concurrency remain unverified. |
| 30 | Consent, retention and transfer policy | DECISION REQUIRED | No data-owner policy supplied. |
| 31 | Phase status accuracy across docs | PARTIALLY FIXED | README, `PROJECT_STRUCTURE.md`, and `LOCAL_DATASET_MANIFEST.md` make stale current-presence/current-results claims against this checkout. Correct those docs after this audit. |
| 32 | Implemented versus planned architecture | FIXED AND VERIFIED | Source inventory confirms no Adaptive Kalman/EMA/ICS/cursor stabilization/desktop implementation. Documentation describes those as future work, subject to corrections noted below. |
| 33 | Unified tested environment/dependency lock | NOT FIXED | Per-phase requirements remain; no unified lock/constraints verified. |
| 34 | Generated artifact provenance/inventory | BLOCKED | Raw ZIP, cleaned candidate, and fresh generation directory/manifests are absent; remaining flat window tables and model binaries lack canonical source/run lineage. |
| 35 | Archive and cleanup decision | PARTIALLY FIXED | Historical artifacts remain preserved; no full current archive/provenance index exists and the previous ignored-data package is now absent. |
| 36 | Model/data licensing review | DECISION REQUIRED | Redistribution and packaging rights for participant and RobustPDX data are not established. |
| 37 | Python environment available and recorded | PARTIALLY FIXED | ML venv is Python 3.12.14; `pip check` passes, but the declared `huggingface_hub` package is absent from this venv and FastAPI is absent, so the collector suite fails to import. No PATH launcher or unified clean environment was verified. |
| 38 | Non-destructive test suite rerun | PARTIALLY FIXED | Current command: `05_ML_MODELS/.venv/Scripts/python.exe -B -m unittest discover -s tests -v`. Result: 18 tests attempted, 16 passed, 1 failed (window count expected 14, actual 16), and collector `setUpClass` errored (`ModuleNotFoundError: fastapi`). `pip check` passed. No tests are silently counted as passing. |
| 39 | Fresh end-to-end current-data pipeline | BLOCKED | The input path used by the historical successful run and its output/manifests are absent. The pipeline cannot be rerun against canonical data in this checkout. |
| 40 | ML phase acceptance gates met | NOT FIXED | Missing dataset provenance/fresh metrics, RF run manifest, and owner decisions prevent acceptance. |
| 41 | Stable desktop/inference interface definition | PARTIALLY FIXED | Schema and hard-label prediction are described; confidence, safe fallback, timing and runtime interface remain open. |
| 42 | Start future stabilization/desktop only after gates | NOT APPLICABLE | Future phase work is explicitly out of scope and was not started. |
| 43 | Mark legacy five-class results historical and regenerate a consistent four-class evaluation suite | BLOCKED | Per-model result READMEs label the old five-class CSVs/images historical, and suffixed historical comparison files exist. However, `all_models_task_classification_summary.csv` and `latest_fresh_model_comparison.png` call unlinked screenshot-derived scores “Latest Fresh Evaluation”; legacy prediction CSVs and 5×5 confusion images still exist. No canonical evaluation was regenerated. |
| 44 | Define verified model artifact storage and offline desktop model-pack delivery | PARTIALLY FIXED | Hub upload/download/checksum/cache utilities and mocked tests exist. No repo ID, token, Hub repo state, or model bundles exist; three model binaries are tracked in Git; private/immutable live workflow and offline installer are unverified. |
| 45 | Verify the owner-provided RF checksum, training provenance, and prediction manifest | PARTIALLY FIXED | RF size 219,421,010 bytes and SHA-256 `493efeb421e786e3c6900f6aebcf25e0c971a0ec3e12f2e5754a2a03b07ad377` match the recorded local artifact; it loads and fixture-predicts. No trusted upstream hash, data/run provenance, or adjacent manifest exists; its actual CLI fails before prediction. |
| 46 | Bind Hub bundle identity and trust checks to the requested release | PARTIALLY FIXED | Upload enforces private repo and bundle hashes; mocked tests pass. Download pins commit and validates file hashes, but does not verify requested repo path against bundle `model_name`/`model_version` or enforce repository privacy. Approval/provenance JSON fields are assertions, not independently trusted evidence. No configured repo/token/live access. |
| 47 | Establish canonical source dataset and permissions | BLOCKED | The raw/archive/cleaned candidate paths are absent in the current checkout; the prior archive lacked original participant recordings and proof of consent/source lineage. Restore approved source and permissions before data use. |
| 48 | Verify model training provenance and authorize fresh evaluation | BLOCKED | None of the four model artifacts has a genuine run manifest/data hash/split identity. Existing screenshot values are unlinked; no fresh evaluation is authorized or substantiated by this audit. |
| 49 | Retain prior outputs and clearly distinguish historical runs | PARTIALLY FIXED | Five-class result files and suffixed historical comparisons remain preserved, but the four-class comparison CSV/graph are mislabeled as latest/fresh despite missing run linkage; the previously reported generated run directory is absent. Re-label/index outputs after their provenance is established. |

## Files changed during this remediation and evidence import

- `03_SYNTHETIC_TREMOR_GENERATION/scripts/run_pipeline.py` — repository-scoped safe-directory option for manifest Git commands.
- `05_ML_MODELS/scripts/train_all_4_models_task_classification.py` — same manifest Git provenance correction.
- `docs/LOCAL_DATASET_MANIFEST.md` — current ignored data hashes, counts, split inventory, and provenance limits.
- `docs/ML_PHASE_REMEDIATION_REPORT.md` — marked as the historical execution record and corrected current artifact claims.
- `docs/DATA_AND_ML_SCHEMA_CONTRACT.md` — timestamp statement now reflects the cleaned file's current absence.
- `05_ML_MODELS/models/README.md`, `05_ML_MODELS/models/random_forest/README.md`, `05_ML_MODELS/README.md`, `05_ML_MODELS/data/windows/README.md` — corrected absent dataset/RF binary and obsolete folder claims.
- `PROJECT_STRUCTURE.md` and `README.md` — corrected current inventory/status and report links.
- `05_ML_MODELS/requirements.txt` — pins NumPy/scikit-learn to the model's recorded versions and retains the ML/runtime dependencies; `.venv` was created under the ML phase and is ignored there.
- `.gitignore` — added a narrow ignore for the imported participant-behavior evidence directory.
- `01_DATA_COLLECTION/data/imported_combined/` — retained the original ZIP and three extracted files; archive-member hashes were verified.
- `docs/SECOND_REPOSITORY_AUDIT.md`, `docs/PRE_NEXT_PHASE_FIX_LIST.md`, and `docs/LOCAL_DATASET_MANIFEST.md` — reconciled archive, mapping, screenshot, model, and status evidence.

No supplied archive members, screenshots, historical result files, notebooks, or model binaries were modified. The source ZIP was copied intact and extracted with SHA-256 verification to the owner-selected ignored import folder. No fresh performance metrics were generated.

## Current pending findings and work order

The latest independent verification and the 49-item register above supersede older dated status claims. The task mapping is **approved and FIXED AND VERIFIED**; it is not a pending owner decision. Current unresolved items are those marked **BLOCKED**, **PARTIALLY FIXED**, **DECISION REQUIRED**, or **NOT FIXED** in the register. Work them in this order:

1. **BLOCKED — Restore approved source data and permissions.** Supply original participant recordings or an owner-approved source package with collection history, consent/privacy approval, version/date, schema, and hashes. The archive, raw inputs, and cleaned candidate are absent in this checkout; old archive measurements are historical only.
2. **BLOCKED — Reconcile and rerun the data pipeline.** Verify collector-to-cleaner schema, stable pseudonym handling, timestamp/duplicate/invalid-row rules, and row accounting on approved real inputs. Regenerate cleaned data and participant-separated windows with split/configuration manifests and hashes. Existing flat feature tables are candidates without accepted lineage; the conventional combined training table and generation manifest are absent.
3. **BLOCKED — Replace the current ML performance presentation with a verified four-class evaluation.** Preserve and label all five-class outputs as historical. After canonical data and lineage are established, evaluate Random Forest, KNN, Logistic Regression, and SVM on the same protocol. Generate reports, predictions, per-class metrics, 4×4 confusion matrices, graphs, and comparison tables with exactly Navigation, Clicking, Dragging, and Idle. Mark screenshot-derived/unlinked scores historical or unverified; do not convert or fabricate metrics.
4. **PARTIALLY FIXED — Complete artifact provenance and inference handoff.** Preserve the owner-provided RF binary. Obtain trusted training/source provenance, verify its checksum against a trusted source, supply its genuine sibling run manifest, and make the prediction CLI succeed with genuine metadata. Apply the same provenance and interface checks to all four classifiers.
5. **PARTIALLY FIXED / DECISION REQUIRED — Close remaining data, model, and desktop interface contracts.** Define schema versions, invalid/outlier and duplicate policy, confidence/fallback behavior, input-window/latency bounds, artifact licensing, and stable participant IDs. Record these decisions before dependent acceptance gates.
6. **PARTIALLY FIXED / BLOCKED — Complete artifact storage and offline packaging readiness.** Keep source and lightweight metadata in GitHub; use approved external versioned artifact storage during development; package a verified model pack with the eventual Windows installer for offline inference. Configure an owner-controlled private store, bind artifact identity/version/revision and provenance to trusted evidence, verify access/checksum/cache/update/rollback behavior, and resolve tracked binaries/licensing.
7. **NOT FIXED / PARTIALLY FIXED — Resolve dependencies, tests, and security findings.** Investigate the test that expected 14 rows but received 16 after clean/tremor separation; provision FastAPI in the collector test environment; rerun the full suite. Complete collector ownership/lifecycle/deployment checks, consent/retention/transfer policy, and validate Hub dependency setup in a clean environment.
8. **PARTIALLY FIXED / BLOCKED — Reconcile documentation and generated-file inventory.** Correct stale claims in README, project structure, local dataset manifest, and comparison documentation so they agree with the current checkout and historical status of unlinked outputs.
9. **ACCEPTANCE GATE — Keep Adaptive Kalman, EMA, ICS, cursor stabilization, real-time processing, and desktop implementation on hold** until canonical data, fresh four-model evaluation, provenance-backed artifacts, complete acceptance outputs, required decisions, environment, and tests have been verified.

## Final readiness classification

**NOT READY.** The four supplied model artifacts pass only a one-row interface smoke check; their training provenance and genuine run manifests are absent, and the prediction CLI fails for all four. Canonical raw/cleaned inputs and the current generation manifest are missing; the available four-label window tables have unverified lineage. Saved evaluation outputs still include five-class results, while the four-class comparison values are unlinked screenshot transcriptions. A fresh, manifest-backed evaluation of Random Forest, KNN, Logistic Regression, and SVM across reports, predictions, per-class metrics, 4×4 confusion matrices, graphs, and comparison tables is blocked. The current test suite has one failing assertion and one FastAPI import error. Hub storage, offline model-packaging, licensing, collector security/privacy, dependency setup, and documentation reconciliation remain unresolved. The four-class task mapping is approved; it is not a blocker. Preserve historical outputs and do not use unlinked scores as current performance. Do not begin Adaptive Kalman, EMA, ICS, cursor stabilization, real-time processing, or desktop implementation until every ML phase acceptance gate is verified.

## Four-class pipeline finalization addendum — 2026-12-13

This addendum records the owner-approved mapping and the final code review. It supersedes earlier statements in this document and the fix list that the mapping was still awaiting owner approval or that the `drag` parser problem remained unfixed. Those statements remain as the historical state at the time of the earlier audit.

### Findings and corrections

- **Mapping — VERIFIED as an owner decision.** The approved classes are exactly `Navigation`, `Clicking`, `Dragging`, and `Idle`. The mapping is `fast`/`normal`/`slow` → Navigation; `click`/`double_click`/`precision`/`target_selection` → Clicking; `drag` → Dragging; and `idle` → Idle. The original `task` column is retained; the separate Boolean `drag` flag does not determine the target. Counts and group totals are in `LOCAL_DATASET_MANIFEST.md`.
- **Drag parsing — VERIFIED by focused tests.** The warning came from blank values introduced for synthetic idle rows and subsequent default dtype inference, not malformed values in the supplied combined CSV. CSV reads now request nullable Boolean for `drag`; generated idle rows use nullable missing values. A temporary write/read test preserved True, False, NA and row count with no pandas warning. Original CSVs were not edited.
- **Feature leakage review — PARTIALLY VERIFIED.** The 46-feature allowlist does not include `drag`, task/label, participant/session/trial IDs, time bounds, tremor status or split identity. Feature calculations are window-local; button state examines only prior/current state. Participant splitting precedes windowing and the available train/test sets have zero participant overlap. Window-level overlap is 400 ms (500 ms windows, 100 ms stride), so windows are correlated. The exact split manifest and provenance of the existing feature CSVs are missing.
- **Future-use correction — VERIFIED by fixture.** Synthetic trajectory normal directions previously used backward fill, which could use later movement direction for leading samples. Leading missing normals now use fixed `(0, 1)` fallback while later missing values carry the latest observed direction forward. A regression fixture confirms no future backfill. This changes only synthetic perturbation generation at leading undefined directions; it does not edit existing generated data or supplied models.
- **Class casing/interface — PARTIALLY VERIFIED.** New window labels and training outputs use the exact approved title-case class names. Training normalizes historical lowercase labels in memory; source data stay unchanged. The prediction adapter canonicalizes legacy artifact labels. Existing model binaries and their lowercase internal classes remain intact. Focused unit tests pass; no fresh model fit or metric generation was run.

### Screenshot and model evidence

Four screenshots show four classes and 28,404 test samples, with per-class support clicking 10,631; dragging 3,461; idle 3,025; navigation 11,287. Historical aggregate results as displayed:

| Model | Accuracy | Balanced accuracy | Macro F1 | Weighted F1 | Dragging recall |
| --- | ---: | ---: | ---: | ---: | ---: |
| Random Forest | 0.9418 | 0.9154 | 0.9310 | 0.9400 | 0.73 |
| KNN | 0.8006 | 0.7329 | 0.7361 | 0.7822 | 0.22 |
| Logistic Regression | 0.9280 | 0.8937 | 0.9116 | 0.9249 | 0.65 |
| SVM | 0.9041 | 0.8354 | 0.8546 | 0.8913 | 0.40 |

The screenshot reports are readable and clearly show the four class names/support, but none identifies the exact feature CSV, participant split, artifact hash, feature count or run manifest. They are historical four-class screenshot evidence, not independently reproducible or linked to the four supplied artifacts. No confusion matrices or training row count are visible. Do not present these as a fresh canonical evaluation.

All four preserved model artifacts previously loaded under the pinned ML environment, exposed 46 input features in the documented order, had the same four classes modulo case, and produced an in-class fixture prediction. Those checks verify loadability/interface only. No adjacent run manifests or trusted training-data hashes identify their training procedure/data, so training provenance is **NOT VERIFIED**. No training was performed in this finalization.

### Final status register

| Area | Status | Evidence / remaining issue |
| --- | --- | --- |
| Owner-approved mapping in pipeline | VERIFIED | Exact nine-label mapping listed above and recorded in code; original task retained |
| Drag Boolean warning and missing-value round trip | VERIFIED | Focused tests preserve bool/NA and rows; no warning |
| 46-feature target/provenance leakage review | PARTIALLY VERIFIED | No direct target/provenance fields found; correlation from overlapping windows and historical split provenance remain limits |
| Synthetic normal direction causality | VERIFIED | Regression fixture verifies fixed leading fallback, no backfill |
| Screenshot metric extraction | PARTIALLY VERIFIED | Values/support are readable; no run identity or artifact link |
| Four model files found/load/feature interface | VERIFIED (interface only) | Earlier pinned-environment checks; no model files modified |
| Training procedure/data/provenance | BLOCKED | No run manifests/data hashes link artifacts to training inputs |
| Fresh canonical four-model evaluation | BLOCKED | Not run; the available dataset's source/consent and feature split lineage are unverified |
| Raw-data lineage and consent | BLOCKED | Archive is anonymized cleaned combined data; original participant CSVs and consent/policy evidence absent |
| Adaptive Kalman / real-time / desktop phase | NOT APPLICABLE | Explicitly not started; current upstream gates are still open |

Tests this pass: `test_data_ml_contracts.py` (9 passed) and `test_model_artifacts.py` (8 passed) in `05_ML_MODELS/.venv` with `python -B`. The initial repository-wide unittest discovery in the ML-only environment could not import FastAPI for collector setup. The full suite was rerun in the repository venv and passed all 21 tests. No training or fresh accuracy metrics were generated. A new full-size pipeline-to-windowing run after the nullable Boolean change was not completed; the focused generation/window tests passed, and the prior audit records the earlier full synthetic-generation run. No supplied data, screenshots, notebooks or models were changed. The local source dataset was left intact; generated checks used a temporary directory.

**Final readiness remains NOT READY.** The mapping decision and parser/future-use corrections are complete, but raw-data provenance/consent, canonical split/run lineage, artifact training provenance, and fresh evaluation remain blockers. Do not start Adaptive Kalman, EMA, ICS, real-time processing or desktop work until upstream acceptance gates are satisfied.

## Full pipeline verification and provenance addendum — 2026-12-13

### Execution status

- **Cleaning from supplied archive — BLOCKED.** Imported master is one anonymized cleaned 43-column CSV with `user_id`; the cleaner expects individual original participant CSVs under `02_DATA_CLEANING/data/raw/`. That folder has no CSV files. The archive is not valid original raw input, so no cleaner run was fabricated.
- **Idle-row reconstruction + synthetic generation from the matched local cleaned candidate — VERIFIED.** Complete pipeline exit code 0. Input 555,321 rows / 66 participants, SHA-256 `85ba3ac2ed09fa0a6d6d68fb702dbc97b55a5b1cdf9469334e5520f778923c86`. Idle reconstruction produced 709,849 rows (154,528 added), preserving all original rows in original order. It passed its 37-column, original-row, non-idle-row, and idle-only-addition safety checks. No dtype warning was emitted. The generated train/test split is 53/13 participants; output counts are 567,853 train and 283,992 test rows. Train/test participant and trial assertions passed.
- **Full-size windowing + feature extraction — BLOCKED.** It was started against those fresh full-size outputs in a temporary directory. It ran for more than ten minutes without returning its report and was interrupted; fresh window counts and fresh generated feature distributions are unavailable. No smaller run is being substituted for this result.

### Duplicate and split interpretation

The completed idle-stage output had zero exact full-row duplicates. The generation validation reported 2,213 repeated `(participant, session, trial, elapsed_sec, tremor_status)` keys in train and 1,106 in test. Investigation of the input established zero exact full-row duplicates but 2,766 extra rows sharing participant/session/trial/elapsed time (2,213 train, 553 test); most are simultaneous press/double-click events. The test output pairs clean and tremor renderings, doubling the same-timestamp count to 1,106. This is tied event timing plus paired conditions, not identical copied rows. No data were removed from the source.

On the existing historical window-feature tables, not fresh outputs, train/test participant overlap was 0 and participant-session overlap was 0. There were 0 identical cross-split vectors over all 46 model features and 0 matches after each feature was rounded to 6 decimal places. These tables have 103,778 train windows / 53 participants and 28,404 test windows / 13 participants. Each window is 500 ms, with 100 ms stride (400 ms overlap) and observed duration 0.5 seconds. All 9 original labels remain in their `original_task` column; feature ordering matches the current 46-column JSON. Because splitting is participant-level before windowing, overlapping windows remain inside one split. Fresh full-run window leakage tests remain blocked by the incomplete run.

### Model evidence update

Artifact hashes and inspected pipeline settings are recorded in `LOCAL_DATASET_MANIFEST.md`. All four artifacts load and their 46-feature order matches the current JSON, but their input data/split/run cannot be identified. Current trainer settings match the inspected estimators in broad strokes; this does not prove the artifacts were made with this code. No run manifest, dataset hash, source revision, training date, or explicit per-model evaluation record is present in the artifact folders. The metadata names NumPy 2.4.6 and scikit-learn 1.6.1 but does not bind them to a training run. Screenshot results are historical and not linked to these hashes.

### Status register

| Finding | Status | Evidence |
| --- | --- | --- |
| Cleaning the supplied archive with the existing cleaner | BLOCKED | No original per-participant inputs; supplied master has different stage/schema and is already cleaned/combined |
| Idle reconstruction on existing matched cleaned candidate | VERIFIED | 555,321 original rows retained; 154,528 rows added; 709,849 output; no exact duplicate rows; nullable True/False/NA counts preserved |
| Full synthetic generation | VERIFIED | Exit code 0; 53/13 split; 567,853 train and 283,992 test output rows; split checks passed |
| Full-size fresh window extraction | BLOCKED | No completion after >10 minutes; no fresh outputs to inspect |
| Leakage in existing feature tables | VERIFIED for inspected tables | 0 participant/session overlap; 0 exact or 6-decimal rounded feature-vector cross-split matches |
| Feature order and window contract in existing tables | VERIFIED for inspected tables | 46 ordered features match JSON; 500 ms windows; all nine original task values present |
| Model artifact hashes/interface/settings | VERIFIED as artifact inspection | Four model hashes and pipeline parameters recorded; 46-feature interface loads |
| Model training dataset, split and date | BLOCKED | Missing run manifest/input hashes/split identity; filesystem modified time is not training provenance |
| Fresh reproducible model evaluation | BLOCKED | Needs canonical data lineage, completed fresh feature run with hashes/split manifest, then explicit training/evaluation authorization |
| Adaptive Kalman / EMA / ICS / real-time / desktop | NOT APPLICABLE | No implementation performed |

The fresh run did not modify the imported ZIP/CSV, existing cleaned candidate, historical feature tables, screenshots or model artifacts. A new training run was not started.

## Window generation performance and completed full run — 2026-12-13

### Findings

- **VERIFIED — Performance bottleneck:** profiling of the pre-optimization implementation on a representative 4,000-event fixture took 6.536 seconds for 398 windows. Repeated per-window DataFrame/Series construction and numeric conversion dominated the feature extractor, with per-window event-table output adding memory and CSV overhead. The optimized array-based hot path processed the same fixture in 0.643 seconds (10.17× faster) with equivalent feature/window results. The implementation sorts once per group, converts feature inputs once, and uses timestamp boundary searches; it retains the 500 ms window, 100 ms stride, 5-event/200 ms minimums, feature schema, approved mapping, and causal button-state calculation.
- **VERIFIED — Fresh full-size run:** input was the newly generated 709,849-row idle-expanded dataset, split upstream by participant into 53 train and 13 test participants. Window generation completed in 322.51 seconds (train 214.41 s; test 105.18 s) with exit code 0 and no warning output. The pipeline before it took 337.27 seconds. Expanded per-event window CSVs were disabled; window-level ML features and indexes were saved.
- **VERIFIED — Final condition separation:** inspection found that the first completed window pass had grouped paired clean/tremor test renditions together. The generator was corrected to include `tremor_status` in grouping and window identity, and a two-condition regression test verifies separate clean and tremor outputs. The first output remains in its sibling `windows/` directory and is superseded; the authoritative fresh pass is `windows_condition_separated/`.

| Split | Windows | Participants | Status 0 / 1 | Navigation | Clicking | Dragging | Idle | Missing feature cells |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Train | 105,219 | 53 | 32,109 / 73,110 | 45,490 | 35,271 | 12,538 | 11,920 | 13,014 |
| Test | 53,692 | 13 | 26,846 / 26,846 | 22,570 | 17,220 | 6,750 | 7,152 | 8,954 |

### Schema, boundaries, and leakage

- **VERIFIED — Feature contract:** both tables contain the ordered 46 features from `feature_columns.json`; no schema change was made. Missing feature cells are reported above, not silently filled during generation. Window duration is 0.2–approximately 0.5 seconds, and window starts span 0–29.8 seconds for train and 0–29.7 seconds for test. Window indexes preserve participant/session/trial, original task, class, tremor condition, start/end, duration, and event count. The approved nine-to-four mapping is unchanged.
- **VERIFIED — Split separation:** 53 train / 13 test participants match the upstream assignment. Participant, participant/session, participant/session/trial, and full window-identity intersections are zero. Grouping and IDs include `tremor_status`; no window can combine events across participant/session/trial/condition groups. The upstream participant split occurs before windowing, so the 400 ms overlap between adjacent windows remains within one participant's split.
- **PARTIALLY VERIFIED — Duplicate feature summaries:** 27 identical feature-only vectors appear across splits. Feature summaries are not unique window identifiers; all provenance identity-key intersections remain zero. This does not demonstrate duplicate source windows or cross-split overlap. No near-duplicate threshold was used as a leakage criterion.
- **PARTIALLY VERIFIED — Memory:** peak process memory was not available to measure. Event-window export was skipped to reduce memory and I/O; it does not affect the ML feature or index outputs.

The full run's input, feature schema, seed-42 participant assignments, class mapping, configuration, timings, output hashes, and leakage results are recorded in `05_ML_MODELS/data/windows/window_generation_20261213T090609Z/generation_manifest_condition_separated.json`. SHA-256 hashes for each feature/index CSV are in that manifest. Git HEAD at generation was `0b18d35531c0ffd7f06442b46c92d64d6b3f7ae4`; the working tree was dirty, so the commit does not identify all executed code by itself.

### Updated readiness

- **VERIFIED — Fresh full-size window generation completed** from the locally available idle-expanded candidate.
- **BLOCKED — Cleaner rerun from original recordings:** the imported ZIP contains a cleaned combined master, not per-participant raw recordings accepted by the existing cleaner.
- **BLOCKED — Canonical data lineage/permissions:** collection provenance, consent, and source history are still not established by the matching cleaned candidate.
- **BLOCKED — Existing model training provenance:** model input hashes, split, date, and exact training code remain unidentified. No models were retrained and no fresh evaluation was run.
- **PARTIALLY VERIFIED — Evaluation preparation:** fresh four-class windows and split metadata now exist, but canonical data approval/lineage and model provenance remain gates before results can be considered canonical.
- **NOT APPLICABLE — Adaptive Kalman, EMA, ICS, cursor stabilization, real-time processing, desktop UI, and installer:** none was implemented.

The repository test suite passed 22 tests with `python -B -m unittest discover -s tests -v`. This was a prior-workspace run and is retained as historical evidence; the fresh final-verification run below failed and supersedes it as current test status.

## Independent final verification report — 2026-12-13

This section supersedes earlier dated claims in this file and the fix list about current data availability, completed current tests, and current ML performance. Historical results and previous successful runs remain recorded above, but their outputs/manifests are not present in this checkout for re-execution.

### A. Repository state

- Branch: `main`.
- HEAD: `5e2c30d46c57e8570e1db4e1fce1c4724efdb8f1` — `made all consistent,checked dataset schema,entire pipeline till ml`.
- `HEAD` equals `origin/main`; initial `git status -sb` was `## main...origin/main`, with no tracked modifications or untracked files. The RF artifact is ignored by `.gitignore` and does not appear in ordinary status.
- During this audit, only `docs/PRE_NEXT_PHASE_FIX_LIST.md` and `docs/SECOND_REPOSITORY_AUDIT.md` were edited, as authorized. No source, data, model, screenshot or historical result was changed.

### B. Verification summary

The 49-item status register above has: **9 FIXED AND VERIFIED; 21 PARTIALLY FIXED; 11 BLOCKED; 4 DECISION REQUIRED; 3 NOT FIXED; 1 NOT APPLICABLE.** “Fixed” applies to the named implementation contract only; it does not make the full data/ML phase ready.

### C. Commands and test results

- Repository state: `git branch --show-current`; `git log -1 --format="%H%n%s"`; `git status -sb`; `git rev-parse HEAD origin/main`; `git ls-files` for model binaries. Results are recorded above.
- Environment/dependency check: `05_ML_MODELS/.venv/Scripts/python.exe --version` → Python 3.12.14; `... -m pip check` → `No broken requirements found.` Importing `huggingface_hub` fails (`ModuleNotFoundError`); `fastapi` is also absent from this ML-only venv. No global `python`/`py` launcher was found on PATH.
- Syntax: AST-parsed 38 repository Python files (excluding virtual environments, caches and `.git`); 0 syntax failures.
- Full current unit suite: `05_ML_MODELS/.venv/Scripts/python.exe -B -m unittest discover -s tests -v` → 18 tests attempted; 16 passed, 1 failed, 1 collector test-class setup errored. `test_process_dataset_can_skip_expanded_events_without_changing_ml_schema` expected 14 feature rows but implementation returned 16 after condition separation. `test_collector_lifecycle` could not import `fastapi`. This is a failing current suite, not a pass.
- Direct model fixture check: each of the four local model pipelines loaded and predicted `navigation` for one row from the available four-label test-feature CSV; each exposed the matching 46-feature order and four internal classes. This is an interface smoke check only, not performance evidence.
- Actual prediction CLI: invoked against each supplied model and the available feature CSV. All four exited 1 before prediction because sibling `run_manifest.json` is missing. No fake manifest was placed beside the real artifacts.
- Hugging Face tests are local mocks; no live Hub request/upload/download occurred. No token value was read or printed. Environment check found no `HF_TOKEN`/`HUGGINGFACE_HUB_TOKEN`; no owner/repository is configured.
- Full data pipeline, current model training/evaluation, collector integration tests, and live Hub checks were not completed. Data-dependent runs are blocked by absent inputs; the collector suite is blocked by missing FastAPI; live Hub work is blocked by missing repo/auth config and unavailable Hub dependency. No tests were skipped silently.

### D. Data and ML state

- Missing in this checkout: `01_DATA_COLLECTION/data/imported_combined/`, `02_DATA_CLEANING/data/raw/`, `03_SYNTHETIC_TREMOR_GENERATION/data/all_participants_cleaned.csv`, and the recorded `05_ML_MODELS/data/windows/window_generation_20261213T090609Z/` generation-manifest directory. This contradicts current-presence statements in `README.md`, `PROJECT_STRUCTURE.md`, and `docs/LOCAL_DATASET_MANIFEST.md`; those files must be reconciled separately after this audit.
- Present but not canonical: `train_clean_ml_features.csv` (31,739 rows, 50 participants), `train_tremor_ml_features.csv` (72,039 rows, 53 participants), `test_clean_ml_features.csv` and `test_ml_features.csv` (28,404 rows, 13 participants and identical SHA-256 `6f275b3774ccca1a479925dae8387587b5aec4b10c1fa28421340e602a4e30b6`), and empty `test_tremor_ml_features.csv`. Feature tables have 56 columns and four labels. The index files show 53/13 participants and zero overlap. This verifies present-file schema/support and disjoint IDs, not source lineage or canonical split provenance. The conventional combined training feature CSV is absent.
- `data/processed/train_ml_features.csv` (103,778 rows; SHA-256 `ad59e7ae1ea103d7fbf8ee3137ceaebf21676a5ecb5e11e0aa04dd0e1006a133`) and `test_ml_features.csv` (28,404 rows; SHA-256 `a20837fd2bde869a23b5cefdb9c090a00f5fc39a58ef8c2d4dbc3763e56f13f7`) contain five labels, including independent `target_selection`.
- Owner-approved mapping: `fast`/`normal`/`slow` → Navigation; `click`/`double_click`/`precision`/`target_selection` → Clicking; `drag` → Dragging; `idle` → Idle. The current mapping test passes. This approval does not establish dataset consent/provenance.
- All four artifacts exist locally and load. SHA-256: RF `493efeb421e786e3c6900f6aebcf25e0c971a0ec3e12f2e5754a2a03b07ad377` (219,421,010 bytes); KNN `3f66f4e4cd978a65212959e1c76d8ebbd2f020dd8c65da98f66ff3d56407a316` (39,023,248 bytes); Logistic Regression `b8658d8a50b06ce79dab797e715d3e6067dee93d51140f39d4db19bb179fc06b` (4,281 bytes); SVM `30148f432d990688ee2be892ef3a7dbe2523667b53ddfe44d1afb69090e87890` (5,621 bytes). All have 46 ordered inputs and classes `clicking`, `dragging`, `idle`, `navigation`. Preprocessing: median imputer for RF/KNN/Logistic; median imputer + StandardScaler for SVM. The internal labels are lowercase, while prediction adapter maps them to approved title-case names.
- All four model artifacts lack genuine sibling `run_manifest.json`, dataset hashes, split identity, training date/revision and verified training linkage. Three smaller binaries (KNN, Logistic Regression, SVM) are tracked in Git; the RF binary is local/ignored. The code settings broadly match estimators but do not prove what data trained them.
- Historical five-class processed CSVs, four per-model actual/prediction CSV pairs, aggregate metric CSVs and four 5×5 confusion-matrix images remain. Their result READMEs mark them historical; historical comparison files are retained with five-class names. No historical metrics were converted.
- Current `all_models_task_classification_summary.csv` and `latest_fresh_model_comparison.png` display the approved four labels/values but claim “Latest Fresh Evaluation — No Retraining.” The values exactly match the screenshot-derived metrics recorded in this report; screenshots are not in the checkout and there is no run manifest linking the numbers to test files or supplied model hashes. These outputs are **UNVERIFIED/HISTORICAL**, not current performance. `comparison/results/README.md` incorrectly calls them a latest verified evaluation. No current four-model evaluation is accepted.

### E. Hugging Face and offline model packaging

- Code present: `05_ML_MODELS/common/model_artifacts.py`, `scripts/upload_model_bundle.py`, `scripts/download_model_bundle.py`. The upload path checks bundle hashes/metadata, requests a private repo, verifies repo privacy, checks a version path is unused and returns the Hub commit hash. The download path pins a 40-character revision, uses Hub cache/local-files-only mode, then validates hashes. Test coverage substitutes a fake `HfApi`/snapshot; it does not touch Hugging Face.
- Not verified/live: no configured owner/repository, no token, no installed `huggingface_hub` in the current venv, no model bundles with metadata/manifest/checksums, no remote privacy/ownership state and no uploads/downloads. Three artifacts are currently in Git, which conflicts with the target “GitHub source/light metadata; private Hub for large models” layout. Offline Windows installer bundling is still a future requirement.
- Code-level gap: downloader does not compare the requested `model_name`/`version` to the bundle metadata/path or independently enforce a private repository on download. Bundle fields `approval_status=APPROVED`, `provenance_status=VERIFIED`, and `canonical_data_verified=true` are self-asserted JSON, not a trusted signature or owner-linked attestation. Resolve these controls before trusting a model release.

### F. Remaining issues and required corrections

| Priority | Issue and evidence | Required correction | Affected files |
|---|---|---|---|
| P0 | Original raw recordings, imported archive, and cleaned candidate are absent at the documented paths. No source/consent chain exists in the checkout. | Restore an owner-approved auditable dataset; document consent/source/version; perform cleaner run with row/hash counts; do not treat old archive notes as current files. | `01_DATA_COLLECTION/data/imported_combined/` (missing); `02_DATA_CLEANING/data/raw/` (missing); `02_DATA_CLEANING/scripts/final_clean.py`; `03_SYNTHETIC_TREMOR_GENERATION/data/all_participants_cleaned.csv` (missing); `docs/LOCAL_DATASET_MANIFEST.md` |
| P0 | Fresh condition-separated windows/manifest described in addenda are absent. Existing candidate window tables lack lineage; test tremor table is empty. | Rerun full pipeline/windowing after approved data recovery into a new output directory, save manifests/hashes and participant split evidence. | `03_SYNTHETIC_TREMOR_GENERATION/scripts/run_pipeline.py`; `05_ML_MODELS/common/windowing.py`; `05_ML_MODELS/data/windows/` |
| P0 | No verifiable current four-class metrics. Legacy model outputs are five-class; four-class comparison figures are unlinked screenshot transcriptions labeled “Latest Fresh.” | Mark current comparison as unverified/historical; after canonical data, freshly evaluate all four classifiers and produce per-class reports, metrics, predictions and 4×4 matrices in a separate run. | `05_ML_MODELS/comparison/results/all_models_task_classification_summary.csv`; `latest_fresh_model_comparison.png`; `05_ML_MODELS/models/*/results/`; `05_ML_MODELS/data/processed/*` |
| P0 | All four actual prediction CLI invocations fail because model siblings lack `run_manifest.json`; model training provenance is unknown. | Obtain genuine per-model run manifests/data hashes and verify model-to-data lineage; rerun CLI only with those authentic manifests. | `05_ML_MODELS/models/*/`; `05_ML_MODELS/scripts/predict_from_windows.py`; `05_ML_MODELS/scripts/train_all_4_models_task_classification.py` |
| P1 | Current test suite fails: expected 14 windows, actual 16; collector setup errors because FastAPI is missing. | Reconcile the test’s expected rows with separate clean/tremor grouping; provision a backend test environment and rerun all tests. Do not count current suite as passing. | `tests/test_data_ml_contracts.py`; `05_ML_MODELS/common/windowing.py`; `tests/test_collector_lifecycle.py`; `01_DATA_COLLECTION/backend/requirements.txt` |
| P1 | Hub is mocked only; package missing in active venv; no repository/auth config. Download path/model-version binding and trust assertions are incomplete. | Select owner-controlled private Hub repo and credential procedure; install declared dependency in a clean environment; verify pinned upload/download/cache read-only when authorized; bind metadata/path/revision and approvals to trusted source evidence. | `05_ML_MODELS/common/model_artifacts.py`; `05_ML_MODELS/requirements.txt`; `05_ML_MODELS/requirements-lock.txt`; `05_ML_MODELS/scripts/*model_bundle.py` |
| P1 | Session UUID is bearer access, no separate participant/session ownership auth found; live concurrency, rate limit, TLS and deployment privacy controls not verified. | Review threat model, add/verify ownership and deployment controls, run collector tests in its supported environment, define consent/retention/transfer policy. | `01_DATA_COLLECTION/backend/main.py`; `tests/test_collector_lifecycle.py`; `01_DATA_COLLECTION/DEPLOY.md` |
| P1 | Cleaner pseudonyms can change when sorted input file set changes; raw data absent, so duplicate/outlier/collector schema behavior is not validated on originals. | Adopt secure stable ID mapping, source-based schema/duplicate policy, and document outlier/gap rules; verify with representative approved raw inputs. | `02_DATA_CLEANING/scripts/final_clean.py`; `docs/DATA_AND_ML_SCHEMA_CONTRACT.md` |
| P2 | Docs claim archive/cleaned data are currently present and comparison metrics are verified, contradicting filesystem and missing model lineage. | Reconcile user-facing README/project structure/dataset manifest/comparison README with this final audit. | `README.md`; `PROJECT_STRUCTURE.md`; `docs/LOCAL_DATASET_MANIFEST.md`; `05_ML_MODELS/comparison/results/README.md` |
| P2 | One pinned ML environment passes `pip check`, but lacks declared Hub dependency and FastAPI; no unified clean lock/install verified. | Validate `requirements-lock.txt` in a clean supported environment; document phase-specific setup and collector test environment; avoid claiming tests pass until rerun. | `05_ML_MODELS/requirements.txt`; `05_ML_MODELS/requirements-lock.txt`; `01_DATA_COLLECTION/backend/requirements.txt`; `README.md` |

### G. Final recommendation

**NOT READY FOR NEXT PHASE.** Canonical input data and provenance are unavailable; full current pipeline/window generation cannot be reproduced; current test suite has a failure and an environment import error; fresh four-class evaluation and genuine model manifests are absent; all four real-model CLI calls fail at manifest validation; live Hugging Face integration is unconfigured and untested; collector security/privacy and environment handoff remain incomplete. Do not begin Adaptive Kalman Filtering, EMA, ICS, cursor stabilization, real-time processing or desktop integration until every P0 acceptance criterion is satisfied and the verified suite passes.
