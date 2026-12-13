# Phase 06 tests

Stage 1 unit coverage is in `test_stage1_contracts.py`. Run from the repository root:

```powershell
python -B -m unittest discover -s 06_ADAPTIVE_KALMAN_FILTER\tests -v
```

The tests cover record validation, finite values, labels, parameter ranges, sequence/timestamp ordering, timestamp gaps, explicit reset, CSV replay, and deterministic reuse of the phase 03 synthetic generator. They do not test a filter or desktop runtime.
