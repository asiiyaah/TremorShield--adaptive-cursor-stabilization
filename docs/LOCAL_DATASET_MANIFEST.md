# Local ML Input Dataset Manifest

> **Phase 2 update (2026-12-17):** The former snapshot below predates extraction of the participant archive into `02_DATA_CLEANING/data/raw/` and the reported cleaner run. Current Phase 2 input/output identities and the record-level comparison are documented in [`PHASE_2_CLEANING_AUDIT.md`](PHASE_2_CLEANING_AUDIT.md). Statements below that say the archive was not extracted or the cleaner input was empty describe the earlier snapshot, not the current checkout. The current Phase 2 output hash is `fd12f6bce777a5ef2b11fb3d6d6f570e733cf9ca0dda37a33c7be29dcd406cdc`.

> Snapshot scope: this manifest records files inspected in a prior local checkout. Several paths described below are absent in integration/ml-adaptive-kalman. Retain these identities as historical evidence; do not interpret them as currently available bytes. See AUDIT/PROJECT_AUDIT.md.

Manifest format version: `1.0.0`
Manifest created: 2026-12-13
Status: **combined cleaned archive imported locally; source records cross-match the local cleaned candidate; original raw source, consent, and canonical approval remain unverified**

The cleaned CSV is present in this local checkout but ignored by Git. Its size, SHA-256, row/participant/task counts, and schema were rechecked on 2026-12-13 and match the previous workspace record. These facts do not establish source provenance, consent, or approval as canonical. The full candidate generation pipeline completed successfully with 555,321 source rows, 709,849 rows after synthetic idle insertion (154,528 added), and a manifest declaring seconds. The imported archive and local cleaned candidate both parse source `drag` values as Boolean without a warning. The earlier warning is from generated idle rows writing blank `drag` values into that Boolean field before a default-inference reload; see the second audit. The newly supplied archive is an anonymized cleaned combined dataset, not original participant recordings. Its core observation rows match the local cleaned candidate after participant-ID normalization and sorting; this supports data identity but does not establish collection provenance, consent, or the historical transformation chain. The archive was imported under `01_DATA_COLLECTION/data/imported_combined/`, not into the collector/cleaner raw input folder. The initial combined archive did not contain one-file-per-participant CSVs. A separate `raw data.zip` was supplied and inspected on 2026-12-14; it contains 66 collector-shaped CSVs, but exact event-level reconciliation is incomplete and the files were not extracted to `02_DATA_CLEANING/data/raw/`. RobustPDX reference files under `04_DATA_VALIDATION/data/robustpdx/` are separate.

| Property | Recorded value |
| --- | --- |
| Relative path | `03_SYNTHETIC_TREMOR_GENERATION/data/all_participants_cleaned.csv` |
| File size | 263,681,503 bytes |
| SHA-256 | `85ba3ac2ed09fa0a6d6d8d94423d206ee41f5ad7c8381de169bfe539783d56ac` |
| Rows | 555,321 |
| Participants | 66 |
| Columns | 37 |
| Timestamp representation | Seconds in this local file; observed median positive timestamp interval in the first 20,000 rows was about 0.0167 seconds. Windowing and idle reconstruction require explicit seconds or milliseconds; pipeline manifest records `seconds`. Original source units remain unknown. |
| Collection/source/version/date | Unknown; must be supplied by the data owner |
| Consent, privacy, and redistribution permissions | Not verified; must be supplied by the data owner |

## Task counts

| Task | Rows |
| --- | ---: |
| `fast` | 117,589 |
| `normal` | 105,700 |
| `slow` | 104,661 |
| `target_selection` | 83,249 |
| `drag` | 69,522 |
| `precision` | 27,947 |
| `click` | 24,069 |
| `double_click` | 20,140 |
| `idle` | 2,444 |

The 37-column schema, in file order, is:

```text
participant_id, session_id, trial_id, task, action_type, event, button, drag,
target_id, timestamp, elapsed_sec, dt, x, y, screen_width, screen_height,
dt_raw, dx_raw, dy_raw, velocity_x_raw, velocity_y_raw, velocity_raw, dv_raw,
acceleration_raw, x_normalized, y_normalized, dx, dy, velocity_x, velocity_y,
velocity, acceleration, direction_change, target_x_normalized,
target_y_normalized, target_width_normalized, target_height_normalized
```

## Current local window-feature candidates

These local CSVs contain four-class labels (stored lowercase) and have disjoint participants. The owner subsequently designated the root `data/windows/train_ml_features.csv` and `test_ml_features.csv` paths as the canonical pair for the existing-model diagnostic evaluation. Their source/generation lineage is still not fully proven. Git tracks the test CSV (introduced at `d87e046`); the training CSV is ignored and has no Git history.

| Relative path | Bytes | SHA-256 | Rows | Participants | Label counts |
| --- | ---: | --- | ---: | ---: | --- |
| `05_ML_MODELS/data/windows/train_ml_features.csv` | 73,052,264 | `0cd945372e428b6c98981d8948cce13fa23890fb4f4e9e2554d7d085aea33ab2` | 103,778 | 53 | navigation 45,490; clicking 35,271; dragging 12,538; idle 10,479 |
| `05_ML_MODELS/data/windows/test_ml_features.csv` | 19,978,061 | `6f275b3774ccca1a479925dae8387587b5aec4b10c1fa28421340e602a4e30b6` | 28,404 | 13 | navigation 11,287; clicking 10,631; dragging 3,461; idle 3,025 |

The participant intersection was empty in a direct CSV check. Both files have the same 46 model features plus identity/provenance columns. Existing `data/processed/train_ml_features.csv` and `test_ml_features.csv` are separate historical files with `target_selection` as a fifth label and must not be used as current four-class results.

Treat the root pair as owner-designated canonical for the existing-model evaluation, while keeping its generation provenance qualified until source/version/configuration and participant split evidence are complete. The later condition-separated run is a separate newer generated candidate; do not silently replace either dataset. Keep raw participant data outside Git unless an approved data policy explicitly permits otherwise.


## Supplied archive import and inspection — 2026-12-13

Source file: `[local path removed] data (2).zip`. Inspection/import date: 2026-12-13. Owner-selected local destination: `01_DATA_COLLECTION/data/imported_combined/`. The original ZIP was copied without alteration and its three safe, CRC-checked members were extracted. The folder is ignored by the root `.gitignore` so participant behavior data cannot appear as commit-ready changes. No original raw recording files were present inside the archive; the folder name and reports therefore call this an imported combined/cleaned evidence package.

| Supplied / extracted file | Bytes | SHA-256 | Content |
| --- | ---: | --- | --- |
| `combined data (2).zip` | 43,506,107 | `5414f6098504118b7ba3f8eaa047483abf4d16263d187af3d35cd92354d45821` | Valid ZIP; three files; no unsafe paths or duplicate member names |
| `all_cleaned_data_anonymized.csv` | 269,019,967 | `d28fb15ecce6cdee3b3a80b11967a5ee15cd2be67985a036f9ec11eafcf10865` | 555,321 rows × 43 columns; 66 anonymized participants; 9 `task` labels |
| `combined_dataset_audit_anonymized.csv` | 11,631 | `09eec006cf2bcf5ccafd695c63351f5070375b7e63d44403a591b9b077193441` | 66 participant summary rows × 11 columns |
| `combined_dataset_summary_anonymized.txt` | 1,300 | `45b550ec1fa9f60c6b39339667697c89a480fd5657f6dd76f8ebe4acbfeffe33` | Summary states 66 files, 555,321 rows, 43 columns, and no exact duplicate master rows |

