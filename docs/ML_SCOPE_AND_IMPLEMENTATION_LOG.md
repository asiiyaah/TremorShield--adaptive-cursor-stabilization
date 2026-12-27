# TREMORSHIELD ML Scope and Implementation Log

> Historical evidence log (2026-12-14 to 2026-12-16), not the current readiness report. Use `../AUDIT/PROJECT_AUDIT.md` for current status, `../AUDIT/ML_INTEGRATION_PLAN.md` for next integration work, `LOCAL_DATASET_MANIFEST.md` for dataset lineage, and `../05_ML_MODELS/experiments/historical_training_provenance_audit.md` for retained artifact/screenshot evidence. Retired checklist and audit files are preserved in Git history; their current blockers are consolidated in the two AUDIT documents.

Audit opened: 2026-12-14 (Asia/Kolkata)
Scope: repository behavior through the ML boundary. Adaptive Kalman, EMA, ICS, cursor stabilization, desktop UI, installer, and EXE work are outside this scope.

This is the running evidence log and requirement decision register for the master ML remediation request. Statuses use exactly one of: **REQUIRED**, **CONDITIONAL**, **DEFERRED**, **NOT APPLICABLE**, **BLOCKED**, or **ALREADY VERIFIED**. `REQUIRED` means work remains necessary; it does not mean the requirement has passed.

## Baseline snapshot

| Item | Baseline evidence |
| --- | --- |
| Branch / commit | `main`; `5e2c30d46c57e8570e1db4e1fce1c4724efdb8f1` (`made all consistent,checked dataset schema,entire pipeline till ml`) |
| Remote tracking | `main...origin/main`, 0 commits ahead and 0 behind at inspection |
| Working tree | Clean; no staged, modified, or untracked paths at inspection |
| Repository layout | Numbered collection, cleaning, generation, validation, ML, filtering, desktop, and website directories; `docs/`, `src/`, and `tests/` at root |
| Data availability | Imported anonymized combined evidence under `01_DATA_COLLECTION/data/imported_combined/`; no participant CSVs under `02_DATA_CLEANING/data/raw/`; cleaned candidate under `03_SYNTHETIC_TREMOR_GENERATION/data/all_participants_cleaned.csv` |
| Historical/current feature tables | Ignored/local older four-class `05_ML_MODELS/data/windows/train_ml_features.csv` (103,778 rows) and `test_ml_features.csv` (28,404 rows); tracked processed five-class files remain distinct |
| Fresh condition-separated window run | `05_ML_MODELS/data/windows/window_generation_20261213T090609Z/`; independently verified manifest, all input/schema/split/output hashes, feature order, class counts, participant assignments, unique IDs, condition grouping and durations. 105,219 train windows/53 participants; 53,692 test windows/13 participants. |
| Feature schema | `05_ML_MODELS/models/feature_columns.json`: ordered 46-name list. The list has no embedded schema version. |
| Approved classes | Navigation, Clicking, Dragging, Idle; source mapping is recorded in `docs/LOCAL_DATASET_MANIFEST.md`. Some historical CSV/model interfaces serialize these labels lowercase; `predict_from_windows.py` normalizes at the public output boundary. |
| Model artifacts | RF 219,421,010 bytes (ignored, local); KNN 39,023,248 bytes; Logistic Regression 4,281 bytes; SVM 5,621 bytes. Local hashes and interface checks are recorded in the prior audit. All four artifacts lack verified training-run lineage; RF is not tracked. |
| Existing manifests and integrity code | Pipeline/window-generation manifests exist. `common/model_artifacts.py` validates approved, provenance-verified Hugging Face bundles before upload/download use. Existing supplied model binaries do not have verified per-model training manifests. |
| Inference | `scripts/predict_from_windows.py` provides hard-label CSV prediction for a trained run with an adjacent run manifest. It directly deserializes the selected Joblib file after checking the manifest exists; it does not independently validate the artifact checksum or offer a versioned single-record response. |
| Storage/distribution | Hugging Face Hub upload/download utilities exist for approved, pinned model bundles; no owner-approved repository or live upload/download was found in the reviewed docs. Normal local prediction does not call the Hub. |
| Collector | FastAPI/HTTP/WebSocket collector, not local-only. Existing lifecycle/security tests cover four cases. Deployment docs require HTTPS and an admin token; deployed TLS, abuse/rate limits, consent/retention, and hosting behavior need evidence. |
| Baseline tests | `.\venv\Scripts\python.exe -B -m unittest discover -s tests -v`: 22 tests passed, 0 failures/errors/skips (Python 3.12.10; Windows; scikit-learn root venv 1.9.1). The ML artifact-matching environment is `05_ML_MODELS/.venv`, Python 3.12.10, scikit-learn 1.6.1, NumPy 2.4.6, pandas 3.1.2. |
| Current reference docs | `AUDIT/PROJECT_AUDIT.md`, `AUDIT/ML_INTEGRATION_PLAN.md`, `docs/LOCAL_DATASET_MANIFEST.md`, `docs/DATA_AND_ML_SCHEMA_CONTRACT.md`, ML README and window/training guide |
| Integration contract | Added in Stage 3; see `docs/ML_INTEGRATION_CONTRACT.md`. |

### Data lineage caution

The imported archive is an anonymized cleaned/combined master, not original participant recordings. The current cleaner expects one original participant CSV per input. The source provenance, consent, stable identity mapping, and complete transformation history are not available in the repository evidence. No data is to be described as canonical raw data on this basis alone.

The 103,778/28,404 older feature pair and the 105,219/53,692 condition-separated run are different artifacts. Their metrics, labels, hashes, or counts must not be silently combined. A current test score is only evidence for the exact test CSV hash it used.

## Requirement decision register

