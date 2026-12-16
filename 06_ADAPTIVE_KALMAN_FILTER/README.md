# 06_ADAPTIVE_KALMAN_FILTER

## Purpose
Develop an adaptive cursor filter that reduces tremor-related movement while keeping intended movement responsive.

## Current status
**Stages 1–4 and Stage 6 implemented; Stage 5 partially implemented; Stage 7 in progress.** Stage 6 adds optional task-based user calibration, bounded personalized initialization, validated JSON profile storage and a six-method synthetic evaluation. No real-user calibration has been performed. The optional Win32 I/O prototype is disabled by default; native hooks, DPI behavior and SendInput have not been verified. The PySide6 tray/overview shell is implemented in Phase 07, but its native Windows tray and cursor operation are unverified; calibration/profile/settings screens and packaging remain pending. Real-recording validation is **BLOCKED** because no approved consented dataset is available. ICS remains unavailable: calibration metrics do not define or validate an ICS. Live ML inference is not implemented.

- [Architecture and proposed module interfaces](ARCHITECTURE.md)
- [Adaptive Kalman and desktop development plan](DEVELOPMENT_PLAN.md)

## Intended work
- Estimate and smooth cursor position.
- Adapt filtering behavior to movement and interaction context.
- Integrate ML predictions from 05_ML_MODELS.
- Measure the balance between stability, responsiveness, and delay.

The baselines do not infer or consume interaction labels. Simulated/manual contexts remain explicit fixture inputs and are not ML predictions. Real ML output remains behind a future adapter; the existing ML prediction CLI is batch-only and returns hard labels.

Run the reproducible seeded validation with `python 06_ADAPTIVE_KALMAN_FILTER/experiments/run_stage4_validation.py`. It writes a 19-scenario five-method report (the 18 prior fixtures plus curved motion) and synthetic spectral diagnostic to `experiments/results/stage4_validation.json`. Timings are machine-dependent; synthetic results are not evidence of user efficacy or clinical validation.

Example RMS errors (raw/EMA/standard Kalman/RSA-KF/context-aware, px) were `0.672/4.496/0.351/0.378/0.410` for the generated tremor scenario and `0.000/18.679/0.796/3.319/2.753` for fast intentional motion. These are fixture-specific tradeoffs; the raw path has zero error on clean intentional paths by construction.

Recorded CSV replay requires a separate provenance JSON with explicit consent, pseudonymous participant/session IDs, source, permitted use, coordinate frame and monotonic timestamp semantics. The loader preserves only supplied intended coordinates and never treats observed movement as ground truth. See [the architecture](ARCHITECTURE.md) and [the development plan](DEVELOPMENT_PLAN.md) for the schema, spectral assumptions and current evidence.

See [recorded data use and provenance](experiments/RECORDED_DATA.md) for the CSV schema, consent handling, sidecar template and replay command.

See [Stage 6 calibration and personalization](experiments/CALIBRATION.md) for the task workflow, metric estimators and assumptions, parameter bounds/fallbacks, local profile schema, public APIs and synthetic evaluation. Start with `CalibrationSession`, `create_profile`, `ProfileStore`, then explicitly apply a `ProfileLoadResult` to `ContextAwareAdaptiveFilter`; profile application does not activate native input/output.

The native I/O design, activation/bypass controls, queue policy, coordinate conversion and verification status are documented in [the Windows I/O prototype README](src/tremorshield_filter/windows_io/README.md). Do not enable it outside a controlled test; native behavior has not been verified in this environment.

Run the seeded Stage 6 synthetic calibration and six-method comparison with `python -B 06_ADAPTIVE_KALMAN_FILTER\experiments\run_stage6_personalization.py`. Its results are synthetic engineering evidence, not real-user validation or clinical evidence.

## Review note
The root overview describes implementation as in progress. Do not treat adaptive filtering or real-time stabilization as available functionality.