The ZIP has no nested directories. It contains no original participant CSVs, notebook, script, model, image, or documentation beyond the summary text. The audit CSV names anonymized `participant_001.csv` through `participant_066.csv` and reports their row/task totals, but those participant files are not included. The summary includes an unverified source path `[local path removed] cleaning/data/combined_new/`; this is metadata, not provenance proof.

### Dataset contents and quality observations

`all_cleaned_data_anonymized.csv` has one `master_row_id`, pseudonymous `user_id`, `source_file`, session/trial/task labels, timestamps, mouse coordinates/events, screen dimensions, and several original/recalculated kinematic columns. It is already combined and cleaned/augmented with derived/audit fields. It is not a set of untouched raw recordings. Pandas inferred `drag` as boolean (`False` 450,070; `True` 105,251), identifiers/coordinates as integers, measures as floating point, and IDs/labels/events as strings. The CSV parsed without a mixed-type warning.

Blank counts in the 555,321-row master CSV:

| Column(s) | Missing values |
| --- | ---: |
| `dt`, `dx`, `dy`, `dt_recalculated`, `dx_recalculated`, `dy_recalculated` | 580 each |
| `velocity`, `vx`, `vy`, `velocity_recalculated`, `vx_recalculated`, `vy_recalculated` | 3,346 each |
| `acceleration`, `acceleration_recalculated` | 6,683 each |
| `direction_change_recalculated_audit` | 56,994 |
| `target_x`, `target_y`, `target_width`, `target_height`, `target_id` | 2,534 each |

No missing `x`, `y`, or `timestamp` values or malformed row widths were found. A hash-based comparison found no duplicate core event records on participant/session/trial/task/timestamp/event/button/drag/coordinates/screen/target fields; there are 2,766 repeated participant/session/trial/timestamp keys, so that tuple is not a unique event identifier. The supplied summary also reports zero duplicate master rows.

The ZIP master and local 37-column cleaned candidate both contain 555,321 rows and 66 participants with identical task counts and drag counts. After converting `Participant 1` to `Participant_01` style and sorting by participant/session/trial/timestamp, all 555,321 rows matched on the compared original-observation fields: timestamp, elapsed time, session/trial/task, action/event/button/drag, x/y, screen dimensions, and target ID. The row keys have ties, and the two files have different column sets and hashes (43 vs 37 columns), so this verifies matching observation content, not a unique historical cleaning execution or consent/source chain.

### Original activity labels and owner-approved mapping counts

Counts come from the archive's unchanged `task` column. The owner approved the displayed target mapping for this pipeline; it does not establish canonical data provenance.

| Original `task` label | Count | Proposed target | Evidence / ambiguity |
| --- | ---: | --- | --- |
| `fast` | 117,589 | Navigation | Existing code groups it with normal/slow; intended semantics still need owner approval |
| `normal` | 105,700 | Navigation | Same |
| `slow` | 104,661 | Navigation | Same |
| `target_selection` | 83,249 | Clicking | Existing code groups it with clicking; target-selection intent may differ |
| `drag` | 69,522 | Dragging | Existing code maps by task; `drag` Boolean disagrees on many rows |
| `precision` | 27,947 | Clicking | Existing code groups it with clicking; precision selection may be a distinct behavior |
| `click` | 24,069 | Clicking | Existing mapping; double-click relationship requires owner confirmation |
| `double_click` | 20,140 | Clicking | Existing mapping |
| `idle` | 2,444 | Idle | Contains 2,419 `mouse_move`/`move` rows and 25 button press/release events; not demonstrably stationary/no-action idle |

The separate `drag` flag has 105,251 true rows, while the `task == drag` label has 69,522 rows. Of task `drag` rows, 50,119 have `drag=True` and 19,403 have `drag=False`; other tasks also contain `drag=True`. Preserve `task` and `drag` as separate original fields. The owner approved the four-class mapping; the separate Boolean drag flag remains distinct from the original task label.

### Screenshot evidence received

Four reported screenshots and their exact hashes and displayed metrics are preserved in the [historical model provenance audit](../05_ML_MODELS/experiments/historical_training_provenance_audit.md). Their test support totals (28,404) and per-class support exactly match the local four-label test table, but the screenshots do not show the input file, split membership, model hash, feature count, or run manifest. The image files are not in this checkout; the metrics are historical evidence, not reproducible evaluation provenance.

### Data handling and Git

The archive and extracted files are present at `01_DATA_COLLECTION/data/imported_combined/` and ignored by the newly added narrow root `.gitignore` rule. `git check-ignore` confirmed the ZIP and CSV are ignored. The filenames use pseudonyms and do not show names/emails, but mouse trajectories and coordinates are sensitive participant behavior. Keep the dataset local unless the data owner approves a storage/redistribution policy.

## Four-class pipeline finalization — 2026-12-13

The project owner approved this output mapping for the current task-classification pipeline. The archive's original `task` values remain unchanged in the imported CSV; `drag` remains a separate nullable Boolean field and is not used as the class label or as an ML feature.

| Original `task` | Approved output class | Rows | Notes |
| --- | --- | ---: | --- |
| `fast` | `Navigation` | 117,589 | Original label retained |
| `normal` | `Navigation` | 105,700 | Original label retained |
| `slow` | `Navigation` | 104,661 | Original label retained |
| `click` | `Clicking` | 24,069 | Original label retained |
| `double_click` | `Clicking` | 20,140 | Original label retained |
| `precision` | `Clicking` | 27,947 | Owner-approved grouping |
| `target_selection` | `Clicking` | 83,249 | Owner-approved grouping |
| `drag` | `Dragging` | 69,522 | Class follows original `task`; Boolean `drag` is not substituted |
| `idle` | `Idle` | 2,444 | Owner-approved class |

Totals: Navigation 327,950; Clicking 155,405; Dragging 69,522; Idle 2,444 (555,321 overall). These counts describe the imported cleaned combined candidate, not verified original recordings. The candidate is 555,321 rows × 43 columns, 66 pseudonymous participants. The local 37-column cleaned candidate matches the checked core observation fields; source collection history, consent and cleaning provenance remain unverified. The ZIP provides an anonymized cleaned/combined master and summary files, not the 66 individual original participant recordings.

The existing four-class train/test feature CSVs remain historical local inputs: 103,778 train rows (53 participants) and 28,404 test rows (13 participants), no participant intersection, with screenshot-matching test supports. Their exact generating run and relation to the archive are not proven. Old CSVs, five-class results, screenshots and supplied `.joblib` artifacts were not rewritten. New windowing/training code now emits `Navigation`, `Clicking`, `Dragging`, `Idle`; the trainer normalizes older lowercase labels in memory only. The prediction adapter maps lowercase classes from the preserved legacy artifacts to the approved display names. This casing adapter is not new evaluation evidence.

The extractor currently emits the ordered 46 features recorded in `05_ML_MODELS/models/feature_columns.json`. Review found no target, original task, `drag`, participant/session/trial identifiers, window bounds, split or tremor-status field in that feature list. Features summarize events and kinematics within the 500 ms window; button state looks backward within the window. The 100 ms stride gives 400 ms overlap. Participant assignment occurs upstream of windowing, and the available train/test sets have no participant overlap; their original split lineage still needs a run manifest. Synthetic perturbation direction filling was made causal: leading undefined directions use a fixed fallback instead of future backfill.

The `drag` parser issue is addressed without editing source CSVs: readers explicitly use pandas nullable Boolean, and idle reconstruction writes missing values as nullable missing. Focused round-trip tests confirm True, False, missingness, and row count are preserved without a parser warning. The current audit summarizes the remaining provenance and reproduction gates; the historical test is `tests/test_data_ml_contracts.py`.

## Full pipeline verification — 2026-12-13

### Status summary

