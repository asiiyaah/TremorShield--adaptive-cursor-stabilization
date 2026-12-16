# TREMORSHIELD Master Project Documentation

**Purpose:** primary technical handoff for developers and future Codex sessions. This is a snapshot of the inspected working tree on 2026-12-16 (Asia/Kolkata), not a claim that the product or its data are production-ready. Supporting reports, manifests, historical run records, and phase READMEs are retained because they contain detailed source evidence and chronology.

## 1. Project overview

TremorShield is an assistive-technology research project intended to reduce unintended cursor movement for people with hand tremor while preserving intended cursor motion. The intended product combines browser-collected mouse events, cleaning, synthetic tremor stress data, validation, a task classifier, an adaptive cursor filter, a desktop application, and a website.

The current checkout implements collection source, a cleaner, synthetic tremor generation, offline validation, window/feature extraction, experimental ML training, and a local inference contract. Adaptive Kalman filtering and desktop real-time processing are **not implemented in this checkout**. The website is a static preview. This is a research and engineering prototype, not a clinical tool and not a released cursor-stabilization product.

The user-approved task classes are **Navigation, Clicking, Dragging, Idle**. The classifier predicts task category, not tremor presence, clinical status, intent confidence, or filter strength.

## 2. Architecture and data flow

```text
Browser task protocol / mouse events
  └─ 01_DATA_COLLECTION FastAPI + WebSocket collector
       └─ participant CSV exports (not currently in the cleaner's raw input folder)
            └─ 02_DATA_CLEANING/scripts/final_clean.py
                 └─ 37-column candidate → 03 synthetic pipeline
                      ├─ idle stationary-row reconstruction
                      ├─ seeded participant-level split
                      ├─ clean and synthetic-tremor conditions
                      └─ 04_DATA_VALIDATION offline signal/spatial/reference checks
                           └─ 05_ML_MODELS/common/windowing.py
                                └─ 46 numeric features + four-class task label
                                     └─ experimental model training/evaluation
                                          └─ gated local inference interface
                                               └─ future filter/desktop consumer (not present)
```

The intended flow is not fully lineage-verified. The available anonymized combined archive is not equivalent to original participant files. Do not imply the original source-to-clean transition is proven. Phase numbering in the repository is authoritative: **04 is Data Validation; 06 is Adaptive Kalman**. A supplied audit prompt referred to signal processing as Phase 04; this document resolves that naming conflict using the actual repository folders.

| Repository phase | Responsibility | Current state |
|---|---|---|
| `01_DATA_COLLECTION/` | Browser task protocol, mouse event capture and FastAPI/WebSocket persistence | Source present; automated lifecycle coverage exists; live study/deployment not verified |
| `02_DATA_CLEANING/` | Per-participant CSV cleaning, derived kinematics and combine | Script present; current `data/raw/` lacks participant CSV input; not reproducible from present inputs |
| `03_SYNTHETIC_TREMOR_GENERATION/` | Idle fill, anonymization, participant split, synthetic perturbation and output | Code and local datasets exist; upstream source lineage unresolved |
| `04_DATA_VALIDATION/` | Synthetic signal/spatial checks and descriptive RobustPDX comparison | Executed with corrected parser; works with scientific limitations; not clinical validation |
| `05_ML_MODELS/` | Windowing, features, training, evaluation, gated inference | Corrected experimental dataset/run present; dataset integrity verified, lineage/approval unverified |
| `06_ADAPTIVE_KALMAN_FILTER/` | Adaptive filtering | Placeholder folders only; not implemented |
| `07_DESKTOP_APPLICATION/` | Desktop UI, cursor capture, integration and packaging | Placeholder folders only; no runtime or installer |
| `08_WEBSITE/` | Public project preview | Static `index.html`; not connected to an app |

## 3. Phase-wise implementation

### 3.1 Collection and cleaning (`01_DATA_COLLECTION/`, `02_DATA_CLEANING/`)

**Collection implementation.** `01_DATA_COLLECTION/backend/main.py` is a FastAPI backend with WebSocket event ingestion and CSV persistence. The browser frontend provides the task protocol. The server uses an opaque session UUID and separate random bearer secret, stores only the secret hash, validates task/event names, message/event limits, finite numeric fields, screen bounds, trial IDs and nondecreasing timestamps. Optional admin routes require `ADMIN_TOKEN`; deployment guidance requires HTTPS and rate limiting. The collector records CSS viewport coordinates from the browser, so they are not automatically equivalent to physical Windows desktop pixels. The participant's submitted `user_id` is not authenticated identity. Runtime tests use temporary data; browser-driven collection, consent, retention, deployed HTTPS/proxy controls and live operations remain unverified. See `01_DATA_COLLECTION/README.md` and `DEPLOY.md`.

**Cleaning implementation.** `02_DATA_CLEANING/scripts/final_clean.py` discovers top-level `*.csv` in `02_DATA_CLEANING/data/raw/` and treats each file as one participant. It sorts filenames and assigns `Participant_01…` pseudonyms in that order; removing `user_id` does not establish consent or irreversible anonymization. It checks required timestamp/position/screen/session/trial columns; parses numeric values with coercion; orders by session/trial/time; drops exact duplicate rows; removes rows missing essential fields, nonfinite time/coordinates/screen dimensions, nonpositive screen sizes and out-of-screen coordinates; then derives elapsed time, intervals, displacement, velocity, acceleration and related fields. It creates outputs in `data/final clean/` and `data/final combine/` and is side-effectful (including directory creation and data writes), so it was not executed in this audit.

