# TREMORSHIELD ML-Phase Remediation Report

> **Execution record with latest verification.** Current status is synchronized with [SECOND_REPOSITORY_AUDIT.md](SECOND_REPOSITORY_AUDIT.md). The cleaned input and four-label window tables are present locally and hash-recorded; raw-source lineage and consent remain unverified. All four supplied model files were rechecked against the current four-class interface. No fresh model accuracy metrics are claimed.

Updated: 2026-12-13  
Decision: **Not ML-phase ready; do not begin Phase 06/07 implementation yet.**  
Scope: safe remediation through the existing data and ML implementation. Adaptive Kalman, EMA, ICS, cursor stabilization, and desktop processing were not implemented.

## 1. Summary

The path, timestamp-unit, data-preservation, collector-input validation, ML preflight, and model-artifact issues that could be addressed without inventing data or owner policy were corrected. The full synthetic pipeline ran successfully from an unrelated working directory to a temporary output folder. Its input was not changed. Idle reconstruction and windowing were checked on fixtures, and training/model loading were checked on a small, clearly synthetic smoke fixture.

No new full-data four-class model metrics are reported. A full real-data generation→windowing→training attempt ran for an extended period and was interrupted before the actual training report was available. Previously saved five-label scores remain historical only.

## 2. Architecture and data status

Current source flow:

```text
browser collection → cleaning → synthetic generation and participant split
→ overlapping-window feature extraction → classifier training/evaluation
→ optional hard-label prediction from a saved pipeline
```

The local cleaned input exists at `03_SYNTHETIC_TREMOR_GENERATION/data/all_participants_cleaned.csv`; it is ignored by Git. It has 555,321 rows, 66 participants, 37 columns, and SHA-256 `85ba3ac2ed09fa0a6d6d68fb702dbc97b55a5b1cdf9469334e5520f778923c86`. Its provenance, canonical status, source version/date, and consent are unknown. The raw collection CSVs needed to verify the cleaner are not present. See [LOCAL_DATASET_MANIFEST.md](LOCAL_DATASET_MANIFEST.md).

The current four-label mapping is retained provisionally, as directed: normal/fast/slow → navigation; click/double-click/precision/target-selection → clicking; drag → dragging; idle → idle. This is not final scientific approval. Historical comparison artifacts include `target_selection` as a separate fifth class and must not be presented as current four-class results.

At the time this report was written, it recorded KNN, Logistic Regression, SVM, and Random Forest `.joblib` files as copied. The first second-audit inventory did not find the owner RF artifact; it has since been confirmed at the ignored local path and inspected. See the latest artifact hash, load, feature, class, and prediction evidence in `SECOND_REPOSITORY_AUDIT.md`. The 46 listed feature names match the current windowing feature set. Metadata versions were scikit-learn 1.6.1 and NumPy 2.4.6; the local audit venv now uses those versions and successfully loaded the supplied RF model. Training provenance remains unverified.

## 3. Checklist status

Status labels follow the supplied readiness checklist.

### P0 — Reproducible data-to-ML baseline