- **Cleaning from the imported ZIP — BLOCKED.** The ZIP contains one anonymized, cleaned combined master (`all_cleaned_data_anonymized.csv`, 43 columns, with `user_id`), not the original participant CSVs. `02_DATA_CLEANING/scripts/final_clean.py` explicitly searches `02_DATA_CLEANING/data/raw/*.csv`, expects one participant per CSV, and the raw folder contains no CSV files. The current cleaner also writes to its fixed `data/final clean` and `data/final combine` paths. I did not run it against unsuitable combined data or alter those paths/data.
- **Idle reconstruction and synthetic generation — VERIFIED on the existing cleaned candidate.** The input was `03_SYNTHETIC_TREMOR_GENERATION/data/all_participants_cleaned.csv` (555,321 rows × 37 columns, 66 participants; SHA-256 `85ba3ac2ed09fa0a6d6d68fb702dbc97b55a5b1cdf9469334e5520f778923c86`). This candidate's core observations were previously cross-matched against the imported master; this was not a cleaner rerun from original recordings.
- **Window generation from this fresh full-size output — BLOCKED by runtime.** Windowing started on the full generated `train_combined.csv` and `test_combined.csv` in a temporary directory, ran for over ten minutes without returning progress or its completion summary, and was interrupted. No fresh full-run window counts, class distribution, or output files are claimed. Existing feature tables were inspected separately below.

### Rows, labels, and Boolean drag evidence

Source labels and rows in the 555,321-row cleaned candidate: `fast` 117,589; `normal` 105,700; `slow` 104,661; `target_selection` 83,249; `drag` 69,522; `precision` 27,947; `click` 24,069; `double_click` 20,140; `idle` 2,444. Approved four-class counts before idle reconstruction: Navigation 327,950; Clicking 155,405; Dragging 69,522; Idle 2,444.

The complete generation stage finished with exit code 0. Idle reconstruction retained all 555,321 input rows unchanged and in original order, added 154,528 stationary idle rows, and produced 709,849 rows × 37 columns. Idle then had 156,972 rows; applying the approved mapping gives Navigation 327,950, Clicking 155,405, Dragging 69,522, Idle 156,972. The parser emitted no dtype warning in the completed generation stage. Drag counts changed exactly as intended: input True 105,251 / False 450,070 / missing 0; idle-expanded output True 105,251 / False 450,070 / missing 154,528. The expanded idle-stage table had zero exact duplicate full rows.

The synthetic-generation split was 53 train / 13 test participants, with 567,853 train-source rows and 141,996 test-source rows before the test clean/tremor paired renderings. The generated outputs contained 567,853 train rows and 283,992 test rows. Pipeline validation confirmed train/test participants disjoint and no trial assigned to both. The source file SHA-256 was checked again after the attempted pipeline run and was unchanged.

The pipeline's duplicate counter is based on `(participant_id, session_id, trial_id, elapsed_sec, tremor_status)`, not full-row equality. The source has zero exact full-row duplicates, but 2,766 excess rows sharing the participant/session/trial/time key. These are simultaneous events, predominantly `press` and `double_click`. Reapplying the exact participant split yields 2,213 repeated-key excess rows in the train source and 553 in the test source; test A/B clean/tremor pairings report 1,106 (2 × 553). This matches pre-existing tied timestamps and paired renderings; it is not evidence of newly created identical event rows. The idle-expanded table's exact duplicate count is independently zero.

## Fresh condition-separated window generation — 2026-12-13

The optimized window generator completed against the fresh 709,849-row idle-expanded pipeline output. It wrote new files under `05_ML_MODELS/data/windows/window_generation_20261213T090609Z/windows_condition_separated/`; prior feature files and models were not overwritten. The accompanying `generation_manifest_condition_separated.json` records input/output hashes, the feature schema and hash, split seed and participant assignments, configuration, timings, counts, and leakage checks. Expanded event-window CSVs were omitted to avoid a large diagnostic export; ML features and window indexes were written.

| Split | Windows | Participants | Tremor status 0 / 1 | Navigation | Clicking | Dragging | Idle | Missing feature cells |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Train | 105,219 | 53 | 32,109 / 73,110 | 45,490 | 35,271 | 12,538 | 11,920 | 13,014 |
| Test | 53,692 | 13 | 26,846 / 26,846 | 22,570 | 17,220 | 6,750 | 7,152 | 8,954 |

Both outputs contain the same ordered 46 features as `05_ML_MODELS/models/feature_columns.json`. Original task labels remain in `original_task`, with all nine labels represented. Window indexes retain participant/session/trial, tremor condition, timestamps, duration, event count, original task, and mapped label. Durations range from 0.2 to approximately 0.5 seconds; starts are spaced at 0.1 seconds within each group. Generation took 214.41 seconds for train and 105.18 seconds for test (322.51 seconds total); the preceding idle/synthetic pipeline took 337.27 seconds. Peak memory was not measured.

Participant, participant/session, participant/session/trial, and full window identity intersections between splits were all zero. Windows were grouped independently by participant/session/trial/tremor condition; overlapping windows therefore did not cross split or group boundaries. There were 27 identical 46-feature summary vectors across splits; these are feature collisions, while window identity and participant/trial keys remain disjoint. They are not evidence that the same source window crossed the split.

Profiling located the performance cost in repeated per-window DataFrame/Series construction and repeated numeric coercion, plus per-window expanded event output. An equivalent 4,000-event fixture took 6.536 seconds in the previous implementation and 0.643 seconds in the array-based hot path (10.17× faster). Full fresh generation now finished successfully. The first full window output combined clean/tremor test renderings; it is retained as historical and superseded by the condition-separated output above.

This completed feature generation does not establish raw-data provenance or model training provenance. Cleaning the supplied combined archive with the original per-participant cleaner remains blocked; model retraining/evaluation was not performed.

### Window-level leakage check on available historical feature tables

These are the existing, previously inventoried feature CSVs, not outputs from the interrupted fresh full-size windowing run:

| Split | Windows | Participants | Label counts (stored lowercase) |
| --- | ---: | ---: | --- |
| Train | 103,778 | 53 | navigation 45,490; clicking 35,271; dragging 12,538; idle 10,479 |
| Test | 28,404 | 13 | navigation 11,287; clicking 10,631; dragging 3,461; idle 3,025 |

Both feature tables have 56 columns: the same 46 numeric features plus label, original task, participant/session/trial and window metadata. Feature order matches `feature_columns.json`. Both retain all nine original task labels in `original_task`. Every inspected window has a 0.5-second duration (floating-point representation tolerance); current configuration is 500 ms length, 100 ms stride, minimum 5 events, minimum duration 200 ms. The windows overlap 400 ms within a trial.

Observed leakage checks on those tables: participant intersection **0**; `(participant_id, session_id)` intersection **0**; identical 46-feature vectors in both splits **0**; vectors still identical after rounding every feature to 6 decimal places **0**. IDs and labels were excluded from the feature-vector comparison. Participant split occurs before windowing, and windowing processes separate train/test files, grouping by participant/session/trial; therefore overlapping windows do not cross the generated split boundary. The current full-size feature-generation run itself remains unverified because it did not finish.

### Model provenance and artifact identity

All four artifacts load in the pinned ML environment and expose 46 features matching `feature_columns.json`. Their classes are lowercase internal strings corresponding to the four approved display names. The stored training metadata records 46 features, class names, NumPy 2.4.6 and scikit-learn 1.6.1, but does not record dataset hashes, split identity, source revision, training date, or a per-model run manifest. No sibling `run_manifest.json` was found. File modification times are not treated as training dates.

