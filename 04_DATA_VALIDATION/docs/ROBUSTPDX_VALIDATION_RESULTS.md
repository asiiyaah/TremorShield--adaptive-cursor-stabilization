# RobustPDX Validation Results

## Execution finding

`validation_robustpdx.py` **was executed previously** as part of the main validation pipeline. `scripts/run_validation.py` imports `run_robustpdx_validation()` and calls it in stage 2b; the earlier execution manifest records the RobustPDX raw CSV as consumed and records standardized-point, feature-summary, group-summary, and comparison outputs. The earlier comparison tables were generated from RobustPDX raw data by this module, then compared downstream by `validation_statistics.py`.

The earlier report did execute the module, but its parser had a data-handling defect: splitting on the character `s` split the Boolean word `false`, so false in/out flags were emitted as missing. The earlier geometry comparisons were still computed from RobustPDX coordinates, but the `percent_inside_target` and r1 centerline-distance summaries were incomplete. A narrow parser correction and new repeated runs now preserve those flags. Separately, the earlier report had described loaded RobustPDX distributions as “comparable” without an accepted threshold. The raw reference supports mouse-task spatial summaries only; it does not supply a reliable per-point time series or known tremor-frequency/amplitude truth.

The module has no standalone command-line entry point. It was executed through its public function in two isolated runs and through the documented project runner four times (two before and two after the parser correction). No path correction was needed. No execution failed.

## Files and identity

| Path | Size | SHA-256 | Dimensions / role |
|---|---:|---|---|
| `04_DATA_VALIDATION/data/robustpdx/raw/01_raw_dataset (1).csv` | 444,497 bytes | `2f54bf0bd839064c1f261a3a96ea88b15771fb8a378e307e1592358c87c77ae4` | 261 × 38; consumed raw reference |
| `04_DATA_VALIDATION/data/robustpdx/raw/02_raw_dataset_field_dictionary.xlsx` | 10,500 bytes | `3a6b367f4d6af7fbc256e720fc2be442adaedc5bbca8fb1daf7b03fe5e9cdff8` | Dictionary, inspected, not consumed |
| `04_DATA_VALIDATION/data/robustpdx/features/03_feature_extracted_dataset.csv` | 160,934 bytes | `6e7ba55e0248ffe07f6f9f996687823c41ddb9dfa6976a0393e6d4b6787f1001` | 251 × 81; not consumed, 251 distinct session IDs |
| `04_DATA_VALIDATION/data/robustpdx/features/04_feature_extracted_dataset_field_dictionary.xlsx` | 13,403 bytes | `ea922155bfe4e20783bc449c2881dee70bd79a3cb1e8dc10737eb9fb75c4e607` | Feature dictionary, inspected, not consumed |
| `03_SYNTHETIC_TREMOR_GENERATION/data/final/train_combined.csv` | 335,132,351 bytes | `014321da185277c9d9dc8266a10fca689f43bfb6353e2ab27c520bf0e7e1f0a7` | 554,320 × 52; consumed |
| `03_SYNTHETIC_TREMOR_GENERATION/data/final/test_combined.csv` | 159,551,034 bytes | `98f2cd218ad5395cb7d551086f2efcea2ba72ae63141142cec4aedf2b2731127` | 273,690 × 52; consumed |
| `03_SYNTHETIC_TREMOR_GENERATION/data/final/tremor_metadata.csv` | 36,611 bytes | `62e914935069d834e06640cc0de2f568359601cb292a30ce9b8a83a9d05cace5` | 696 × 10; consumed |

The recursive reference-directory inventory has seven files. The three README files are explanatory only: `data/robustpdx/README.md` (469 bytes, SHA-256 `330212d4d01d8e8ff00e3e2fda2f8735ba5de910ee8e76ff1a487c06e9867900`), `raw/README.md` (413 bytes, SHA-256 `3057a0be9a779a88e0d81768ca158ec2db737804fa747a792bb1bef868985e10`), and `features/README.md` (430 bytes, SHA-256 `bc58c1f71c2ba307fecd6aaf1dd9ab5a540e5d1b588be47e1f5242d911ee32e8`). The raw dictionary has 38 field entries matching all 38 raw headers. The feature dictionary has 79 entries for 81 feature-export headers, with only three exact header-name matches. Exact CSV column order is preserved in the execution manifest. CSVs loaded successfully with pandas' default encoding; the validator does not request an alternate encoding.

