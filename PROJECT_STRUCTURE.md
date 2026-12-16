# Repository structure

This document describes the integration checkout. See AUDIT/PROJECT_AUDIT.md for readiness and evidence boundaries.

- 01_DATA_COLLECTION: browser collector, FastAPI/WebSocket backend and deployment docs.
- 02_DATA_CLEANING: CSV cleaning and feature derivation source.
- 03_SYNTHETIC_TREMOR_GENERATION: synthetic perturbation source. Its data directory is absent in this checkout.
- 04_DATA_VALIDATION: validation source, RobustPDX references, historical reports; some referenced ignored run outputs are absent.
- 05_ML_MODELS: offline windowing/features, schema, training/inference gates, tracked historical tables and a subset of window files. Corrected dated run paths are absent here.
- 06_ADAPTIVE_KALMAN_FILTER: filter core, calibration/profile/replay and optional Windows I/O source/tests.
- 07_DESKTOP_APPLICATION: PySide6 tray UI/services/tests and PyInstaller/Inno Setup definitions.
- AUDIT: current combined repository audit and ML integration plan.
- docs: research evidence, data/schema contracts, audit history and project records.
- requirements and scripts: shared root Python environment setup and utility scripts.
- tests: root collector, schema, feature and model-contract tests.

The former `08_WEBSITE` directory contained only a static project/interface preview and had no shared code or dependency. It is excluded from the deliverable. The Phase 01 browser client is retained because it is a distinct data-collection interface.

The repository uses a shared root .venv. Phase-specific requirements remain organized under root requirements/ and compatibility files; do not create per-phase environments. Source presence does not establish dataset lineage, model trust, native Windows behavior or user efficacy.
