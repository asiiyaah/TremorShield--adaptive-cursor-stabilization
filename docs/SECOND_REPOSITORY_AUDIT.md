# TREMORSHIELD Second Repository Audit

Audit date: 2026-12-13
Scope: implementation through ML training and prediction. No Adaptive Kalman Filter, EMA, ICS, cursor stabilization, or desktop integration work was performed.

## Overall result

**Readiness: NOT READY** for the Adaptive Kalman Filter or desktop phase under the supplied acceptance criteria.

Substantial remediation code is now present: idle reconstruction accepts explicit paths and timestamp units; the generator and windowing/trainer CLIs use safer output handling; ML preflight checks participant overlap, labels, features, and leakage; the trainer can serialize fitted pipelines; a hard-label prediction script exists; collector validation and admin token handling were hardened; schema and run-documentation files were added. The prior remediation report records successful focused fixture checks and a full synthetic-generation run in the prior workspace.

The supplied ZIP and three members are now present under the ignored `01_DATA_COLLECTION/data/imported_combined/` directory. The main member is anonymized, cleaned and combined, not original raw recordings. Its 555,321 core observation records match the existing local cleaned candidate after ID normalization/sorting. This verifies row content correspondence, but not original source/consent or the transformation history. Four-label train/test tables are present and disjoint; their run manifest and canonical data lineage remain absent; the owner-approved mapping is now recorded below. `data/processed` CSVs and saved model result artifacts still show the older five-class task. All four owner-supplied `.joblib` artifacts are present locally, ignored or otherwise protected by Git rules, and have no adjacent training-run manifest. Their hashes, loading, pipeline steps, labels, 46-feature order, and one current-format fixture prediction each are verified below. Their training data, run hashes, and linkage to the screenshot metrics remain unverified. The data identity of the current cleaned candidate is strengthened, but the full training run and current four-class performance still cannot be reproduced from a provenance-backed, owner-approved dataset now. The project owner has approved the four-class mapping; dataset provenance and evaluation lineage remain unverified.

An isolated `05_ML_MODELS/.venv` was created and installed from pinned ML requirements. All four supplied model pipelines load without warnings and predict a valid class for a current 46-feature row. Four readable four-class screenshots are now available; their per-class support exactly matches the local 28,404-row test feature table. Neither screenshot nor artifact has a run manifest linking model, data, code, and metrics. This is compatibility and historical evidence only; no fresh evaluation was run.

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

- The ignored cleaned candidate exists at `03_SYNTHETIC_TREMOR_GENERATION/data/all_participants_cleaned.csv` (263,681,503 bytes; SHA-256 `85ba3ac2ed09fa0a6d6d68fb702dbc97b55a5b1cdf9469334e5520f778923c86`; 555,321 rows; 66 participants).
- The owner-designated root `data/windows` pair contains 103,778 train rows and 28,404 test rows, with disjoint 53/13 participants. Labels are lowercase forms of the four approved classes. Git tracks the test CSV (introduced at `d87e046`); the train CSV is ignored. Their generation relationship to the later condition-separated run is reconciled in the 2026-12-14 addendum.
- No original per-participant raw collection CSVs are present. The archive documents 66 source filenames and the combined master; core duplicates were checked, but source provenance, consent, raw cleaning row-removal counts, and an actual collector-to-cleaner run cannot be verified. The ZIP master and local cleaned candidate both parse `drag` consistently as bool (`False` 450,070; `True` 105,251), with no warning. The earlier warning is traced to generated idle rows: `add_idle_rows.py` writes `NaN` into the Boolean `drag` field, then the pipeline reloads the mixed Boolean/blank CSV with default pandas inference. It is a generated-output dtype issue, not a mixed-type source CSV. This issue is now corrected with nullable Boolean parsing/writing and verified by a round-trip test; the warning was not suppressed. `drag` is not used as an ML feature.
- The cleaner still assigns pseudonyms from sorted filenames on each invocation. Adding/removing a participant file can renumber IDs. A secure stable mapping is unresolved.
- Source inspection shows the cleaner uses full-row `drop_duplicates()`, not coordinate-only deduplication, and prints removed counts. It sorts by session/trial/timestamp and drops missing essential fields, nonfinite core time/coordinate/screen values, invalid screen dimensions and out-of-bounds coordinates. There is no real input on which to verify those rules or duplicate behavior. No synthetic data was substituted for missing participant data.
- `docs/LOCAL_DATASET_MANIFEST.md` records current local measurements; the hash was rechecked during this audit. The measurement does not establish source provenance or approval.
- `docs/LOCAL_DATASET_MANIFEST.md` records current local measurements; the cleaned candidate hash was rechecked. The archive import is separately hashed and classified as anonymized cleaned/combined data.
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

