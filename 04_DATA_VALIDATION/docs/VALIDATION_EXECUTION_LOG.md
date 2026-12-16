# Phase 04 Validation Execution Log

All commands ran from the repository root using `05_ML_MODELS/.venv/Scripts/python.exe -B`. No packages were installed. The source Phase 03 CSVs and RobustPDX data were read-only throughout. Existing `04_DATA_VALIDATION/data/results/` files were not overwritten; every execution used a new output directory.

## 2026-12-16 client-local audit record

### Inspection and preparation

1. Inventoried `04_DATA_VALIDATION/` recursively. Found one CLI, eight Python source modules including the config bridge, folder README files, raw RobustPDX data and dictionaries, a separate unused feature export, and an existing results bundle of CSVs, plots, and report. No validation-specific requirements file, notebook, or test suite was present.
2. Inspected the actual CLI and every validation module. Confirmed the entry point is `scripts/run_validation.py`, and its stages execute automatically in signal → synthetic spatial → RobustPDX spatial → statistics → report order. The script supports `--outdir`, so no code change was needed to preserve old output files.
3. Checked installed versions: Python 3.12.10, pandas 3.1.2, NumPy 2.4.6, SciPy 1.18.1, Matplotlib 3.11.2. `openpyxl` was absent; no install was necessary. Excel dictionaries were inspected through the XLSX ZIP/XML representation using the standard library.
4. Hashed and inventoried the persisted inputs before execution. Exact identities are recorded in the final run manifest. The RobustPDX feature CSV was confirmed not to be consumed by the runner.

### Runs, findings, and corrections

1. **Initial run** — `python -B 04_DATA_VALIDATION/scripts/run_validation.py --outdir 04_DATA_VALIDATION/data/results/audit_run_20261215T183447Z`. Completed all stages in about 47 seconds. Pandas emitted a `DtypeWarning` for the train `drag` column. It produced 440 trial rows, 436 spatial rows, 718 RobustPDX trace summaries, and 12 feature/cohort comparisons.
2. The report claimed RobustPDX distributions were “comparable” merely when the reference loaded. Its event check also covered only event types outside the injector's `{move, press, release, double_click}` set, while the report implied all non-move events were unchanged.
3. Adjusted report wording to identify targeted and non-target events, describe within-tremor-trial ground-truth/observed spatial summaries, clarify frequency skips, and avoid an unsupported cross-dataset similarity conclusion.
4. **Intermediate audit run** — `audit_run_corrected_20261216T000000Z` completed after the report edits but before the condition-selection correction. It is preserved and superseded.
5. A key-level input audit then found 116 test trials have clean and tremor variants sharing participant/session/trial identifiers. Key-only selection mixed these conditions. Added `select_trial_rows()` to filter by participant, session, trial, task, and `tremor_status` in both signal and spatial stages. No Phase 03 source or input data changed.
6. In-memory helper checks verified that a matching test trial selects only the requested task/condition, and that event checks count expected target/non-target rows correctly.
7. **Condition-correct run** — `python -B 04_DATA_VALIDATION/scripts/run_validation.py --outdir 04_DATA_VALIDATION/data/results/audit_run_final_20261216T000000Z`. Completed in about 78 seconds. It produced 440 signal rows (386 frequency estimates; 54 skips), 436 spatial summaries, 718 RobustPDX summaries, and 12 comparisons. The `drag` DtypeWarning remained and was not suppressed.
8. After final report wording refinements, **reproducibility rerun** used `audit_run_repro_20261216T000000Z`; observed runtime was 82.97 seconds. CSV and PNG hashes matched the condition-correct run exactly. Only `validation_report.md` differed because explanatory wording changed; metrics did not.
9. Created `execution_manifest.json` after the reproducibility rerun. It records hashes/sizes/dimensions for consumed and contextual inputs, hashes for 12 relevant source files, all 18 outputs, package versions, Git HEAD `7888ed6b65e15ca5ead710a634d41691ea2f6df1`, and the dirty-worktree flag. Phase 03's original generation run remains unbound to a source revision.

### Observed results and warnings

- Mean frequency error: 0.1451 Hz; 362 of 386 estimates are within 0.5 Hz; 24 exceed 0.5 Hz; maximum 1.4896 Hz. Fifty-four trials are skipped, including idle trials.
- Amplitude/RMS association: Pearson `r=0.9595`; positive trend across configured amplitudes. The hardcoded `r>0.3` rule lacks a recorded justification.
- Clean-row deviation: zero; non-target event coordinate deviations: zero.
- RobustPDX parsed 8,072 points into 718 trace summaries. The four pooled geometry comparisons exhibit substantial differences and raw KS p-values are small; these tests assume independent observations and are uncorrected for 12 comparisons.
- `drag` mixed-type pandas warning was observed on both complete runs. Validation calculations do not use that column; it was not coerced or edited.

## Remaining issues

