# TremorShield Phase 04 — Results and Audit Report

**Earlier condition-correct audit run (historical; predates the false-flag parser fix):** `audit_run_repro_20261216T000000Z` (archive reference: ../data/results/audit_run_repro_20261216T000000Z/; run output not included in this checkout)

**Execution evidence:** `execution_manifest.json` (archive reference: ../data/results/audit_run_repro_20261216T000000Z/execution_manifest.json; run output not included in this checkout)
**Generated report:** `validation_report.md` (archive reference: ../data/results/audit_run_repro_20261216T000000Z/validation_report.md; run output not included in this checkout)

Execution manifest SHA-256: `16c612cd4571fb581eef27ff221f3d5eaa0b296db2a557c1b72a71c7f2880241`.

**Latest corrected full execution:** `robustpdx_full_20261216T4` (archive reference: ../data/results/robustpdx_full_20261216T4/; run output not included in this checkout), repeated byte-for-byte in `robustpdx_full_20261216T3` (archive reference: ../data/results/robustpdx_full_20261216T3/; run output not included in this checkout).

Corrected execution manifest SHA-256: `ea90ba95be6538f052091d2712f2bdc42bbb7516ec2fd275523feba1511d517d`.

## Executive finding

The corrected pipeline executed end to end and its numerical CSVs and plots reproduced byte-for-byte in a second run. Internal checks support that the persisted synthetic data has a recoverable target-frequency peak in most eligible trials, residual magnitude increases with configured amplitude, clean rows match their ground truth, and non-target event rows remain unchanged.

The scientific claim that the synthetic tremor is similar to RobustPDX is **INSUFFICIENT EVIDENCE**. RobustPDX has mouse task traces, not timestamped tremor reference signals. The four compared statistics use different task designs, time spans, event sampling, and unnormalized screen scales. The current pooled KS tests treat related traces as independent and are not multiplicity-adjusted. No practical similarity margins were defined. Do not call the synthetic data clinically realistic or clinically validated.

## Exact inputs and identity

| Input | Size (bytes) | SHA-256 | Rows × columns | Use |
| --- | ---: | --- | ---: | --- |
| `03_SYNTHETIC_TREMOR_GENERATION/data/final/train_combined.csv` | 335,132,351 | `014321da185277c9d9dc8266a10fca689f43bfb6353e2ab27c520bf0e7e1f0a7` | 554,320 × 52 | Read |
| `03_SYNTHETIC_TREMOR_GENERATION/data/final/test_combined.csv` | 159,551,034 | `98f2cd218ad5395cb7d551086f2efcea2ba72ae63141142cec4aedf2b2731127` | 273,690 × 52 | Read |
| `03_SYNTHETIC_TREMOR_GENERATION/data/final/tremor_metadata.csv` | 36,611 | `62e914935069d834e06640cc0de2f568359601cb292a30ce9b8a83a9d05cace5` | 696 × 10 | Read |
| `03_SYNTHETIC_TREMOR_GENERATION/data/final/run_config.json` | 233 | `62fa5f52a41f751df28b3d941992c8d6bc05e030406f29eaba661d197e438c1f` | JSON | Context only; runner does not load it |
| `04_DATA_VALIDATION/data/robustpdx/raw/01_raw_dataset (1).csv` | 444,497 | `2f54bf0bd839064c1f261a3a96ea88b15771fb8a378e307e1592358c87c77ae4` | 261 × 38 | Read |
| Raw field dictionary `.xlsx` | 10,500 | `3a6b367f4d6af7fbc256e720fc2be442adaedc5bbca8fb1daf7b03fe5e9cdff8` | Workbook | Inspected, not read by runner |
| RobustPDX feature CSV | 160,934 | `6e7ba55e0248ffe07f6f9f996687823c41ddb9dfa6976a0393e6d4b6787f1001` | 251 × 81 | Not used |
| Feature dictionary `.xlsx` | 13,403 | `ea922155bfe4e20783bc449c2881dee70bd79a3cb1e8dc10737eb9fb75c4e607` | Workbook | Inspected, not read by runner |

The code reads 828,010 synthetic rows in total. Train has 53 pseudonymous participants; test has 13; these are 66 distinct participants, with one recorded session per participant. Train status counts are 379,926 tremor and 174,394 clean. Test has 136,845 clean and 136,845 tremor rows. Metadata has 440 tremor and 256 clean entries. It lists nine task labels: `normal`, `fast`, `slow`, `click`, `double_click`, `drag`, `precision`, `target_selection`, `idle`.