The master fix list is [PRE_NEXT_PHASE_FIX_LIST.md](PRE_NEXT_PHASE_FIX_LIST.md). Each item is assigned exactly one requested status below. Statuses reflect current source inspection and the test evidence recorded in this audit and its linked remediation report. The original register counts are a historical snapshot from before the latest full-generation verification; see the dated addenda below for current statuses.

| # | Checklist item | Status | Current evidence / remaining work |
|---:|---|---|---|
| 1 | Canonical raw data, provenance and manifest | PARTIALLY VERIFIED | The imported combined archive matches the cleaned candidate on compared rows. A separate external `raw data.zip` now supplies 66 collector-shaped CSVs; exact timestamp/elapsed reconciliation, consent, source version/date, and transformation history remain unresolved. |
| 2 | Run cleaner and record row counts/hashes | BLOCKED | The imported combined ZIP lacks individual CSVs. A separate external ZIP has 66 collector-shaped CSVs, but they are not in the cleaner's configured raw directory and their exact linkage to the cleaned master remains incomplete. |
| 3 | Collector-to-cleaner schema reconciliation | PARTIALLY VERIFIED | The combined cleaned file exposes original observation columns and matches the local cleaned core rows; original collector exports and an actual collector-to-cleaner run are missing. |
| 4 | Stable pseudonyms as participants change | NOT FIXED | Cleaner still numbers sorted files; adding/removing a file changes IDs. |
| 5 | Idle reconstruction honors input/output and preserves source | VERIFIED | Current CLI/caller propagation inspected; seconds/ms tests pass; full pipeline passed and preserved source; manifest records `timestamp_unit=seconds`. |
| 6 | Paths independent of CWD | VERIFIED | Pipeline, idle, windowing, and trainer use resolved/explicit paths; prior unrelated-CWD pipeline/test evidence recorded. Manifest Git lookup was hardened and exercised in the successful full pipeline run. |
| 7 | Canonical four-label window dataset | DECISION REQUIRED | Owner-approved mapping is implemented and local split files are present; verified dataset lineage is missing. |
| 8 | Diagnostic current four-class model metrics | PARTIALLY VERIFIED | Fresh diagnostic scores were reproduced on the owner-designated 28,404-row test CSV and match screenshot supports; model/data/run provenance remains unverified. Saved historical result CSVs remain five-class. |
| 9 | Final task/context mapping and idle class | DECISION REQUIRED | Owner-approved mapping is implemented; historical artifacts retain their lowercase class strings. |
| 10 | Versioned schema at every stage | PARTIALLY VERIFIED | Documentation contract added; CSV schema version is not embedded and raw-to-cleaned schema is unverified. |
| 11 | Explicit timestamp units | PARTIALLY VERIFIED | Idle reconstruction supports seconds/ms; windowing and idle reconstruction now require explicit seconds/milliseconds; source-unit provenance and embedded schema declaration still need confirmation. |
| 12 | Duplicate policy verified on real data | PARTIALLY VERIFIED | Source and idle-expanded input have zero exact duplicate rows; repeated timestamp keys are quantified and mostly simultaneous press/double-click events. Event-aware duplicate policy still needs review. |
| 13 | Invalid-value and outlier policy | PARTIALLY VERIFIED | Existing essential/finite/bounds filtering is documented; no agreed thresholds for outliers, impossible motion, or long gaps and no raw data counts. |
| 14 | Synthetic vs observed data distinction | VERIFIED | Source marks synthetic condition and idle generated rows; prior full pipeline and preservation checks recorded. |
| 15 | Train/test participant separation | VERIFIED | Trainer preflight rejects participant overlap; prior smoke test recorded. No current full data files to inspect. |
| 16 | Overlap handling/evaluation independence | PARTIALLY VERIFIED | Window overlap and participant grouping documented/test fixture recorded; no participant-level uncertainty analysis. |
| 17 | Target/provenance leakage checks | VERIFIED | Trainer excludes specified metadata and checks features; previous smoke evidence recorded. |
| 18 | Explicit trainer paths and validation | VERIFIED | Required train/test arguments, output protection, label/schema checks present; prior fixture run recorded. |
| 19 | Run protocol/provenance manifest | PARTIALLY VERIFIED | Pipeline manifest emitted successfully for a full candidate run and records the explicit timestamp unit and row counts; raw source lineage remains unverified. Git safe-directory handling was exercised through the generated pipeline manifest; source data lineage remains incomplete. |
| 20 | Persist fitted pipeline/model | PARTIALLY VERIFIED | Trainer saves pipelines; the supplied RF now loads, but source run/input hash/evaluation provenance is missing and no canonical model was trained in this checkout. |
| 21 | Standalone load/predict round trip | PARTIALLY VERIFIED | Synthetic-fixture trainer/predictor CLI smoke passed for all four classifiers. Supplied artifact CLI remains blocked by the missing genuine sibling run manifest. |
| 22 | Clear classifier naming | VERIFIED | Current trainer uses “Logistic Regression”; old historical filenames/metadata retain old name. |
| 23 | Per-class evaluation artifacts | PARTIALLY VERIFIED | Trainer writes per-class report/confusion data; prior smoke tested; no fresh canonical full-data results. |
| 24 | Probability/confidence/fallback contract | DECISION REQUIRED | Current predictor gives hard labels only; probability/ICS/fallback behavior needs owner decision. |
| 25 | Inference latency and window contract | DECISION REQUIRED | No target desktop/hardware latency bound or measurement. |
| 26 | Collection ID path traversal | VERIFIED | Server-generated UUID paths inspected; prior traversal check recorded. User ID remains content requiring privacy policy. |
| 27 | Admin default secret and auth | VERIFIED | No default token; fail-closed configuration and constant-time comparison visible; prior direct route tests recorded. |
| 28 | WebSocket validation, limits, ownership | PARTIALLY VERIFIED | Validation and limits present; prior fake-socket checks recorded. Session UUID is bearer access, no separate ownership auth; no live/browser tests. |
| 29 | Lifecycle/concurrency/overwrite tests | PARTIALLY VERIFIED | Direct lifecycle tests cover one active socket, finished-session rejection, finish/archive flow, and safe generated paths. Multi-process and live-browser/concurrent-client behavior remain untested. |
| 30 | Consent, retention and transfer policy | DECISION REQUIRED | No data-owner policy supplied. |
| 31 | Phase status accuracy across docs | PARTIALLY VERIFIED | Root README and `PROJECT_STRUCTURE.md` corrected; some detailed module/experiment docs remain historical and need a full consistency pass. |
| 32 | Implemented versus planned architecture | VERIFIED | Root README and schema/report state explicitly that filtering/desktop are not implemented; source inventory confirms no code there. |
| 33 | Unified tested environment/dependency lock | NOT FIXED | Per-phase requirements remain; no unified lock/constraints verified. |
| 34 | Generated artifact provenance/inventory | PARTIALLY VERIFIED | Cleaned input and feature CSVs exist locally but lack trusted source/run lineage; legacy five-class results are inventoried; RF binary has no adjacent run manifest. |
| 35 | Archive and cleanup decision | PARTIALLY VERIFIED | No files were removed; historical outputs were preserved. No complete archival/provenance index exists. |
| 36 | Model/data licensing review | DECISION REQUIRED | Redistribution and packaging rights for participant and RobustPDX data are not established. |
| 37 | Python environment available and recorded | PARTIALLY VERIFIED | Created `05_ML_MODELS/.venv`; installed artifact-matching NumPy/scikit-learn and ML requirements. No unified cross-phase lock exists. |
| 38 | Non-destructive test suite rerun | PARTIALLY VERIFIED | 18 unit tests passed; all four model artifacts loaded and predicted on a current-format row. Synthetic four-model train/predict smoke and full generation pipeline passed. The supplied ZIP was CRC-checked and inspected; no fresh model fit/evaluation was run. |
| 39 | Fresh end-to-end current-data pipeline | PARTIALLY VERIFIED | Full idle and synthetic generation completed successfully from the existing cleaned candidate; the cleaner cannot run from this ZIP and full-size window extraction did not complete within >10 minutes. |
| 40 | ML phase acceptance gates met | NOT FIXED | Missing dataset provenance/fresh metrics, RF run manifest, and owner decisions prevent acceptance. |
| 41 | Stable desktop/inference interface definition | PARTIALLY VERIFIED | Schema and hard-label prediction described; confidence, safe fallback, timing and runtime interface remain open. |
| 42 | Start future stabilization/desktop only after gates | NOT APPLICABLE | Future phase work is explicitly out of scope and was not started. |
| 43 | Mark legacy five-class results historical and regenerate a consistent four-class evaluation suite | PARTIALLY VERIFIED | Five-class processed tables, four model prediction/metric sets, four confusion images, and comparison distribution/summary are identified above. All supplied result READMEs now mark five-class outputs historical and the four-label local feature files are inventoried. Regeneration remains blocked until dataset lineage is established. |
| 44 | Define verified model artifact storage and offline desktop model-pack delivery | PARTIALLY VERIFIED | The target split (GitHub for code/metadata, external versioned storage for large development artifacts, local model bundle in the eventual Windows installer) is recorded above. The artifact store is not selected/configured; RF provenance/manifest and installer checksum, offline inference, licensing, and version-update checks remain outstanding. |
| 45 | Verify the owner-provided RF checksum, training provenance, and prediction manifest | PARTIALLY VERIFIED | Local artifact size/hash/type/features/classes and fixture prediction are verified; no trusted upstream checksum/source lineage or sibling `run_manifest.json` is present. Preserve the binary and complete provenance/manifest verification before using it as a released model. |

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

