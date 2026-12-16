# Phase 04 — Data Validation

## Purpose and scope

This module checks the persisted synthetic tremor outputs from Phase 03 and computes descriptive spatial summaries for comparison with the local RobustPDX mouse-tracing reference. It does not regenerate tremor, modify inputs, train ML models, validate cursor stabilization, or establish clinical validity.

## Actual data flow

```mermaid
flowchart TD
  A[Phase 03 train_combined.csv] --> E[run_validation.py: load and combine]
  B[Phase 03 test_combined.csv] --> E
  C[Phase 03 tremor_metadata.csv] --> E
  E --> F[Signal checks: transverse residual, frequency, amplitude, envelope, preservation]
  E --> G[Synthetic spatial summaries: ground truth vs observed on tremor trials]
  H[RobustPDX raw CSV] --> I[Parse r1/r2/r3 point strings]
  I --> J[Per-session and round spatial summaries]
  G --> K[Four-feature descriptive comparison]
  J --> K
  F --> L[CSV tables and plots]
  G --> L
  J --> L
  K --> L
  L --> M[validation_report.md]
```

The sole orchestrator is `scripts/run_validation.py`. It runs the signal, synthetic spatial, RobustPDX parsing/feature, statistical comparison, and report stages in that order. It does **not** invoke Phase 03 generation. Input paths can be overridden; `--outdir` supports a separate run directory. The default output folder is shared and would overwrite same-named reports, so use a new output directory as shown below.

## Inputs used in the audited run

- Synthetic train/test and metadata: `03_SYNTHETIC_TREMOR_GENERATION/data/final/`. The manifest-backed output folder used in this audit is `data/results/audit_run_repro_20261216T000000Z/`; its `execution_manifest.json` records SHA-256, sizes, dimensions, code hashes, environment, Git revision, and output hashes.
- RobustPDX raw input: `data/robustpdx/raw/01_raw_dataset (1).csv`.
- `data/robustpdx/features/03_feature_extracted_dataset.csv` and the two field dictionaries are inventoried but **not consumed** by the current runner. The feature export is not an equivalent input substitute: it has fewer records and a different header schema.

The Phase 03 files are persisted outputs from the earlier pipeline run. Their exact bytes are verified, but no run-specific source manifest proves which historical source state produced them. See `docs/VALIDATION_RESULTS_REPORT.md` for file identities and the limitation.

## RobustPDX execution status

`src/validation_robustpdx.py` is called by the main runner; it has no independent CLI entry point. The parser was corrected after an audit found `false` flags were split by the `s` delimiter and lost. Latest corrected full run: `data/results/robustpdx_full_20261216T4/`; repeat: `data/results/robustpdx_full_20261216T3/`; corrected module-only outputs: `data/results/robustpdx_module_only_20261216T2/`. All 18 corrected full-run output hashes matched. Pre-fix runs T1/T2 remain preserved as historical evidence. The data/results tree is gitignored; `docs/ROBUSTPDX_EXECUTION_MANIFEST.json` records corrected run T4.

The raw table produced 8,072 parsed points, including all 5,748 true and 2,324 false in/out flags, and 718 trace summaries; 65 of 783 session/round pairs had fewer than three points and were excluded by the documented minimum. The geometry comparison table did not change because it does not use the Boolean fields. The comparison uses raw RobustPDX spatial trajectories, not the adjacent pre-extracted feature CSV. Results remain descriptive and do not establish similarity or clinical validity. See `docs/ROBUSTPDX_VALIDATION_METHODOLOGY.md`, `docs/ROBUSTPDX_VALIDATION_RESULTS.md`, and `docs/CHATGPT_HANDOFF.md`.

## Code map

| Path | Responsibility |
| --- | --- |
| `scripts/run_validation.py` | CLI, input loading, stage order, output directory. |
| `src/config.py` and `src/_generation_bridge.py` | Import shared Phase 03 constants, config, and transverse unit-normal function without duplicating the implementation. |
| `src/validation_common.py` | Signed transverse residual, irregular-to-uniform interpolation, native-rate check, Welch PSD, peak selection, and condition/task-aware trial selection. |
| `src/validation_signal.py` | Frequency recovery, residual amplitude summaries, Hilbert envelope proxy, clean-data check, and non-target event check. |
| `src/validation_spatial.py` | Per-tremor-trial ground-truth/observed path, deviation, spread, bounding-box, and direction-change summaries. |
| `src/validation_robustpdx.py` | Parse `NEXT`-separated point strings and compute per-session/round spatial features. |
| `src/validation_statistics.py` | Pooled descriptive statistics, two-sample KS, Wasserstein distance, Cohen's d, and comparison plots. |
| `src/validation_report.py` | Writes the generated narrative report and internal consistency statuses. |

The RobustPDX point parser ignores invalid point strings/coordinates and traces with fewer than three valid points. See `docs/VALIDATION_METHODOLOGY.md` for formulas and assumptions.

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
  --robustpdx "04_DATA_VALIDATION/data/robustpdx/raw/01_raw_dataset (1).csv" `
  --outdir $out
```

Use a new output directory every time. `-B` prevents Python bytecode creation. Check that the input paths exist and that the output directory is new before execution. The script loads both large synthetic tables into memory and concatenates them for validation.

## Output files

The runner writes `trial_level_validation.csv`, `frequency_validation.csv`, `amplitude_validation.csv`, `signal_validation_summary.csv`, `spatial_validation.csv`, RobustPDX standardized points/features/group summaries, `robustpdx_comparison.csv`, plots under `validation_plots/`, and `validation_report.md`. The audit's `execution_manifest.json` is an additional evidence file made after the run; the current CLI does not create that manifest itself.

## Current interpretation

The latest rerun passes the code's stated internal checks for frequency mean error, amplitude association, clean preservation, and unmodified event rows outside the injection target set. It skips 54 frequency checks and emits a mixed-type `drag` DtypeWarning. The RobustPDX comparison is descriptive only: data rows are clustered, the tasks and screen scales are not matched, and the code defines no cross-dataset practical-similarity threshold. No clinical claim follows.

Full results, evidence categories, and limitations: `docs/VALIDATION_RESULTS_REPORT.md`. Reproducible methods: `docs/VALIDATION_METHODOLOGY.md`. Execution history: `docs/VALIDATION_EXECUTION_LOG.md`.