**Lineage finding.** `02_DATA_CLEANING/data/raw/` contains only its placeholder/readme, not the original participant CSVs. `01_DATA_COLLECTION/data/imported_combined/` contains `combined data (2).zip`, `all_cleaned_data_anonymized.csv`, and anonymized audit/summary files. Previous record-level investigations report that the main CSV inside the combined ZIP is byte-identical to the standalone anonymized CSV (555,321 × 43), but the archive is already combined/cleaned, not demonstrated original recordings. The idle reconstruction contract in Phase 03 expects 37 ordered columns, and no proven 43-to-37 transformation was found. Existing `03_SYNTHETIC_TREMOR_GENERATION/data/all_participants_cleaned.csv` is a 37-column candidate, but the persisted idle output is not fully reconciled to it. The supplied `raw data.zip` had 66 CSV members and 555,321 rows in prior inspection; exact-record reconciliation to the anonymized candidate failed. These facts are recorded in `docs/DATA_COLLECTION_AND_PROVENANCE.md` and `docs/LOCAL_DATASET_MANIFEST.md`; they do not establish which source export was used historically.

**Consent and rights.** No consent records, collection protocol approval, original source export authentication, or data/model redistribution license is established in this checkout. These are owner/data-steward evidence requirements, not assumptions a developer can fill in.

Previously computed local identities are retained below as historical inventory evidence. The raw ZIP identity came from the supplied external archive; it is not proof of an authenticated original handoff. Files are kept in place and were not re-extracted or modified during this audit.

| Dataset artifact | Dimensions | SHA-256 | Lineage finding |
|---|---:|---|---|
| Owner-supplied `raw data.zip` (external) | 66 CSVs, 555,321 rows total | `cece4b4ae281045d54dc9ecfccb3cf53d71ac564a6e7f9f8e46ff3c8a12e1b48` | Exact row reconciliation to the cleaned candidate failed; source handoff not authenticated |
| `01_DATA_COLLECTION/data/imported_combined/combined data (2).zip` | 3 archive members | `5414f6098504118b7ba3f8eaa047483abf4d16263d187af3d35cd92354d45821` | Combined/anonymized package, not source participant archive |
| Main CSV in combined ZIP and `all_cleaned_data_anonymized.csv` | 555,321 × 43 | `d28fb15ecce6cdee3b3a80b11967a5ee15cd2be67985a036f9ec11eafcf10865` | Exact byte identity verified between archive member and standalone copy |
| `03_SYNTHETIC_TREMOR_GENERATION/data/all_participants_cleaned.csv` | 555,321 × 37 | `85ba3ac2ed09fa0a6d6d68fb702dbc97b55a5b1cdf9469334e5520f778923c86` | Schema-compatible candidate; not hash/record-identical to 43-column file |
| Idle-filled CSV copies (root `data/` and `data/final/`) | 691,165 × 37 | `eec678e5e9a798ea3a29ff6f7864b309d96a2dd7e8c329fa0f4b47bd5e33bd22` | Copies byte-identical; 135,844 additional Idle rows, but exact historical input not established |
| Historical `data/final/train_combined.csv` | 554,320 × 52 | `014321da185277c9d9dc8266a10fca689f43bfb6353e2ab27c520bf0e7e1f0a7` | Hashed input to corrected 2026-12-15 window generation |
| Historical `data/final/test_combined.csv` | 273,690 × 52 | `98f2cd218ad5395cb7d551086f2efcea2ba72ae63141142cec4aedf2b2731127` | 136,845 clean and 136,845 tremor rows; hashed input to corrected generation |
| Historical root/final train feature pair | 103,778 × 56 | `0cd945372e428b6c98981d8948cce13fa23890fb4f4e9e2554d7d085aea33ab2` | Historic diagnostic data; no generation manifest binds it to current generator |
| Historical root/final test feature pair | 28,404 × 56 | `6f275b3774ccca1a479925dae8387587b5aec4b10c1fa28421340e602a4e30b6` | Historic clean-only feature table despite mixed-condition upstream test CSV |

### 3.2 Synthetic tremor generation (`03_SYNTHETIC_TREMOR_GENERATION/`)

`scripts/run_pipeline.py` accepts an input path, explicit `--timestamp-unit seconds|milliseconds`, optional output directory, random seed and split fractions. It does **not** invoke the cleaner. It invokes `scripts/add_idle_rows.py` first into a fresh run folder, loads that output, renames participant IDs, performs participant-level train/test split, labels training trials for clean/tremor assignment, constructs clean and tremor test conditions, validates, and writes CSVs plus a pipeline manifest. It defaults to `data/all_participants_cleaned.csv`; its default output is a timestamped `data/runs/` folder and it refuses to overwrite a nonempty output directory.

`add_idle_rows.py` requires the exact 37-column schema. It fills Idle trials toward 30 seconds using stationary rows at 10 ms intervals. New rows keep trial identity and coordinates, use null event/action fields, and have zero displacement/speed/acceleration. Original rows are checked for unchanged values and order. There is no explicit generated-row flag; null event/action fields are only an indirect marker. It requires an explicit timestamp unit and refuses same input/output or existing output paths. This synthetic row generator should not be confused with the physical collection of a participant remaining still.