| Model | Artifact size | SHA-256 | Stored pipeline / estimator settings |
| --- | ---: | --- | --- |
| KNN | 39,023,248 bytes | `3f66f4e4cd978a65212959e1c76d8ebbd2f020dd8c65da98f66ff3d56407a316` | Median imputer → KNN; 5 neighbors, uniform weights, Minkowski distance. No model random seed. |
| Logistic Regression | 4,281 bytes | `b8658d8a50b06ce79dab797e715d3e6067dee93d51140f39d4db19bb179fc06b` | Median imputer → logistic regression; C=1, lbfgs, max_iter=1000, class_weight=balanced, random_state=42. |
| Random Forest | 219,421,010 bytes | `493efeb421e786e3c6900f6aebcf25e0c971a0ec3e12f2e5754a2a03b07ad377` | Median imputer → RF; 300 trees, unlimited depth, min split 2, min leaf 1, balanced_subsample, random_state=42. |
| SVM | 5,621 bytes | `30148f432d990688ee2be892ef3a7dbe2523667b53ddfe44d1afb69090e87890` | Median imputer → StandardScaler → LinearSVC; C=0.5, balanced, max_iter=5000, random_state=42. |

The current trainer source contains these settings, a median-imputation pipeline, and an explicit participant-overlap check, but that does **not** establish that these artifacts were produced by this script or from these feature files. The estimator parameter matches are partial compatibility evidence only. Historical screenshot metrics remain separate and unlinked: RF accuracy 0.9418 / macro F1 0.9310; KNN 0.8006 / 0.7361; Logistic Regression 0.9280 / 0.9116; SVM 0.9041 / 0.8546. The screenshot test supports match the existing 28,404-row test table, but neither screenshots nor artifacts identify the run inputs.

### Evaluation readiness

**A fresh diagnostic four-class evaluation has now completed** on the corrected canonical test path. See the 2026-12-14 path-correction section below. Trusted artifact-to-training-run provenance, exact historical input identity, and production approval remain blocked because the supplied models have no trusted run manifests. No retraining was done.

No further evaluation is required to reproduce the diagnostic metrics reported below. To establish artifact provenance, retain authentic records tying each artifact hash to its training CSV hash, code revision, split, seed, preprocessing fit boundary, parameters and evaluation output. Do not retrain unless separately approved. Resolve dataset source/consent lineage and redistribution policy before production use; historical five-class exports remain unchanged.

## Independent verification of condition-separated run — 2026-12-14

The existing run was verified in place; the expensive pipeline was not rerun. Using `generation_manifest_condition_separated.json`, SHA-256 and file-size checks passed for the cleaned source, idle-expanded output, participant split, train/test pipeline CSVs, feature schema, and all eight window feature/index CSVs. The ordered 46-feature list, schema-file hash, and participant assignments matched. The generated source was 709,849 rows; the window tables contain 105,219 train windows across 53 participants and 53,692 test windows across 13 participants. Train/test participant and participant/session/trial intersections were zero. Each output contains all four approved labels and retains original task and tremor condition in its index. Durations are 200–approximately 500 ms, with the recorded 500 ms nominal window and 100 ms stride. The previous 28,404-row test table used for existing-artifact evaluation is a different dataset file and must not be conflated with this fresh 53,692-window test output.

**Source/cleaning status remains BLOCKED:** `02_DATA_CLEANING/data/raw/` contains no participant CSVs. The supplied archive contains an anonymized cleaned/combined master rather than the cleaner's expected original participant files. No cleaner rerun or raw-source provenance claim is made.

## Shared ML schema and model identity addendum — 2026-12-14

The 46-feature order, approved title-case labels, source-task mapping and window settings are now represented in `05_ML_MODELS/models/ml_schema.json`. The schema loader verifies the SHA-256 of the referenced feature list (`e32473b077d5da4967593098503e23c211ee485e61369b09bf9c0ccb825eee94`); feature and label contract versions are both `1.0.0`. Existing feature formulas and original `task` values were not changed.

The four local model identities were rechecked by file size and SHA-256: KNN 39,023,248 bytes (`3f66f4e4…07a316`), Logistic Regression 4,281 bytes (`b8658d8a…9fc06b`), Random Forest 219,421,010 bytes (`493efeb4…ad377`), and SVM 5,621 bytes (`30148f43…e87890`). None has a sibling `run_manifest.json`. These checksums identify current bytes; they do not establish model provenance or approve deserialization. The shared inference service rejects these binaries until trusted manifests and approvals are supplied.

A non-destructive Random Forest `joblib` compression candidate was created only inside a temporary directory, using 2,000 rows from the existing condition-separated test features. The candidate was 57,671,565 bytes (26.28% of the 219,421,010-byte original) and yielded identical hard predictions on those rows. Original and candidate load times were 3.314 s and 0.873 s; compressed save took 2.699 s; original prediction took 0.076 s for 2,000 rows on this Windows host. The temporary candidate was not retained. This subset check is not a full evaluation, provenance verification, or approval to replace the original model.

One diagnostic load/predict pass over 2,000 rows of the existing condition-separated test features measured: Random Forest 1.361 s load / 0.062 s prediction; KNN 0.040 s / 0.417 s; Logistic Regression 0.003 s / 0.003 s; SVM 0.001 s / 0.003 s. These are single-run workstation timings (not a benchmark or latency guarantee); all four produced the approved four labels, serialized lowercase internally. The rows were used for timing, not to report fresh accuracy metrics. The new application inference service still rejects these artifacts without trusted manifests.

## Dataset provenance and exact-path follow-up — 2026-12-14

The supplied `[local path removed] data.zip` was inspected without extraction or modification: 66 CSV members, 555,321 rows total, a consistent 25-column collector-like schema, and safe archive paths. Its aggregate core field distributions agree with the local cleaned candidate for session/trial/task/action/event/button/drag/coordinates/screen/target values, but timestamp and elapsed-time distributions differ (59,971 and 91,913 unmatched marginal occurrences). Exact 14-field row-multiset reconciliation fails. This makes the archive relevant source-shaped evidence, not a verified exact reconstruction of the cleaned candidate. No participant identifiers are recorded here.

This preceding 2026-12-14 note used the wrong singular path spelling and is superseded by the corrected verification below. The canonical files are in plural `05_ML_MODELS/data/windows/`; both were evaluated diagnostically. Do not mistake those results for provenance-verified model-run metrics.

The four local model byte sizes and hashes were rechecked and match the values recorded above; all four still lack adjacent `run_manifest.json`. Historical interface checks establish 46-feature/four-class compatibility only, not dataset or training provenance. The inference manifest gate remains unchanged. See `docs/DATA_COLLECTION_AND_PROVENANCE.md` for collection, consent, archive and model details.

Owner-reported history/consent is now recorded accurately: website participation, individual-file email transfer then combination, verbal permission reportedly obtained, no written checkbox/statement, research/training intended, and exact wording/model redistribution scope undocumented. No email records were inspected. The archive contents were not extracted. No dataset, model, source implementation, label mapping, or feature schema was changed.

## Corrected canonical paths and diagnostic ML evaluation — 2026-12-14

The project owner corrected the earlier path typo. The canonical pair is under plural `05_ML_MODELS/data/windows/`; the prior “files absent” conclusion based on singular `data/window/` is superseded. Both files were re-read and hashed, their exact feature order was checked against `models/feature_columns.json`, and the four existing model artifacts were evaluated on the exact test CSV in the pinned ML environment. No dataset, model, schema, or production inference rule was changed. Full results and leakage evidence are recorded below.

### Dataset schema, labels and leakage checks

| Split | Bytes | SHA-256 | Rows × columns | Participants | Participant/session pairs | Participant/session/trial groups | Class counts (approved names; CSV stores lowercase) |
|---|---:|---|---:|---:|---:|---:|---|
| Train | 73,052,264 | `0cd945372e428b6c98981d8948cce13fa23890fb4f4e9e2554d7d085aea33ab2` | 103,778 × 56 | 53 | 53 | 464 | Navigation 45,490; Clicking 35,271; Dragging 12,538; Idle 10,479 |
| Test | 19,978,061 | `6f275b3774ccca1a479925dae8387587b5aec4b10c1fa28421340e602a4e30b6` | 28,404 × 56 | 13 | 13 | 116 | Navigation 11,287; Clicking 10,631; Dragging 3,461; Idle 3,025 |

