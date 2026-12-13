# TREMORSHIELD repository structure

This inventory reflects a local inspection on 2026-12-13. The cleaned dataset, generated feature CSVs, and the owner-supplied Random Forest file exist locally but are ignored by Git. Their source/generation lineage is not established, so their presence does not mean they are approved canonical inputs or model releases.

## Top-level folders

- `01_DATA_COLLECTION/`: browser collector, FastAPI/WebSocket backend, frontend, deployment instructions.
- `02_DATA_CLEANING/`: cleaning script and empty raw data folder; no original participant CSVs are available.
- `03_SYNTHETIC_TREMOR_GENERATION/`: synthetic generation source/scripts and a local ignored cleaned candidate dataset.
- `04_DATA_VALIDATION/`: validation source and checked-in RobustPDX reference/result files; licensing/provenance still requires confirmation.
- `05_ML_MODELS/`: window features, training/prediction code, historical results, metadata, and four supplied model binaries. Local four-label train/test features are present and participant-disjoint; generation lineage is unverified. The Random Forest model is ignored by Git and its provenance remains unresolved.
- `05_ML_MODALS/`: legacy misspelled local data folder, untracked and ignored; do not use as a canonical project location.
- `06_ADAPTIVE_KALMAN_FILTER/`: scaffold documentation and empty markers; no filter source implementation.
- `07_DESKTOP_APPLICATION/`: scaffold documentation and empty markers; no desktop runtime.
- `08_WEBSITE/`: static HTML preview.
- `docs/`: repository audit, schema contract, historical local data manifest, remediation report, and second audit.
- `tests/`: focused data/ML contract tests added during remediation.
- `src/`: README only; no shared Python implementation.

## Current execution flow

The intended path is collector exports → cleaning → synthetic generation and participant split → overlapping-window feature extraction → model training/evaluation → optional hard-label prediction. The cleaned candidate dataset and four-label feature tables exist locally, but raw files and their provenance/consent are unavailable. A fresh result run may exercise code, but cannot be accepted as canonical evaluation until source and class-mapping decisions are verified.

The current four-class mapping in windowing/training code is provisional: navigation, clicking, dragging, idle. Historical evaluation artifacts show a separate `target_selection` label and are not current four-class evidence.

## Known artifact state

- KNN, Logistic Regression, SVM, and Random Forest `.joblib` files are present locally; the Random Forest copy is ignored by the root `.gitignore`. All four supplied models were loaded in the pinned ML environment and each passed a one-row schema/class prediction smoke check; training provenance and accuracy remain unverified.
- `docs/LOCAL_DATASET_MANIFEST.md` records the local cleaned candidate and feature tables, checksums, counts, and unresolved source provenance.
- Historical CSV metrics and predictions are retained; they are not a substitute for a fresh canonical four-class evaluation.

## Further documentation

- [Current audit](docs/SECOND_REPOSITORY_AUDIT.md)
- [Prior remediation audit](docs/REPOSITORY_AUDIT.md)
- [ML remediation evidence](docs/ML_PHASE_REMEDIATION_REPORT.md)
- [Data and ML schema contract](docs/DATA_AND_ML_SCHEMA_CONTRACT.md)
- [Pre-next-phase checklist and verification statuses](docs/PRE_NEXT_PHASE_FIX_LIST.md)
