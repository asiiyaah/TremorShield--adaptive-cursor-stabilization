# External artifacts

Public source contains the application, research scripts, schemas and reviewed aggregate results. Authorized users obtain restricted inputs and builds separately.

## Restoration

- Restricted research data and manifests: [RESEARCH_DRIVE_LINK_PENDING]. Obtain authorization from the research owner before access. Restore each file to its repository-relative path recorded in the private manifest. Raw inputs belong under `01_DATA_COLLECTION/data/` and cleaned inputs under `02_DATA_CLEANING/data/`.
- ML training inputs: obtain the approved final window datasets under `05_ML_MODELS/data/windows/actual_final_windows/` and the corresponding run records under `05_ML_MODELS/runs/` from the research owner. The public schema files are in `05_ML_MODELS/models/`.
- Approved inference model: [APPROVED_MODEL_DRIVE_LINK_PENDING]. Restore `random_forest.joblib` to `05_ML_MODELS/models/random_forest/random_forest.joblib`. The approved artifact is 221854034 bytes, SHA-256 `072a70b25278044b60437ac13327b2f2c42679ba50f6ffe0b19ccdcd3d89fed8`. Verify with PowerShell `Get-FileHash -Algorithm SHA256 -LiteralPath .\05_ML_MODELS\models\random_forest\random_forest.joblib` and compare the full digest. Use the pinned desktop environment and 46-feature schema. Load only trusted, verified joblib files because loading can execute code.
- Application builds: [BUILD_DRIVE_LINK_PENDING]. Download only approved builds and retain them outside Git.

The desktop application can operate with independent stabilization when the model is unavailable. Do not commit datasets, model artifacts or builds. For inference verification, use the desktop model validation and focused test instructions in the project handoff documentation. Training remains a separate authorized research workflow.

## Verification

The approved model identifier is actual_final_windows_4model_actualFinalML.
Use Python 3.12.10, scikit-learn 1.9.1, NumPy 2.5.3, SciPy 1.18.1,
pandas 3.0.5 and joblib 1.6.0 with the locked desktop requirements.
Restore the authorized final training and test feature CSVs, run manifest,
and random_forest_task_predictions.csv from the matching run before full evaluation. From the repository root run

    .\.venv\Scripts\python.exe -B scripts/validate_final_random_forest.py

For an inference smoke test without mouse I/O, follow the model check in
07_DESKTOP_APPLICATION/DEVELOPER_SETUP.md. These checks require a trusted,
authorized model. Training inputs and run records require separate authorization.

## Drive organization and access

The privately managed Drive folders are 01_RESTRICTED_RESEARCH_DATA,
02_DEVELOPER_ARTIFACTS and 03_APPLICATION_BUILDS. The first requires
research-owner authorization and private manifests. The second provides
the approved inference artifact to authorized developers. The third stores
complete generated application distributions. Request access through the
project owner. Placeholder links above are intentionally unassigned.

For each authorized download, compare file sizes and SHA-256 digests with
the corresponding trusted private manifest before restoring files to the
manifest's repository-relative destinations. Keep the manifest and private
links outside the public repository. The approved model is the only large
artifact needed for ML-assisted desktop use. Basic stabilization and source
development need neither a model nor participant data. Training, validation
and exact evaluation reproduction require separately authorized inputs and
run records. Keep generated builds, datasets and model binaries out of Git.