## Remaining owner decisions and prerequisites

1. Supply the 66 original per-participant CSVs or data-owner confirmation of the combined package’s collection/source history, plus consent/privacy policy, source version/date, and cleaning lineage. The combined file matches the local cleaned candidate on checked observation fields, but is not original raw data.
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

**NOT READY.** All four supplied model artifacts load and are interface-compatible with the current four-class feature schema, but its verified provenance and required adjacent run manifest are missing. Original participant recordings are absent; the combined cleaned archive matches the local cleaned candidate on compared observation fields, but its original source/consent is unverified. Four-label windows exist and are disjoint; canonical dataset/run lineage is outstanding; mapping approval is recorded. Existing evaluation artifacts still include five-class outputs. Full fresh evaluation of Random Forest, KNN, Logistic Regression, and SVM across all output types is blocked until canonical data are supplied and verified. External model storage, eventual offline installer packaging, and broader tests/security/privacy/dependency handoff remain unverified. Preserve historical results and do not treat them as current performance. Phase 06/07 implementation remains out of scope until all ML acceptance gates are genuinely satisfied.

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
| Fresh diagnostic four-model evaluation | VERIFIED as diagnostic | Completed on exact corrected test CSV; source/consent and artifact-to-training lineage remain unverified |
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
| Full-size fresh window extraction | VERIFIED with lineage limits | Condition-separated output exists with 105,219 train and 53,692 test windows; root-pair feature values do not fully match and root generation metadata is absent |
| Leakage in existing feature tables | VERIFIED for inspected tables | 0 participant/session overlap; 0 exact or 6-decimal rounded feature-vector cross-split matches |
| Feature order and window contract in existing tables | VERIFIED for inspected tables | 46 ordered features match JSON; 500 ms windows; all nine original task values present |
| Model artifact hashes/interface/settings | VERIFIED as artifact inspection | Four model hashes and pipeline parameters recorded; 46-feature interface loads |
| Model training dataset, split and date | BLOCKED | Missing run manifest/input hashes/split identity; filesystem modified time is not training provenance |
| Provenance-verified model evaluation | BLOCKED | Diagnostic evaluation completed; authentic artifact-to-training data/run linkage and provenance remain unavailable |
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