| Checklist concern | Status | Evidence / remaining work |
| --- | --- | --- |
| Canonical raw collection data and provenance | BLOCKED BY MISSING DATA | Raw participant CSVs are absent. A local cleaned file is identified and hashed, but its origin, consent, version/date, and canonical status need the data owner. |
| Run cleaner and record row-removal counts | BLOCKED BY MISSING DATA | `02_DATA_CLEANING/data/raw/` has no raw CSVs. Cleaner was not run against nonexistent raw data. |
| Collector-to-cleaner fields and units | FIXED BUT NOT RUNTIME-VERIFIED | Collector emits time, coordinates, viewport dimensions, task/event/session/trial, and target data required by cleaner. The collector uses monotonic seconds; the local cleaned file also uses seconds. No actual collector-export file was available for a browser-to-cleaner test. |
| Stable participant pseudonyms across new inputs | REQUIRES PROJECT-OWNER DECISION | Cleaner renumbers based on sorted filenames; generator's seeded mapping is repeatable only for a fixed input participant set. A secure external mapping or keyed-secret policy is needed. No secret or identity mapping was invented or stored. |
| Idle reconstruction honors caller paths and preserves input | FIXED AND TESTED | Added `--input`/`--output`, explicit path passing from pipeline, same-file and overwrite guards, seconds/milliseconds detection, unit-preserving 10 ms intervals, and numeric-safe source-row verification. Temporary tests pass for both units and confirm input preservation. |
| Paths independent of current working directory | FIXED AND TESTED | Pipeline relative paths resolve from repo root; idle script is addressed by its source path; windowing paths resolve from repo root; trainer requires explicit inputs. Full pipeline passed from an unrelated CWD. Windowing and trainer smoke checks used explicit temporary paths. |
| Canonical four-label window dataset | REQUIRES PROJECT-OWNER DECISION | Four-class mapping remains provisional. Fixture windowing produced all four classes and matching schemas, but no owner-approved canonical dataset is declared. |
| Fresh four-class model metrics on canonical data | NOT FIXED – REASON DOCUMENTED | No full actual-data model training report completed. Do not claim the historical 0.7651 accuracy, 0.7304 balanced accuracy, or 0.7305 macro F1 as current results. |

### P1 — Data semantics and integrity

| Checklist concern | Status | Evidence / remaining work |
| --- | --- | --- |
| Task/context mapping | REQUIRES PROJECT-OWNER DECISION | User selected the current four classes provisionally. Project-owner final approval is still required for target-selection/precision grouping and idle-as-class semantics. |
| Versioned stage schema descriptions | FIXED BUT NOT RUNTIME-VERIFIED | Added [DATA_AND_ML_SCHEMA_CONTRACT.md](DATA_AND_ML_SCHEMA_CONTRACT.md). CSVs do not embed a schema version, and real raw-to-cleaned contract verification is blocked. |
| Timestamp semantics | FIXED AND TESTED | Inspection found the local file's timestamps are seconds (first 20,000 rows: median positive interval ≈0.0167 s), whereas idle reconstruction assumed milliseconds. Reconstruction now infers scale from timestamp and elapsed time. Seconds/ms fixture tests pass; the full pipeline was rerun successfully. |
| Duplicate behavior | NOT FIXED – REASON DOCUMENTED | Cleaner removes exact full-row duplicates. Whether to remove repeated coordinates or other near-duplicates needs a scientific policy; no broader deduplication was applied. |
| Invalid rows/outliers | NOT FIXED – REASON DOCUMENTED | Existing essential-field, finite-value, screen-size, and coordinate checks remain. No approved speed/acceleration, long-gap, or outlier thresholds exist. Raw input absence also prevents row-level accounting. |
| Synthetic versus observed data | FIXED AND TESTED | Pipeline records clean/tremor condition; idle additions are stationary and have no fabricated event/action. Full pipeline passed on a temporary output, and unit tests verify originals remain unchanged. Synthetic amplitudes remain experimental, not clinical measures. |
| Participant/session split assertions | FIXED AND TESTED | Pipeline reported 53 train / 13 test participants from 66. Trainer now rejects overlapping participant IDs. A full trainer run on the generated real-data windows did not finish. |
| Window correlation/overlap | FIXED BUT NOT RUNTIME-VERIFIED | Window guide/schema docs record 500 ms duration, 100 ms stride, 400 ms overlap. Windows remain grouped inside upstream participant splits. No participant-level uncertainty analysis was run. |
| Feature leakage and schema checks | FIXED AND TESTED | Trainer excludes labels, condition, IDs, split, source task, and time bounds; verifies matching numeric features and all four provisional labels in both splits. Smoke fixture passed. |

### P1 — ML artifact, evaluation, and inference

