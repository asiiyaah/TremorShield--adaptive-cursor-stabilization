# 06_ADAPTIVE_KALMAN_FILTER/src

## Purpose
Stage 1–6 contract, filtering, offline evaluation, user calibration/personalization and optional Windows I/O prototype.

## Contents
- `tremorshield_filter/types.py`: validated immutable sample/context/metrics/parameter/result records.
- `tremorshield_filter/replay.py`: ordered sample validation, explicit discontinuity/reset markers, repeatable CSV/manual trajectory replay.
- `tremorshield_filter/synthetic.py`: optional lazy adapter to the existing phase 03 synthetic tremor generator.
- `tremorshield_filter/analysis.py`: causal kinematics and bounded movement history.
- `tremorshield_filter/filters/kalman.py`: standard 2D constant-velocity Kalman baseline.
- `tremorshield_filter/filters/ema.py`: independent time-normalized coordinate EMA baseline.
- `tremorshield_filter/comparison.py`, `experiments.py`: replay metrics, seeded scenarios and JSON result generation.
- `tremorshield_filter/context.py`, `policy.py`, `pipeline.py`: scripted contexts, bounded policy and context-aware RSA-KF composition; simulated/manual contexts only.
- `tremorshield_filter/filters/adaptive_kalman.py`: residual-adaptive RSA-KF implementation with covariance diagnostics.
- `tremorshield_filter/recorded.py`, `recorded_experiments.py`: provenance/consent-gated CSV replay and five-method baseline comparison, with an optional personalized sixth path.
- `tremorshield_filter/spectral.py`: optional offline sampling and explicitly band-configured spectral descriptors.
- `tremorshield_filter/stage3_comparison.py`, `stage3_experiments.py`: five-method comparisons and 18 seeded scenarios; optional personalized comparison adds a sixth path.
- `tremorshield_filter/calibration.py`: task session states, progress, sample validation and descriptive baseline/precision/general/stationary metrics.
- `tremorshield_filter/personalization.py`: bounded per-parameter estimator with quality-gated safe-default fallbacks.
- `tremorshield_filter/profiles.py`: validated schema-v1 JSON profiles, explicit load status, recalibration updates and atomic replacement.
- `tremorshield_filter/calibration_experiments.py`: synthetic task fixtures and six-method replay validation; no participant data.
- `tremorshield_filter/pipeline.py`: explicit `apply_profile(ProfileLoadResult)` and `reset_personalization()` integration; profile application resets filter state but does not control Windows output.
- `../experiments/CALIBRATION.md`: estimator definitions, assumptions, storage behavior and synthetic-only interpretation.
- `../experiments/run_stage6_personalization.py`: seeded six-method calibration/replay validation; default report path is `experiments/results/stage6_personalization_validation.json`.
- `tremorshield_filter/windows_io/`: portable bounded queue, runtime worker/controller and coordinate math; `win32.py` lazily provides optional `ctypes` hooks and `SendInput` output.

Stage 6 synthetic calibration and comparison are implemented; no real-user validation has been performed. Real recording validation is blocked until an approved consented dataset is supplied. ICS remains unavailable. Stage 5 native hook/output behavior is NOT VERIFIED; portable mock tests do not exercise Windows APIs. Live ML integration and desktop UI remain outside this package and are not implemented.