The repository test suite passed 22 tests with `python -B -m unittest discover -s tests -v`. This verifies existing contracts, including nullable Boolean behavior, feature/window behavior, condition-separated test outputs, and model bundle checks; it does not substitute for data lineage or model provenance evidence.

## Independent data-run verification — 2026-12-14

This addendum supersedes the earlier status that full-size fresh window generation was blocked. The previous full run is independently checked below; no regeneration was needed.

- **VERIFIED — Manifest and output integrity:** SHA-256/size checks passed for the 555,321-row cleaned candidate, 709,849-row idle-expanded table, train/test pipeline inputs, participant split, 46-feature JSON, and all eight condition-separated output feature/index CSVs. Feature order exactly matches the recorded JSON.
- **VERIFIED — Split and window contract:** 105,219 train windows/53 participants; 53,692 test windows/13 participants. Indexed participants agree with the seed-42 split assignment. Participant, participant/session, and participant/session/trial overlap are zero. All windows have unique IDs and remain in their participant/session/trial/tremor-condition group. Durations meet the 200–500 ms rules; clean and tremor test conditions remain separate.
- **VERIFIED — Four-class output:** both window outputs contain exactly Navigation, Clicking, Dragging, and Idle. Per-split counts and missing feature cells are in `LOCAL_DATASET_MANIFEST.md` and the generation manifest.
- **BLOCKED — Cleaner on original data:** the imported evidence is an anonymized cleaned combined master, not the per-participant raw CSVs expected by the cleaner; the raw input folder is empty. Original source history, consent, and stable cross-rerun identity policy remain unresolved.
- **IMPORTANT DATASET DISTINCTION:** the previously evaluated 28,404-row test CSV and its screenshot-matching metrics are not the same file as the newly generated 53,692-window condition-separated test output. No metric from the 28,404-row table is attributed to the 53,692-row output.
- **BLOCKED — Training provenance:** these data checks do not establish which dataset trained the four supplied model artifacts. No training was started and no model was changed.

