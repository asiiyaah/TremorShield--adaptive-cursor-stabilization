# TREMORSHIELD repository structure

This inventory reflects the current checkout inspected on 2026-12-13. Data files excluded by Git ignore rules may exist in a developer's local environment; the cleaned ML input and feature CSVs described by the previous audit are **not present in this checkout**.

## Top-level folders

- `01_DATA_COLLECTION/`: browser collector, FastAPI/WebSocket backend, frontend, deployment instructions.
- `02_DATA_CLEANING/`: cleaning script and empty/placeholder data directories; no raw participant CSVs are available.
- `03_SYNTHETIC_TREMOR_GENERATION/`: synthetic generation source and scripts; current checkout lacks its cleaned input dataset.
- `04_DATA_VALIDATION/`: validation source and checked-in RobustPDX reference/result files; licensing/provenance still requires confirmation.
- `05_ML_MODELS/`: window features, training/prediction code, historical results, metadata, and supplied model binaries. Current train/test feature CSVs are absent. The owner-provided Random Forest model exists locally, is ignored by Git, and was verified for interface compatibility; provenance remains unresolved.
- `06_ADAPTIVE_KALMAN_FILTER/`: scaffold documentation and empty markers; no filter source implementation.
- `07_DESKTOP_APPLICATION/`: scaffold documentation and empty markers; no desktop runtime.
- `08_WEBSITE/`: static HTML preview.
- `docs/`: repository audit, schema contract, historical local data manifest, remediation report, and second audit.
- `tests/`: focused data/ML contract tests added during remediation.
- `src/`: README only; no shared Python implementation.

## Current execution flow

The intended path is collector exports → cleaning → synthetic generation and participant split → overlapping-window feature extraction → model training/evaluation → optional hard-label prediction. The scripts and interfaces exist, but a fresh end-to-end run is currently blocked because the cleaned input is absent. The raw collection files needed to validate cleaning are also absent.

The current four-class mapping in windowing/training code is provisional: navigation, clicking, dragging, idle. Historical evaluation artifacts show a separate `target_selection` label and are not current four-class evidence.

## Known artifact state

- `05_ML_MODELS/models/knn/knn.joblib`, Logistic Regression and SVM model files are present but were not deserialized in the second audit.
- `05_ML_MODELS/models/random_forest/random_forest.joblib` is present locally but ignored by the root `.gitignore`, so it is not tracked. Its size/hash and current four-class feature compatibility are documented in the second audit.
- `docs/LOCAL_DATASET_MANIFEST.md` preserves metadata from a file present during an earlier remediation run. That file is absent now; its provenance remains unknown.
- Historical CSV metrics and predictions are retained; they are not a substitute for a fresh canonical four-class evaluation.

## Further documentation

- [Current audit](docs/SECOND_REPOSITORY_AUDIT.md)
- [Prior remediation audit](docs/REPOSITORY_AUDIT.md)
- [ML remediation evidence](docs/ML_PHASE_REMEDIATION_REPORT.md)
- [Data and ML schema contract](docs/DATA_AND_ML_SCHEMA_CONTRACT.md)
- [Pre-next-phase checklist and verification statuses](docs/PRE_NEXT_PHASE_FIX_LIST.md)