Both CSVs have an identical ordered 56-column layout: metadata/identity fields plus the exact ordered 46 features in `05_ML_MODELS/models/feature_columns.json` (SHA-256 `e32473b077d5da4967593098503e23c211ee485e61369b09bf9c0ccb825eee94`).

Exact model feature order (46):

```text
window_duration_sec
n_events
n_move_events
n_press_events
n_release_events
n_double_click_events
velocity_mean
velocity_std
velocity_median
velocity_p10
velocity_p90
velocity_max
vx_mean
vx_std
vy_mean
vy_std
dx_mean
dx_std
dy_mean
dy_std
acceleration_mean
acceleration_std
acceleration_median
acceleration_p90
acceleration_max
direction_change_mean
direction_change_std
direction_change_median
direction_change_p90
path_length
net_displacement
path_straightness
pause_ratio
x_std
y_std
x_range
y_range
held_fraction
held_at_start
held_at_end
n_button_changes
hold_duration_end
time_since_press_end
time_since_release_end
path_while_held
held_move_ratio
``` All 46 features are numeric (40 float64, 6 int64). The non-feature columns include `window_id`, `split`, participant/session/trial identifiers, `original_task`, `label`, `tremor_status`, and window bounds. Train labels are exactly four lowercase values and map case-insensitively to the approved `Navigation`, `Clicking`, `Dragging`, `Idle`; test contains the same four. All nine original task labels are preserved.

Missing cells: train 11,980, test 2,840; all are `path_straightness`. Infinite feature values: zero in each split. No rows have a missing label or identity field. Full-row duplicates: zero; duplicate window IDs: zero; repeated participant/session/trial/condition/time/task/label window identities: zero. Cross-split intersections: zero participants, zero participant/session pairs, zero participant/session/trial groups, zero window IDs, and zero identical 46-feature vectors. The bare integer `session_id` appears in both splits (it is reused per participant); the meaningful participant/session key is disjoint. Source-file names are not present, so exact source-file overlap could not be checked independently; participant/session/trial is the available source-group proxy and is disjoint.

Train includes both conditions (tremor_status 0: 31,739; 1: 72,039); test contains only condition 0 (28,404). This is a condition-distribution difference and limits conclusions about tremor-condition robustness; it is not evidence by itself of train/test record leakage. No direct target, original-task, identity, split, tremor-status, or window-bound field appears among the 46 features. This static schema check does not prove absence of every indirect/statistical leak. Preprocessing-leakage history cannot be proved from these CSVs and saved models alone; see model provenance below.

### Isolated diagnostic evaluation — no retraining

The four existing Joblib pipelines loaded under Python 3.12, NumPy 2.4.6, scikit-learn 1.6.1, and Joblib 1.6.0. Each expects the exact 46-feature order and has four legacy lowercase classes. Evaluation used all 28,404 rows, selected features in the central schema order, called each stored pipeline's `predict` (including its fitted imputer/scaler), and normalized output label casing only in memory. No rows were dropped; no prediction warnings occurred. Metrics are **DIAGNOSTIC**, not verified training-run metrics, because no trusted run manifests or historical input hashes link these binaries to this data.

| Model | Accuracy | Balanced accuracy | Macro precision | Macro recall | Macro F1 | Weighted F1 | Dragging recall |
|---|---:|---:|---:|---:|---:|---:|---:|
| Random Forest | 0.941804 | 0.915353 | 0.954650 | 0.915353 | 0.931007 | 0.939962 | 0.726669 |
| KNN | 0.800591 | 0.732922 | 0.763248 | 0.732922 | 0.736052 | 0.782182 | 0.221323 |
| Logistic Regression | 0.928003 | 0.893750 | 0.942499 | 0.893750 | 0.911564 | 0.924873 | 0.652124 |
| SVM | 0.904063 | 0.835367 | 0.933134 | 0.835367 | 0.854601 | 0.891251 | 0.402196 |

Per-class precision / recall / F1 (support is identical for all models): Navigation 11,287; Clicking 10,631; Dragging 3,461; Idle 3,025.

| Model | Class | Precision | Recall | F1 |
|---|---|---:|---:|---:|
| Random Forest | Navigation | 0.935301 | 0.979800 | 0.957033 |
|  | Clicking | 0.929926 | 0.954943 | 0.942268 |
|  | Dragging | 0.953374 | 0.726669 | 0.824725 |
|  | Idle | 1.000000 | 1.000000 | 1.000000 |
| KNN | Navigation | 0.782702 | 0.968548 | 0.865764 |
|  | Clicking | 0.829547 | 0.759007 | 0.792710 |
|  | Dragging | 0.441753 | 0.221323 | 0.294899 |
|  | Idle | 0.998992 | 0.982810 | 0.990835 |
| Logistic Regression | Navigation | 0.928517 | 0.967839 | 0.947770 |
|  | Clicking | 0.906518 | 0.955037 | 0.930145 |
|  | Dragging | 0.934963 | 0.652124 | 0.768340 |
|  | Idle | 1.000000 | 1.000000 | 1.000000 |
| SVM | Navigation | 0.903236 | 0.984141 | 0.941955 |
|  | Clicking | 0.874516 | 0.955131 | 0.913047 |
|  | Dragging | 0.962656 | 0.402196 | 0.567353 |
|  | Idle | 0.992129 | 1.000000 | 0.996049 |

Confusion matrices use rows=actual and columns=predicted in the order **Navigation, Clicking, Dragging, Idle**:

- Random Forest: `[[11059, 140, 88, 0], [444, 10152, 35, 0], [321, 625, 2515, 0], [0, 0, 0, 3025]]`
- KNN: `[[10932, 273, 81, 1], [1686, 8069, 875, 1], [1341, 1353, 766, 1], [8, 32, 12, 2973]]`
- Logistic Regression: `[[10924, 261, 102, 0], [423, 10153, 55, 0], [418, 786, 2257, 0], [0, 0, 0, 3025]]`
- SVM: `[[11108, 160, 19, 0], [442, 10154, 35, 0], [748, 1297, 1392, 24], [0, 0, 0, 3025]]`

The model SHA-256 values and byte sizes are unchanged from the preceding table in this document. The test hash above binds these diagnostic results to the present test bytes, not to the artifacts' training history.

### Training provenance and interpretation

A sibling `run_manifest.json` is absent for all four artifacts. The historical notebook currently reads `05_ML_MODELS/data/processed/{train,test}_ml_features.csv`, not the canonical `data/windows/` pair; current files at the notebook paths are 47-column/five-class. The notebook output reports 56 columns/four classes, has no input hashes/split manifest/run date, and does not export the inspected artifacts. The artifact preprocessors' median statistics agree with medians of the current training features within floating-point precision across all 46 features. This is useful compatibility evidence, but does not prove the classifiers were fitted on these exact rows or that test rows were excluded when fitting all pipeline steps. Training-data identity, split seed/run, source revision, and preprocessing fit boundary remain **PARTIALLY VERIFIED / UNVERIFIED**. The production inference service still rejects these artifacts until genuinely verified manifests exist.

These scores reproduce the supplied screenshot values at their displayed precision. Separate saved five-class result CSVs/confusion images remain historical and untouched; no five-class metric is presented as a current four-class result.
## Dataset generation and model provenance reconciliation — 2026-12-14

This investigation is read-only for datasets and models. It does not rerun the pipeline or the already completed diagnostic model evaluation.