Independent verification used Python 3.12.10 with `-B` in `05_ML_MODELS/.venv`; hash, schema, split, class, ID, duration, and boundary assertions passed. See `generation_manifest_condition_separated.json` for recorded input/output hashes and counts.

## Shared schema, artifacts and local inference — 2026-12-14

- **VERIFIED — Central schema:** added `05_ML_MODELS/models/ml_schema.json` and `common/schema.py`. The manifest pins feature/label versions, the ordered feature-list SHA-256, the approved four labels and mapping, and existing 500 ms / 100 ms window settings. Windowing and trainer now read the shared contract; feature calculations and order are unchanged.
- **VERIFIED — Artifact identity, BLOCKED — provenance:** current local files are KNN 39,023,248 B / SHA-256 `3f66f4e4…07a316`; Logistic Regression 4,281 B / `b8658d8a…9fc06b`; Random Forest 219,421,010 B / `493efeb4…ad377`; SVM 5,621 B / `30148f43…e87890`. No model has an adjacent run manifest. File hashes are identity only; do not mistake them for trusted provenance or approval.
- **VERIFIED — Pre-load inference checks:** `common/inference.py` rejects absent/unapproved manifests and checks schema version/hash/order, classes, artifact checksum and size before deserializing. `predict_from_windows.py` and the new single-record CLI use that shared service. New training manifests record schema versions and per-artifact hashes but mark approval and provenance `UNVERIFIED` until reviewed.
- **VERIFIED, LIMITED — Compression experiment:** a temporary compression-level-3 Random Forest candidate measured 57,671,565 B (26.28% of original) with identical predictions on a 2,000-row subset. This did not evaluate full metrics or establish provenance; the candidate was not retained and the supplied model was not modified.
- **PARTIALLY VERIFIED — Distribution:** at 219,421,010 B, RF favors a separate model package over installer bundling. No redistribution license/permission or approved host is recorded. GitHub Release assets are a reasonable first choice if the owner approves redistribution and repository access; private object storage is appropriate when access must be restricted. Existing Hugging Face utilities remain optional and mocked-only; no live transfer or EXE test is claimed.
- **VERIFIED — Test suite:** Windows/Python 3.12 repository venv, `python -B -m unittest discover -s tests -v`: 29 passed, 0 failed/errors/skipped. Inference tests include a genuinely fitted and serialized sklearn pipeline, reordered-feature rejection, and checks that unapproved/hash-mismatched bundles are rejected before deserialization. Collector tests include separate session-secret authentication. No unmanifested production artifact was loaded through the new service.

