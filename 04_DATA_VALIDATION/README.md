# Phase 04 — Data Validation

## Purpose and scope

This module checks the persisted synthetic tremor outputs from Phase 03 using synthetic-only signal and trajectory checks. RobustPDX is no longer part of the active validation methodology. The module does not regenerate tremor, modify inputs, train ML models, validate cursor stabilization, or establish clinical validity.

## Actual data flow

```mermaid
flowchart TD
  A[Phase 03 train_combined.csv] --> E[run_validation.py: load and combine]
  B[Phase 03 test_combined.csv] --> E
  C[Phase 03 tremor_metadata.csv] --> E
  E --> F[Signal checks: transverse residual, frequency, amplitude, envelope, preservation]
  E --> G[Synthetic spatial summaries: ground truth vs observed on tremor trials]
  F --> L[CSV tables and plots]
  G --> L
  L --> M[validation_report.md]
```

The sole orchestrator is `scripts/run_validation.py`. It runs signal, synthetic spatial, and report stages. It does **not** invoke Phase 03 generation or RobustPDX parsing/comparison. Input paths can be overridden; `--outdir` supports a separate run directory.

## Inputs used in the audited run

- Synthetic train/test and metadata: `03_SYNTHETIC_TREMOR_GENERATION/data/final/`. The manifest-backed output folder used in this audit is `data/results/audit_run_repro_20261216T000000Z/`; its `execution_manifest.json` records SHA-256, sizes, dimensions, code hashes, environment, Git revision, and output hashes.
- RobustPDX raw and feature files are historical artifacts and are not consumed by the current runner.

The Phase 03 files are persisted outputs from the earlier pipeline run. Their exact bytes are verified, but no run-specific source manifest proves which historical source state produced them. See `docs/VALIDATION_RESULTS_REPORT.md` for file identities and the limitation.

## Historical RobustPDX artifacts

The parser, old reports, raw reference data, and prior output folders remain preserved as historical evidence. They are not loaded by the active runner and are not part of the current validation claim.

## Code map

| Path | Responsibility |
| --- | --- |
| `scripts/run_validation.py` | CLI, input loading, stage order, output directory. |
| `src/config.py` and `src/_generation_bridge.py` | Import shared Phase 03 constants, config, and transverse unit-normal function without duplicating the implementation. |
| `src/validation_common.py` | Signed transverse residual, irregular-to-uniform interpolation, native-rate check, Welch PSD, peak selection, and condition/task-aware trial selection. |
| `src/validation_signal.py` | Frequency recovery, residual amplitude summaries, Hilbert envelope proxy, clean-data check, and non-target event check. |
| `src/validation_spatial.py` | Per-tremor-trial ground-truth/observed path, deviation, spread, bounding-box, and direction-change summaries. |
| `src/validation_robustpdx.py` | Historical RobustPDX parser; not called by the active runner. |
| `src/validation_statistics.py` | Historical external-comparison utility; not called by the active runner. |
| `src/validation_report.py` | Writes the generated narrative report and internal consistency statuses. |

The historical RobustPDX parser remains available for provenance only; it is not part of the active run. See `docs/VALIDATION_METHODOLOGY.md` for active formulas and assumptions.

## Dependencies and environment

No validation-specific requirements/lock file is present in this folder. The audited run used `05_ML_MODELS/.venv` with Python 3.12.10, pandas 3.1.2, NumPy 2.4.6, SciPy 1.18.1, and Matplotlib 3.11.2. No package was installed or upgraded for this task. `openpyxl` is not installed; the `.xlsx` dictionaries were inspected read-only through their ZIP/XML structure, which required no extra package.

## Reproduce without overwriting prior results

From the repository root in PowerShell:

```powershell
$out = "04_DATA_VALIDATION/data/results/validation_run_<unique_id>"
05_ML_MODELS/.venv/Scripts/python.exe -B 04_DATA_VALIDATION/scripts/run_validation.py `
  --train "03_SYNTHETIC_TREMOR_GENERATION/data/final/train_combined.csv" `
  --test "03_SYNTHETIC_TREMOR_GENERATION/data/final/test_combined.csv" `
  --metadata "03_SYNTHETIC_TREMOR_GENERATION/data/final/tremor_metadata.csv" `
  --outdir $out
```

Use a new output directory every time. `-B` prevents Python bytecode creation. Check that the input paths exist and that the output directory is new before execution. The script loads both large synthetic tables into memory and concatenates them for validation.

## Output files

The runner writes `trial_level_validation.csv`, `frequency_validation.csv`, `amplitude_validation.csv`, `signal_validation_summary.csv`, `spatial_validation.csv`, plots under `validation_plots/`, and `validation_report.md`. Historical RobustPDX outputs are not produced by the active runner.

## Current interpretation

The active methodology reports internal frequency, amplitude, clean-preservation, event-preservation, spatial, and boundary checks. Human-reference comparisons are not yet integrated; suitable digitized tablet trajectories or public tremor recordings may be considered later after their timing, task and coordinate contracts are documented. No clinical claim follows.

Full results, evidence categories, and limitations: `docs/VALIDATION_RESULTS_REPORT.md`. Reproducible methods: `docs/VALIDATION_METHODOLOGY.md`. Execution history: `docs/VALIDATION_EXECUTION_LOG.md`.

The CLI is in scripts/run_validation.py. Shared configuration and the Phase 03 transverse-normal helper are bridged through src/config.py and src/_generation_bridge.py. Use a new output directory for each run.