**Tremor model.** `src/tremor_model.py` generates a scalar transverse displacement `s(t)=A r(t) sin(2πft+phase)`. The envelope `r` follows a clipped Euler-style Ornstein–Uhlenbeck recurrence with `tau=0.20 s`, `sigma=0.55`, level `0.55`, bounds `[0.05,1.00]`, and safe `dt` floor `1e-4 s`. The configured frequency candidates are 4, 6, 8, 10 Hz and amplitudes 2, 4, 6, 8 px; phase is randomized. `src/injection.py` applies the displacement perpendicular to the intended path for move/press/release/double-click rows, stores normalized observed/ground-truth positions and `tremor_status`; coordinate clipping is currently commented out. The normal direction is carried forward causally, with a neutral leading fallback for stationary starts. The generator is a controlled synthetic stressor, not a physiological tremor model.

`src/config.py` defaults to seed 42, 80/20 participant split, 70% of training trials tremor assigned, and 100% of test trials selected for a paired tremor rendering. `src/splitting.py` separates participants before windowing; test clean and tremor copies share the same held-out participant/trial set. A later corrected window run reports 53 train and 13 test participants. `src/features.py` recalculates observed kinematics; `src/validation.py` checks participant separation, condition composition and duplicate keys; `src/io_writer.py` writes results. Full source-to-output reproducibility for historical `data/final/` files is not established merely by current code or hashes.

### 3.3 Validation and reference comparison (`04_DATA_VALIDATION/`)

`scripts/run_validation.py` orchestrates signal checks, synthetic spatial summaries, RobustPDX parsing/features, descriptive comparisons and report creation. It reads persisted Phase 03 files; it does not generate tremor. The current documented inputs include local train/test `train_combined.csv`, `test_combined.csv`, `tremor_metadata.csv`, and `data/robustpdx/raw/01_raw_dataset (1).csv`. The adjacent RobustPDX feature export and field dictionaries are inventoried but are not consumed by the runner.

Signal validation examines transverse residuals, estimated frequency/amplitude, envelopes, clean preservation and non-target events. Spatial checks compare synthetic ground truth and observed trajectories. The RobustPDX parser consumes `NEXT`-separated point sequences and calculates geometric summaries. A prior parser bug split text on the character `s`, losing the word `false`; it was corrected. The corrected raw parser reports 8,072 points, all 5,748 `true` and 2,324 `false` flags, no missing parsed Boolean flags, and 718 usable trace summaries after the documented minimum of three points excluded 65 of 783 session/round pairs. Two corrected full-run outputs were byte-identical across 18 files; the current run evidence is `04_DATA_VALIDATION/docs/ROBUSTPDX_EXECUTION_MANIFEST.json` and `ROBUSTPDX_VALIDATION_RESULTS.md`.

**Evidence interpretation.** The runner completing and reproducing its files proves implementation/execution repeatability for recorded inputs, not clinical or scientific equivalence. RobustPDX tasks, device scales and coordinate systems are not matched to TremorShield. RobustPDX has no reliable per-event time base or known tremor-frequency/amplitude truth. The analysis is row-clustered, reports unadjusted comparisons across multiple metrics and has no predeclared practical similarity margin. The documented conclusion remains **INSUFFICIENT EVIDENCE** for similarity and no clinical validity. Earlier pre-fix result folders remain historical; do not present them as latest corrected results.

### 3.4 ML feature windows and corrected dataset (`05_ML_MODELS/`)

The central contract is `models/ml_schema.json` plus ordered `models/feature_columns.json`. Schema versions are feature `1.0.0`, label `1.0.0`; the feature-list SHA-256 is `e32473b077d5da4967593098503e23c211ee485e61369b09bf9c0ccb825eee94`. The approved source-task mapping is:

| Original task | ML class |
|---|---|
| `fast`, `normal`, `slow` | Navigation |
| `click`, `double_click`, `precision`, `target_selection` | Clicking |
| `drag` | Dragging |
| `idle` | Idle |

Original task remains in metadata. The `drag` Boolean is a separate source attribute and does not change the target label. `tremor_status` marks clean/tremor condition and is metadata, never a feature or target.

The 46 ordered features cover window/event counts, speed and axis velocity statistics, displacement/acceleration/direction-change summaries, path geometry, pause/spread, and button-state measures. The exact names/order are in `feature_columns.json`; do not duplicate or silently change them. `path_straightness` may be NaN for zero-distance windows; no infinite values were reported in the corrected manifest. Median imputation is fitted only on training rows. SVM additionally standardizes.

`common/windowing.py` uses 500 ms windows, 100 ms stride (400 ms overlap), minimum 5 events and 200 ms observed span. The corrected manifest records trial-relative `elapsed_sec` in seconds as the time axis because `timestamp` scales are inconsistent for some generated Idle records. It groups by participant/session/trial/condition, records window index and expanded events, and checks condition homogeneity. The generation manifest records source revision `7888ed6b65e15ca5ead710a634d41691ea2f6df1`, dirty worktree `true`, and the actual windowing file hash. A dirty source tree means the commit alone is insufficient source identity; retain the manifest and local source hash together.

**Current corrected experimental dataset:** `05_ML_MODELS/data/windows/window_generation_corrected_20261215T161742Z/`. Manifest SHA-256: `8ec4c2c62d7602e8f240d83b94025deb3ebbb39bd4c0b7cb988f8a9564aba14e`. It has 103,991 train windows (53 participants), 26,377 clean test windows and 26,377 tremor test windows (52,754 combined; 13 participants). The train/test participant intersection is zero. Test clean and tremor IDs are disjoint and combined IDs equal their union. Per-condition class counts are balanced by construction in this generation: Navigation 11,284; Clicking 8,610; Dragging 3,375; Idle 3,108 per condition. The generation validation reports 46 features in exact schema order, four approved labels, zero infinite values, 20,147 missing feature cells (only `path_straightness`), and expanded-event/window metadata validation `PASSED`. Actual hashes for all four principal feature CSVs were recomputed during this audit and matched the manifest:

