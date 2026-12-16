# 04_DATA_VALIDATION/data/results

This is the legacy default destination. Its existing reports and plots are **HISTORICAL / SUPERSEDED**; they were not edited or overwritten in this audit. Running without `--outdir` may overwrite them, so use a new output directory for every execution. In particular, the old default `validation_report.md` contains an unsupported cross-dataset “comparable” conclusion; use the current audited report below.

## Current audited output

The latest corrected full Phase 04 execution is [`robustpdx_full_20261216T4/`](robustpdx_full_20261216T4/); its repeat is [`robustpdx_full_20261216T3/`](robustpdx_full_20261216T3/). All 18 corrected output hashes match. The isolated corrected RobustPDX module call is in [`robustpdx_module_only_20261216T2/`](robustpdx_module_only_20261216T2/). Earlier T1/T2 and module-only T1 are preserved but predate the parser fix for false flags. Each run has a local manifest; T4's evidence is recorded under `../../docs/ROBUSTPDX_EXECUTION_MANIFEST.json`. See [`../../docs/ROBUSTPDX_VALIDATION_RESULTS.md`](../../docs/ROBUSTPDX_VALIDATION_RESULTS.md).

The previous audited condition-correct result [`audit_run_repro_20261216T000000Z/`](audit_run_repro_20261216T000000Z/) and pre-fix follow-up runs remain preserved as evidence history. The corrected T3/T4 outputs use the same inputs and corrected parser and reproduce byte-for-byte.

Other timestamped `audit_run_*` folders are preserved earlier attempts. In particular, `audit_run_20261215T183447Z/` used the earlier condition-mixing selector, and `audit_run_corrected_20261216T000000Z/` was also generated before the selector included tremor condition. Those outputs are retained for audit history and must not be treated as authoritative results. `audit_run_final_20261216T000000Z/` has condition-correct numerical outputs but predates the last report wording refinement; the reproducibility run is the current reference.

The train `drag` column still triggers a pandas mixed-type warning. The validator does not use `drag`; the raw input was not changed.