| Ref | Original requirement | Status | Baseline decision / evidence | Risk and revisit condition |
| --- | --- | --- | --- | --- |
| 1 | Keep scope at the ML boundary; do not implement filtering, desktop, or installer behavior | DEFERRED | Future phases are present in the repository but are outside the requested ML scope. | No ML risk. Revisit in the separately authorized filtering/desktop phase. |
| 2 | Maintain this requirement log, baseline, decisions, tests, files and Git evidence | REQUIRED | This log is being created as a mandatory deliverable. | Audit traceability risk until each stage and commit is recorded. Update after each meaningful unit. |
| 3 | Use local offline inference; separate development distribution from runtime inference | REQUIRED | Intended Windows/local architecture is documented. Existing CLI predicts locally; artifact/run validation is incomplete. | Unsafe/unreliable model loading risk. Revisit as the runtime interface is implemented and tested. |
| 4 | Inspect repository branch, commit, worktree, docs, scripts, data, artifacts, tests before edits | ALREADY VERIFIED | Baseline recorded above; branch and worktree were clean before this task. | Recheck before each commit. |
| 5 | Preserve the approved four-class names and mapping; retain original `task` and separate Boolean `drag` | ALREADY VERIFIED | Mapping exists in generation/windowing and manifest docs; fresh output records original task separately. Legacy files/artifacts use lowercase serialization and require an explicit boundary adapter. | Schema-case mismatch risk; revisit if any code bypasses the adapter or introduces a second mapping. |
| 6 | Verify the four existing models and evaluation; do not retrain without a demonstrated issue | ALREADY VERIFIED | Prior current-test evaluation loaded and predicted with all four; screenshots matched. No training provenance link is established. | Not evidence of canonical model validity. Revisit only for an identified model defect or approved training run. |
| 7.1 | Establish source origin, schemas, checksums, consent, participant and recording lineage | BLOCKED | Only an anonymized cleaned/combined archive and matching candidate observations are available; original recordings and consent/source documentation are absent. | Canonical data/clinical validity and redistribution risk. Revisit when owner supplies source records and policy. |
| 7.2 | Keep participant pseudonyms stable across reruns and all stages | REQUIRED | Cleaner currently assigns IDs from sorted filenames, so adding/removing inputs may renumber participants. No secure stable mapping contract is established. | Cross-run identity mismatch/privacy risk. Revisit with owner-approved pseudonymization and key storage. |
| 7.3 | Verify cleaning rules, invalid values, duplicates, nullable Booleans, reports and hashes | BLOCKED | Cleaner cannot be validated on its intended original participant CSV inputs because those files are unavailable. Existing fixtures check nullable `drag`; pipeline evidence covers the matched cleaned candidate. | Unknown raw cleaning loss/outlier policy. Revisit when original files or authoritative lineage arrive. |
| 7.4 | Define explicit deterministic timestamp units and semantics | ALREADY VERIFIED | Pipeline/windowing require declared seconds or milliseconds; tests cover explicit units and finite timestamps. Original source clock origin/precision remains unresolved (tracked separately under 7.1). | Source-level unit misstatement risk. Revisit with original collector exports. |
| 7.5 | Distinguish observed, generated, and synthetic rows and record configuration/seed/hashes | ALREADY VERIFIED | Generation pipeline and condition-separated run manifest identify seed, mapping, inputs, and outputs; verify hashes in Stage 2. | Provenance still inherits the unknown cleaned source. Revisit with canonical raw inputs. |
| 7.6 | Verify window duration, stride, overlap, boundaries, minimums and grouping | ALREADY VERIFIED | Current window implementation/config and full condition-separated output are documented: 500 ms/100 ms, 5 events, ≥200 ms, participant/session/trial/condition groups. Stage 2 will revalidate local output hashes. | Outdated sibling run exists and must stay marked superseded. Revisit if configuration or output changes. |
| 7.7 | Independently verify current data lineage, split assignments, hashes, schema and leakage | ALREADY VERIFIED | Stage 2 independently matched the source, idle-expanded, split, pipeline input, feature schema, and all eight window output hashes/sizes; direct indexes confirmed participant/session/trial separation and condition-specific boundaries. | This validates the existing run artifacts, not source consent/lineage or model training provenance. Revisit when data/output files change. |
| 8.1 | Version and centrally define the exact 46-feature schema | ALREADY VERIFIED | Stage 3 added `models/ml_schema.json` and a loader that hash-checks the ordered 46-column list; windowing and training consume the shared labels/mapping/window configuration. | Feature formulas remain in windowing. Revisit versions only through reviewed compatibility changes. |
| 8.2 | Validate feature names/order, type, finite/missing policy, shape and inference consistency | ALREADY VERIFIED | Local inference validates required ordered features, numeric values, infinity, schema/hash/version/class compatibility before model deserialization; NaN is sent only to the model's recorded fitted preprocessing. Four targeted service tests pass. | Current supplied artifacts cannot pass absent manifests; do not use until provenance is approved. |
| 8.3 | Ensure training and inference share feature extraction implementation | ALREADY VERIFIED | Windowing is the shared feature extraction path; trainer and predictor consume ordered generated features rather than reimplementing formulas. | Prevent future duplicate formulas; revisit if an application feature extractor is added. |
| 9.1 | Maintain participant-independent split and detect participant/session/trial/target leakage | ALREADY VERIFIED | Current available split assignments are disjoint; fresh run manifest records zero identity overlap. Stage 2 verifies manifest files and outputs. | Historical lineage and participant-level uncertainty remain. Revisit on new data/splits. |
| 9.2 | Keep preprocessing fit on training data and appropriate for KNN/Logistic/SVM | ALREADY VERIFIED | Existing pipelines inspected: median imputation; SVM also StandardScaler. Fresh artifact predictions succeeded in pinned environment. | Exact historical fit data remain unverified. Revisit only with provenance-backed training. |
| 9.3 | Report consistent metrics, class supports, confusion matrices, dragging recall and uncertainty | ALREADY VERIFIED | Latest fresh metrics and confusion matrices have been reproduced and stored in comparison results; historical five-class results were backed up and labeled. | Metrics apply to one 28,404-row test file with unknown canonical lineage; no participant-level variability. Revisit with canonical data and run manifest. |
| 9.4 | Record training time, inference latency and model size; do not pick only by accuracy | PARTIALLY VERIFIED | Artifact sizes and one-pass 2,000-row load/predict timings for all four models are recorded in the dataset manifest. Training time and repeatable target-device benchmark/participant-level variation are unavailable. | Timings are diagnostic only; benchmark on the intended application device after provenance is approved. |
| 10.1 | Provide genuine per-model manifests with training provenance, schema, config, versions, hashes and revision | BLOCKED | No trusted training date, dataset/run linkage, split seed, or data hashes exist for supplied artifacts. Do not fabricate them. New future runs can emit truthful manifests. | Cannot assert historical provenance. Revisit when trusted training records or a new approved run exists. |
| 10.2 | Validate manifest, model identity/version, schema/classes, artifact checksum before deserialization | ALREADY VERIFIED | Shared local inference gates `joblib.load` on explicit APPROVED/VERIFIED status and matching artifact size/hash, schema versions/hash/order, and classes. Tests assert invalid status/hash never calls the loader. | Current artifacts lack manifests and are rejected. |
| 10.3 | Document Joblib/pickle trust boundary | ALREADY VERIFIED | `docs/ML_INTEGRATION_CONTRACT.md` states Joblib/pickle can execute code and only trusted, verified model packages may load. | Keep this trust gate in any future integration. |
| 11.1 | Choose bundled versus separate model distribution using actual sizes | PARTIALLY VERIFIED | RF is 219,421,010 bytes; integration contract recommends a separate model package. Host/access and redistribution permissions are not approved. | Do not distribute until license/permission and hosting/access decision are recorded. |
| 11.2 | Evaluate compression/format/complexity options without replacing canonical model | PARTIALLY VERIFIED | Temporary compression-level-3 RF candidate measured 57,671,565 bytes with identical predictions on 2,000 test rows; it was discarded. Full evaluation and approved candidate remain outstanding. | Revisit only with provenance-backed test set; preserve original. |
| 11.3 | Decide Hugging Face role; no mandatory Hub runtime or public upload | CONDITIONAL | Hub upload/download utilities exist, but no approved repo, access, license, or live verification. Runtime CLI is local. | Remote distribution unverified. Revisit when owner approves repo/access and licenses. Do not upload now. |
| 11.4 | If remote download used, require HTTPS, immutable revision, SHA, safe cache and interruption handling | ALREADY VERIFIED | Existing Hub utility pins revision and validates bundle hashes; its genuine remote behavior remains unverified. | Hub SDK/cache behavior needs real approved integration. Revisit when repository/auth are provided. |
| 11.5 | Perform genuine Hub verification only with authorization and credentials | BLOCKED | No approved repository/credentials or owner authorization were found. | Live remote transfer cannot be claimed. Revisit when all three exist. |
| 12.1 | Provide reusable verified local inference, validation, predictions, metadata and errors | ALREADY VERIFIED | `common/inference.py` provides schema-checked model loading, record/batch prediction and explicit errors; both prediction CLIs route through it. | Real artifact use remains blocked pending approved manifests. |
| 12.2 | Version prediction response fields and represent probabilities only if supported | ALREADY VERIFIED | Response schema `1.0.0` documents ID, UTC timestamp, predicted class, model/schema versions, status/warnings and optional estimator probabilities marked uncalibrated. Targeted tests pass. | No ICS or confidence behavior is claimed. |
| 12.3 | Keep inference independent of data, training files, Hub and network | ALREADY VERIFIED | Current prediction CLI consumes local features/model/manifest and has no Hub call. | Integrity guard must remain entirely local. Revisit only for an approved downloader, isolated from prediction. |
| 12.4 | Document exact ML integration contract for the future branch | ALREADY VERIFIED | New `docs/ML_INTEGRATION_CONTRACT.md` documents imports, install, schema, compatibility, errors, response and an example. | Desktop branch should import this interface rather than copy prediction logic. |
| 13.1 | Determine collector architecture and assess applicable controls | ALREADY VERIFIED | Actual collector is FastAPI with HTTP/WebSocket and remote email API integration, not a local-only collector. Existing tests cover lifecycle, UUID storage, traversal/admin checks, reconnect and concurrent writers. | Deployed TLS, proxy rate limiting, consent/retention and hosted operations remain unverified. Review security requirements before changing code. |
| 13.2 | Apply online-collector controls, ownership, authorization, resource limits, safe files and logging | PARTIALLY VERIFIED | Separate random per-session secret now gates WebSocket access; only its SHA-256 is stored. Existing lifecycle tests cover auth failure, UUID path safety, limits, admin auth and traversal. No real participant identity provider exists. | HTTPS, proxy rate limiting, retention/consent and real deployment checks remain required before live study use. |
| 13.3 | Exclude load balancing, Kubernetes, remote inference, gateways and mandatory online auth absent real service need | NOT APPLICABLE | Intended runtime is one local downloadable application with no remote inference API. | Revisit only if an actual network inference service is adopted. |
| 14.1 | Reproducible dependencies; separate development from inference runtime | ALREADY VERIFIED | Added `requirements-runtime.txt` pinning only joblib, NumPy, pandas and scikit-learn, aligned to the tested ML lock. | Clean offline package-install validation remains part of final stage. |
| 14.2 | Document supported Python/OS, versions, compatibility, offline operation, memory/latency | PARTIALLY VERIFIED | Contract records Windows 11/Python 3.12.10 and pinned sklearn 1.6.1 runtime; no EXE/PyInstaller test or supported product matrix. | Do not claim installer compatibility; retest in desktop phase. |
| 15 | Keep modular, reusable, memory-conscious architecture without unnecessary distributed services | ALREADY VERIFIED | Current ML has shared windowing, trainer, artifact utilities and local predictor; no cloud inference server. Interface and schema versioning are remaining gaps. | Keep local architecture; revisit with measured scaling evidence. |
| 16.1 | Test real data/ML/artifact/inference/collector behavior and report exact counts | ALREADY VERIFIED for current local suite | Final Windows/Python 3.12 discovery: 29 passed, 0 failures/errors/skips. Includes data/collector contracts, a genuinely fitted/serialized pipeline round-trip, schema-order rejection, manifest/hash gates, and bundle validation. | Does not verify source consent, deployed web security, canonical evaluation, or production artifacts lacking manifests. |
| 16.2 | Distinguish mocked Hub tests from genuine Windows/remote verification | ALREADY VERIFIED | Hub tests are mocked; current host is Windows. No live Hub or EXE test was claimed. | Do not overstate deployment verification. Revisit when authorized resources are available. |
| 17 | Maintain audit, fix list, scope log, integration contract and relevant docs | ALREADY VERIFIED | Stage 3 updates add dated evidence to the existing audit/fix/manifest docs, this scope log, and the integration contract. | Continue updating before each stage commit. |
| 18 | Commit coherent verified units, never stage unrelated work, never push/force | REQUIRED | Baseline is clean and `main` matches `origin/main`; user explicitly requests local commits and prohibits push/force. | Every unit will be tested, diff-checked, specifically staged, and committed; never stage all files. |
| 19 | Execute in staged order; avoid unnecessary full data regeneration | REQUIRED | Full condition-separated data and hashes exist; inspect/validate before rerunning generation. | Expensive unnecessary run risk. Re-run only for failed checks or demonstrated code defects. |
| 20 | Verify applicable completion gates and do not call ML phase complete while provenance is unresolved | BLOCKED | Source consent/provenance and artifact training lineage are unresolved at baseline. | Overall ML integration readiness cannot be claimed until blockers are resolved. |
| 21 | Deliver final baseline, decisions, implementation, tests, docs, Git and remaining risks | REQUIRED | This register and staged log are being created. | Keep final report aligned with committed evidence and current branch status. |
| 22 | Do not fabricate, upload without permission, add cloud infra or implement next phase | ALREADY VERIFIED | No external upload, model retraining, cloud inference, filtering, or desktop implementation is planned. | Maintain these boundaries throughout the task. |