| File | Rows | SHA-256 |
|---|---:|---|
| `train_ml_features.csv` | 103,991 | `d5b668a7ea6a81858fbcf0fb6ddce4f1524514c223113f4fa5675d7a0400027f` |
| `test_clean_ml_features.csv` | 26,377 | `915659df17399f6e5f501301b367a628c3976051e7e29dd1514a51d15d8ee188` |
| `test_tremor_ml_features.csv` | 26,377 | `43d923a4fc4b6b7bd4f312f73d1b68b602a779569f812b5316e78b5a9803d6e9` |
| `test_ml_features.csv` | 52,754 | `15412f788553a9a36816420eec817d9149a8584f84874ea6ac3254f5cbde8998` |

These checks establish dataset-byte/schema/manifest consistency. They do **not** establish consent or raw-to-clean lineage. The locally available clean input, intermediate idle-filled outputs and generation manifests have a documented reconciliation history in `docs/LOCAL_DATASET_MANIFEST.md`; unresolved upstream provenance remains explicit.

**Historical datasets.** The old root ML pair was 103,778 train / 28,404 test windows; the test was clean-only despite a combined CSV upstream containing clean and tremor events. Old five-class result tables retain `target_selection` as a separate class. The intermediate `window_generation_20261213T090609Z` and earlier corrected sibling run are not the current baseline. They remain valuable historical evidence and must not be overwritten or silently relabeled. Do not compare their metrics as if they were from the current corrected generation.

### 3.5 Experimental model training and results

`common/training.py` and `scripts/train_models.py` define the current local experimental workflow. Training validates the generation hashes/schema/classes/participants/conditions, uses only the ordered 46 features, fits preprocessing on training rows only, evaluates clean, tremor and combined test sets, and writes a unique run folder rather than overwriting an existing run. `scripts/validate_dataset.py` is the read-only generation validator; `scripts/evaluate_models.py` evaluates a saved local run into a new requested output directory. `canonical_four_model_training.ipynb` is the current notebook path; `TremorShield (1).ipynb` and `colab_reproducible_four_model_training.ipynb` are historical/inactive workflows. A previous notebook identity/export investigation is documented in `experiments/historical_training_provenance_audit.md`.

**Current local run:** `05_ML_MODELS/data/training_runs/local_corrected_20261215T175528Z/`. It records the canonical generation manifest SHA above and 114.397 seconds training/evaluation duration. The run manifest declares `dataset_integrity_status=VERIFIED`, `upstream_provenance_status=UNVERIFIED`, `provenance_status=UNVERIFIED`, `approval_status=UNVERIFIED`, source worktree dirty, revision `7888ed6b65e15ca5ead710a634d41691ea2f6df1`. Model artifact SHA-256 values were recomputed in this audit and matched `artifact_hashes.json`:

| Model | Combined accuracy | Balanced accuracy | Macro F1 | Dragging recall | Clean accuracy / macro F1 | Tremor accuracy / macro F1 |
|---|---:|---:|---:|---:|---:|---:|
| Random Forest | 0.946431 | 0.928453 | 0.939729 | 0.804296 | 0.945634 / 0.938379 | 0.947227 / 0.941070 |
| KNN | 0.855347 | 0.797500 | 0.808322 | 0.405630 | 0.856959 / 0.810139 | 0.853736 / 0.806512 |
| Logistic Regression | 0.929730 | 0.911398 | 0.920377 | 0.769630 | 0.929370 / 0.919989 | 0.930091 / 0.920766 |
| SVM (LinearSVC) | 0.931285 | 0.908654 | 0.921719 | 0.746815 | 0.930546 / 0.920856 | 0.932024 / 0.922584 |

The exact aggregate values, full per-class metrics, confusion matrices, plots and artifact checksums are in the run folder. Run configurations: Random Forest 300 trees, balanced-sub-sample class weights, seed 42; KNN 5 neighbors; Logistic Regression max_iter 1000, balanced class weights, seed 42; LinearSVC C=0.5, balanced class weights, seed 42, max_iter 5000. All models use median imputation; SVM uses standard scaling. The Logistic Regression run emitted a convergence warning at max_iter=1000. This result was reported as generated; no tuning was performed to hide it. KNN's low Dragging recall is material. Do not select/approve a production model from aggregate accuracy alone.

Historical screenshot evaluation on the 28,404-row test pair (not the corrected generation) showed accuracy / macro F1: Random Forest `0.9418 / 0.9310`; KNN `0.8006 / 0.7361`; Logistic Regression `0.9280 / 0.9116`; SVM `0.9041 / 0.8546`. Screenshot supports were 10,631 Clicking, 3,461 Dragging, 3,025 Idle and 11,287 Navigation. These are preserved as historic diagnostics and do not substitute for the local run table above.

Prior supplied-model screenshots/metrics and original `.joblib` files are historical evidence, not this new run. Similarity of metrics between prior external Colab values and the local run is not provenance. The local artifacts have manifests, but manifests truthfully preserve UNVERIFIED provenance and approval; they are not production manifests.

### 3.6 Shared inference interface and downstream integration

`common/schema.py` verifies schema version, exact feature-list hash/order, four class labels, task mapping and window settings. `common/inference.py` provides synchronous local `load_approved_model`, `predict_record`, `predict_batch`, and `predict_frame` functions. It validates feature presence/order/numeric values, rejects Boolean/infinite values, and allows missing values only when the approved manifest records imputation. It checks manifest status, schema, artifact filename/hash/size, class names, full source revision, clean worktree and exact runtime package versions **before** calling `joblib.load`. That ordering protects against unsafe pickle deserialization. `scripts/predict_record.py` and `scripts/predict_from_windows.py` use the shared interface.

