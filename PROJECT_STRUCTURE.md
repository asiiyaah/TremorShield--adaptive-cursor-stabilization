# TremorShield repository structure

This document reflects the current on-disk repository, not the earlier archive layout. See each folder README for its inventory and review notes.

## Top-level folders

- 01_DATA_COLLECTION: browser data collector and FastAPI/WebSocket backend.
- 02_DATA_CLEANING: cleaning script and placeholder data directory.
- 03_SYNTHETIC_TREMOR_GENERATION: synthetic tremor generation modules, scripts, and existing datasets.
- 04_DATA_VALIDATION: validation scripts and modules.
- 04_DATA_VALIDATION/data: local RobustPDX raw/features inputs and validation results.
- 05_ML_MODALS: separate source folder containing window CSVs.
- 05_ML_MODELS: feature processing, ML experiments, datasets, model results, and diagnostics.
- 06_ADAPTIVE_KALMAN_FILTER: in progress; currently scaffold folders only.
- 07_DESKTOP_APPLICATION: in progress; real-time processing is not completed and the directory is currently a scaffold.
- 08_WEBSITE: static HTML preview.
- docs: placeholder documentation folder.
- src: no Python source modules found; cache artifacts only.

## Review findings

- 02_DATA_CLEANING/scripts/final_clean.py expects data/raw, which is absent in the phase folder.
- 03_SYNTHETIC_TREMOR_GENERATION/scripts/run_pipeline.py defaults to data/raw/all_participants_cleaned.csv, while the visible input CSV is directly under data/.
- 04_DATA_VALIDATION/scripts/run_validation.py anchors its inputs to Phase 03 and the local RobustPDX raw file; shared generation helpers are loaded through a phase-local bridge.
- The RobustPDX feature-extracted CSV has 251 rows and 81 columns, while its dictionary has 79 entries and only three exact header-name matches. The validator uses raw point trajectories instead; the feature export is retained for later reconciliation.
- 05_ML_MODELS processed CSVs currently contain 47 columns and five observed labels; the expected held/button fields are absent. The trainer and diagnostics also reference data paths that do not match the current layout.

No source code or data files were changed during this documentation review.

## COMMANDS
- python -B "03_SYNTHETIC_TREMOR_GENERATION/scripts/run_pipeline.py" --input "03_SYNTHETIC_TREMOR_GENERATION/data/all_participants_cleaned.csv" --outdir "03_SYNTHETIC_TREMOR_GENERATION/data/final"  to run idle add,tremor generation
- python -B "05_ML_MODELS/common/windowing.py" --train "03_SYNTHETIC_TREMOR_GENERATION/data/final/train_combined.csv" --test "03_SYNTHETIC_TREMOR_GENERATION/data/final/test_combined.csv" --outdir "05_ML_MODELS/data/final/windows"  to create windows
-  

