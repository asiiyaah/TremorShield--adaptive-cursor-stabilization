# TREMORSHIELD ML Scope and Implementation Log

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
| Existing key docs | `docs/PRE_NEXT_PHASE_FIX_LIST.md`, `docs/SECOND_REPOSITORY_AUDIT.md`, `docs/LOCAL_DATASET_MANIFEST.md`, `docs/DATA_AND_ML_SCHEMA_CONTRACT.md`, `docs/ML_PHASE_REMEDIATION_REPORT.md`, ML README and window/training guide |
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
- Updated `docs/SECOND_REPOSITORY_AUDIT.md` and `docs/PRE_NEXT_PHASE_FIX_LIST.md` with a dated superseding verification addendum.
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