## Change log

### Stage 1 — Repository baseline and requirement register

#### Change

Created this scope log with the repository baseline, evidence inventory, and decision register covering the master prompt's requirements.

#### Reason

The prompt requires a traceable decision for every major requirement before implementation, and existing audit documents include dated findings that must be reconciled rather than assumed current.

#### Files

- Created `docs/ML_SCOPE_AND_IMPLEMENTATION_LOG.md`.

#### Verification

- `git branch --show-current`, `git rev-parse HEAD`, `git rev-list --left-right --count main...origin/main`, and `git status --porcelain=v1 --untracked-files=all`.
- `.\venv\Scripts\python.exe -B -m unittest discover -s tests -v`.
- Read existing audit, schema, data manifest, ML README/training guide, model metadata, model artifact validator/predictor, and collector implementation/docs.

#### Result

Baseline was clean on `main`, equal to `origin/main`. Test suite passed 22/22, no skips. The register keeps unavailable source provenance and training provenance blocked rather than inventing them.

#### Git

`b7cbc70` — `docs(ml): record pipeline audit baseline and decisions`. This documentation-only commit contains the baseline and requirement register; it contains no implementation changes. The baseline worktree was clean before it. The commit reference is recorded here as a follow-up log update; do not stage unrelated files.

#### Remaining work

