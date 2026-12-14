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
| Integration contract | `docs/ML_INTEGRATION_CONTRACT.md` did not exist at baseline. |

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
| 8.1 | Version and centrally define the exact 46-feature schema | REQUIRED | `feature_columns.json` is ordered but unversioned; training, inference, and artifact contracts need a shared schema version. | Silent incompatibility risk. Implement and test without changing feature order. |
| 8.2 | Validate feature names/order, type, finite/missing policy, shape and inference consistency | REQUIRED | Trainer checks numeric schema and artifacts were checked against 46 names; single-input reusable validation and explicit versions are incomplete. | Invalid predictions/schema drift risk. Revisit after a shared validator and inference interface exist. |
| 8.3 | Ensure training and inference share feature extraction implementation | ALREADY VERIFIED | Windowing is the shared feature extraction path; trainer and predictor consume ordered generated features rather than reimplementing formulas. | Prevent future duplicate formulas; revisit if an application feature extractor is added. |
| 9.1 | Maintain participant-independent split and detect participant/session/trial/target leakage | ALREADY VERIFIED | Current available split assignments are disjoint; fresh run manifest records zero identity overlap. Stage 2 verifies manifest files and outputs. | Historical lineage and participant-level uncertainty remain. Revisit on new data/splits. |
| 9.2 | Keep preprocessing fit on training data and appropriate for KNN/Logistic/SVM | ALREADY VERIFIED | Existing pipelines inspected: median imputation; SVM also StandardScaler. Fresh artifact predictions succeeded in pinned environment. | Exact historical fit data remain unverified. Revisit only with provenance-backed training. |
| 9.3 | Report consistent metrics, class supports, confusion matrices, dragging recall and uncertainty | ALREADY VERIFIED | Latest fresh metrics and confusion matrices have been reproduced and stored in comparison results; historical five-class results were backed up and labeled. | Metrics apply to one 28,404-row test file with unknown canonical lineage; no participant-level variability. Revisit with canonical data and run manifest. |
| 9.4 | Record training time, inference latency and model size; do not pick only by accuracy | REQUIRED | File sizes known; formal comparable load/predict timing and participant-level variation were not in baseline audit. | Packaging and model selection risk. Measure non-destructively in Stage 4. |
| 10.1 | Provide genuine per-model manifests with training provenance, schema, config, versions, hashes and revision | BLOCKED | No trusted training date, dataset/run linkage, split seed, or data hashes exist for supplied artifacts. Do not fabricate them. New future runs can emit truthful manifests. | Cannot assert historical provenance. Revisit when trusted training records or a new approved run exists. |
| 10.2 | Validate manifest, model identity/version, schema/classes, artifact checksum before deserialization | REQUIRED | Hub bundle validator verifies bundle metadata/checksums but does not inspect the deserialized artifact; current CSV predictor loads Joblib without verifying artifact bytes. | Pickle code-execution and tampering risk. Add local pre-load validation and tests; never load arbitrary files. |
| 10.3 | Document Joblib/pickle trust boundary | REQUIRED | Not explicit in the main inference contract at baseline. | Arbitrary pickle can execute code. Document that artifacts must come from a trusted, checksum-verified source. |
| 11.1 | Choose bundled versus separate model distribution using actual sizes | REQUIRED | RF is 219,421,010 bytes; local inference architecture permits separate model package. No final documented recommendation was found. | Installer bloat or confusing setup. Recommend using measured sizes in Stage 4. |
| 11.2 | Evaluate compression/format/complexity options without replacing canonical model | REQUIRED | No candidate comparison found. Existing RF must remain untouched; provenance uncertainty limits release claims. | Size and latency unknown. Evaluate a separate candidate only if safe and useful; compare predictions and metrics. |
| 11.3 | Decide Hugging Face role; no mandatory Hub runtime or public upload | CONDITIONAL | Hub upload/download utilities exist, but no approved repo, access, license, or live verification. Runtime CLI is local. | Remote distribution unverified. Revisit when owner approves repo/access and licenses. Do not upload now. |
| 11.4 | If remote download used, require HTTPS, immutable revision, SHA, safe cache and interruption handling | ALREADY VERIFIED | Existing Hub utility pins revision and validates bundle hashes; its genuine remote behavior remains unverified. | Hub SDK/cache behavior needs real approved integration. Revisit when repository/auth are provided. |
| 11.5 | Perform genuine Hub verification only with authorization and credentials | BLOCKED | No approved repository/credentials or owner authorization were found. | Live remote transfer cannot be claimed. Revisit when all three exist. |
| 12.1 | Provide reusable verified local inference, validation, predictions, metadata and errors | REQUIRED | Current predictor supports run-directory CSVs and hard labels but direct-loads Joblib and lacks a reusable single-record API. | Future desktop would otherwise duplicate or bypass validation. Implement within ML boundary. |
| 12.2 | Version prediction response fields and represent probabilities only if supported | REQUIRED | Existing interface writes hard labels; versioned response and probability semantics are absent. | Consumers can misinterpret outputs. Define types; probabilities remain optional only for estimators that expose them. |
| 12.3 | Keep inference independent of data, training files, Hub and network | ALREADY VERIFIED | Current prediction CLI consumes local features/model/manifest and has no Hub call. | Integrity guard must remain entirely local. Revisit only for an approved downloader, isolated from prediction. |
| 12.4 | Document exact ML integration contract for the future branch | REQUIRED | `docs/ML_INTEGRATION_CONTRACT.md` absent at baseline. | Integration drift. Create after API shape and validators are implemented/tested. |
| 13.1 | Determine collector architecture and assess applicable controls | ALREADY VERIFIED | Actual collector is FastAPI with HTTP/WebSocket and remote email API integration, not a local-only collector. Existing tests cover lifecycle, UUID storage, traversal/admin checks, reconnect and concurrent writers. | Deployed TLS, proxy rate limiting, consent/retention and hosted operations remain unverified. Review security requirements before changing code. |
| 13.2 | Apply online-collector controls, ownership, authorization, resource limits, safe files and logging | REQUIRED | Code has opaque session UUID paths, message/event/session caps, admin token and validation; deployment controls need review. | Public deployment abuse and privacy risk. Implement only issues demonstrated in the actual threat model; verify TLS/proxy externally when deployed. |
| 13.3 | Exclude load balancing, Kubernetes, remote inference, gateways and mandatory online auth absent real service need | NOT APPLICABLE | Intended runtime is one local downloadable application with no remote inference API. | Revisit only if an actual network inference service is adopted. |
| 14.1 | Reproducible dependencies; separate development from inference runtime | REQUIRED | ML environment lock exists; one requirements file includes training/reporting/Hub packages. Dedicated minimal runtime dependency set was not established. | Larger install surface and reproducibility risk. Split only after identifying imports and tested supported versions. |
| 14.2 | Document supported Python/OS, versions, compatibility, offline operation, memory/latency | REQUIRED | Environment reports Windows/Python 3.12.10 and scikit-learn 1.6.1; no PyInstaller test and no declared product support matrix. | Avoid unsupported Windows EXE claims. Record tested environment and limits; reassess in desktop phase. |
| 15 | Keep modular, reusable, memory-conscious architecture without unnecessary distributed services | ALREADY VERIFIED | Current ML has shared windowing, trainer, artifact utilities and local predictor; no cloud inference server. Interface and schema versioning are remaining gaps. | Keep local architecture; revisit with measured scaling evidence. |
| 16.1 | Test real data/ML/artifact/inference/collector behavior and report exact counts | REQUIRED | Baseline suite: 22 passed. Existing tests do not cover a reusable verified local inference API or schema-version contract. | Regression coverage gap. Add tests with genuine small fitted estimators and fixtures. |
| 16.2 | Distinguish mocked Hub tests from genuine Windows/remote verification | ALREADY VERIFIED | Hub tests are mocked; current host is Windows. No live Hub or EXE test was claimed. | Do not overstate deployment verification. Revisit when authorized resources are available. |
| 17 | Maintain audit, fix list, scope log, integration contract and relevant docs | REQUIRED | Existing three audit documents exist; scope log and integration contract absent. Other ML docs contain stale contradictory statements, so reconcile by additive dated updates rather than destructive rewrites. | Developer handoff risk until docs agree with code and verified outputs. |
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

Stage 1 baseline register commit: `b7cbc70` — `docs(ml): record pipeline audit baseline and decisions`. Stage 2 documentation commit is pending review. No unrelated files will be staged.

#### Remaining work

Reconcile all remaining stale documentation, version the feature/label schema without changing feature order, build a checksum-gated local inference interface, measure model packaging/performance non-destructively, and preserve source/model provenance blockers.

## Later stage records

Append one dated change-log entry after each meaningful unit, using the same Change, Reason, Files, Verification, Result, Git, and Remaining work headings. Keep the requirement register statuses current; do not claim a commit's own hash inside the commit that creates it.