- The validator does not write its own run manifest; the final audit manifest is an added evidence file.
- No exact Phase 03 output-generation source revision or lineage manifest was available.
- Pooled inference is not participant-clustered, confidence intervals and KS tests do not account for dependence, and no multiple-testing adjustment or practical similarity margins exist.
- A full duplicate fingerprint audit was performed here, not by the validation CLI.
- No existing tests are included in `04_DATA_VALIDATION`; helper checks and full runs were used. `git diff --check` is required before closing this task.

## 2026-12-16 RobustPDX execution follow-up

1. Re-read `src/validation_robustpdx.py`, its imported scientific/statistics/report modules, `scripts/run_validation.py`, reference-folder READMEs, existing report, and earlier run manifest. Confirmed the main runner calls the RobustPDX function at stage 2b before statistical comparisons. The module has no own `__main__` entry point. Prior manifest and persisted outputs prove that the earlier full run did execute it.
2. Inspected the full `data/robustpdx/` tree. Raw input selected by code is `raw/01_raw_dataset (1).csv`; dictionaries are contextual only. The 251 × 81 pre-extracted feature export and its dictionary are not consumed. No substitute input or path correction was needed. Exact file hashes and dimensions are recorded in `ROBUSTPDX_VALIDATION_RESULTS.md` and the execution manifest.
3. Directly invoked `run_robustpdx_validation()` using Python 3.12.10 with `-B`, passing the configured raw CSV and fresh outdir `data/results/robustpdx_module_only_20261216T1/`. It loaded 261 records, parsed 8,072 points, summarized 718 traces, and wrote the three expected CSVs. No error or warning occurred in this module-only call.
4. Ran the full entry point twice, each to a fresh output folder:
   - `05_ML_MODELS/.venv/Scripts/python.exe -B 04_DATA_VALIDATION/scripts/run_validation.py --outdir 04_DATA_VALIDATION/data/results/robustpdx_full_20261216T1`
   - `05_ML_MODELS/.venv/Scripts/python.exe -B 04_DATA_VALIDATION/scripts/run_validation.py --outdir 04_DATA_VALIDATION/data/results/robustpdx_full_20261216T2`
   Both loaded the same 554,320-row train, 273,690-row test, 696-row metadata, and 261-row RobustPDX inputs. Each parsed 8,072 points, produced 718 trace summaries, and generated 12 feature/cohort comparisons. The full runs emitted the existing pandas mixed-type warning for the unused `drag` field; it was not suppressed.
5. Hash-checked both full output trees: each contained 18 files and all 18 relative-path SHA-256 pairs matched (9 CSVs, 8 PNGs, report). The module-only three CSVs matched their full-run counterparts. Each new run has a manifest; the second run's manifest is copied into `docs/ROBUSTPDX_EXECUTION_MANIFEST.json` for review and commit.
6. Statistical review confirms these are pooled descriptive spatial summaries. The 12 unadjusted KS tests and naive intervals do not account for repeated participants/rounds, and no practical similarity margins exist. All four cross-dataset feature conclusions remain **INSUFFICIENT EVIDENCE**; no physiological frequency/amplitude comparison is possible.
7. Source/reference data was not modified. Generated tables, plots, and run manifests are under ignored `04_DATA_VALIDATION/data/`; documentation and source corrections are separately reviewed before staging. No package was installed, and no remote Git operation was performed.

### Parser defect and corrected reruns

8. A focused parser assertion using an encoded false flag failed: splitting a point on the literal `s` also split `false` into `fal` and `e`. A raw-data count confirmed 2,324 encoded false flags across r1/r2/r3 had been emitted as missing, while all 5,748 true flags parsed. Thus previous `percent_inside_target` and r1 centerline-distance summaries were incomplete even though coordinates and geometric comparison values were present.
9. Corrected only `src/validation_robustpdx.py` by protecting the case-insensitive `false` token before splitting point fields, then restoring it before parsing. This preserved raw input and point ordering. Targeted assertions confirmed both Boolean values and following r1 distance fields parse; an audit of all raw point strings confirmed 5,748 true, 2,324 false, and zero missing parsed flags.
10. Directly invoked the corrected module into `data/results/robustpdx_module_only_20261216T2/`; its 3 output CSV hashes matched the corresponding corrected full-run outputs.
11. Re-ran the complete pipeline twice into fresh folders `robustpdx_full_20261216T3/` and `robustpdx_full_20261216T4/`. Each completed with 18 outputs, 12 spatial comparisons, and the existing mixed-type `drag` warning. All 18 relative-path output SHA-256 hashes matched. The `robustpdx_comparison.csv` is byte-identical to the pre-fix table because its four geometry features do not depend on the Boolean flags; standardized-point and feature-summary hashes changed, as expected.
12. Corrected output manifests were verified against all input, source, and output hashes. T4's manifest is copied to `docs/ROBUSTPDX_EXECUTION_MANIFEST.json`; exact parser counts, excluded trace counts, and refreshed run references are documented in the RobustPDX results and handoff docs.