Prediction results are a versioned response with canonical predicted class, timestamp, UUID, model/schema identity, status and warnings. Optional estimator probabilities are explicitly uncalibrated; LinearSVC does not provide `predict_proba`. They are not a confidence score or Interaction Confidence Score (ICS). Errors are exceptions; no fallback model or network service is invoked. The module accepts a row of already computed 46-feature values; it does not expose a live event/window streaming API, coordinate conversion, asynchronous queue, latency guarantee or filter decision policy. No Phase 06 or desktop source currently consumes it.

**Readiness distinction:** the ML interface is technically connectable by a future caller if it can supply a completed window's ordered feature record. Existing corrected artifacts cannot be loaded through the trust gate because approval/provenance are UNVERIFIED. A live feature bridge and a runtime model release are therefore not ready.

## 4. Signal-processing methodology and status

The only signal-generation implementation in the current core is the synthetic perturbation model in `03_SYNTHETIC_TREMOR_GENERATION/src/`. The current `06_ADAPTIVE_KALMAN_FILTER/` contains README files and `.gitkeep` placeholders only; there is no Kalman state vector, prediction/correction implementation, covariance tuning, initialization, timestamp handling, filter experiments or tests. EMA, ICS, cursor stabilization and real-time processing are also not implemented here. Their parameters or proposed equations must not be represented as experimentally validated functionality. Desktop-specific coordinate conversion, cursor capture and output control have not been implemented.

## 5. ML integration readiness assessment

Overall verdict: **NOT READY for production ML integration or Adaptive Kalman/desktop integration.** Technical interface connectability and production approval are distinct:

- **Can code be connected technically?** Partially. A local synchronous prediction API and schema exist, but an upstream live window-feature producer and downstream consumer/policy do not.
- **Are current data/models approved for production?** No. Corrected file integrity is verified; upstream source/consent lineage, artifact provenance and model approval remain unverified. The trust gate rejects the current run artifacts as designed.

| Readiness area | Status | Evidence and blocker | Blocks production integration? |
|---|---|---|---|
| Dataset provenance | UNVERIFIED | Combined/cleaned archives and source datasets do not reconcile to original participant files; consent/source authentication unresolved. | Yes |
| Cleaning reproducibility | BLOCKED | Cleaner expects per-participant CSVs in empty `02_DATA_CLEANING/data/raw/`; current imported combined schema is not that input. | Yes |
| Synthetic generation reproducibility | PARTIALLY VERIFIED | Code/config and corrected window manifests/outputs exist; historical Phase 03 raw-to-clean origin and source execution are not fully bound. | Yes for canonical evidence |
| External validation evidence | PARTIALLY VERIFIED | Phase 04 corrected outputs repeat; external reference tasks/scale/time are incompatible and no similarity margin/cluster correction was established. | Yes for performance claims |
| Corrected dataset integrity | VERIFIED | Four feature CSV hashes match generation manifest; validation records schema/condition and event-window checks. | No for technical experimentation; yes for claiming source validity |
| Participant split | VERIFIED | Manifest has 53/13 train/test; zero participant intersection. | No |
| Feature schema | VERIFIED | Central schema hash/order and 46 names; `tremor_status` remains metadata. | No |
| Four-class label mapping | VERIFIED | Owner-approved mapping encoded in central schema and generator/trainer. | No |
| Model training reproducibility | PARTIALLY VERIFIED | Run artifacts, config, hashes, environment, metrics and dirty source identity recorded; upstream data provenance unresolved and worktree dirty. | Yes for verified training lineage |
| Model artifact integrity | VERIFIED for local bytes | Four joblib hashes match local artifact inventory and per-model run evidence; this says nothing about historical provenance. | No for integrity; yes for trust approval |
| Inference implementation | VERIFIED at interface level | Code validates schema and trust before deserialization; targeted tests previously recorded and five non-fitting contract tests were run in this audit. | No for interface; yes for release |
| Approval/provenance gate | VERIFIED as enforced | Current run manifests remain UNVERIFIED; the gate requires APPROVED/VERIFIED and rejects these artifacts. | Yes |
| Runtime dependencies | PARTIALLY VERIFIED | Python 3.12 and pinned ML requirements exist; runtime environment recorded, but supported product/platform matrix and packaged app are absent. | Yes for shipped deployment |
| Integration contract | PARTIALLY VERIFIED | `docs/ML_INTEGRATION_CONTRACT.md` describes schema, call, response and trust. Live event producer, cadence and consumer policy are unspecified. | Yes for live integration |
| Prediction latency | UNVERIFIED | No target-device latency or end-to-end event-to-prediction benchmark. | Yes for real-time use |
| Adaptive Kalman compatibility | UNVERIFIED | No filter module/consumer exists; feature timing and prediction-to-filter policy undefined. | Yes |
| Test coverage | PARTIALLY VERIFIED | Existing test suite covers contracts, collector lifecycle, data/window behavior and artifact gates. This audit ran 5 non-fitting ML contract tests; full suite was not run because an inference test fits a fixture classifier. | Yes for product release |

## 6. Decisions and rationale