The raw RobustPDX file has 155 `nonpd`, 73 `pd`, and 33 `suspectedpd` session records. It has 198 missing values in `medicationTiming`. The runner parsed 8,072 points into 718 usable session/round summaries. The feature-extracted CSV has 251 records and is not consumed by this code.

The raw field dictionary contains 38 field entries, all matching the 38 raw CSV headers exactly. The feature dictionary contains 79 entries for an 81-column feature export, with only 3 exact header-name matches; that export's lineage/mapping remains unresolved and it was not used here.

The synthetic CSVs contain many expected missing values (e.g. tremor parameters are absent on clean rows and event-specific fields are sparse). A row-hash fingerprint scan found no duplicate fingerprints in either synthetic CSV. That scan was an audit check, not a duplicate check performed by `run_validation.py`. `elapsed_sec` ranges from 0 to about 30 seconds; `timestamp` ranges about 11 to 30,281, while the run configuration does not specify timestamp units. The validator uses `elapsed_sec` for analysis. In train data, a few `observed_x/y` values slightly exceed normalized [0,1] bounds (minimum about −0.0010, maximum about 1.0033); the injector leaves clipping disabled, so this reflects persisted unclipped perturbation. This was a bounded integrity scan, not a comprehensive validation of every numeric column, encoding, or event timestamp.

### Provenance limits

The hashes identify the exact persisted inputs. `run_config.json` records seed 42, 0.8 train fraction, 0.7/1.0 train/test tremor fractions, frequencies 4/6/8/10 Hz, and amplitudes 2/4/6/8 px. It does not bind the output hashes to the generation source state. The output folder's historical generation run ID and exact source revision are therefore **UNRESOLVED**. The audit ran at Git HEAD `7888ed6b65e15ca5ead710a634d41691ea2f6df1` with a dirty worktree; execution and source hashes are recorded in the execution manifest.

## Internal signal and spatial results

| Check | Result | Interpretation |
| --- | --- | --- |
| Frequency | 440 tremor metadata trials; 386 had frequency estimates, 54 skipped. Mean absolute error 0.1451 Hz (2.50%); 362/386 estimates were ≤0.5 Hz error; 24 exceeded 0.5 Hz; maximum error 1.4896 Hz. | Internal signal check **PARTIAL**: mean meets the code's 0.5 Hz cutoff, but this average hides 24 larger errors; 20 eligible trials receive per-trial `CHECK` because their error exceeds 1 Hz. 40 skips were idle trials; others failed sample-count, duration, or native-rate criteria. Search is constrained to ±1.5 Hz around the injected target. |
| Amplitude | Pearson `r=0.9595`; Spearman `ρ=0.9477`. Mean RMS by configured amplitude: 2 px → 0.815 px (n=105), 4 px → 1.668 (n=124), 6 px → 2.474 (n=104), 8 px → 3.296 (n=107). | Clear increasing descriptive trend. The source's `r>0.3` PASS threshold is hardcoded without a recorded scientific justification. |
| Envelope | Mean lag-1 autocorrelation of Hilbert envelope proxy = 0.9433. | Smooth-looking proxy only; exact OU envelope was not persisted or recovered. |
| Clean preservation | 311,239 clean rows; 0 coordinate violations; max error 0 px. | **PASS** for this stored input and implemented check. |
| Event preservation | 413,160 rows use injection-target event types; 103,611 other rows checked; 0 coordinate violations among other rows. | **PASS** for the specific “non-target rows unchanged” check. The four targeted events are move, press, release, and double-click; the check does not test event-count preservation. |
| Spatial perturbation | 436 tremor trials summarized; 4 had fewer than 3 move samples. Mean RMS deviation 2.055 px, mean path-length increase 21.87%, mean increase in direction-change count 139.08. | Describes observed vs ground truth within each tremor trial, not an independent clean-trial versus tremor-trial comparison. |

The validation runner emits a real pandas `DtypeWarning` for mixed values in the training CSV `drag` column. The validation calculations do not use `drag`; this indicates a data typing inconsistency but did not block this run. No warning was suppressed or source CSV changed.

## RobustPDX descriptive comparison

For each row below, the synthetic distribution is 436 tremor trial summaries. The comparison CSV contains mean, standard deviation, median, IQR, naive 95% mean interval, KS statistic/p-value, Wasserstein distance, and Cohen's d at full output precision. The table below displays rounded descriptive values; the CSV is authoritative for exact values.