The local integration contract is in `docs/ML_INTEGRATION_CONTRACT.md`; runtime pins are in `05_ML_MODELS/requirements-runtime.txt`. Overall readiness remains **NOT READY** because source/consent lineage and training provenance remain unresolved, and the existing binaries are intentionally rejected until approved manifests exist.

### Collector authentication clarification — 2026-12-14

The earlier audit notes that the WebSocket session UUID was a bearer capability. That issue is corrected in the current code: session creation returns an independent random secret; only its SHA-256 is stored; the WebSocket requires the secret in its initial authentication frame and acknowledges only successful authentication. Lifecycle tests now include wrong-secret rejection. This is session-level access control, not participant identity verification. Public deployment still requires HTTPS, proxy-level rate limiting and resource limits; the repository does not establish the deployed proxy topology or consent/retention policy.

## Dataset provenance and canonical evaluation follow-up — 2026-12-14

- **VERIFIED — supplied source-shaped archive:** `raw data.zip` contains 66 CSV members with one consistent collector-like schema and 555,321 records total; it was inspected without extraction. Archive path safety passed. Aggregate values match the cleaned candidate for 12 of 14 core fields. Timestamp and elapsed-time marginal distributions differ; exact row multiset comparison fails. Source-to-cleaned event lineage is therefore **PARTIALLY VERIFIED**, not proven.
- **CORRECTION — canonical paths:** the owner confirmed the plural `05_ML_MODELS/data/windows/` paths. The earlier check of singular `data/window/` was incorrect; both plural-path CSVs now have verified stats and diagnostic model results documented in the correction addendum below.
- **VERIFIED — artifact identity:** four local model hashes/sizes are unchanged and recorded in `LOCAL_DATASET_MANIFEST.md`; no adjacent training run manifests exist. Previously recorded load/schema compatibility does not prove training data, run settings, or metric linkage. Inference still rejects unmanifested artifacts; no trust-gate bypass or retraining occurred.
- **REPORTED BY PROJECT OWNER:** website collection, individual file transfer by email and later combination, verbal permission reportedly sought/agreed to, no written consent statement/checkbox, and research/model training for distribution as intended uses. Email records and participant-level consent evidence were not inspected. Exact wording and explicit model-redistribution scope remain undocumented; dataset redistribution is a separate unapproved question.
- **VERIFIED — collector implementation boundary:** source implements browser WebSocket collection, per-session task CSVs, session archive/combined CSV creation and optional Brevo HTTPS email. Deployed HTTPS, proxy rate limits, resource limits, retention, backups and transfer policy remain deployment/owner decisions, not source-verified facts.

No pipeline rerun, evaluation, training, model load through a bypass, archive extraction, or source/data/model changes were performed. See `docs/DATA_COLLECTION_AND_PROVENANCE.md` for evidence and pending items.

## Corrected dataset paths and diagnostic evaluation — 2026-12-14

The owner corrected the previous path spelling: canonical files are the existing plural `05_ML_MODELS/data/windows/train_ml_features.csv` and `test_ml_features.csv`. The earlier missing-file result checked the wrong singular folder; it is superseded. The exact files now have fresh size/hash/row/schema/label/identity checks and a four-model diagnostic evaluation recorded in `LOCAL_DATASET_MANIFEST.md`.

| Model | Accuracy | Balanced accuracy | Macro precision | Macro recall | Macro F1 | Weighted F1 | Dragging recall |
|---|---:|---:|---:|---:|---:|---:|---:|
| Random Forest | 0.941804 | 0.915353 | 0.954650 | 0.915353 | 0.931007 | 0.939962 | 0.726669 |
| KNN | 0.800591 | 0.732922 | 0.763248 | 0.732922 | 0.736052 | 0.782182 | 0.221323 |
| Logistic Regression | 0.928003 | 0.893750 | 0.942499 | 0.893750 | 0.911564 | 0.924873 | 0.652124 |
| SVM | 0.904063 | 0.835367 | 0.933134 | 0.835367 | 0.854601 | 0.891251 | 0.402196 |

