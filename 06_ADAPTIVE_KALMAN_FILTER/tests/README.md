# Phase 06 tests

Stage 1–4 coverage is in `test_stage1_contracts.py`, `test_stage2_analysis_filters.py`, `test_stage3_adaptive_context.py` and `test_stage4_evaluation.py`. Run from the repository root:

```powershell
python -B -m unittest discover -s 06_ADAPTIVE_KALMAN_FILTER\tests -v
```

The tests cover data records, replay and resets; kinematics; EMA, standard and adaptive Kalman behavior; context freshness/fallback/hysteresis; covariance validity; provenance and consent checks; missing-ground-truth handling; offline spectral suitability; scenario metrics/aggregation; and deterministic replay apart from measured timing. They do not establish real-recording validity (no approved dataset is present), clinical tremor validity, user efficacy or live desktop performance.

Run the 13-scenario Stage 2 baseline comparison from the repository root:

```powershell
python -B 06_ADAPTIVE_KALMAN_FILTER\experiments\run_comparison.py
```

The default output is `06_ADAPTIVE_KALMAN_FILTER/experiments/results/stage2_reference_comparison.json`.

Run the 18-scenario Stage 3 context/adaptive comparison with `python -B 06_ADAPTIVE_KALMAN_FILTER\experiments\run_stage3_comparison.py`.

Run the 19-scenario Stage 4 validation with `python -B 06_ADAPTIVE_KALMAN_FILTER\experiments\run_stage4_validation.py`. Recorded data has a separate provenance-gated runner; see `experiments/RECORDED_DATA.md`. No real participant data is committed.
