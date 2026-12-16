# TremorShield Validation Methodology

## Scope and reference choice

Phase 04 checks whether the persisted synthetic perturbations have expected internal properties and compares four broad trajectory-geometry summaries with point sequences in the RobustPDX mouse-tracing data. RobustPDX is present as a Parkinson’s disease / non-PD / suspected-PD assessment dataset, with straight, sine-wave, and spiral mouse tracing. It is an external movement-task reference; the available data does not provide a per-point timestamped physiological tremor signal or known tremor amplitude/frequency ground truth. It is not a clinical ground truth for TremorShield's injected signals.

The separate pre-extracted RobustPDX CSV is not used. The code parses raw `r1points`, `r2points`, and `r3points` strings because it needs the recorded coordinates. Its field dictionary identifies each token as mouse X/Y, in-target flag, and (for r1) centerline distance. The dictionary does not establish a shared screen scale or a time base for every point.

## Synthetic signal features

| Feature/check | Calculation in code | Unit | Meaning and limits |
| --- | --- | --- | --- |
| Signed transverse residual | `r = (observed_x-ground_truth_x)*W*n_x + (observed_y-ground_truth_y)*H*n_y`, where `(n_x,n_y)` is recomputed using the Phase 03 normal helper. | px | Signed displacement in the local normal direction; preserves sinusoid sign for frequency analysis. Depends on reconstruction matching the generation helper. |
| Native sampling rate | `1 / median(positive diff(elapsed_sec))` for sorted move events. | Hz | Event-driven rate estimate, not a fixed device sampling rate. Frequencies are skipped if rate `< 3 × injected frequency`. |
| Detected frequency | Resample signed residual linearly to uniform `fs=max(native_fs,40 Hz)`, calculate Welch PSD, take largest PSD bin in injected frequency ±1.5 Hz, with boundaries. | Hz | A narrow search around the known injected frequency conditions the estimate on the target; it is not a blind tremor detector. Welch uses at most 256 samples per segment. |
| Frequency error | `abs(detected-injected)` and `100*error/injected`. | Hz, % | Reported only where sampling, duration, and signal constraints pass. The report's aggregate rule is mean error ≤ 0.5 Hz; individual status uses a separate 1 Hz cutoff. |
| Residual amplitude | For move events, `mag=sqrt(((obs_x-gt_x)*W)^2+((obs_y-gt_y)*H)^2)`. Report RMS `sqrt(mean(mag²))`, max, standard deviation, and p95. | px | Configuration `A` multiplies a stochastic envelope and sinusoid, so RMS is not expected to equal A. The code checks Pearson association between A and RMS, using `r>0.3` as a hardcoded threshold; no external justification for 0.3 was found. |
| Envelope proxy | Hilbert magnitude of uniformly resampled signed residual; lag-1 correlation of adjacent envelope samples. | px and unitless correlation | Indirect proxy for `A*r(t)` because the envelope `r(t)` is not saved. Not an estimate of the exact OU parameters. |
| Clean preservation | Pixel-scaled Euclidean distance between observed and ground-truth coordinates on `tremor_status=0`; violation if > `1e-9 px`. | px | Exact-preservation check for the stored clean rows. |
| Non-target event preservation | On tremor rows, check event values outside `{move, press, release, double_click}` for unchanged coordinates. | px | The injection code targets all four listed action types. This check does not claim those actions are unchanged and does not test event-count preservation. |

The Phase 03 injector uses `T(t)=A*r(t)*sin(2πft+φ)` projected transverse to the trajectory and applies it to the four named event types. `A` is an engineering pixel parameter; it is not equivalent to wrist angular acceleration or a clinical tremor measurement.

For the PSD plot, the code selects the single trial with the most move samples for each injected frequency. The displayed spectrum is therefore an illustrative high-sample trial, not a mean spectrum or participant-level distribution.

## Synthetic spatial summaries

For each tremor metadata row, the validator now selects the matching participant, session, trial, task **and tremor condition**. This is essential because test data has clean and tremor variants with the same participant/session/trial/task identifiers.

