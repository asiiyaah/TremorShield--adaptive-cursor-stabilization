# 06_ADAPTIVE_KALMAN_FILTER/src

## Purpose
Stage 1 typed contracts and deterministic replay package for subsequent filtering work.

## Contents
- `tremorshield_filter/types.py`: validated immutable sample/context/metrics/parameter/result records.
- `tremorshield_filter/replay.py`: ordered sample validation, explicit discontinuity/reset markers, repeatable CSV/manual trajectory replay.
- `tremorshield_filter/synthetic.py`: optional lazy adapter to the existing phase 03 synthetic tremor generator.

Kalman, adaptive policy, EMA and desktop/input code are not implemented here.