### Dataset versions and integrity

| Version / files | Train rows / participants / bytes / SHA-256 | Test rows / participants / bytes / SHA-256 | Recorded meaning |
|---|---|---|---|
| Owner-designated root pair: `05_ML_MODELS/data/windows/{train,test}_ml_features.csv` | 103,778 / 53 / 73,052,264 / `0cd945372e428b6c98981d8948cce13fa23890fb4f4e9e2554d7d085aea33ab2` | 28,404 / 13 / 19,978,061 / `6f275b3774ccca1a479925dae8387587b5aec4b10c1fa28421340e602a4e30b6` | Used for the four existing-model diagnostic results and screenshot-support match. No pair-level generation manifest exists. Test file tracked from `d87e046` (2026-12-12); train file is ignored/untracked. |
| First output inside `window_generation_20261213T090609Z/windows/` | 105,219 / 53 / 73,644,587 / `6fb28f4dabcd1ec12df47d642f209e70f13667c5b5c03b1aa93ca6ee71dcb8ed` | 28,955 / 13 / 20,217,490 / `1db28b1d76adbe807ce85cc3cfdf33911b4313550449056c84c5dd99b8f58405` | Intermediate output from the 2026-12-13 generation. Test file is the clean test output only (`tremor_status=0`). |
| Corrected output inside `window_generation_20261213T090609Z/windows_condition_separated/` | 105,219 / 53 / 74,065,463 / `38433060f55b48def0f2ed0c7f50b14e0cc701416a48b40ad2840ac65722de98` | 53,692 / 13 / 36,433,626 / `340eccdb7e9eb7fdd24ea28f394cb7d3e43c87193246adc60ff578d6f1f0f921` | Latest full-size condition-separated output; manifest says it supersedes the sibling intermediate output. It does not state that it replaces the owner-designated root pair. |

All six files use the same 46 feature names/order, feature-list SHA-256 `e32473b077d5da4967593098503e23c211ee485e61369b09bf9c0ccb825eee94`, and four-class mapping. The two generation manifests both specify 500 ms windows, 100 ms stride, minimum 5 events, minimum 200 ms duration, seconds, and the same participant-level 53/13 assignment (seed 42; exact participant sets match). The root files have no generation manifest, so their exact configuration cannot be independently bound; their observed window metadata is consistent with that configuration.

Classes by version:

| Version | Train: Navigation / Clicking / Dragging / Idle | Test: Navigation / Clicking / Dragging / Idle | Test condition |
|---|---|---|---|
| Root pair | 45,490 / 35,271 / 12,538 / 10,479 | 11,287 / 10,631 / 3,461 / 3,025 | 28,404 clean (`0`) |
| Intermediate output | 45,490 / 35,271 / 12,538 / 11,920 | 11,287 / 10,631 / 3,461 / 3,576 | 28,955 clean (`0`) |
| Condition-separated output | 45,490 / 35,271 / 12,538 / 11,920 | 22,570 / 17,220 / 6,750 / 7,152 | 26,846 clean (`0`) + 26,846 tremor (`1`), balanced by condition |

### What the record comparisons establish

- The root training CSV's 103,778 `window_id`s and root test CSV's 28,404 `window_id`s all occur in the corresponding intermediate generated files. The intermediate files add 1,441 training Idle windows and 551 test Idle windows; non-Idle class counts are unchanged. The exact reason the root pair contains fewer Idle windows is not recorded in a root-pair manifest.
- Matching IDs do **not** mean the feature rows are equal. Compared on matching window IDs, 10,824 root training rows differ in at least one of the 46 numeric features (48,678 feature cells); 3,233 root test rows differ (16,374 cells). The root files and intermediate output have the same ordered feature schema, but not identical numeric content. The reason is unresolved because the root training file has no generation record, and the root test's commit does not bind it to input data or a clean code revision.
- The condition-separated training output matches the intermediate training output on all 105,219 window-keyed feature rows. For test, the intermediate clean output has 28,955 rows. The corrected output retains 26,846 paired clean windows and 26,846 tremor windows with matching participant/session/trial/task/time keys. Pairing excludes 2,109 unpaired non-Idle clean windows (2 Navigation, 2,021 Clicking, 86 Dragging); the 551 Idle windows absent from the root but present in the intermediate output remain in the paired clean set. This explains the corrected test total of 53,692: paired clean/tremor conditions, not a doubled copy of all 28,955 intermediate test rows.
- The 26,846 common test clean metadata keys between the intermediate and corrected output have different `window_id`s and different feature values; `n_events` also differs for every such key. Thus condition pairing/filtering explains the counts, but does not explain the full feature-value change. The source/version responsible for the change is not established.
- Both generation manifests name Git HEAD `0b18d35531c0ffd7f06442b46c92d64d6b3f7ae4` while recording `working_tree_dirty: true`; they record different `windowing.py` hashes for the intermediate and corrected runs. The exact dirty source snapshots are not committed in the run folder. Git history shows the root test CSV entered at `d87e046`, before the 2026-12-13 generation. The root training file is ignored and has no Git history. These facts establish that the root pair is not the latest generated output and prevent full source-level reproducibility of the old/current pair.

### Intended canonical status

The project owner previously designated the root `data/windows/train_ml_features.csv` and `test_ml_features.csv` pair as the canonical paths for existing-model evaluation; this remains the reference for the reported 28,404-row diagnostic metrics and screenshot comparison. The later condition-separated files are the newest manifest-backed generated output and are the only current files that include both clean and tremor test conditions. No instruction or manifest explicitly promotes them over the root pair for future model training/evaluation. Preserve both versions; do not replace the root pair. For any future evaluation, state which version is being evaluated and do not transfer the current model metrics to the 53,692-row test set.

### Existing models and dataset linkage

All four artifacts have no sibling trusted `run_manifest.json`. The historical notebook reads `05_ML_MODELS/data/processed/{train,test}_ml_features.csv`; the present files at those paths are 47-column/five-class, while the saved notebook output is 56-column/four-class and matches the root pair's counts/supports. It has no input hashes, split manifest, or model export call. The current trainer source can write manifests but no such manifest ties these artifacts to it. No evaluation output or model run in the 2026-12-13 generation directory links any artifact to that newer generation.

For each of RF, KNN, Logistic Regression, and SVM, the saved imputer medians match the root training CSV's feature medians across all 46 columns within `1e-12` tolerance, but match only 18/46 medians from the newer generated training CSV. This is evidence that the stored preprocessing is more consistent with the root training table; median matches alone do not prove the classifier fit used that exact file, that test data were excluded, or that the screenshot run exported these particular artifact bytes. Per-model artifact hashes and sizes remain in the preceding artifact table. The existing diagnostic evaluation applies only to the root test hash; the newer test set has no associated model evaluation.

### Missing `path_straightness`

`common/windowing.py` computes `path_length` as the sum of step distances and `net_displacement` from summed dx/dy. It sets `path_straightness = net_displacement / path_length` only when path length is finite and positive; otherwise it returns NaN. In the root data every missing `path_straightness` row has `path_length == 0`: train 11,980 missing (9,904 Idle and 2,076 Clicking), test 2,840 missing (all Idle). 11,955 of the training rows have zero move events; the other 25 record move events but still have zero path length. The test missing rows have 42–102 events each and 200–500 ms duration, so this is a zero-distance/stationary trajectory case, not simply a short or under-event window.

All four stored estimators are pipelines with a median `SimpleImputer`; SVM applies `StandardScaler` afterward. At prediction the full pipeline transforms the input, and the completed root-test diagnostic prediction produced no warnings and dropped no rows. The stored imputer medians match the root training feature medians and differ from test medians. This supports train-derived imputation. However, since the artifacts lack trusted run manifests and exact input lineage, training-only fit cannot be independently proven; preprocessing leakage in the historical model build therefore remains possible but is not demonstrated. No feature or imputation behavior was changed.