For move-event coordinates, normalized coordinates are converted to pixels with per-row screen dimensions. Path length is `Σ sqrt((Δx)²+(Δy)²)`. Deviation is the Euclidean observed-vs-ground-truth distance per point; reported summaries include mean, median, RMS, p95, and maximum. X/Y spread uses population standard deviation (`ddof=0`). Bounding-box area is `(max(x)-min(x))*(max(y)-min(y))`. Direction changes count consecutive heading changes greater than 15 degrees after wrapping angle differences into `[-π, π]`. Path-length/bounding-box percentage changes compare observed trajectory with that trial's ground-truth trajectory. These are within-trial perturbation summaries, not comparisons between a clean and an independent tremor trial.

## RobustPDX extraction and mapped features

The parser splits each encoded point field on `NEXT`, reads X/Y and an optional Boolean, and parses r1 centerline distance when available. It groups each session by round. Non-finite coordinates are dropped; traces with fewer than three points are skipped. The code calculates path length, X/Y population SD, bounding width/height/area, direction changes, and percent-in-target. Centerline deviation is available only for r1. No timestamps are used in these four comparisons.

| Compared feature | Synthetic calculation | RobustPDX calculation | Nominal unit | Directly comparable? |
| --- | --- | --- | --- | --- |
| `path_length_tremor_px` ↔ `path_length_px` | Sum of pixel-scaled move-point step lengths for one tremor task trial. | Sum of raw stored point step lengths for one whole tracing round. | px-like coordinate units | Same geometric formula, but task duration, trace design, point sampling, and screen scale are unmatched. Descriptive only. |
| `x_std_tremor_px` ↔ `x_std_px` | Population SD of observed X pixels during a synthetic task trial. | Population SD of raw X coordinates within a RobustPDX round. | px-like coordinate units | Same statistic, but screen dimensions, coordinate origin, and task geometry are not normalized/matched. Descriptive only. |
| `y_std_tremor_px` ↔ `y_std_px` | Population SD of observed Y pixels during a synthetic task trial. | Population SD of raw Y coordinates within a RobustPDX round. | px-like coordinate units | Same statistic, but scale, origin, and task geometry are unmatched. Descriptive only. |
| `bbox_area_tremor_px2` ↔ `bbox_area_px2` | Product of observed X/Y pixel ranges for a synthetic task trial. | Product of raw RobustPDX coordinate ranges for one tracing round. | px²-like coordinate units | Same formula, but display scale and trace geometry are unmatched. Descriptive only. |

No RobustPDX frequency or amplitude feature is calculated. The raw point records lack a reliable per-point time axis and the four computed features do not represent oscillation frequency or tremor amplitude. Those comparisons are **NOT COMPARABLE**.

## Statistical methods currently implemented

For each of the four shared geometry metrics and each RobustPDX status group, the code compares pooled synthetic trial values with pooled RobustPDX session-round trace values:

- **Mean, sample standard deviation, median, IQR:** distribution summaries; standard deviation uses `ddof=1`; IQR is p75−p25.
- **95% mean interval:** `mean ± 1.96 × SEM`. This is a normal approximation that assumes independent observations and does not account for repeated participant/trial/round clusters.
- **Two-sample KS statistic and p-value:** maximum distance between empirical cumulative distributions. The p-value has no multiple-comparison correction. The independence assumption is not satisfied by treating all three rounds from a RobustPDX participant and repeated synthetic trials from one participant as unrelated.
- **Wasserstein-1 distance:** one-dimensional earth-mover distance, expressed in that feature's units; its scale is not standardized across features.
- **Cohen's d:** mean difference divided by pooled sample standard deviation. It assumes a meaningful common scale and is also calculated as if pooled observations were independent.

There are 12 feature-by-cohort tests (4 features × 3 groups). No Holm/FDR correction is implemented. Statistical significance cannot be read as practical mismatch or similarity. A non-significant p-value would not establish equivalence. No accepted practical-similarity margins were found in code or documentation, so the current run cannot assign evidence-based GOOD/PARTIAL/POOR similarity grades. Participant-clustered bootstrap intervals or participant-level summaries and predeclared domain margins are needed for inferential similarity claims.

## Missingness, filtering, and reproducibility

The validator reads full CSVs with pandas defaults. The training input emits `DtypeWarning` for mixed values in `drag`; the validation computations do not reference that field. This audit found no duplicate row fingerprints in the two synthetic files, but the runner does not perform a duplicate-record audit itself. The runner also does not create an input/output manifest. The final audit run adds `execution_manifest.json`, which binds hashes for the exact inputs, code files, and generated files. Reproduction can verify outputs while still being unable to prove the historical Phase 03 generation lineage.