| Decision | Rationale / consequence | Status and record |
|---|---|---|
| Use four approved task classes while retaining original task | Explicit owner decision; target class derives from original task, not `drag` Boolean or tremor condition. | Final for current task; `models/ml_schema.json`, `docs/DATA_AND_ML_SCHEMA_CONTRACT.md` |
| Use corrected condition-separated generation as current experimental reference | Clean, tremor and combined test sets are separately recorded; old mixed 28,404 test is historically clean-only. | Current experimental reference only; not promotion to ground-truth/canonical source data |
| Never reinterpret historical five-class metrics as four-class | The historical `target_selection` class and different tests are incompatible. | Final; retain historical assets labelled historical |
| Train-only imputation; exclude metadata | Avoid test leakage and condition/identity leakage; central 46 feature list is the contract. | Implemented and tested in training path |
| Require trusted manifest before deserializing joblib | Pickle/joblib can execute code; checksum, schema, package, provenance and approval checks precede loading. | Final security boundary; do not bypass |
| Keep current experiment `UNVERIFIED` | Dataset bytes can be checked while original lineage and approval are not. | Final until evidence/owner approval exists |
| Preserve source docs and histories | They contain audit evidence, local run details and chronology not fully duplicated elsewhere. | Retained; master is primary orientation/handoff, source reports remain evidence records |
| Do not start Adaptive Kalman/desktop work before upstream gates | No approved production model or complete data lineage yet; downstream live behavior is not specified. | Current recommended sequence |

## 7. Historical experiments and current references

| Purpose | Current reference | Do not confuse with |
|---|---|---|
| Corrected experimental feature dataset | `05_ML_MODELS/data/windows/window_generation_corrected_20261215T161742Z/` | `data/windows/` root pair, 28,404 historical test, intermediate `window_generation_20261213T090609Z/`, or `window_generation_corrected_20261215T160320Z/` |
| Corrected local four-model run | `05_ML_MODELS/data/training_runs/local_corrected_20261215T175528Z/` | Existing owner-supplied models under `models/*`, screenshot outputs, older five-class result CSVs/plots |
| Current experiment notebook | `05_ML_MODELS/experiments/canonical_four_model_training.ipynb` | `TremorShield (1).ipynb` and `colab_reproducible_four_model_training.ipynb` historical workflow/identity |
| Current shared schema | `05_ML_MODELS/models/ml_schema.json`, `feature_columns.json` | Old 47-column/five-class schema and path-specific notebook assumptions |
| Corrected RobustPDX report | `04_DATA_VALIDATION/docs/ROBUSTPDX_VALIDATION_RESULTS.md`, execution manifest | Pre-fix runs T1/T2 or claims of scientific/clinical equivalence |

Raw datasets, generated datasets, models and many results are local and gitignored. Presence in the workspace does not mean they are part of GitHub or approved for distribution. Never overwrite them. Keep new experiments in new run folders.

## 8. Pending work and blockers

### Critical before any production ML approval

1. **Resolve source and consent evidence.** Obtain authenticated original participant-level inputs and lawful consent/use/redistribution terms. Reconcile them record-by-record to the combined/anonymized data; the archive already labelled cleaned/combined is not a substitute. Evidence: participant file hashes, schemas, pseudonymous identity map kept privately, exact row multiset accounting, transformation records, consent/protocol and data rights. Relevant: `docs/DATA_COLLECTION_AND_PROVENANCE.md`, `docs/LOCAL_DATASET_MANIFEST.md`, `02_DATA_CLEANING/scripts/final_clean.py`.
2. **Explain the 43-to-37 schema transition.** Identify the historical transformer and demonstrate exact record retention/derivation. Do not run the current cleaner on the combined archive as a workaround; its file discovery/cleaning behavior is different.
3. **Bind generated dataset to reviewed source.** Record exact source script bytes, clean Git revision/diff, command/config, raw input identity and every output hash for a fresh approved generation; do not replace current history.
4. **Approve model evidence and use.** Review the current run, confirm its data mapping and use case, document model version/limitations, and only then issue explicit approval and provenance status. Never manually fabricate an approval manifest.

### Required before real-time/filter integration

5. Implement and separately test a live causal event/window-to-46-feature adapter; prove parity with offline feature calculations and coordinate/time units.
6. Specify prediction cadence, synchronous/asynchronous call strategy, stale/error handling, target-device latency budget, model reload/version policy and downstream action for each class. The classifier alone does not specify cursor behavior.
7. Implement the Adaptive Kalman method only after defining equations/state/noise covariance, initialization, variable-dt behavior, bounds, safety behavior and measurable stability/responsiveness outcomes. None exists in `06_ADAPTIVE_KALMAN_FILTER/` now.
8. Implement desktop capture/output, permissions/accessibility, integration tests, supported Windows version and packaging only after the model/data trust gates and filter requirements pass.

### Research and operations

9. For RobustPDX claims, obtain compatible task and calibrated coordinate data, participant-level analysis, cluster-aware uncertainty, multiplicity correction and pre-registered practical margins. Do not call current descriptive statistics validation of clinical efficacy.
10. Clarify consent, retention, user identity, deployment HTTPS/proxy/rate limiting, model redistribution rights and hosting. Live collection and model distribution remain unverified.
11. Reconcile older Markdown that preserves time-stamped historical claims. Do not delete it; clearly read it as chronology. This master supersedes older conflicting status summaries where current manifests/code below provide stronger evidence.

12. **Research/manuscript evidence.** `docs/TREMORSHIELD_RESEARCH_FOUNDATION.md` frames the contribution as a proposed context-aware assistive cursor-stabilization framework; novelty and user benefit remain hypotheses. `docs/RESEARCH_EVIDENCE_REGISTER.md` reports that the supplied conference PDF could not be byte-linked to an available LaTeX package, the newest draft uses a Springer Nature journal class with conference-template compatibility unverified, and its figures need revision. Obtain the exact paper source/build inputs and official conference template before editing or claiming submission compliance. These manuscript materials do not establish clinical performance.

