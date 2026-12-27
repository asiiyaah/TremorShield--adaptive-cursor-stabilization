# Phase 06 tests

Stage 1–6 portable coverage is in `test_stage1_contracts.py`, `test_stage2_analysis_filters.py`, `test_stage3_adaptive_context.py`, `test_stage4_evaluation.py`, `test_calibration.py` and `test_windows_io_core.py`. Run from the repository root:

```powershell
python -B -m unittest discover -s 06_ADAPTIVE_KALMAN_FILTER\tests -v
```

The tests cover data records, replay and resets; kinematics; EMA, standard and adaptive Kalman behavior; context freshness/fallback/hysteresis; covariance validity; provenance and consent checks; missing-ground-truth handling; offline spectral suitability; task calibration states and metrics; personalized parameter bounds/fallbacks; JSON profile validation/persistence/recalibration; pipeline application/reset; six-method deterministic replay apart from measured timing; and mocked I/O lifecycle, queue pressure, bypass and coordinate mapping. They do not establish real-recording validity (no approved dataset is present), clinical tremor validity, user efficacy or native Windows hook/SendInput behavior.

Portable verification for this integration merge with CPython 3.12.14: **130 tests passed**. Coordinate layout, metric refresh, DPI failure, sampling-rate, calibration, profile persistence, stale-ordering and output-recovery cases use synthetic inputs/mocks; the native Windows suite was not run in this verification pass.

The optional passive native Windows hook install/uninstall test is isolated under `tests_windows` and is skipped unless run from an interactive Windows session with explicit opt-in:

```powershell
$env:TREMORSHIELD_RUN_WIN32_IO_TESTS = '1'
python -B -m unittest discover -s 06_ADAPTIVE_KALMAN_FILTER\tests_windows -v
```

This test always passes mouse events through; it does not verify filtered cursor output. Native hook/DPI/SendInput behavior remains NOT VERIFIED until a separate controlled end-to-end hardware test is completed.

Run the 13-scenario Stage 2 baseline comparison from the repository root:

```powershell
python -B 06_ADAPTIVE_KALMAN_FILTER\experiments\run_comparison.py
```

The default output is `06_ADAPTIVE_KALMAN_FILTER/experiments/results/stage2_reference_comparison.json`.

Run the 18-scenario Stage 3 context/adaptive comparison with `python -B 06_ADAPTIVE_KALMAN_FILTER\experiments\run_stage3_comparison.py`.

Run the 19-scenario Stage 4 validation with `python -B 06_ADAPTIVE_KALMAN_FILTER\experiments\run_stage4_validation.py`. Recorded data has a separate provenance-gated runner; see `experiments/RECORDED_DATA.md`. No real participant data is committed.

Stage 5 mock tests, including hook startup/shutdown coordination, coordinate layouts, metric refresh, 60/125/500 Hz and irregular sample intervals, and cleanup failure paths, are included in the main portable test command above. The native hook test remains opt-in and was not run; mock results do not establish native behavior. Timing and verification status are recorded in `DEVELOPMENT_PLAN.md` and `src/tremorshield_filter/windows_io/README.md`.
