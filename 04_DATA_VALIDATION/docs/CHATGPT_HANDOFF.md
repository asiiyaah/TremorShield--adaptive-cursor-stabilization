# Phase 04 Validation — ChatGPT Handoff

This note is for a new contributor/session without access to the earlier conversation.

## Verified facts

- Phase 04 validates persisted synthetic mouse-trajectory perturbations and computes descriptive comparisons against the local RobustPDX mouse-tracing reference. It does not regenerate Phase 03 data, train ML models, or implement adaptive filtering.
- Main entry point: `04_DATA_VALIDATION/scripts/run_validation.py`. It loads Phase 03 train/test/metadata, runs signal checks, synthetic spatial checks, calls `src/validation_robustpdx.py`, runs distribution comparisons, and writes a report.
- `validation_robustpdx.py` is a module without its own CLI entry point. `run_validation.py` imports and calls `run_robustpdx_validation()`. It ran in the earlier pipeline, in two isolated module calls, and in four fresh full runs (two pre-fix and two corrected).
- Raw RobustPDX input: `04_DATA_VALIDATION/data/robustpdx/raw/01_raw_dataset (1).csv` (261 × 38; SHA-256 `2f54bf0bd839064c1f261a3a96ea88b15771fb8a378e307e1592358c87c77ae4`). The adjacent raw file is a field dictionary. The `features/03_feature_extracted_dataset.csv` export (251 × 81) and feature dictionary are not used as substitutes.
- RobustPDX parsing produced 8,072 points and 718 valid session/round summaries; 65 of 783 possible pairs had fewer than three points and were omitted. Statuses are 414 nonpd, 205 pd, and 99 suspectedpd trace summaries.
- Latest corrected full executions: `04_DATA_VALIDATION/data/results/robustpdx_full_20261216T3/` and `.../robustpdx_full_20261216T4/`. All 18 output hashes match. Corrected module-only outputs are in `.../robustpdx_module_only_20261216T2/`. Pre-fix T1/T2 outputs remain preserved.
- The first isolated check found 2,324 encoded `false` flags were lost because the parser split on `s`. The parser now protects that token; all 5,748 true and 2,324 false flags parse, with zero missing flags. Geometric comparison metrics are unchanged, but percent-inside and r1 centerline summaries are now accurate.
- Run outputs are locally present but under a gitignored data directory. The tracked evidence manifest is `04_DATA_VALIDATION/docs/ROBUSTPDX_EXECUTION_MANIFEST.json`.
- Clean/tremor selection in both signal and synthetic spatial checks includes participant, session, trial, task, and `tremor_status`, because 116 test identifiers have both condition variants.

## Owner-reported information

- The task identifies the local reference folder as RobustPDX. This audit verified the repository files and schemas but did not independently establish external source provenance, participant consent, publication history, or redistribution rights.

## Assumptions used for this audit

- The point dictionary and parser schema support interpreting the first two encoded fields as mouse X/Y coordinates. The raw coordinates are treated as coordinate units; equivalence to the synthetic pixel scale is not assumed.
- The `status` values `pd`, `nonpd`, and `suspectedpd` are used as the file's cohort labels. This audit does not independently verify diagnoses or clinical status.
- `Session_ID` is used as the trace grouping identifier. It is not assumed to prove unique natural persons across visits.

## Run commands

From the repository root in PowerShell, use a new output folder for every run:

```powershell
05_ML_MODELS/.venv/Scripts/python.exe -B 04_DATA_VALIDATION/scripts/run_validation.py `
  --train "03_SYNTHETIC_TREMOR_GENERATION/data/final/train_combined.csv" `
  --test "03_SYNTHETIC_TREMOR_GENERATION/data/final/test_combined.csv" `
  --metadata "03_SYNTHETIC_TREMOR_GENERATION/data/final/tremor_metadata.csv" `
  --robustpdx "04_DATA_VALIDATION/data/robustpdx/raw/01_raw_dataset (1).csv" `
  --outdir "04_DATA_VALIDATION/data/results/validation_run_<unique_id>"
```

The standalone RobustPDX callable can be invoked with Python `-B` by importing `src.validation_robustpdx` after adding `04_DATA_VALIDATION` to `sys.path`. The module-only call creates standardized point, per-trace feature, and group-summary CSVs; use the complete runner for synthetic comparisons and plots.

## Current interpretation

The latest run measured synthetic frequency error, amplitude/RMS association, clean and non-target-event preservation, within-trial spatial perturbation, and four descriptive geometric comparisons against the three RobustPDX status groups. RobustPDX has no reliable timestamp per mouse point and no tremor amplitude/frequency ground truth. It represents mouse tracing tasks, not a physiological tremor waveform.

All four mapped spatial features are **INSUFFICIENT EVIDENCE** for similarity. Frequency/amplitude are **NOT COMPARABLE**. The pooled KS tests, normal-approximation intervals, Wasserstein distances, and Cohen's d do not establish equivalence or clinical validity; repeated observations are not cluster-adjusted, and 12 tests are not multiplicity-adjusted. The hardcoded Pearson `r > 0.3` amplitude check has no documented scientific justification.

## Warnings and unresolved points

- Both full runs emitted a pandas `DtypeWarning` for mixed values in Phase 03 train `drag`; validation calculations do not use the column. Do not suppress or rewrite the input as part of Phase 04 without separate approval.
- Phase 03 inputs have file hashes but lack a source-bound generation manifest. Current validation reproducibility does not prove historical generation lineage.
- RobustPDX screen dimensions/calibration and matching to synthetic task geometry have not been established. The raw CSV includes user-like fields; do not copy their values into documentation or publish the raw export without review.
- The original RobustPDX publication/source citation, acquisition lineage, point-sampling times/rates, participant-to-session mapping, and data-use license/consent record remain unresolved.
- There is no dedicated Phase 04 automated test suite. Existing work used helper assertions and repeat full executions. Add automated tests for case-insensitive true/false parsing (including the delimiter collision), malformed/empty point tokens, r1 centerline-distance alignment, the three-point trace cutoff, clean/tremor/task trial isolation, and deterministic output hashes on a small fixture.
- Do not promote historical default results. Use the latest run names above and the methodology/results docs.

## Further reading

- `04_DATA_VALIDATION/README.md`
- `04_DATA_VALIDATION/docs/ROBUSTPDX_VALIDATION_METHODOLOGY.md`
- `04_DATA_VALIDATION/docs/ROBUSTPDX_VALIDATION_RESULTS.md`
- `04_DATA_VALIDATION/docs/VALIDATION_RESULTS_REPORT.md`
- `04_DATA_VALIDATION/docs/VALIDATION_EXECUTION_LOG.md`
- `04_DATA_VALIDATION/docs/ROBUSTPDX_EXECUTION_MANIFEST.json`
