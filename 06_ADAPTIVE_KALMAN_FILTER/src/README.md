# 06_ADAPTIVE_KALMAN_FILTER/src

## Purpose
Stage 1 contracts/replay and Stage 2 motion-analysis/reference-filter package.

## Contents
- `tremorshield_filter/types.py`: validated immutable sample/context/metrics/parameter/result records.
- `tremorshield_filter/replay.py`: ordered sample validation, explicit discontinuity/reset markers, repeatable CSV/manual trajectory replay.
- `tremorshield_filter/synthetic.py`: optional lazy adapter to the existing phase 03 synthetic tremor generator.
- `tremorshield_filter/analysis.py`: causal kinematics and bounded movement history.
- `tremorshield_filter/filters/kalman.py`: standard 2D constant-velocity Kalman baseline.
- `tremorshield_filter/filters/ema.py`: independent time-normalized coordinate EMA baseline.
- `tremorshield_filter/comparison.py`, `experiments.py`: replay metrics, seeded scenarios and JSON result generation.

Adaptive Kalman/policy and desktop/input code are not implemented here.