The raw reference has 261 unique `Session_ID`s, status counts 155 non-PD, 73 PD, 33 suspected-PD, and 198 missing values, all in `medicationTiming`. Pandas inferred 29 string, 4 float, and 5 integer columns. The audit found no exact duplicate raw rows. The schema includes demographic, treatment, keyboard/task, session, and user-like fields; identifiers and user-field values are intentionally not exposed here. `Session_ID` is present, but the relationship between session IDs and distinct people/visits is not independently established. Each of `r1points`, `r2points`, and `r3points` is populated. The separate feature export is not used because the code parses raw point strings; it has 10 fewer session IDs than the raw table, no missing cells, no exact duplicate rows, and loaded types of 46 float, 29 integer, and 6 string columns. It is not an interchangeable substitute. The two dictionary files are reference only.

The corrected parser yielded 8,072 finite-coordinate points across 783 possible session/round pairs. Encoded nonblank point counts and parsed counts match for each round: r1 1,753/1,753, r2 4,082/4,082, r3 2,237/2,237. It parsed 5,748 true flags and 2,324 false flags, with zero missing parsed flags; pre-fix it had parsed 5,748 true, zero false, and treated the 2,324 false values as missing. All 783 pairs had points; 65 had fewer than three points (126 points across those pairs) and were omitted by the explicit feature minimum. The remaining 718 trace summaries comprise 202 r1, 258 r2, and 258 r3 traces. Status trace counts are 414 non-PD, 205 PD, and 99 suspected-PD. There was no statistical outlier rejection or coordinate normalization. No participant names or user-field values are reproduced here.

## Run records

The initial follow-up runs `robustpdx_full_20261216T1/T2` and module-only `robustpdx_module_only_20261216T1` are preserved as pre-fix evidence. After confirming the false-flag bug, the corrected parser was executed in fresh folders:

- `robustpdx_full_20261216T3` (archive reference: ../data/results/robustpdx_full_20261216T3/; run output not included in this checkout) — first corrected full run; about 41 seconds.
- `robustpdx_full_20261216T4` (archive reference: ../data/results/robustpdx_full_20261216T4/; run output not included in this checkout) — corrected repeat; about 39 seconds; use this as the current execution reference.
- `robustpdx_module_only_20261216T2` (archive reference: ../data/results/robustpdx_module_only_20261216T2/; run output not included in this checkout) — isolated corrected module call; about 3 seconds.

The corrected full runs produced 18 files each. SHA-256 matched for **all 18/18**: 9 CSVs, 8 PNGs, and `validation_report.md`. The corrected module-only run's three output CSV hashes matched the corresponding full-run outputs. The four distribution-comparison metrics and `robustpdx_comparison.csv` hash (`f0ca0de9a9a301b7e29aa87bd7e2f4459b7b10aa6d4c2771d13b10a7b22513cf`) are unchanged from pre-fix runs because they use only coordinate geometry; the RobustPDX feature-summary and standardized-point hashes changed because Boolean flags and r1 centerline data are now preserved. Corrected mean `percent_inside_target` by round: r1 89.326%, r2 58.624%, r3 79.500%. Per-run input/source/output hashes are in local manifests; the corrected second run's evidence is in [`ROBUSTPDX_EXECUTION_MANIFEST.json`](ROBUSTPDX_EXECUTION_MANIFEST.json), SHA-256 `ea90ba95be6538f052091d2712f2bdc42bbb7516ec2fd275523feba1511d517d`. The corrected full runs each emitted pandas `DtypeWarning` for the synthetic train CSV `drag` column. That field is not used by these calculations; no warning was suppressed and no input was changed.

## Statistical results

All values below come from corrected full run T4's `robustpdx_comparison.csv`. They match pre-fix values because the compared geometric features do not depend on the repaired Boolean parsing. SD is sample SD; intervals are the code's normal-approximation 95% intervals. `W1` is Wasserstein-1, `d` is Cohen's d, and `p` is the unadjusted two-sample KS p-value. Values are rounded here; CSV retains full precision.

