# 04_DATA_VALIDATION/scripts

## Purpose
Validation command-line entrypoint.

## Contents
- run_validation.py

## Review notes
run_validation.py anchors its default synthetic inputs to Phase 03 and writes to 04_DATA_VALIDATION/data/results. RobustPDX is not loaded by the active runner. Use a unique output directory for each run.