Independently verify the existing fresh window-run manifest and outputs, then proceed to data/schema/evaluation and artifact/inference reviews. Canonical source data and supplied-model provenance remain blocked by missing owner evidence.

### Stage 2 — Existing pipeline data and lineage verification

#### Change

Independently verified the already generated condition-separated full-size window run. Updated the dataset manifest, repository audit, readiness checklist, and schema contract to correct stale blocked/provisional statements and make the approved class casing and dataset distinctions explicit.

#### Reason

The repository contained a completed generated run and manifest, while older audit text still said full window generation was blocked. Reusing verified files avoided repeating a multi-minute full pipeline.

#### Files

- Updated `docs/LOCAL_DATASET_MANIFEST.md` with independent hash/count/split findings.
- Updated the dated audit and checklist with a superseding verification addendum. Those separate status files were later consolidated into `AUDIT/PROJECT_AUDIT.md` and `AUDIT/ML_INTEGRATION_PLAN.md`; their technical evidence remains in the dataset manifest and historical provenance audit.
- Updated `docs/DATA_AND_ML_SCHEMA_CONTRACT.md` to show the owner-approved four-class mapping, preserve source task/Boolean semantics, and document legacy lowercase serialization.
- Updated this log's 7.7 status and baseline run evidence.

#### Verification

- Python 3.12.10 (`05_ML_MODELS/.venv`, command used `-B`) recomputed and matched SHA-256 and sizes for the cleaned input, idle-expanded output, train/test pipeline inputs, participant split, schema JSON, and all eight condition-separated window feature/index files.
- Directly loaded both output indexes and feature CSVs. Verified schema order (46), split participants (53/13), no participant or participant/session/trial intersection, exact approved labels, unique window IDs, separate tremor conditions, and 200–500 ms accepted durations.
- Confirmed `02_DATA_CLEANING/data/raw/` has no participant CSVs. Existing source/archive documentation identifies the supplied package as already combined and cleaned.
- `git diff --cached --check` passed for the reviewed Stage 2 diff.

#### Result

All run-manifest, hash, schema, split, class, ID and duration assertions passed. Counts are 105,219 train and 53,692 test windows. The separate 28,404-row test CSV used by the existing-artifact evaluation is not this 53,692-row test file; its metrics are not transferred to this output. Cleaning from original participant files and canonical source lineage remain blocked.

#### Git

Stage 1 baseline register commit: `b7cbc70` — `docs(ml): record pipeline audit baseline and decisions`. Stage 2 data verification docs commit: `a2608c5` — `docs(ml): verify condition-separated full pipeline outputs`. No unrelated files will be staged.

#### Remaining work

Reconcile all remaining stale documentation, version the feature/label schema without changing feature order, build a checksum-gated local inference interface, measure model packaging/performance non-destructively, and preserve source/model provenance blockers.

## Later stage records

Append one dated change-log entry after each meaningful unit, using the same Change, Reason, Files, Verification, Result, Git, and Remaining work headings. Keep the requirement register statuses current; do not claim a commit's own hash inside the commit that creates it.

### Stage 3 — Shared feature contract and gated local inference

#### Change

Added a hash-validated, versioned ML schema; routed windowing and training to its feature order, classes, task mapping and window settings; recorded per-artifact hashes and truthful `UNVERIFIED` statuses in future trainer manifests; added a local inference service that checks approval, provenance, schema, classes, size and checksum before Joblib deserialization; routed both record and window-CSV CLIs through the same service; added minimal runtime pins and an integration contract. Added inference regression tests.

#### Reason

Before a model can safely cross the ML boundary, its exact schema and provenance must match, and pickle-backed artifacts must not deserialize before trust checks. Existing local model files lack run manifests, so the service rejects them until trusted evidence and approval exist.

#### Files

- Added `05_ML_MODELS/models/ml_schema.json`, `common/schema.py`, `common/inference.py`, `scripts/predict_record.py`, `requirements-runtime.txt`, `tests/test_inference_service.py`, and `docs/ML_INTEGRATION_CONTRACT.md`.
- Updated `common/windowing.py`, `common/model_artifacts.py`, `scripts/train_all_4_models_task_classification.py`, and existing audit, fix-list, dataset-manifest and schema documentation.

#### Verification

