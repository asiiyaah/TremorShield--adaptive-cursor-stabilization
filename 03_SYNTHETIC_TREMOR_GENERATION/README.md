# 03_SYNTHETIC_TREMOR_GENERATION

## Purpose
Synthetic tremor generation pipeline, supporting source modules, input datasets, and generated outputs.

## Contents
- `scripts/run_pipeline.py` — runs idle reconstruction, participant split, synthetic tremor generation, validation, and export.
- `scripts/add_idle_rows.py` — inserts stationary rows inside idle trials, with explicit input/output options.
- `src/` — configuration, loading, anonymization, split, injection, feature recalculation, validation, and writing modules.
- `data/` — local input and generated outputs; large datasets are ignored by Git and should be treated as data-owner-controlled.

## Review notes
The pipeline resolves default input/output locations from the repository, interprets relative CLI paths from the repository root, and passes explicit paths to idle reconstruction. By default it writes into a unique timestamped run folder and refuses to overwrite non-empty output folders. Idle reconstruction detects timestamp seconds versus milliseconds from the timestamp/elapsed-time relationship, preserves the original timestamp unit, and verifies that original observations remain unchanged. The local cleaned CSV's provenance is unverified; see `docs/LOCAL_DATASET_MANIFEST.md`.

The complete PowerShell sequence is in the repository root README. It uses `-B`, then passes generated train/test CSV paths to windowing.