### Windowing source snapshot reconciliation — 2026-12-14

**Verified source identities:** the intermediate `generation_manifest.json` records `windowing_py_sha256=7b2f91b50ae500725f29193f767e6904c250720f01f80a1f97b249fa4c020e51`, Git HEAD `0b18d35531c0ffd7f06442b46c92d64d6b3f7ae4`, and a dirty worktree. The corrected manifest records `c8081d22222b046964c11508a5355393589ea10a465818518d54cb7414fa2233` with the same HEAD and dirty flag. A scan of reachable and unreachable Git blobs, including CRLF-normalized content, did not recover the intermediate hash. No intermediate source snapshot is present beside its outputs. Do not claim the exact intermediate implementation is reproducible.

The corrected source hash is recoverable: `05_ML_MODELS/common/windowing.py` at commit `5e2c30d` has LF SHA-256 `6baea52ee3935ee3db376efb0788b69f9dc8f3946e681adebb9873eaedd5e67e`; converting its line endings to CRLF yields the manifest hash `c8081d22222b046964c11508a5355393589ea10a465818518d54cb7414fa2233`. The manifest's recorded Git HEAD is still `0b18...` and dirty, so the hash—not the HEAD—is the source identity for that run. For context only, the committed `0b18...` source has LF SHA-256 `d333bd7f269ff18c6cd18584988de74361128298ab955157901887db4334c50a`; it is not the unrecovered intermediate snapshot.

**Verified differences between the recoverable `0b18...` baseline and corrected `5e2c30d` source (not an exact intermediate-to-corrected diff):** timestamp units changed from inferred-by-median-positive-sample-interval to an explicit seconds/milliseconds argument, and the corrected code rejects any nonnumeric/nonfinite timestamp. Window bounds retain the same `np.arange` starts and inclusive-start/exclusive-end rule; the corrected version uses `searchsorted` slices in place of per-window Boolean masks. The 5-event and 200 ms actual-span filters are retained. The corrected source adds a condition column (`tremor_status` or `tremor_applied`) to the participant/session/trial grouping when present; the `0b18...` baseline grouped only by `TRIAL_KEYS`. Feature extraction changes from a DataFrame function per window to prepared arrays, but the named formulas reviewed—including path length, net displacement, and zero-path `path_straightness=NaN`—are retained in the source comparison. Since the intermediate source bytes are missing, these code changes identify plausible causes, not a definitive complete historical diff. No equivalence test was run in this read-only investigation.

**Feature drift and condition pairing:** root versus intermediate feature values differ for 10,824 train and 3,233 test matching IDs, but the root generation source/input record is absent, so those differences cannot be assigned to a specific implementation, input, or filter. Intermediate versus corrected train feature rows match exactly. In test, all 26,846 paired metadata keys have different `n_events` between intermediate clean and corrected clean. The corrected source's explicit condition grouping explains why combined clean/tremor rows no longer share a logical trial window; this is consistent with the observed event-count and feature changes. The intermediate source hash is unavailable, so attribution to its exact code remains PARTIALLY VERIFIED, rather than a claim that every feature change has one known cause. The corrected manifest pairs exactly 26,846 clean and 26,846 tremor records by participant/session/trial/task/time metadata; 2,109 intermediate clean records without tremor partners are excluded (2 Navigation, 2,021 Clicking, 86 Dragging). The 551 extra Idle windows relative to root remain in the paired clean half.

**Idle-count explanation:** verified output comparison shows intermediate and corrected runs both contain 11,920 train Idle and 3,576 clean test Idle, versus root 10,479 and 3,025. The differences are exactly +1,441 train and +551 test Idle, with non-Idle counts unchanged. Neither a root generation manifest/source hash nor a documented root idle-generation result was found; why those root Idle windows were omitted is unresolved. The corrected pairing filter does not remove those 551 Idle windows.

**Reproduction limits and future manifest fields:** the generated manifests contain input hashes/row counts, feature-order hash, window/split configuration, assignments, class counts, output hashes, timestamp, and some Git state. They are not fully self-sufficient: the dirty worktree snapshots are not retained, and the manifests do not fully identify all executable dependencies/arguments and exact source tree state. Future runs should record immutable hashes for every source/input file (including idle-generation and split scripts), a source archive or clean commit plus dirty diff, repository commit and dirty-file list, exact command/arguments and environment/package versions, all input file paths/sizes/row counts/hashes, timestamp and grouping/filter rules, feature schema bytes/hash, split algorithm/seed and assignments, generation time/timezone, per-output size/row count/hash, and paired-window keys/filter counts. These are recommendations; no data or source was changed or regenerated for this reconciliation.
## End-to-end lineage verification addendum — 2026-12-14

The owner-provided order `raw data.zip` → imported combined ZIP → anonymized combined CSV → idle-filled CSV → `final/train_combined.csv` / `test_combined.csv` → `data/final/windows` features is an intended sequence, not proof of execution. Current file hashes, row counts, source behavior, and link statuses are documented in [DATA_COLLECTION_AND_PROVENANCE.md](DATA_COLLECTION_AND_PROVENANCE.md).

Key independently checked identities: the main CSV inside `combined data (2).zip` is byte-identical to `all_cleaned_data_anonymized.csv` (SHA-256 `d28fb15ecce6cdee3b3a80b11967a5ee15cd2be67985a036f9ec11eafcf10865`, 555,321 × 43). The two idle-filled copies are byte-identical (SHA-256 `eec678e5e9a798ea3a29ff6f7864b309d96a2dd7e8c329fa0f4b47bd5e33bd22`, 691,165 × 37). The named feature pair is byte-identical to the older root pair (train `0cd945372e428b6c98981d8948cce13fa23890fb4f4e9e2554d7d085aea33ab2`, 103,778 rows; test `6f275b3774ccca1a479925dae8387587b5aec4b10c1fa28421340e602a4e30b6`, 28,404 rows). These identities do not prove the intervening transformations.

Raw ZIP → combined ZIP is **BLOCKED**: both total 555,321 rows, but the schemas differ, the strict row multiset has no matches, participant IDs have no direct overlap, and relaxed signatures leave unmatched records and timestamp discrepancies. Combined ZIP main CSV → standalone CSV is **VERIFIED** as an exact copy only. Anonymized CSV → idle-filled CSV is **BLOCKED** because the 43-column import does not meet the idle script’s 37-column input contract, there is no run manifest, and source-to-output records are not exactly reconciled. Idle-filled → train/test is **PARTIALLY VERIFIED**: split/component composition and participant separation are supported, but full record accounting is incomplete and these outputs differ from the newer manifest-backed generation. Train/test → features is **PARTIALLY VERIFIED**: feature/index integrity and schema/config properties were checked, but no generation manifest binds the feature pair to these inputs.

The latest manifest-backed generation remains a distinct 709,849-row idle input and 567,853/283,992-row split output pair; it must not be conflated with the named 691,165-row input and 554,320/273,690-row files. The root pair remains an owner-designated diagnostic reference only; neither it nor the corrected condition-separated pair was promoted. No raw data was extracted or changed during this read-only assessment.


## Local corrected-generation experimental training — 2026-12-15

This addendum records the completed local experiment on the integrity-verified, condition-separated candidate. It does not promote the candidate to canonical status and does not resolve upstream raw-to-clean provenance.
It supersedes earlier entries in this manifest that said the corrected generation had not yet been evaluated; those entries remain historical statements from their respective audit dates.