| Feature | Reference group | n synthetic / ref | Synthetic mean ± SD; median [IQR] | Ref mean ± SD; median [IQR] | Synthetic 95% CI | Ref 95% CI | KS D (p) | W1 | d |
|---|---|---:|---|---|---|---|---:|---:|---:|
| Path length | nonpd | 436 / 414 | 9163.934 ± 9221.680; 6726.185 [16430.909] | 1769.706 ± 1389.461; 1468.622 [909.884] | [8298.322,10029.545] | [1635.861,1903.551] | .553 (2.17e−60) | 7852.266 | 1.108 |
| Path length | pd | 436 / 205 | 9163.934 ± 9221.680; 6726.185 [16430.909] | 1461.573 ± 1308.919; 1231.755 [665.430] | [8298.322,10029.545] | [1282.392,1640.754] | .568 (3.45e−42) | 7964.765 | 1.008 |
| Path length | suspectedpd | 436 / 99 | 9163.934 ± 9221.680; 6726.185 [16430.909] | 1496.982 ± 463.138; 1433.676 [925.789] | [8298.322,10029.545] | [1405.750,1588.214] | .598 (1.21e−27) | 8190.875 | .920 |
| X spread | nonpd | 436 / 414 | 212.586 ± 180.339; 256.548 [365.268] | 384.073 ± 258.635; 347.103 [195.457] | [195.658,229.514] | [359.159,408.987] | .382 (3.44e−28) | 171.487 | −.773 |
| X spread | pd | 436 / 205 | 212.586 ± 180.339; 256.548 [365.268] | 304.250 ± 180.678; 323.615 [280.040] | [195.658,229.514] | [279.516,328.983] | .302 (1.04e−11) | 91.818 | −.508 |
| X spread | suspectedpd | 436 / 99 | 212.586 ± 180.339; 256.548 [365.268] | 381.971 ± 178.050; 472.925 [385.708] | [195.658,229.514] | [346.897,417.044] | .500 (5.69e−19) | 169.912 | −.941 |
| Y spread | nonpd | 436 / 414 | 105.042 ± 80.633; 129.642 [145.183] | 123.247 ± 77.017; 138.150 [141.940] | [97.473,112.610] | [115.828,130.666] | .171 (6.57e−6) | 18.823 | −.231 |
| Y spread | pd | 436 / 205 | 105.042 ± 80.633; 129.642 [145.183] | 72.126 ± 59.301; 74.778 [108.170] | [97.473,112.610] | [64.008,80.244] | .332 (3.94e−14) | 32.916 | .442 |
| Y spread | suspectedpd | 436 / 99 | 105.042 ± 80.633; 129.642 [145.183] | 70.785 ± 43.783; 76.486 [96.045] | [97.473,112.610] | [62.160,79.410] | .527 (3.37e−21) | 40.200 | .455 |
| Bounding-box area | nonpd | 436 / 414 | 503738.965 ± 531249.132; 361830.745 [950727.370] | 341793.756 ± 414152.554; 280216.500 [343679.500] | [453872.216,553605.715] | [301898.960,381688.552] | .303 (1.00e−17) | 244325.014 | .339 |
| Bounding-box area | pd | 436 / 205 | 503738.965 ± 531249.132; 361830.745 [950727.370] | 200637.376 ± 223441.915; 152627.000 [243182.000] | [453872.216,553605.715] | [170049.890,231224.862] | .379 (2.05e−18) | 323231.698 | .664 |
| Bounding-box area | suspectedpd | 436 / 99 | 503738.965 ± 531249.132; 361830.745 [950727.370] | 186884.657 ± 134012.711; 142214.000 [301745.500] | [453872.216,553605.715] | [160485.839,213283.474] | .442 (9.09e−15) | 364906.943 | .656 |

All 12 raw p-values are small, but inference is not valid as independent-sample clinical evidence because observations are clustered and no multiplicity correction is applied. Descriptive cluster means do not resolve task/scale mismatch. Every mapped spatial feature is classified **INSUFFICIENT INFORMATION** for direct comparability and **INSUFFICIENT EVIDENCE** for similarity. Frequency and amplitude are **NOT COMPARABLE**.

## Overall conclusion

**Implementation status: WORKING WITH LIMITATIONS.** The RobustPDX module and full Phase 04 pipeline completed, selected the intended raw reference file, emitted expected artifacts, and reproduced byte-for-byte on a fresh repeat. The previous run did execute RobustPDX; the earlier concern arose from the comparison's scientific limits and overstatement, not an omitted execution stage.

**Scientific evidence status: INSUFFICIENT EVIDENCE.** These results do not establish practical spatial similarity, equivalence, physiological tremor accuracy, or clinical validity. Stronger claims require matched tasks and coordinate calibration, participant-aware analysis, prespecified practical margins, and appropriate multiplicity handling.
