# RobustPDX Validation Methodology

## Scope and verified data source

This comparison describes spatial properties of TremorShield synthetic mouse-task trajectories beside spatial properties computed from the local RobustPDX mouse-tracing reference. It does not test clinical equivalence or validate physiological tremor frequency or amplitude.

The selected input is `04_DATA_VALIDATION/data/robustpdx/raw/01_raw_dataset (1).csv` because it is the local export containing raw encoded `r1points`, `r2points`, and `r3points` sequences required by `src/validation_robustpdx.py`. The adjacent pre-extracted feature export is preserved but not consumed. The raw field dictionary is a reference only.

The raw CSV is 261 rows × 38 columns, with 261 distinct `Session_ID` values and status counts `nonpd=155`, `pd=73`, `suspectedpd=33`. It has 198 missing cells, all in `medicationTiming`, and no exact duplicate rows in the audit check. All three point-sequence fields are populated. The schema also includes demographic/treatment fields and user-like identifiers, whose values are not reproduced here. `Session_ID` uniqueness does not prove one record per person across visits. The three `timestamps.round*` fields are strings, are not used by this feature calculation, and do not provide a reliable per-point time base for mouse coordinates.

The parser splits each round string on `NEXT`, then splits point fields on `s`; the first two fields are parsed as X/Y floats. Since `false` itself contains `s`, the original split lost every false flag. The parser now protects the complete case-insensitive `false` token before splitting, then restores it for Boolean parsing. Tests on the reference confirm 5,748 true flags and 2,324 false flags are retained, with zero missing parsed flags. For `r1`, the numeric field after either Boolean is read as centerline distance. Every encoded point parsed and all standardized coordinates were finite. The feature stage drops nonfinite coordinates and omits a session/round trace with fewer than three coordinates. No statistical outlier rejection is applied. The implementation does not normalize coordinates by screen dimensions or resample by time.

## Code-defined execution

`src/validation_robustpdx.py` is an imported module with no standalone `__main__` runner. The project entry point `scripts/run_validation.py` imports and calls `run_robustpdx_validation()` between synthetic spatial validation and statistical comparison. An additional module-only execution called that public function directly with the configured raw CSV and a fresh output folder. The main runner created full comparison tables and plots.

For each RobustPDX session and round, the module keeps finite X/Y points and requires at least three before calculating a trace summary. It computes:

- Path length: `sum(sqrt(diff(x)^2 + diff(y)^2))`.
- X and Y spread: population standard deviation (`ddof=0`).
- Bounding width and height: coordinate maximum minus minimum; area is their product.
- Direction changes: changes between consecutive headings exceeding 15 degrees after angle wraparound.
- Percent inside target: mean of nonmissing parsed Boolean indicators × 100.
- For `r1` only: mean, RMS, 95th percentile, and maximum of parsed centerline distances.

The synthetic side uses 436 eligible tremor task-trial summaries. Its path length and spread values use pixel-scaled coordinates and are summarized per synthetic trial. The RobustPDX side summarizes one whole trace round per session. There are 261 × 3 = 783 possible RobustPDX session/round pairs; all contained parsed points, but 65 pairs had fewer than three points (126 parsed points across those pairs) and were omitted. The remaining 718 traces contain 8,072 points: 202 `r1`, 258 `r2`, and 258 `r3` summaries.

The four values sent to statistical comparison are path length, X spread, Y spread, and bounding-box area. `r1` centerline deviation, direction changes, percentage inside, and RobustPDX pre-extracted features are not compared with synthetic data. RobustPDX tremor frequency/amplitude are not calculated.

## Feature mapping and comparability