## 9. Reproduction commands

All Python commands should include `-B` to avoid bytecode writes. Commands below reflect current documented paths; data files and the ML `.venv` are local-only and may not be present in a clean clone.

**Validate the corrected persisted generation (read-only validator):**

```powershell
05_ML_MODELS/.venv/Scripts/python.exe -B 05_ML_MODELS/scripts/validate_dataset.py
```

**Create a new synthetic generation** (writes outputs; use only with a verified input and a new, empty run folder):

```powershell
05_ML_MODELS/.venv/Scripts/python.exe -B 03_SYNTHETIC_TREMOR_GENERATION/scripts/run_pipeline.py `
  --input "03_SYNTHETIC_TREMOR_GENERATION/data/all_participants_cleaned.csv" `
  --timestamp-unit seconds `
  --outdir "03_SYNTHETIC_TREMOR_GENERATION/data/runs/<new-run-id>"
```

The pipeline performs idle fill itself. It does **not** run `final_clean.py`. Do not choose a timestamp unit by guess; confirm it from the input. Never point output to an existing run.

**Create new feature windows** (writes feature/index/event files; use separately named input and new output folder):

```powershell
05_ML_MODELS/.venv/Scripts/python.exe -B 05_ML_MODELS/common/windowing.py `
  --train "03_SYNTHETIC_TREMOR_GENERATION/data/runs/<run-id>/train_combined.csv" `
  --test "03_SYNTHETIC_TREMOR_GENERATION/data/runs/<run-id>/test_combined.csv" `
  --outdir "05_ML_MODELS/data/windows/<new-window-run-id>" `
  --train-timestamp-unit seconds `
  --test-timestamp-unit seconds `
  --time-column elapsed_sec
```

Confirm CLI flags against `windowing.py --help` before use if the source has changed. Historical commands in earlier docs may use obsolete `data/final/` paths.

**Train a new experimental run (this is training; not part of audit):**

```powershell
05_ML_MODELS/.venv/Scripts/python.exe -B 05_ML_MODELS/scripts/train_models.py `
  --notebook 05_ML_MODELS/experiments/canonical_four_model_training.ipynb
```

The script defaults to the corrected generation and a new timestamped run. Do not run this to reproduce or replace the current run unless explicitly intended.

**Evaluate an existing local run into a new folder:**

```powershell
05_ML_MODELS/.venv/Scripts/python.exe -B 05_ML_MODELS/scripts/evaluate_models.py `
  --run-dir "05_ML_MODELS/data/training_runs/<run-id>" `
  --output-dir "05_ML_MODELS/data/training_runs/<new-evaluation-id>"
```

**Run validation outputs into a unique folder** (writes reports/plots; documented Phase 04 paths):

```powershell
05_ML_MODELS/.venv/Scripts/python.exe -B 04_DATA_VALIDATION/scripts/run_validation.py `
  --train "03_SYNTHETIC_TREMOR_GENERATION/data/final/train_combined.csv" `
  --test "03_SYNTHETIC_TREMOR_GENERATION/data/final/test_combined.csv" `
  --metadata "03_SYNTHETIC_TREMOR_GENERATION/data/final/tremor_metadata.csv" `
  --robustpdx "04_DATA_VALIDATION/data/robustpdx/raw/01_raw_dataset (1).csv" `
  --outdir "04_DATA_VALIDATION/data/results/<new-run-id>"