| Feature | RobustPDX group | n (reference) | Synthetic mean ± SD; median [IQR] | Reference mean ± SD; median [IQR] | KS D (raw p) | W1 | Cohen d |
| --- | --- | ---: | --- | --- | ---: | ---: | ---: |
| Path length (px-like) | nonpd | 414 | 9,163.934 ± 9,221.680; 6,726.185 [16,430.909] | 1,769.706 ± 1,389.461; 1,468.622 [909.884] | .553 (2.17e−60) | 7,852.266 | 1.108 |
| Path length (px-like) | pd | 205 | 9,163.934 ± 9,221.680; 6,726.185 [16,430.909] | 1,461.573 ± 1,308.919; 1,231.755 [665.430] | .568 (3.45e−42) | 7,964.765 | 1.008 |
| Path length (px-like) | suspectedpd | 99 | 9,163.934 ± 9,221.680; 6,726.185 [16,430.909] | 1,496.982 ± 463.138; 1,433.676 [925.789] | .598 (1.21e−27) | 8,190.875 | .920 |
| X spread (px-like) | nonpd | 414 | 212.586 ± 180.340; 256.548 [365.268] | 384.073 ± 258.635; 347.103 [195.457] | .382 (3.44e−28) | 171.487 | −.773 |
| X spread (px-like) | pd | 205 | 212.586 ± 180.340; 256.548 [365.268] | 304.250 ± 180.678; 323.615 [280.040] | .302 (1.04e−11) | 91.818 | −.508 |
| X spread (px-like) | suspectedpd | 99 | 212.586 ± 180.340; 256.548 [365.268] | 381.971 ± 178.050; 472.925 [385.708] | .500 (5.69e−19) | 169.912 | −.941 |
| Y spread (px-like) | nonpd | 414 | 105.042 ± 80.633; 129.642 [145.183] | 123.247 ± 77.017; 138.150 [141.940] | .171 (6.57e−6) | 18.823 | −.231 |
| Y spread (px-like) | pd | 205 | 105.042 ± 80.633; 129.642 [145.183] | 72.126 ± 59.301; 74.778 [108.170] | .332 (3.94e−14) | 32.916 | .442 |
| Y spread (px-like) | suspectedpd | 99 | 105.042 ± 80.633; 129.642 [145.183] | 70.785 ± 43.783; 76.486 [96.045] | .527 (3.37e−21) | 40.200 | .455 |
| Bounding-box area (px²-like) | nonpd | 414 | 503,738.965 ± 531,249.132; 361,830.745 [950,727.370] | 341,793.756 ± 414,152.554; 280,216.500 [343,679.500] | .303 (1.00e−17) | 244,325.014 | .339 |
| Bounding-box area (px²-like) | pd | 205 | 503,738.965 ± 531,249.132; 361,830.745 [950,727.370] | 200,637.376 ± 223,441.915; 152,627.000 [243,182.000] | .379 (2.05e−18) | 323,231.698 | .664 |
| Bounding-box area (px²-like) | suspectedpd | 99 | 503,738.965 ± 531,249.132; 361,830.745 [950,727.370] | 186,884.657 ± 134,012.711; 142,214.000 [301,745.500] | .442 (9.09e−15) | 364,906.943 | .656 |

Clustered arithmetic means (descriptive only) were also checked to reveal weighting. Synthetic means across its 66 pseudonymous participants were: path length 9,259.7 px (SD 2,592.7), X SD 214.4 px (53.8), Y SD 105.8 px (27.4), and bbox area 505,717.7 px² (180,489.7). RobustPDX means first averaged within its session IDs (the field dictionary calls these participant-record identifiers; uniqueness across visits was not independently established), then ranged by cohort: path length 1,426–1,753 px, X SD 296–382 px, Y SD 71–128 px, and bbox area 186,885–344,918 px². Cluster-level summaries do not remove task, scale, or sampling mismatches; they are not formal equivalence tests.

### Feature evidence categories

| Feature | Evidence category | Reason |
| --- | --- | --- |
| Path length | INSUFFICIENT EVIDENCE | Large observed distribution difference; a trace-round is not duration/task matched to a synthetic task trial and no practical margin exists. |
| X spread | INSUFFICIENT EVIDENCE | Same nominal statistic, but raw screen geometry and task paths are unmatched; pooled p-values are not cluster-valid. |
| Y spread | INSUFFICIENT EVIDENCE | Some summaries are numerically closer than others, but no equivalence margin or matched task/screen basis supports a similarity grade. |
| Bounding-box area | INSUFFICIENT EVIDENCE | Same nominal geometry formula but large screen/task-scale dependence and no accepted practical threshold. |
| Tremor frequency and tremor amplitude vs RobustPDX | NOT COMPARABLE | The validator does not extract a timestamped RobustPDX tremor signal or tremor amplitude. |