| Synthetic feature | RobustPDX feature | Formula | Nominal unit | Classification | Reason |
|---|---|---|---|---|---|
| `path_length_tremor_px` | `path_length_px` | Sum of successive Euclidean coordinate distances | px-like coordinate units | INSUFFICIENT INFORMATION | Same geometric formula, but one synthetic task trial and one complete RobustPDX trace round differ in task, duration, sample count, and potentially coordinate scale. |
| `x_std_tremor_px` | `x_std_px` | Population SD of X coordinates | px-like coordinate units | INSUFFICIENT INFORMATION | Same statistic; device/display scale, origin, and task geometry are not matched or normalized. |
| `y_std_tremor_px` | `y_std_px` | Population SD of Y coordinates | px-like coordinate units | INSUFFICIENT INFORMATION | Same statistic; device/display scale, origin, and task geometry are not matched or normalized. |
| `bbox_area_tremor_px2` | `bbox_area_px2` | `(max X − min X) × (max Y − min Y)` | px²-like coordinate units | INSUFFICIENT INFORMATION | Same formula; scale and task path are not comparable on verified common units. |
| Synthetic observed-vs-ground-truth deviation | `centerline_deviation_*_px` (`r1`) | Euclidean difference from synthetic source path vs recorded distance from a designed straight-line centerline | px-like | NOT COMPARABLE | The reference paths differ; RobustPDX centerline distance is not the perturbation residual from an unperturbed participant trajectory. |
| Injected frequency/amplitude | No RobustPDX counterpart | No reference calculation available | Hz / px | NOT COMPARABLE | No reliable point-level time base or tremor ground truth is present in the supplied RobustPDX files. |

No transformation is currently justified to make the two coordinate scales or task samples equivalent. Thus none of the four distribution comparisons qualifies as `DIRECTLY COMPARABLE` or `COMPARABLE AFTER JUSTIFIED TRANSFORMATION`. Their shared formulas permit descriptive side-by-side summaries only.

## Statistical method and assumptions

For each of four spatial features and each of three RobustPDX status groups, the implementation reports mean, sample SD, median, IQR, a normal-approximation 95% mean interval (`mean ± 1.96 × SEM`), two-sample Kolmogorov–Smirnov D and raw p-value, 1D Wasserstein distance, and Cohen's d. This yields 12 feature/group comparisons.

These are pooled-trace descriptive statistics. The intervals and test p-values assume independent observations, although synthetic trials repeat participants and RobustPDX contributes up to three rounds per session. No cluster correction or multiple-comparison correction is implemented. No accepted practical similarity margin was found in code or project documentation. Therefore:

- Small p-values indicate differences under the test's assumptions; they are not clinical or practical thresholds.
- A nonsignificant p-value would not prove equivalence.
- Wasserstein distance and Cohen's d are scale dependent.
- Neither statistical significance nor mean proximity establishes distributional equivalence or clinical validity.

There is a hardcoded `r > 0.3` Pearson-correlation rule for the separate synthetic amplitude-vs-RMS internal check. No scientific justification for that cutoff was found. It is not used as a RobustPDX acceptance threshold.

## Reproducibility and limitations

Exact data, source, and output hashes and the CSV dtype/missing-value inventory are in [`ROBUSTPDX_EXECUTION_MANIFEST.json`](ROBUSTPDX_EXECUTION_MANIFEST.json); corrected full outputs are under `../data/results/robustpdx_full_20261216T4/`, its repeat under `../data/results/robustpdx_full_20261216T3/`, and isolated module outputs under `../data/results/robustpdx_module_only_20261216T2/`. The data-results tree is gitignored by repository policy. Repository documentation identifies the local reference as RobustPDX but no source publication, acquisition record, or redistribution/license terms were found in the audited folder; these remain unresolved.

The synthetic inputs were read, not regenerated. Their hashes identify the files used in this comparison but do not establish the original Phase 03 generation run or lineage. The raw RobustPDX table also contains user-like fields; this report does not reproduce their values. Do not publish the raw reference export without appropriate data review.

For stronger future comparisons, first establish common task protocols and coordinate calibration, then define an analysis plan and practical margins before inspecting outcomes. Use participant-level summaries or cluster-aware resampling/inference and adjust the family of tests. This is a recommendation, not a change made in this audit.
