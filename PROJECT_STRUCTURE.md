# Repository structure

See the [developer handover](docs/DEVELOPER_HANDOVER.md) for ownership,
[architecture](docs/ARCHITECTURE.md) for runtime flow and
[external artifacts](docs/EXTERNAL_ARTIFACTS.md) for restoration.

- 01_DATA_COLLECTION — browser collector and FastAPI/WebSocket backend.
- 02_DATA_CLEANING — cleaning and feature derivation scripts.
- 03_SYNTHETIC_TREMOR_GENERATION — synthetic generation source.
- 04_DATA_VALIDATION — signal and spatial validation.
- 05_ML_MODELS — feature and label contracts, training and evaluation code.
- 06_ADAPTIVE_KALMAN_FILTER — filters, policy, Windows I/O and tests.
- 07_DESKTOP_APPLICATION — Qt UI, asynchronous inference, tests and packaging.
- AUDIT and docs — evidence, contracts and decisions.
- requirements, scripts and tests — shared environment and verification.

Participant data, generated datasets, trained models and builds are supplied
separately under appropriate access controls. The public checkout contains
reviewed aggregate results and schemas. Preserve the repository-relative
restoration paths recorded in the private manifests. The desktop can run
without participant data or an ML model.