Thus, strongest *descriptive numerical proximity* is Y spread against non-PD traces, and largest *descriptive difference* is path length. Neither is a formal similarity finding.

## Statistical and visualization assessment

The 12 raw KS tests all return very small p-values. They are not reliable independent-sample inferential results because synthetic trials repeat participants and RobustPDX rounds repeat the same session; no cluster correction or multiple-testing correction is applied. The naive confidence intervals share the same independence limitation. Wasserstein distance and Cohen's d are scale-dependent descriptive measures, not acceptance criteria. Do not interpret the p-values or the report's internal PASS labels as evidence of clinical realism.

Plots were inspected: PSD plots mark the injected target, the synthetic spatial plot shows outliers without clipping, and RobustPDX ECDF plots show the large path-length separation. Axis labels are generally readable, but comparison plots do not show sample sizes and omit explicit unit text on y-axes; feature names carry the units only partially. Plot shapes match the generated CSVs. No plotted values were changed.

## Outputs and hashes

The final run contains 18 generated CSV, PNG, and Markdown files. Exact SHA-256 hashes and byte lengths for every output and all 12 source files are in `execution_manifest.json` (archive reference: ../data/results/audit_run_repro_20261216T000000Z/execution_manifest.json; run output not included in this checkout). Key output hashes:

| Output | SHA-256 |
| --- | --- |
| `signal_validation_summary.csv` | `8e690a9456413468179b1160015c758e41c773644ca930bc3519a2f928e927eb` |
| `trial_level_validation.csv` | `dbc092a8017c3e8a66ffcd21d5be2579a50d551edfd690e44ce1ad5060f74be7` |
| `spatial_validation.csv` | `575fceaad648a67764165b0f23031dab946802c9182deb3eea3da3aa0d8204f1` |
| `robustpdx_comparison.csv` | `f0ca0de9a9a301b7e29aa87bd7e2f4459b7b10aa6d4c2771d13b10a7b22513cf` |
| `validation_report.md` | `b53d4c9a9664a748d811f9157a548c6a6f01eae5514f3bac74546579e944c105` |

## Final classifications

- **Pipeline: WORKING WITH LIMITATIONS.** All stages execute and a clean rerun reproduced every CSV and PNG hash exactly. The report/code corrections prevent condition mixing and avoid an unsupported RobustPDX similarity claim. The mixed-type warning remains, output lineage is manually recorded rather than emitted natively by the runner, and the statistical comparisons remain descriptive/non-independent.
- **Scientific conclusion: INSUFFICIENT EVIDENCE.** The run supports internal implementation checks only. It does not establish that synthetic tremor is clinically realistic or equivalent to RobustPDX movement. Upstream synthetic input lineage and practical similarity criteria remain unresolved.

## 2026-12-16 RobustPDX execution follow-up

The follow-up investigation independently confirmed that the prior full pipeline did execute `src/validation_robustpdx.py`: `scripts/run_validation.py` calls `run_robustpdx_validation()`, and the earlier manifest records the raw RobustPDX input and generated feature outputs. The prior limitation was scientific scope and unsupported “comparable” interpretation, not a missing stage.

The first module-only call and two full pipeline runs completed in fresh folders, after which direct parser assertions uncovered that the `s` delimiter was splitting encoded `false` flags. The original folders are preserved as pre-fix evidence. A minimal parser correction was made, followed by another module-only call and two more full runs. In corrected runs the raw input was 261 × 38; parsing returned 8,072 points, including 5,748 true and 2,324 false flags, and 718 session/round features. Sixty-five of 783 possible session/round pairs had fewer than three points and were omitted by the explicit minimum. All 18 output files matched between the corrected full runs. The pre-extracted RobustPDX CSV was inspected but not used. The geometry comparison CSV is byte-identical to the pre-fix result because those four comparisons do not use Boolean flags; the RobustPDX point/feature summaries changed as expected.

The full feature-by-group metrics, input hashes, comparability table, limitations, and execution manifests are in [`ROBUSTPDX_VALIDATION_RESULTS.md`](ROBUSTPDX_VALIDATION_RESULTS.md), [`ROBUSTPDX_VALIDATION_METHODOLOGY.md`](ROBUSTPDX_VALIDATION_METHODOLOGY.md), and [`ROBUSTPDX_EXECUTION_MANIFEST.json`](ROBUSTPDX_EXECUTION_MANIFEST.json). The original audit findings and pre-fix runs remain as historical evidence; use corrected run T4 as the newest run record. Conclusion remains **INSUFFICIENT EVIDENCE** for spatial similarity or clinical validity.