- Windows repository environment: ` .\\venv\\Scripts\\python.exe -B -m unittest discover -s tests -v` — 27 passed, 0 failed, 0 errors, 0 skipped.
- ML environment with `-B` loaded central schema: 46 ordered features, feature/label versions `1.0.0`.
- Tests verify an actual fitted sklearn pipeline round-trip, schema-ordered response, optional uncalibrated probabilities, rejection of infinity, and rejection of unapproved or hash-mismatched manifests before the deserializer is called.
- Recomputed four model sizes and SHA-256 values; no model directory contains `run_manifest.json`.
- Loaded each local artifact in the pinned ML environment and timed one load plus prediction on 2,000 rows: RF 1.361/0.062 s; KNN 0.040/0.417 s; Logistic Regression 0.003/0.003 s; SVM 0.001/0.003 s. These are diagnostic timings only, not accuracy results or guarantees.
- Temporary RF compression-3 experiment: 57,671,565 B versus 219,421,010 B; predictions identical on 2,000 rows. Candidate was removed with its temporary directory. This is not full model evaluation or permission to replace it.
- An initial test invocation exposed a standalone windowing import issue and an incorrect fake probability method; both were corrected before the complete passing suite.

#### Result

The code contract and tests are verified. No supplied artifact is approved: all four are rejected by the new service because each lacks an adjacent manifest. No training/evaluation was performed, no model was modified, and no external upload occurred. Source/consent lineage and artifact provenance remain blocked.

#### Git

Stage 1: `b7cbc70` — `docs(ml): record pipeline audit baseline and decisions`. Stage 2: `a2608c5` — `docs(ml): verify condition-separated full pipeline outputs`. Stages 3–8 were committed as `eb52525` — `feat(ml): add versioned inference and secure collector access`. No push is authorized.

#### Remaining work

Measure all four artifact load/inference performance consistently; finish safe packaging/distribution assessment; review collector security/deployment conditions; validate clean runtime installation and CLI behavior; run final suite and inspect Git state. Obtain source consent/lineage, trusted model training manifests, and redistribution decision before claiming ML readiness.

### Collector security follow-up — 2026-12-14

#### Change

Added a random 256-bit session secret distinct from the public session UUID. The backend stores only its SHA-256, requires a first-frame WebSocket authentication message, and sends an acknowledgement only after the secret is accepted. The browser sends the secret and waits for that acknowledgement.

#### Reason

The WebSocket previously treated the session UUID as the only bearer capability. The security requirement explicitly says a session UUID alone is not participant/session authentication.

#### Files

- Updated collector backend/frontend and `01_DATA_COLLECTION/README.md`.
- Updated `tests/test_collector_lifecycle.py` and this log.

#### Verification

- ` .\\venv\\Scripts\\python.exe -B -m unittest tests.test_collector_lifecycle -v`: 5 passed, including wrong-token rejection, token-hash storage, valid session completion and concurrent connection checks.
- Final repository suite at the collector stage: 28 passed, 0 failed/errors/skipped. Final 29-test result is in Stage 8 below.
- Local fake-WebSocket only; no live browser or deployment exercise.

#### Result

A leaked UUID alone cannot authorize WebSocket access. This does not authenticate a participant's real identity. No infrastructure or external service was added.

#### Git

Stage 6 collector changes are included in `eb52525` — `feat(ml): add versioned inference and secure collector access`. Earlier commits are `b7cbc70` and `a2608c5`. No push is authorized.

#### Remaining work

Before collecting real participant data, configure HTTPS, reverse-proxy rate limiting for session creation/WebSocket connects, server resource limits, admin secret provisioning, and consent/retention/email-transfer policy. Rate limiting is an infrastructure requirement because a safe client-IP policy depends on the actual proxy topology.

### Stage 8 — Final local verification and readiness decision

#### Change

Reconciled current ML and collector behavior in the root README, ML README/training guide, data/schema contract, deployment instructions, audit, checklist, dataset manifest and integration contract. Added a feature-table inference path that avoids expanding CSV rows into Python dictionaries. Updated model-bundle validation to require the exact central feature list, versions, and schema hash.

#### Reason

Final review found stale documentation and places where feature order could be silently changed. The code, tests, schema, run metadata, README guidance, and audit need to agree.

#### Files

- Updated root and ML README/guides, `docs/DATA_AND_ML_SCHEMA_CONTRACT.md`, `docs/ML_INTEGRATION_CONTRACT.md`, existing audit/fix/manifest/scope documents, and `01_DATA_COLLECTION/DEPLOY.md`.
- Updated `common/inference.py`, `common/model_artifacts.py`, trainer/prediction modules, bundle/inference tests, and collector frontend/backend/tests.

#### Verification

- Final: ` .\\venv\\Scripts\\python.exe -B -m unittest discover -s tests -v` — 29 passed, 0 failed, 0 errors, 0 skipped (Windows, Python 3.12).
- ML environment `python -B -m pip check`: “No broken requirements found.” ML prediction/training CLI `--help` commands load successfully.
- Checked current full train/test feature CSV column order against central schema: both contain all 46 features in the exact listed order.
- `git diff --check` passed. Recomputed local model artifact SHA-256s; all four binaries remain unchanged and lack run manifests. No data regeneration, training, model replacement, Hub upload, or Adaptive Kalman/desktop implementation was performed.

#### Result

The local schema, artifact validation, CLI, and session credential behavior pass regression checks. The repository is **not ML-integration-ready**: raw-source/consent lineage, supplied-model provenance, canonical linkage of evaluation, redistribution permission/host decision, and deployed collector controls remain blocked or partial. New inference rejects the existing binaries until trusted approval manifests are provided.

#### Git

Stage 1: `b7cbc70`; Stage 2: `a2608c5`; Stages 3–8: `eb52525` — `feat(ml): add versioned inference and secure collector access`. No push has been made or is authorized.

The first follow-up log commit is `449c16e` — `docs(ml): record implementation commit`; this final entry records that follow-up. The current documentation-only commit is reported in the handoff and is not self-referenced here.

#### Remaining work

Obtain original source/consent lineage or owner approval for the supplied cleaned archive; trusted training records for all four artifacts; authorization for canonical evaluation and artifact use; a distribution-rights/host decision; and deployed HTTPS, proxy rate limits, resource limits, and data-retention/transfer policy before live collection. Adaptive Kalman and desktop processing remain in progress and outside this implementation.

## Dataset provenance and exact-path follow-up — 2026-12-14