```

The collector and cleaner have distinct dependency sets. `05_ML_MODELS/requirements-lock.txt` is the tested ML lock for Python 3.12; `requirements-runtime.txt` is inference-focused. A full clean-clone installation, browser study, real-time Windows runtime and installer are not verified. Inference calls must go through the gated scripts or `common.inference`; do not use direct `joblib.load` on supplied/unapproved models.

## 10. Documentation map and consolidation policy

This master is the **primary orientation, status and handoff document**. Existing docs remain supporting evidence and should not be deleted: the dataset manifest contains hashes/row accounting; provenance documents contain source-reconciliation procedures; the ML scope log contains chronological decisions; Phase 04 reports preserve methods/results and corrected parser history; the inference contract is the operational API/security contract; run folders contain full metrics/manifests. Folder READMEs remain useful local navigation. Several READMEs repeat project overview or old snapshots; where they conflict with current generation manifests or this audit, prefer the current manifest and this dated document, while preserving the historic claim as context.

Reviewed documentation groups include root project/structure/website docs; all phase and nested READMEs; `docs/` audits, schema/provenance, research/evidence, decision/development logs, checklists and integration contract; ML guides, experiment/model/script/result READMEs and historical training audit; and Phase 04 methods, reports, execution log and handoff. The repository's project Markdown inventory also contains machine-generated validation reports under ignored local result folders; those are data outputs, not canonical source documentation. Original Markdown has been retained. No historical documentation has been moved or deleted.

**Snapshot conflict to preserve:** `docs/TREMORSHIELD_RESEARCH_FOUNDATION.md` describes another checkout/branch (`feature/adaptive-kalman-desktop`, commit `a64133d…`) and says Kalman/desktop components exist there. This audit directly inspected the present `main` checkout (`2efae3e…`), where Phase 06/07 contain only placeholders. The other-branch claims are not evidence for this checkout; reconcile that document with its intended branch before treating its filter, calibration, Windows hook, or experiment claims as current. `docs/RESEARCH_EVIDENCE_REGISTER.md` also refers to `06_ADAPTIVE_KALMAN_FILTER/experiments/RECORDED_DATA.md`, which is absent from the current tree. Neither document was edited or deleted.

Key supporting references:

- Dataset and source reconciliation: `docs/LOCAL_DATASET_MANIFEST.md`, `docs/DATA_COLLECTION_AND_PROVENANCE.md`, `docs/RESEARCH_EVIDENCE_REGISTER.md`, `docs/RESEARCHER_MISSING_MATERIALS_QUESTIONS.md`.
- Current ML schema/trust/API: `05_ML_MODELS/models/ml_schema.json`, `05_ML_MODELS/common/schema.py`, `05_ML_MODELS/common/inference.py`, `docs/ML_INTEGRATION_CONTRACT.md`.
- Current experimental metrics: `05_ML_MODELS/data/training_runs/local_corrected_20261215T175528Z/experiment_report.md` and `metrics.json`.
- Corrected window generation: `05_ML_MODELS/data/windows/window_generation_corrected_20261215T161742Z/generation_manifest.json`.
- Phase 04 methods/results: `04_DATA_VALIDATION/docs/ROBUSTPDX_VALIDATION_METHODOLOGY.md`, `ROBUSTPDX_VALIDATION_RESULTS.md`, `ROBUSTPDX_EXECUTION_MANIFEST.json`, `VALIDATION_METHODOLOGY.md`, `VALIDATION_RESULTS_REPORT.md`, `VALIDATION_EXECUTION_LOG.md`.
- Readiness actions and chronology: `docs/PRE_NEXT_PHASE_FIX_LIST.md`, `docs/SECOND_REPOSITORY_AUDIT.md`, `docs/ML_SCOPE_AND_IMPLEMENTATION_LOG.md`, `docs/TECHNICAL_DECISION_LOG.md`, `docs/DEVELOPMENT_PROCESS_LOG.md`.

## 11. Git and handoff state

At audit start, branch was `main`, HEAD was `2efae3e6ec0f46ec01348886785b7c7a78bc2641`, and no staged changes existed. Recent committed history includes the Phase 04 RobustPDX execution/documentation commit `2efae3e` and ML scope/provenance commits `7888ed6`, `449c16e`, `eb52525`, `a2608c5`, and `5e2c30d`. The current working tree already contained 19 modified and 11 untracked files before this master was added; they include ML windowing/training changes, docs, notebooks, tests and research documents. Those are pre-existing user/Codex work and must be reviewed and preserved as a group. No commit or push was made in this audit.

The only new deliverable from this audit is this master file; the root README received a small primary-document link. All existing data, model files, manifests, historical results and documentation were left in place. Local generated data/models are commonly gitignored; a clean clone will not contain them. Check `git status` and inspect each diff before any later staging. Do not use `git add .` for this mixed working tree.

## 12. Instructions for the next Codex instance

1. Read this file first, then consult the linked source evidence. The owner-approved four labels are Navigation, Clicking, Dragging and Idle.
2. Treat `window_generation_corrected_20261215T161742Z/` as the current **experimental** dataset reference and `local_corrected_20261215T175528Z/` as the current local experimental result. Their bytes and metrics are not evidence of original data consent or complete source lineage.
3. Do not treat the 103,778/28,404 mixed-condition historical pair, older five-class tables/screenshots, supplied legacy models, intermediate window outputs, or old notebook outputs as current baseline results.
4. Do not retrain, regenerate data, or overwrite runs just to repeat completed work. First identify the exact missing provenance/owner decision. Use a new run directory for any explicitly authorized experiment.
5. Preserve `approval_status=UNVERIFIED` and `provenance_status=UNVERIFIED` until genuine evidence and owner approval exist. Do not fabricate manifests, deserialize untrusted `.joblib`, bypass checksums, or weaken `common.inference`.
6. Do not claim Adaptive Kalman, EMA, ICS, desktop, real-time processing or installer exists in this checkout. `06_ADAPTIVE_KALMAN_FILTER` and `07_DESKTOP_APPLICATION` are scaffolds.
7. Recommended next milestone: obtain lawful, authenticated source participant files and the documented historical 43-to-37 conversion; then complete deterministic raw→clean→idle→synthetic lineage accounting and secure explicit dataset/model-owner approval before production inference. Keep RobustPDX claims descriptive until a compatible study design is available.
8. Protect this mixed dirty worktree. Inspect `git status`, compare against the audit-start baseline, avoid broad staging, and do not commit or push without a separate explicit instruction.

## 13. Audit verification record

- Branch and commit recorded at audit start: `main`, `2efae3e6ec0f46ec01348886785b7c7a78bc2641`.
- Corrected generation's four principal feature-file SHA-256 values were recomputed and matched its generation manifest.
- Four local experimental model artifact SHA-256 values were recomputed and matched `artifact_hashes.json`.
- Ran only `venv\Scripts\python.exe -B -m unittest discover -s tests -p test_ml_experiment_contracts.py -v`: **5 passed**. This test module instantiates estimator configurations but does not fit models. The broader suite was not run because `tests/test_inference_service.py` includes an actual fitted toy classifier; running it would conflict with the no-retraining boundary. No production model was retrained, no dataset or validation output was regenerated.
- No Adaptive Kalman, desktop, filter, or live integration code was found under the phase 06/07 folders; only README and `.gitkeep` placeholders exist.
- Repository-wide links and Markdown whitespace received a static review; existing documents include historical paths/statuses and remain supporting chronology. Do not interpret this snapshot as a clean worktree or as a push-ready approval.