| Checklist concern | Status | Evidence / remaining work |
| --- | --- | --- |
| Explicit trainer configuration and output paths | FIXED AND TESTED | Trainer requires `--train`/`--test`; `--outdir` is explicit or unique. Existing non-empty outputs are protected. |
| Run provenance | FIXED BUT NOT RUNTIME-VERIFIED | Pipeline and ML manifests record source/window input hashes, generated split hashes/rows, feature order, participant-set hashes/counts, versions, four-label mapping, window parameters, and classifier settings. Pipeline manifest helper and ML manifest were smoke-tested. Full-data post-manifest run was not produced; raw-cleaning lineage remains unknown. |
| Model persistence | FIXED AND TESTED | The updated trainer saves sklearn pipelines; a smoke test produced four artifacts. The separately supplied KNN/Logistic/SVM/Random Forest artifacts were copied but not loaded due to version differences. |
| Standalone prediction | FIXED AND TESTED | Added `predict_from_windows.py`; checks manifest feature requirements and emits hard labels. Test smoke predictions matched the in-memory Random Forest predictions for 8 fixture rows. |
| Model naming | FIXED AND TESTED | Display name is now Logistic Regression. Historical result filenames are preserved as historical artifacts. |
| Per-class evaluation artifacts | FIXED AND TESTED | Training writes a per-class classification report, raw and normalized confusion matrix CSVs, confusion plots, aggregate metrics, and model comparisons. Verified on smoke data only. |
| Probability/confidence contract | REQUIRES PROJECT-OWNER DECISION | Current inference intentionally emits hard labels only. No calibrated probability, low-confidence fallback, or ICS contract is claimed. |
| Inference latency/window contract | NOT FIXED – REASON DOCUMENTED | No desktop target or accepted latency bound; no latency measurement was made. |

### P1 — Collector security and handling

| Checklist concern | Status | Evidence / remaining work |
| --- | --- | --- |
| Client identifier used in filesystem paths | FIXED AND TESTED | Session folders and CSV names use server-generated UUIDs; direct test used `../outside` and confirmed no path escape. `user_id` remains data and email content, so consent/pseudonym policy is still required. |
| Default admin credential and comparison | FIXED AND TESTED | No code default; endpoints fail closed until `ADMIN_TOKEN` is configured. Uses `hmac.compare_digest` and `X-Admin-Token`. Direct missing/wrong/correct-token checks passed. |
| Download path traversal | FIXED AND TESTED | Admin download requires a basename and resolved path under the data directory. Traversal test rejected. |
| WebSocket validation and bounds | FIXED AND TESTED | Validates object/JSON shape, payload bytes, batch/session limits, task/event/button, numeric finite coordinates and dimensions, trial ID, target ID, and nondecreasing timestamps. Direct fake-WebSocket test passed. A live browser test was not run. |
| Session lifecycle, concurrency, and file overwrite cases | NOT FIXED – REASON DOCUMENTED | Disconnect flush and one valid event were directly tested. Two concurrent clients, repeated finish, browser task transitions, ZIP lifecycle, and multi-process deployment were not tested. |
| Privacy, consent, retention, and transfer | REQUIRES PROJECT-OWNER DECISION | No study policy was supplied. Admin routes now require a deployment secret; production HTTPS and reverse-proxy rate limiting are documented, not enforced by the app. |

### P2 — Docs, artifacts, dependencies, validation, and handoff