- Generation: `05_ML_MODELS/data/windows/window_generation_corrected_20261215T161742Z/`
- Generation manifest SHA-256: `8ec4c2c62d7602e8f240d83b94025deb3ebbb39bd4c0b7cb988f8a9564aba14e`
- Training input SHA-256: `014321da185277c9d9dc8266a10fca689f43bfb6353e2ab27c520bf0e7e1f0a7`
- Testing input SHA-256: `98f2cd218ad5395cb7d551086f2efcea2ba72ae63141142cec4aedf2b2731127`
- Training features SHA-256: `d5b668a7ea6a81858fbcf0fb6ddce4f1524514c223113f4fa5675d7a0400027f`
- Clean test features SHA-256: `915659df17399f6e5f501301b367a628c3976051e7e29dd1514a51d15d8ee188`
- Tremor test features SHA-256: `43d923a4fc4b6b7bd4f312f73d1b68b602a779569f812b5316e78b5a9803d6e9`
- Combined test features SHA-256: `15412f788553a9a36816420eec817d9149a8584f84874ea6ac3254f5cbde8998`
- Feature schema SHA-256: `e32473b077d5da4967593098503e23c211ee485e61369b09bf9c0ccb825eee94`

Validation was rerun against actual files: all 16 generation input/output hashes matched; train has 103,991 windows/53 participants and test has 52,754 windows/13 participants. The clean and tremor halves each have 26,377 windows, equal per-class counts, zero shared test window IDs, and zero train/test participant overlap. The exact 46-feature order and approved four-class mapping matched. No infinities were found; missing values were only `path_straightness`. The manifest's expanded-event/window validation passed. Dataset integrity is **VERIFIED**; upstream provenance is **UNVERIFIED**.

Run `local_corrected_20261215T175528Z` was trained/evaluated locally on Windows 11, Python 3.12.10, NumPy 2.4.6, pandas 3.1.2, scikit-learn 1.6.1, joblib 1.6.0, matplotlib 3.11.2; eight logical CPUs. Elapsed fit plus evaluation was 114.397 seconds. The source was Git revision `7888ed6b65e15ca5ead710a634d41691ea2f6df1` with a dirty worktree; per-file code and notebook identity hashes are recorded in every model run manifest. No remote push occurred.

Training source identities: `common/training.py` SHA-256 `d970e158c39a0f7ab64ae9045cf63df063cbef5652436f9da0c0e58dc9a44988`; `scripts/train_models.py` SHA-256 `eecf3b31aaba4666947c9af4e3b99359fa5b2104dd16a0bb90c5421b4937f800`; notebook training-source identity (execution outputs normalized away) SHA-256 `b6a675e48ee5b91ec77e294a4bd990acf116628c3b7bc475a73a108e66da99f8`. The executed notebook file SHA-256, including actual outputs/plots, is `7be2d0e1968b2dac3af73b97cd137cf1131375620f7d9f4c93245a849d4abef9`.

| Model | Condition | Accuracy | Balanced accuracy | Macro F1 | Dragging recall |
|---|---|---:|---:|---:|---:|
| Random Forest | Clean | 0.945634 | 0.926751 | 0.938379 | 0.796444 |
| Random Forest | Tremor | 0.947227 | 0.930155 | 0.941070 | 0.812148 |
| Random Forest | Combined | 0.946431 | 0.928453 | 0.939729 | 0.804296 |
| KNN | Clean | 0.856959 | 0.798946 | 0.810139 | 0.407407 |
| KNN | Tremor | 0.853736 | 0.796055 | 0.806512 | 0.403852 |
| KNN | Combined | 0.855347 | 0.797500 | 0.808322 | 0.405630 |
| Logistic Regression | Clean | 0.929370 | 0.911015 | 0.919989 | 0.769778 |
| Logistic Regression | Tremor | 0.930091 | 0.911780 | 0.920766 | 0.769481 |
| Logistic Regression | Combined | 0.929730 | 0.911398 | 0.920377 | 0.769630 |
| SVM | Clean | 0.930546 | 0.908110 | 0.920856 | 0.746667 |
| SVM | Tremor | 0.932024 | 0.909198 | 0.922584 | 0.746963 |
| SVM | Combined | 0.931285 | 0.908654 | 0.921719 | 0.746815 |

The owner's Colab figures remain `EXTERNAL_COLAB_REFERENCE_RESULTS`, not locally reproduced evidence. Their combined metrics are very close to this run (differences are in the machine-readable report); this does not prove identical Colab configuration or provenance. Logistic Regression reached the existing `max_iter=1000` limit and emitted a convergence warning; its configuration was not altered.

Artifacts, preprocessing values, metrics, 15 plots, external-reference values, per-model manifests, and the report are under the ignored local-only directory `05_ML_MODELS/data/training_runs/local_corrected_20261215T175528Z/`. Model artifact SHA-256 values: RF `3c662e82f9cac026230c2ce7ff86c24e8d400b6b29f78a8f465dff18e20885c3`; KNN `8b2b48aeaa302ce8b929ef842dda17f547062cbe834908e4cc865c0ee9a7fe84`; Logistic Regression `ace702510bfcd004afe8b01485f19b8064d44e5bdae03f717972f2289701f2d8`; SVM `78de70372e4debf4b41921f76615df2476ef6bdddb978ebb7daec655f040bdf4`. Independent reload/evaluation reproduced every aggregate metric and confusion matrix exactly. The unchanged inference gate rejected the new RF on `approval_status=UNVERIFIED`, as intended.

Five focused unittest checks passed. The repository's pytest suite could not run: pytest is absent from the ML environment and package installation failed because package-index DNS resolution was unavailable. Full pytest baseline/results therefore remain unverified. The canonical notebook's five standard-Python code cells were executed sequentially in a fresh Python process, and actual metrics and 15 PNG outputs were saved into the notebook; no Jupyter/nbformat package was available to run a kernel.
# Phase 3 generation audit addendum — 2026-12-17

The owner-reported Phase 3 command generated `03_SYNTHETIC_TREMOR_GENERATION/data/runs/run_20261216/` from the Phase 2 combined dataset. The input SHA-256 is `fd12f6bce777a5ef2b11fb3d6d6f570e733cf9ca0dda37a33c7be29dcd406cdc`, identical to the Phase 2 combined output. The manifest binds the input and combined train/test hashes; it reports a dirty worktree and does not hash every source or intermediate output. Primary output details and limitations are in [PHASE_3_SYNTHETIC_GENERATION_AUDIT.md](PHASE_3_SYNTHETIC_GENERATION_AUDIT.md).

The generated tremor rows include out-of-range normalized coordinates in 510 training rows and 160 test rows. Spectral realization was not checked by the generation runner. This generation is therefore not promoted as a validated canonical dataset. Preserve it as historical/experimental evidence pending owner decision and condition-specific validation. No output was regenerated during this audit.

## Phase 5 ML run addendum — 2026-12-17

The actual Phase 4 window files under `05_ML_MODELS/data/windows/actual_final_windows/` were used by the local four-model run at `05_ML_MODELS/runs/actual_final_windows_4model_actualFinalML/`. Input hashes are train `fd8f705748c55ec6e717bcfba5880eef68ed68efe3bd625c2e5dd198624c5b27` and test `0914b69afdaa5aaf49c9faeec5e06ab6365d483c0831f96e4397ec93c6be7527`. The run manifest records zero participant overlap, the 46-feature schema, four classes, aggregate metrics and model artifact hashes. All artifact hashes match. These are experimental results, not approved models: `approval_status` and `provenance_status` remain `UNVERIFIED`, the worktree was dirty, and the Phase 3 coordinate bounds issue above remains unresolved. See [PHASE_5_ML_MODELS_AUDIT.md](PHASE_5_ML_MODELS_AUDIT.md) for full results, condition-specific rescoring of saved predictions, and remaining blockers.
