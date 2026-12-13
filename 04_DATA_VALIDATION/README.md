# 04_DATA_VALIDATION

## Purpose
Validate TremorShield synthetic data and compare spatial movement summaries with RobustPDX reference trajectories.

## Data layout

- data/robustpdx/raw/: raw RobustPDX CSV and its field dictionary.
- data/robustpdx/features/: pre-extracted RobustPDX feature CSV and its field dictionary.
- data/results/: default destination for generated validation reports and tables.

The runner reads the raw CSV by default. It parses r1points, r2points, and r3points, then recomputes spatial features. The feature-extracted CSV is retained as a reference dataset; the current validator does not consume it.

## Paths and imports

The runner resolves synthetic train/test/metadata inputs from 03_SYNTHETIC_TREMOR_GENERATION/data/final, and writes results under this phase's data/results. Shared config and tremor geometry are loaded from the Phase 03 source package through src/_generation_bridge.py, avoiding duplicate implementations.

## Data review

- The raw CSV has 261 records and 38 columns. Its field dictionary lists the same 38 fields.
- The feature-extracted CSV has 251 records and 81 columns; it omits 10 raw session IDs. Its dictionary has 79 entries, with only 3 names matching the CSV headers exactly. Treat it as a separate reference export until its field mapping is reconciled.
- The raw RobustPDX reader accepts all required columns and parsed 8,072 points into 718 trace summaries during a read-only check.

RobustPDX is used here as an external spatial reference only. This validation is not a diagnosis or prediction function.
