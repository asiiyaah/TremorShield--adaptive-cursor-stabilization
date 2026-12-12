# 04_DATA_VALIDATION/data

## Purpose
Hold the RobustPDX reference inputs used by the validation stage and keep generated validation output separate from source data.

## Contents
- robustpdx/raw/: raw trajectory CSV and raw field dictionary.
- robustpdx/features/: feature-extracted CSV and feature dictionary.
- results/: default output location for validation runs.

Source datasets are copied unchanged. The validation runner writes derived tables and reports to results/.