Verified the actual Git state before this documentation update: branch `main`, HEAD `7888ed6b65e15ca5ead710a634d41691ea2f6df1`, clean working tree, five commits ahead and zero behind `origin/main`. No prior work was repeated unnecessarily.

Inspected `raw data.zip` without extraction. It contains 66 participant CSVs with collector-like schema and 555,321 rows. Aggregate comparison supports several fields but timestamp/elapsed-time counts differ; exact record reconciliation is incomplete. The prior audit mistakenly checked the singular `data/window/` path; the owner-confirmed canonical files are in plural `data/windows/`. The subsequent 2026-12-14 path correction records the completed diagnostic evaluation on this owner-designated root test file. The dataset-generation reconciliation below distinguishes it from the later full-size condition-separated outputs. The four model checksums remain the previously recorded identities and no artifact run manifests exist. Collector source implements a website WebSocket flow and optional HTTPS email; deployment controls remain unverified.

Created `docs/DATA_COLLECTION_AND_PROVENANCE.md` and added dated evidence updates to the dataset manifest, repository audit and fix list. No source, dataset, model, schema, mapping, generated output or inference trust rule was changed. Repository tests: `.\\venv\\Scripts\\python.exe -B -m unittest discover -s tests -v` — 29 passed, 0 failed, 0 errors, 0 skipped. The tests verify existing contracts; they do not resolve canonical dataset availability or source/model provenance. `git diff --check` passed. No pipeline, model evaluation, or training was run. The documentation changes remain uncommitted: the sandbox denied Git index access, and the approval reviewer rejected staging/committing on `main` without a clearer explicit authorization. No push was attempted.

## Corrected canonical path and evaluation follow-up — 2026-12-14

Correction: the canonical train/test files are in `05_ML_MODELS/data/windows/` (plural). The preceding follow-up incorrectly marked them absent after checking `data/window/`; that path conclusion is superseded. Both correct files exist, are 103,778 × 56 and 28,404 × 56, and match the ordered 46-feature schema. Fresh file hashes, class distributions and all detailed checks are in `docs/LOCAL_DATASET_MANIFEST.md`.

The four existing models were evaluated diagnostically on the correct test file without retraining. The exact test SHA-256 is `6f275b3774ccca1a479925dae8387587b5aec4b10c1fa28421340e602a4e30b6`. Accuracy / macro F1 / Dragging recall: Random Forest `0.941804 / 0.931007 / 0.726669`; KNN `0.800591 / 0.736052 / 0.221323`; Logistic Regression `0.928003 / 0.911564 / 0.652124`; SVM `0.904063 / 0.854601 / 0.402196`. Full metrics and confusion matrices are documented in the manifest. Do not promote these diagnostic results to provenance-verified training-run results.

Train/test participant and participant/session/trial group overlap are zero; window IDs and exact 46-feature vectors do not cross splits. The test has only tremor_status 0, unlike training, which includes both 0 and 1. Preprocessing leakage cannot be conclusively excluded because model manifests and artifact-to-run identity are missing. Current training data medians match all four model imputers within floating precision, a compatibility clue but not proof of fit provenance. The raw ZIP reconciliation limitation, website/email owner report, consent status, and redistribution distinctions are unchanged.

Dataset-level readiness: **PARTIALLY VERIFIED** (schema, labels and split checks pass; condition balance and source lineage remain limitations). Diagnostic model evaluation: **VERIFIED as diagnostic only**. Trusted production inference: **BLOCKED** because run manifests remain absent and the inference gate correctly rejects these artifacts. Overall ML integration readiness: **PARTIALLY READY WITH BOUNDED BLOCKERS**, not integration-ready for production or model redistribution.

## Dataset-version and preprocessor provenance — 2026-12-14

The owner-designated root data pair used for current model diagnostics (103,778 train / 28,404 test) is distinct from the 2026-12-13 full-size condition-separated run (105,219 train / 53,692 test). The root test is tracked from `d87e046`; its training counterpart is ignored and lacks Git history. Both generation manifests use the same feature names/order, nominal 500 ms window, 100 ms stride, 5-event/200 ms minimum, and same participant-level 53/13 split. The root pair has no source/run manifest. Detailed record-level comparisons show all root window IDs occur in the first generated output, but feature values differ in 10,824 train and 3,233 test rows. The fresh train output adds only Idle rows; the fresh paired test includes 26,846 clean and 26,846 tremor windows after filtering 2,109 unpaired non-Idle clean windows. Corrected test content differs materially even for aligned metadata keys. The exact cause of root/new feature discrepancies is not established.

All four stored model imputers match every root training median (46/46, within 1e-12), but only 18/46 medians in the newer generated training data. Notebook output and screenshot supports match the root test counts; the notebook reads present-day `data/processed` paths and has no input hashes or artifact export. This supports a relationship between saved preprocessing and root training data, but does not prove classifier training lineage or exclude historical test leakage. No artifact is linked to the newer run, and the models were not re-evaluated on its 53,692-row test file. `path_straightness` is missing exactly when path length is zero; the stored imputer handles it at prediction. Full breakdown is in the dataset manifest.

The root pair remains owner-designated for the existing model comparison. The latest condition-separated output is a separate candidate, not an automatically approved replacement. No pipeline, model, data, schema, or inference-gate change was made.

The 2026-12-14 generation-reconciliation pass compared preserved outputs and existing manifests only. No model metrics were recomputed, no generation/tests were rerun, and no data or model files were written. `git diff --check` passed. The five documentation files remain uncommitted/unstaged; no push was made. The root pair stays the owner-designated reference for existing metrics, while the later output is retained separately pending explicit promotion for future runs.

## Window-generation source snapshot reconciliation — 2026-12-14

### Verified

