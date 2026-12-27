# 06_ADAPTIVE_KALMAN_FILTER

## Purpose
Provide a testable filtering and calibration core, plus an optional isolated Windows input/output prototype.

## Current status
Stages 1–4 and 6 have portable source and tests; Stage 5 Windows I/O has extensive mocked coverage but native behavior is unverified. The Phase 07 tray application now includes dashboard, calibration, profile, settings, diagnostics and about screens, with PyInstaller/Inno Setup definitions. A built/installed package, native hook/cursor output, live ML inference and real-user efficacy have not been verified. Stabilization is OFF by default. Interaction Confidence Score is unavailable.

## Architecture and evidence
- [Architecture](ARCHITECTURE.md)
- [Development plan](DEVELOPMENT_PLAN.md)
- [Windows I/O safety and limitations](src/tremorshield_filter/windows_io/README.md)
- [Calibration and personalization](experiments/CALIBRATION.md)
- [Recorded trajectory provenance](experiments/RECORDED_DATA.md)

The standard Kalman filter is a 2D constant-velocity baseline. RSA-KF is a documented project adaptation, not an equation-for-equation reproduction. Synthetic replay is engineering evidence only. No approved human recording was available for user-efficacy claims.

Run portable Phase 06 tests from repository root with the shared environment:
python -B -m unittest discover -s 06_ADAPTIVE_KALMAN_FILTER/tests -v

The portable Windows tests use mocks. Native test at tests_windows/test_win32_native.py is opt-in and installs a passive hook; it was not run for this audit. Do not infer native input/output behavior from mocks.


configuration/ is currently a scaffold; runtime settings live in the desktop settings and filter configuration code.


integration/ is currently a scaffold; live integration is in the desktop services and filter policy modules.
