# 03_SYNTHETIC_TREMOR_GENERATION

## Purpose
Synthetic tremor generation pipeline, supporting source modules, input datasets, and generated outputs.

## Contents
- `scripts/run_pipeline.py` — runs idle reconstruction, participant split, synthetic tremor generation, validation, and export.
- `scripts/add_idle_rows.py` — inserts stationary rows inside idle trials, with explicit input/output options.
- `src/` — configuration, loading, anonymization, split, injection, feature recalculation, validation, and writing modules.
- `data/` — local input and generated outputs; large datasets are ignored by Git and should be treated as data-owner-controlled.

## Review notes
The pipeline resolves default input/output locations from the repository, interprets relative CLI paths from the repository root, and passes explicit paths to idle reconstruction. The CLI requires `--timestamp-unit seconds|milliseconds`; the runner passes that explicit unit to idle reconstruction. By default it writes into a unique timestamped run folder and refuses to overwrite non-empty output folders. Idle reconstruction checks that the declared unit is consistent with timestamp and elapsed-time values, preserves the original timestamp unit, and verifies that original observations remain unchanged.

The owner-reported run in `data/runs/run_20261216/` used the Phase 2 combined dataset, added idle rows, split participants, and generated paired clean/tremor test outputs. Its primary combined output hashes match `pipeline_manifest.json`. The manifest records a dirty worktree and does not hash every intermediate, component output, or executed source file. The run is not a fully reproducible or canonical dataset: the audit found tremor-condition coordinates outside `[0,1]`, and the generation command did not independently validate the output tremor spectrum. See [`docs/PHASE_3_SYNTHETIC_GENERATION_AUDIT.md`](../docs/PHASE_3_SYNTHETIC_GENERATION_AUDIT.md) and `docs/LOCAL_DATASET_MANIFEST.md`.

The complete PowerShell sequence is in the repository root README. Use `-B`, pass an explicit timestamp unit, and then pass the generated train/test CSV paths to windowing. See the Phase 3 audit for the exact recorded command and limitations.

### Boundary-safe experimental generation — 2026-12-17

The new experimental run `data/runs/run_20261217_boundary_safe_retry1/` uses direction-preserving common-factor attenuation for synthetic tremor vectors that would leave `[0,1]`. It was generated separately from the historical `run_20261216/` output. All 670 previously out-of-range tremor rows were corrected (510 train, 160 test); zero clean observations changed and zero ground-truth or observed normalized coordinates remain out of bounds. The run manifest now hashes the input, source files and all output files, and records configuration, validation and dirty-worktree state. Do not treat the run as a promoted or provenance-complete canonical dataset. See [`docs/ML_REMEDIATION_AND_DESKTOP_COMPATIBILITY_AUDIT.md`](../docs/ML_REMEDIATION_AND_DESKTOP_COMPATIBILITY_AUDIT.md).


The CLI scripts are run_pipeline.py and add_idle_rows.py under scripts/.


The src/ package contains anonymization, configuration, loading, feature, injection, output, pipeline, splitting, tremor-model and validation modules.
