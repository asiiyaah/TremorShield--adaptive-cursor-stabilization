# Phase 06 tests

Stage 1 coverage is in `test_stage1_contracts.py`; Stage 2 coverage is in `test_stage2_analysis_filters.py`. Run from the repository root:

```powershell
python -B -m unittest discover -s 06_ADAPTIVE_KALMAN_FILTER\tests -v
```

The tests cover Stage 1 record validation, plus Stage 2 hand-calculated kinematics, irregular sampling, reset/gap handling, Kalman correction and covariance, EMA response, deterministic outputs, numerical failure, ground-truth preservation and comparison metrics. They do not establish live desktop performance or clinical tremor validity.

Run the 13-scenario machine-readable comparison from the repository root:

```powershell
python -B 06_ADAPTIVE_KALMAN_FILTER\experiments\run_comparison.py
```

The default output is `06_ADAPTIVE_KALMAN_FILTER/experiments/results/stage2_reference_comparison.json`.