- The corrected generation's recorded source hash `c8081d22222b046964c11508a5355393589ea10a465818518d54cb7414fa2233` is the CRLF form of `05_ML_MODELS/common/windowing.py` committed at `5e2c30d` (LF hash `6baea52ee3935ee3db376efb0788b69f9dc8f3946e681adebb9873eaedd5e67e`). Its manifest says HEAD `0b18d35531c0ffd7f06442b46c92d64d6b3f7ae4`, dirty worktree; therefore the recorded file hash is the usable identity.
- The intermediate hash is `7b2f91b50ae500725f29193f767e6904c250720f01f80a1f97b249fa4c020e51`. It was not found in reachable/unreachable Git blobs, including CRLF-normalized snapshots, or in the generation output directory. Its exact source is unrecoverable from inspected repository evidence.
- Comparison of the recoverable corrected file to the committed `0b18...` baseline shows explicit timestamp-unit handling and finite-value rejection; equivalent stated half-open window boundaries implemented with `searchsorted` instead of Boolean-mask scans; condition-specific grouping added to participant/session/trial keys; and array-based feature extraction replacing repeated per-window DataFrame feature calculation. The reviewed path-distance formulas preserve zero-distance straightness as NaN. This baseline is not proven to be the intermediate source, and no optimized-versus-legacy equivalence test was run here.
- The condition-separated test has 26,846 clean/tremor metadata-key pairs. It excludes 2,109 unmatched non-Idle clean candidates. The output evidence shows the intermediate and corrected training tables are identical by window ID/features; in test the 26,846 aligned clean records have changed event counts/features, consistent with the corrected source separating conditions that had previously shared trial groups. Exact intermediate code attribution remains PARTIALLY VERIFIED because its source hash cannot be recovered.
- Root has 1,441 fewer train Idle and 551 fewer clean test Idle windows than the intermediate output; non-Idle counts match. The absence of a root run manifest and source identity leaves the cause BLOCKED/unresolved. The condition pairing retains these 551 additional Idle records.

### Reproducibility limits and safeguards

The two generation manifests record different source hashes while both say `working_tree_dirty=true` and point at the same Git HEAD. Inputs, row counts/hashes, feature order, main window settings, split assignments, and outputs are substantially recorded, but the intermediate implementation snapshot is missing. Future generation records should bind source snapshots/dirty diffs, every input and transformation script by path and SHA-256, exact command/configuration and environment, schema bytes, grouping/filter rules, split algorithm/seed/assignments, and output hashes/counts.

This was a documentation-only follow-up. No datasets, models, source, notebooks or schemas were altered; no generation, evaluation, retraining or tests were run. The investigation's per-file counts, hashes, pairing details, and unresolved root Idle cause are recorded in `docs/LOCAL_DATASET_MANIFEST.md`.

## Final dataset and model provenance readiness assessment — 2026-12-14

### Status

- **Root pair:** remains the owner-designated reference for its existing diagnostic metrics. Its local hashes, schema and metrics are verified; its complete raw-to-window lineage is not. Describe it as an owner-designated diagnostic reference, not a fully provenance-verified canonical dataset.
- **Corrected generation:** a candidate for future canonical selection, not promoted. Its source `windowing.py` hash matches commit `5e2c30d`, and its 46-feature schema, class mapping, participant split and clean/tremor test pairing are recorded. Raw-to-clean lineage and complete upstream source state remain unresolved. Existing models have not been evaluated on it.
- **Models:** artifact identity and feature-interface compatibility have supporting evidence; training dataset, split, preprocessing fit boundary and contemporaneous evaluation linkage remain unverified. No trusted per-model manifests exist, so production inference remains blocked under the existing contract.
- **Raw data:** the supplied `raw data.zip` is verified as a 66-CSV archive (SHA-256 `cece4b4ae281045d54dc9ecfccb3cf53d71ac564a6e7f9f8e46ff3c8a12e1b48`), not independently authenticated as the original email export. Exact row reconciliation to the cleaned candidate failed.

### Minimum evidence and next milestone

Obtain the original per-participant files and, for each, a restricted opaque participant key, original file hash/size/row count/schema, and collection/session identity; provide source/handoff confirmation and a combine run manifest tying those file hashes to the combined output. Then document the combined-to-clean transformation with exact source/configuration, input/output hashes, row rejection/deduplication accounting, timestamp semantics, and privacy-preserving stable pseudonym mapping. For clean-to-window lineage, retain immutable hashes/snapshots of every transformation/split source and all stage inputs/outputs/configuration. For model lineage, require exact train/test hashes, training code/revision, split/seed, training-only preprocessing evidence, hyperparameters/runtime/date, metrics tied to test hash, artifact hashes, and approval for each model.

An owner-authorized, hash-bound diagnostic evaluation on the corrected test data could be reported separately from historical root metrics and without claiming training provenance. Do not bypass `load_approved_model()` or weaken its manifest gate. Canonical retraining should wait until the candidate dataset is explicitly selected and its upstream lineage and split/evaluation protocol are documented. The unchanged inference contract still blocks all four current artifacts because their verified run manifests and provenance are missing.

This assessment changed documentation only. No model/data/source artifacts were touched; no dataset regeneration, training, model evaluation, or tests were run. The evidence matrix, exact per-stage requirements, and candidate-vs-diagnostic distinction are in `docs/DATA_COLLECTION_AND_PROVENANCE.md`.

## Read-only participant reconciliation workflow — 2026-12-14

Inspected the supplied ZIP without extraction. It has 66 UTF-8 CSV members without a BOM, one shared 25-column schema, 555,321 rows total, 66 distinct source `user_id` values, and 9 session/trial pairs. No exact full-row duplicates were found within member files; the candidate event key `(user_id, session_id, trial_id, timestamp, event, x, y)` had no collisions in the archive. Member filenames may identify participants and are excluded from report output. The exact cleaner behavior and safe in-memory, multiset-based reconciliation procedure are documented in `docs/DATA_COLLECTION_AND_PROVENANCE.md`.

The configured `02_DATA_CLEANING/data/raw/` is empty. The exact cleaner `final_clean.py` has write and logging side effects, so it was not run. Existing combined comparison data is audit-enriched and the existing 37-column cleaned candidate has a distinct hash; equal row totals do not resolve the failed exact row match or timestamp discrepancies. No script, dataset, model, or schema was changed; no extraction, generation, evaluation, retraining, or tests were run. This deliverable is a plan only; reconciliation remains unverified until original source/handoff evidence and row-accounted transformation records are available.
## Dataset lineage verification addendum — 2026-12-14

The requested `05_ML_MODELS/data/final/windows/{train,test}_ml_features.csv` pair is byte-identical to the root diagnostic pair: train SHA-256 `0cd945372e428b6c98981d8948cce13fa23890fb4f4e9e2554d7d085aea33ab2` (103,778 × 56), test SHA-256 `6f275b3774ccca1a479925dae8387587b5aec4b10c1fa28421340e602a4e30b6` (28,404 × 56). Each has 46 ordered model features plus metadata/label columns; four mapped labels and original task labels are present. Feature row IDs and window-index sidecars agree, as do the 11 window metadata fields. Train/test participants are disjoint (53 versus 13). The only missing model feature is `path_straightness` (11,980 train and 2,840 test rows); this is consistent with stationary/zero-distance windows described in earlier implementation notes.