All matrices use actual rows and predicted columns in order Navigation, Clicking, Dragging, Idle. They are recorded in the dataset manifest. Results are diagnostic: model bytes load and predict on this test CSV, but none has a trusted adjacent training manifest. No model was retrained; the production inference trust gate was not changed. Dataset checks found zero participant, participant/session, participant/session/trial, window-ID, and exact-feature-vector overlap. The test is condition 0 only while train includes conditions 0 and 1. Missing cells are exclusively `path_straightness` (11,980 train; 2,840 test); no infinities were found. The supplied raw ZIP lineage caveat remains unchanged: timestamp/elapsed values differ and exact event-row reconciliation fails.

## Corrected canonical path and full diagnostic model evaluation — 2026-12-14

**Correction to prior addendum:** the owner-designated canonical files are `05_ML_MODELS/data/windows/train_ml_features.csv` and `test_ml_features.csv` (plural `windows`). The previous missing-path result incorrectly checked the singular directory. Both correct files exist; see detailed hashes/schema/counts in `LOCAL_DATASET_MANIFEST.md`.

The 103,778-row train and 28,404-row test sets have matching ordered 46-feature schemas and four labels (CSV casing lowercase). Training has 53 participants/53 participant-session pairs; testing has 13/13. Participant, participant/session, participant/session/trial, window-ID, and exact-feature-vector intersections are zero. Full-row and composite window-identity duplicates are zero. The source-file identity column is unavailable. The test contains only tremor_status 0; training has statuses 0 and 1, so test evidence does not cover tremor-condition robustness. All missing feature cells are `path_straightness`; no infinite features were found. This is a bounded schema/split check, not proof against every indirect leak.

All four existing artifacts loaded and completed a direct diagnostic `predict` evaluation in the pinned ML environment against test SHA-256 `6f275b3774ccca1a479925dae8387587b5aec4b10c1fa28421340e602a4e30b6`, using the exact central feature order and fitted pipelines. No rows were dropped; no prediction warnings occurred. Results (accuracy / balanced accuracy / macro precision / macro recall / macro F1 / weighted F1 / Dragging recall):

| Model | Accuracy | Balanced accuracy | Macro precision | Macro recall | Macro F1 | Weighted F1 | Dragging recall |
|---|---:|---:|---:|---:|---:|---:|---:|
| Random Forest | 0.941804 | 0.915353 | 0.954650 | 0.915353 | 0.931007 | 0.939962 | 0.726669 |
| KNN | 0.800591 | 0.732922 | 0.763248 | 0.732922 | 0.736052 | 0.782182 | 0.221323 |
| Logistic Regression | 0.928003 | 0.893750 | 0.942499 | 0.893750 | 0.911564 | 0.924873 | 0.652124 |
| SVM | 0.904063 | 0.835367 | 0.933134 | 0.835367 | 0.854601 | 0.891251 | 0.402196 |

The complete per-class scores and confusion matrices are in the dataset manifest. Values match the supplied screenshot metrics at their displayed precision. All remain diagnostic because existing artifacts lack trusted training-run manifests. The notebook presently reads `data/processed/`, has no input hashes or split manifest, and does not export these artifacts. Model preprocessor median statistics match the present train medians within floating-point precision, but this is not proof the estimators were fit only on this exact train CSV. The production inference gate remains unchanged and rejects unmanifested artifacts.

The raw ZIP finding remains unchanged: 66 collector-shaped CSVs/555,321 rows; 12 of 14 checked core field distributions match the cleaned candidate, but timestamp/elapsed distributions differ and exact row reconciliation fails. Website collection and email transfer are owner-reported; consent wording and model-redistribution scope remain unverified. No code, CSV, model, schema, historical result, or owner-supplied file was changed. No training occurred.

## Dataset-generation reconciliation and fit-provenance addendum — 2026-12-14

