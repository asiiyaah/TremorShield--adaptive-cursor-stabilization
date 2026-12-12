# 03_SYNTHETIC_TREMOR_GENERATION

## Purpose
Synthetic tremor generation pipeline, supporting source modules, input datasets, and generated outputs.

## Contents
- No direct files were present when reviewed.
- Folder: data/
- Folder: scripts/
- Folder: src/

## Review notes
The pipeline runner defaults to data/raw/all_participants_cleaned.csv, while the visible source CSV is directly under data/. The idle-row script uses repo-root-prefixed paths. Check the working directory and configured paths before running; no code was changed.