This integrity evidence does **not** bind the feature pair to the named `03_SYNTHETIC_TREMOR_GENERATION/data/final/train_combined.csv` / `test_combined.csv` inputs. The named train/test CSVs have 554,320 and 273,690 rows, while this feature pair is the older root output. There is no pair-specific generation manifest. The intermediate and corrected generation outputs are separate: intermediate has 105,219 train and 28,955 clean-test windows; corrected has 105,219 train and 53,692 paired test windows (26,846 per condition). Do not treat window-ID matches as equal feature values or substitute any generation for another.

Lineage statuses for ML inputs: train/test combined → named ML features is **PARTIALLY VERIFIED** for feature schema/index integrity, but exact source-to-feature reproducibility is unproven. Raw → combined and combined → cleaned remain **BLOCKED** as documented in [DATA_COLLECTION_AND_PROVENANCE.md](DATA_COLLECTION_AND_PROVENANCE.md). The named idle/split files differ from the latest manifest-backed pipeline run. No model evaluation, training, dataset generation, or model changes were performed for this addendum; the root pair remains an owner-designated diagnostic reference and is not represented as fully provenance-verified.

## Idle-filling input/output lineage check — 2026-12-14

The imported `all_cleaned_data_anonymized.csv` is 555,321 × 43 and does not satisfy the current idle script’s exact ordered 37-column contract. The available `all_participants_cleaned.csv` candidate does satisfy that schema, and both the idle script and pipeline wrapper configure it as the default input. This identifies the **configured candidate**, not the actual historical input: the command permits alternate input paths and no execution manifest binds the candidate hash to the persisted output.

The 43-versus-37 difference is a net six columns, not six isolated extras: there are 20 shared field names, 23 anonymized-only names, and 17 cleaned-schema-only names. `user_id` versus `participant_id`, absolute versus normalized target geometry, and audit/recalculated versus raw-derived kinematic fields prevent a simple column drop. No conversion script for this exact imported table was found. Full field lists, types, null counts, script details, and hashes are in [DATA_COLLECTION_AND_PROVENANCE.md](DATA_COLLECTION_AND_PROVENANCE.md).

The persisted 691,165-row idle file has 135,844 more rows than the 555,321-row candidate, all Idle rows with missing action/event/button/drag. That signature matches the current generation code but has no explicit source flag. Comparing the available candidate to the output while excluding participant ID produced only 90 exact full-field row matches; a relaxed signature without timestamp matched all 555,321 occurrences, while requiring timestamp matched 546,835. Therefore this candidate would fail the current script’s full-row preservation check against the persisted output. A separate documented temporary pipeline run produced 709,849 rows and does not establish this 691,165-row output’s source. A new direct comparison found that all 555,321 anonymized-table rows have unique matching event/time keys in the idle output, but only 26,911 exact matches over all 20 common fields; derived-value differences and absent conversion/run records leave actual input identity unresolved.

**Status: PARTIALLY VERIFIED** for core event/time record correspondence and the generated-row signature; **BLOCKED** for historical input identity, the conversion from 43 to 37 columns, and complete source-value accounting. No idle generation was run and no dataset or source file was modified. The exact input file/hash and contemporaneous run record (script hash/revision, command, timestamp unit, environment, exit status, output hash) are needed; see the provenance document for complete evidence requirements.


## Corrected-generation local four-model experiment — 2026-12-15

This latest entry supersedes earlier statements that the corrected generation had not been evaluated; it records an experimental evaluation only and does not verify upstream provenance or approve deployment.

The corrected generation at `05_ML_MODELS/data/windows/window_generation_corrected_20261215T161742Z/` was independently rechecked before training. Its manifest parsed, both input hashes and all 14 output hashes matched, schema and approved mapping matched, test conditions were disjoint and class-balanced, participant separation held, and no infinite feature values were present. The 46-feature order was used exactly; `tremor_status` and all other metadata were excluded. The generated candidate's integrity is **VERIFIED**; raw-to-clean upstream provenance remains **UNVERIFIED**.

All four existing project configurations were run locally without hyperparameter changes. Each fitted pipeline used a median imputer trained only on the training feature frame; SVM also used the established StandardScaler. The models were evaluated on clean, tremor and combined tests, with metrics and confusion matrices stored in `05_ML_MODELS/data/training_runs/local_corrected_20261215T175528Z/`. Full per-class and aggregate results are in `metrics.json`, `metrics_summary.csv`, `per_class_metrics.csv`, and `experiment_report.md`. Independent loading after manifest/hash checks reproduced every metric and confusion matrix exactly.

The local combined scores (accuracy / balanced accuracy / macro F1 / Dragging recall) are: Random Forest 0.946431 / 0.928453 / 0.939729 / 0.804296; KNN 0.855347 / 0.797500 / 0.808322 / 0.405630; Logistic Regression 0.929730 / 0.911398 / 0.920377 / 0.769630; SVM 0.931285 / 0.908654 / 0.921719 / 0.746815. These closely resemble the owner-provided Colab reference values, but exact Colab training provenance/configuration is still not independently established. Logistic Regression emitted a convergence warning at its configured 1,000 iteration limit.

The run's dataset-integrity status is `VERIFIED`; upstream-provenance, model-provenance and approval statuses are `UNVERIFIED`. The Git revision is `7888ed6b65e15ca5ead710a634d41691ea2f6df1`; the worktree was dirty and is truthfully recorded as such. Source-file hashes and the canonical notebook code identity are in each run manifest. The inference service was not changed and rejected the experimental RF as expected because it is not approved.

New files: shared module `05_ML_MODELS/common/training.py`; CLI scripts `scripts/validate_dataset.py`, `scripts/train_models.py`, `scripts/evaluate_models.py`; canonical executed notebook `experiments/canonical_four_model_training.ipynb`; focused tests `tests/test_ml_experiment_contracts.py`. The ML and experiment READMEs and dataset/audit documents were updated. Five focused unittest checks passed. The existing pytest suite could not be run: pytest was missing, and installing it failed due unavailable package-index DNS. A fresh Python process executed the notebook's standard-Python cells and stored execution outputs/plots; no Jupyter kernel or nbformat package was available.