The owner-designated root feature pair is distinct from the newest run output. Root train/test are 103,778/28,404 rows; latest condition-separated train/test are 105,219/53,692. Their ordered feature names and manifest window parameters agree, and the participant assignments are identical, but root feature values are not reproducible from the latest files: among matching root IDs, 10,824 train and 3,233 test rows differ in at least one model feature. Root has 1,441 fewer train Idle and 551 fewer test Idle windows than the first generated output. The condition-separated test contains 26,846 clean and 26,846 tremor windows after excluding 2,109 unpaired non-Idle windows. Corrected test rows differ in feature values and IDs from intermediate clean rows even when metadata keys align. Root generation metadata is missing; both generated manifests record a dirty worktree and distinct `windowing.py` hashes, so the precise historical feature-value cause is not established.

The prior owner instruction remains the canonical designation for the root pair in connection with existing diagnostic model results. The generation manifest calls the later files corrected/condition-separated and supersedes the sibling intermediate output, but does not explicitly replace the root pair. No newer-run model metrics exist; the four diagnostic scores apply only to root test hash `6f275b3774ccca1a479925dae8387587b5aec4b10c1fa28421340e602a4e30b6`.

The models' median imputer statistics match all 46 root training feature medians within `1e-12`, compared with 18/46 for the newer generated training file. This is suggestive of preprocessing fit on root training data, not proof of full model training provenance or no leakage. `path_straightness` is NaN when computed path length is zero; all missing cells in root tables meet that condition. The stored median-imputation pipeline handles these values during prediction. No behavior was changed.

The broader ML READMEs were inspected but not changed in this focused five-document update. `05_ML_MODELS/data/windows/README.md` still describes the root tables as ignored/noncanonical, and `05_ML_MODELS/README.md` describes the newer condition-separated output separately from existing evaluation. These older statements should be reconciled in a later documentation pass; the owner-designated paths and Git tracking facts above are the current evidence.

This reconciliation was documentation and read-only inspection only. Tests were not rerun; no code changed. `git diff --check` passed. All five documentation changes remain uncommitted and unstaged, and nothing was pushed.


## Local corrected-generation experimental ML run — 2026-12-15

This dated update supersedes earlier audit statements that no evaluation existed for the corrected generation. Its results are experimental and do not clear upstream lineage or production approval.

The new corrected generation `05_ML_MODELS/data/windows/window_generation_corrected_20261215T161742Z/` passed fresh local checks: all 16 manifest input/output hashes matched, the authoritative feature order and approved four-class mapping matched, train/test participant overlap was zero, clean/tremor test IDs were disjoint and balanced by class, and no infinite feature values were present. It contains 103,991 train windows and 52,754 test windows (26,377 per condition). The exact generation manifest and feature CSV hashes, including all metrics, are recorded in `LOCAL_DATASET_MANIFEST.md`.

A new local run, `local_corrected_20261215T175528Z`, trained Random Forest, KNN, Logistic Regression and SVM with the existing model configurations and evaluated clean, tremor and combined test conditions. Combined accuracy/macro F1/Dragging recall were respectively RF 0.946431/0.939729/0.804296; KNN 0.855347/0.808322/0.405630; Logistic Regression 0.929730/0.920377/0.769630; and SVM 0.931285/0.921719/0.746815. The clean/tremor condition metrics and per-class results are in the local run report and machine-readable files. Owner-provided Colab numbers are separately labeled external references, not local results. Logistic Regression emitted a convergence warning at its existing `max_iter=1000`.

The four new per-model manifests record `dataset_integrity_status=VERIFIED`, `upstream_provenance_status=UNVERIFIED`, `approval_status=UNVERIFIED`, and `provenance_status=UNVERIFIED`. Artifact hashes and a 34-file inventory were checked; independent reevaluation reproduced scores and confusion matrices. The shared inference contract remains unchanged and rejected the new RF on its unverified approval status. No model was promoted.

This experimental result does not resolve original participant-file availability, raw-to-clean row reconciliation, or the complete upstream cleaning lineage. Historical datasets/results remain preserved. Five focused unittest checks passed; full pytest baseline and suite execution remain blocked because pytest is not installed and package-index DNS failed during the permitted dependency-install attempt.
