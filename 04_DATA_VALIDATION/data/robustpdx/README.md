# RobustPDX reference data

The raw trajectory export is the input consumed by validation_robustpdx.py. The feature-extracted export and both field dictionaries are retained alongside it for reference and schema reconciliation.

- raw/: raw CSV and raw field dictionary.
- features/: feature CSV and feature dictionary.

The current feature validator recomputes spatial summaries from the raw point strings; it does not treat the feature-extracted CSV as a substitute.