| Checklist concern | Status | Evidence / remaining work |
| --- | --- | --- |
| Phase status and documentation | FIXED BUT NOT RUNTIME-VERIFIED | Root docs, module READMEs, window guide, schema contract, dataset manifest, audit, and this report distinguish implemented vs incomplete phases. Adaptive Kalman and real-time processing remain in progress. |
| Setup and dependency lock | NOT FIXED – REASON DOCUMENTED | Python 3.12.10 and core ML imports were verified. Backend requirements installed into the existing venv. Requirements still differ across stages and there is no unified tested lock/constraints file. |
| Artifact provenance and historical results | FIXED BUT NOT RUNTIME-VERIFIED | Local cleaned file is hashed and identified; old five-label artifacts are documented as historical. Existing data, plots, notebook, and results were preserved. A complete provenance manifest for those historical artifacts is absent. |
| Archive/cleanup and licensing | NOT FIXED – REASON DOCUMENTED | No files were deleted or archived. RobustPDx redistribution/model use rights were not verified; obtain dataset license/permission details before packaging or redistribution. |
| Automated focused tests | FIXED AND TESTED | Added and ran `tests/test_data_ml_contracts.py` (3 tests). Additional trainer/serialization/inference and collector checks ran as temporary inline smoke tests. Full collection-to-training acceptance suite remains outstanding. |
| Full end-to-end current ML validation | NOT FIXED – REASON DOCUMENTED | Full synthetic generation passed. A full real-data windowing/training run was interrupted after prolonged execution; no current full-dataset metrics or latency results are available. |
| Phase handoff interfaces | FIXED BUT NOT RUNTIME-VERIFIED | Schema contract documents coordinate/time conventions, window features, labels, and hard-label prediction. Confidence, safe fallback, and real-time latency remain owner decisions. No phase 06/07 code was added. |

## 4. Full pipeline evidence

The corrected full synthetic pipeline ran from a temporary unrelated CWD using the local cleaned CSV and a fresh temporary output folder:

- Input: 555,321 rows; 66 participants.
- Idle reconstruction: 709,849 output rows, including 154,528 stationary additions.
- Participant split: 53 train / 13 test.
- Generated combined sets: 567,853 train rows and 283,992 test rows.
- Pipeline exit status: 0; source file reported unchanged.

These outputs were temporary and were not used to claim model performance. Pipeline split results do not verify source-data provenance or label scientific validity.

## 5. Earlier validation record (superseded where noted below)

- Environment: Windows 11; Python 3.12.10. Core ML packages import; `pip check` reports no broken requirements. Collector dependencies were installed from its declared requirements. `httpx` is not declared/installed, so FastAPI TestClient was unavailable.
- Earlier AST parse: 33 repository Python files outside `venv/` parsed. Latest addendum below records 38 files.
- Earlier unit tests: 3 passed. Latest addendum below records the current 18-test result.
- Idle CLI fixture: passed from an unrelated working directory; input unchanged, output created only in a temporary directory.
- Windowing fixture: passed with all nine source tasks, seconds in train and milliseconds in test, four mapped labels, and identical feature schemas.
- Trainer/prediction fixture: passed; generated four fitted pipelines, per-class reports, raw/normalized confusion CSVs, run manifest, and predictions. Reloaded Random Forest outputs matched the in-memory predictions for all 8 fixture rows.
- The prior Random Forest-only artifact check is superseded by the latest addendum: all four supplied models were loaded and made a current-format fixture prediction. Full provenance and performance remain unverified.
- Pipeline manifest helper: passed with temporary CSVs and wrote input/output hashes and split metadata.
- Collector direct checks: passed for generated storage path, missing/wrong/correct admin token, traversal rejection, invalid task, valid event, and disconnect flush. Test files were written only under a temporary directory. Browser and deployed service were not tested.
- Earlier full pipeline passed. A fresh full candidate run also passed; see the latest addendum below.
- Full real-data windowing/training: the combined command was interrupted after a prolonged run; there is no stage-completion evidence or fresh full-data metric to report.
- Earlier `git diff --check`: passed.

Synthetic smoke-test predictions and metrics are code-path evidence only; they are not reported as project performance.

## 6. Files modified or added

Modified:

- `01_DATA_COLLECTION/backend/main.py`
- `01_DATA_COLLECTION/.env.example`
- `01_DATA_COLLECTION/DEPLOY.md`
- `01_DATA_COLLECTION/README.md`
- `03_SYNTHETIC_TREMOR_GENERATION/scripts/add_idle_rows.py`
- `03_SYNTHETIC_TREMOR_GENERATION/scripts/run_pipeline.py`
- `03_SYNTHETIC_TREMOR_GENERATION/README.md`
- `05_ML_MODELS/common/windowing.py`
- `05_ML_MODELS/scripts/train_all_4_models_task_classification.py`
- `05_ML_MODELS/README.md`
- `05_ML_MODELS/scripts/README.md`
- `05_ML_MODELS/WINDOWING_AND_TRAINING_GUIDE.md`
- `README.md`
- `docs/REPOSITORY_AUDIT.md`

Added:

- `05_ML_MODELS/scripts/predict_from_windows.py`
- `05_ML_MODELS/models/knn/knn.joblib`
- `05_ML_MODELS/models/logistic_regression/linear_regression_(logistic).joblib`
- `05_ML_MODELS/models/svm/svm.joblib`
- `05_ML_MODELS/models/feature_columns.json`
- `05_ML_MODELS/models/training_metadata.json`
- `tests/test_data_ml_contracts.py`
- `docs/LOCAL_DATASET_MANIFEST.md`
- `docs/DATA_AND_ML_SCHEMA_CONTRACT.md`
- `docs/ML_PHASE_REMEDIATION_REPORT.md`

Deleted or archived: none. Participant inputs, historical data/results, notebooks, and files in phases 06–08 were not removed or changed during the recorded run. KNN, Logistic Regression, and SVM copies are present; the owner-provided Random Forest binary was later restored locally and is now inspected in the second audit. Test outputs were written only to temporary folders during the recorded prior run.

## 7. Remaining gates before ML-phase readiness

1. Data owner supplies raw CSVs, source/version/date, cleaning lineage, and consent/privacy/redistribution policy; verify the local cleaned file is an approved input.
2. Project owner approves the final task-to-context mapping and whether `idle` is a class.
3. Agree pseudonym key/mapping storage outside Git; verify IDs remain stable when new participants are added.
4. Run cleaner on approved raw copies and record invalid/duplicate counts and hashes without overwriting originals.
5. Complete full real-data windowing and four-class training in a new run folder; save and review per-class metrics and confusion matrices. Do not reuse historical five-label scores.
6. Add the full test suite, browser/session/concurrency checks, model round-trip tests on project data, and rerun all from repository and unrelated working directories.
7. Agree hard-label vs probability/confidence behavior, fallback, and latency limits before downstream integration.
8. Verify RobustPDx and participant-data use/licensing and deployment HTTPS/rate-limit/retention controls.

Until these gates are satisfied or explicitly accepted by the project owner, keep Adaptive Kalman, EMA, ICS, desktop cursor control, and real-time processing in progress and out of implementation scope.


## 8. Latest verification addendum — 2026-12-13

- Full candidate generation completed from a different working directory into a temporary output directory: 555,321 input rows, 709,849 after adding 154,528 idle rows, 53/13 participants in train/test, and a manifest recording seconds. Original cleaned input remained unchanged.
- The run emitted a pandas mixed-type warning for `drag`. A string-typed scan found only `False`/`True` values across 555,321 rows; the warning's parser dtype cause remains unresolved and must be checked before canonical approval.
- The local `train_ml_features.csv` and `test_ml_features.csv` each contain the four provisional labels and have no participant overlap (53 vs 13); their hashes are in the local manifest. They remain unverified as canonical source artifacts.
- All four supplied model pipelines loaded without warnings in the pinned runtime and each predicted a valid label for one current-format row. This does not establish model accuracy or training lineage.
- `python -B -m unittest discover -s tests -v` in the repository environment: 18 passed. AST parsing: 38 Python files. Pinned ML `pip check` and `git diff --check` passed.
- The ML environment and synthetic command-line smoke checks passed. Live Hub upload/download, browser deployment checks, and real-data model evaluation were not performed.
