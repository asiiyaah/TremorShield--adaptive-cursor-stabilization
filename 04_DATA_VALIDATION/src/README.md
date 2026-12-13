# 04_DATA_VALIDATION/src

## Purpose
Validation functions for signal, spatial, statistical, RobustPDX, and report generation.

## Contents
- validation_common.py
- validation_report.py
- validation_robustpdx.py
- validation_signal.py
- validation_spatial.py
- validation_statistics.py
- config.py
- _generation_bridge.py

## Review notes
config.py and _generation_bridge.py expose the shared Phase 03 configuration and point-normal calculation without copying their implementation into this phase. validation_robustpdx.py reads the raw RobustPDX dataset; it does not read the separate feature-extracted CSV.
