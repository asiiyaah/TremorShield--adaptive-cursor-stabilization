# Local ML Input Dataset Manifest

Manifest format version: `1.0.0`  
Manifest created: 2026-12-13  
Status: **combined cleaned archive imported locally; source records cross-match the local cleaned candidate; original raw source, consent, and canonical approval remain unverified**

The cleaned CSV is present in this local checkout but ignored by Git. Its size, SHA-256, row/participant/task counts, and schema were rechecked on 2026-12-13 and match the previous workspace record. These facts do not establish source provenance, consent, or approval as canonical. The full candidate generation pipeline completed successfully with 555,321 source rows, 709,849 rows after synthetic idle insertion (154,528 added), and a manifest declaring seconds. The imported archive and local cleaned candidate both parse source `drag` values as Boolean without a warning. The earlier warning is from generated idle rows writing blank `drag` values into that Boolean field before a default-inference reload; see the second audit. The newly supplied archive is an anonymized cleaned combined dataset, not original participant recordings. Its core observation rows match the local cleaned candidate after participant-ID normalization and sorting; this supports data identity but does not establish collection provenance, consent, or the historical transformation chain. The archive was imported under `01_DATA_COLLECTION/data/imported_combined/`, not into the collector/cleaner raw input folder. No one-file-per-participant raw CSVs were supplied. RobustPDX reference files under `04_DATA_VALIDATION/data/robustpdx/` are separate.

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

The following ignored CSVs are present and were inspected on 2026-12-13. They contain four-class labels (stored in lowercase in these historical CSVs) and do not share participant IDs across train/test. The owner has approved the label mapping, but their generating command, input hashes, split manifest, and relationship to this cleaned file are not verified; therefore these are local candidate features, not accepted canonical ML inputs.

| Relative path | Bytes | SHA-256 | Rows | Participants | Label counts |
| --- | ---: | --- | ---: | ---: | --- |
| `05_ML_MODELS/data/windows/train_ml_features.csv` | 73,052,264 | `0cd945372e428b6c98981d8948cce13fa23890fb4f4e9e2554d7d085aea33ab2` | 103,778 | 53 | navigation 45,490; clicking 35,271; dragging 12,538; idle 10,479 |
| `05_ML_MODELS/data/windows/test_ml_features.csv` | 19,978,061 | `6f275b3774ccca1a479925dae8387587b5aec4b10c1fa28421340e602a4e30b6` | 28,404 | 13 | navigation 11,287; clicking 10,631; dragging 3,461; idle 3,025 |

The participant intersection was empty in a direct CSV check. Both files have the same 46 model features plus identity/provenance columns. Existing `data/processed/train_ml_features.csv` and `test_ml_features.csv` are separate historical files with `target_selection` as a fifth label and must not be used as current four-class results.

Do not label these inputs canonical until the source, version/date, consent, cleaning history, generation command/configuration, and participant split manifest are confirmed. Keep raw participant data outside Git unless an approved data policy explicitly permits otherwise.


## Supplied archive import and inspection — 2026-12-13

Source file: `C:\Users\HP\Downloads\combined data (2).zip`. Inspection/import date: 2026-12-13. Owner-selected local destination: `01_DATA_COLLECTION/data/imported_combined/`. The original ZIP was copied without alteration and its three safe, CRC-checked members were extracted. The folder is ignored by the root `.gitignore` so participant behavior data cannot appear as commit-ready changes. No original raw recording files were present inside the archive; the folder name and reports therefore call this an imported combined/cleaned evidence package.

| Supplied / extracted file | Bytes | SHA-256 | Content |
| --- | ---: | --- | --- |
| `combined data (2).zip` | 43,506,107 | `5414f6098504118b7ba3f8eaa047483abf4d16263d187af3d35cd92354d45821` | Valid ZIP; three files; no unsafe paths or duplicate member names |
| `all_cleaned_data_anonymized.csv` | 269,019,967 | `d28fb15ecce6cdee3b3a80b11967a5ee15cd2be67985a036f9ec11eafcf10865` | 555,321 rows × 43 columns; 66 anonymized participants; 9 `task` labels |
| `combined_dataset_audit_anonymized.csv` | 11,631 | `09eec006cf2bcf5ccafd695c63351f5070375b7e63d44403a591b9b077193441` | 66 participant summary rows × 11 columns |
| `combined_dataset_summary_anonymized.txt` | 1,300 | `45b550ec1fa9f60c6b39339667697c89a480fd5657f6dd76f8ebe4acbfeffe33` | Summary states 66 files, 555,321 rows, 43 columns, and no exact duplicate master rows |

The ZIP has no nested directories. It contains no original participant CSVs, notebook, script, model, image, or documentation beyond the summary text. The audit CSV names anonymized `participant_001.csv` through `participant_066.csv` and reports their row/task totals, but those participant files are not included. The summary includes an unverified source path `/home/cer/TREMORSHIELD/data cleaning/data/combined_new/`; this is metadata, not provenance proof.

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

Four unchanged screenshots are recorded with exact hashes and extracted metrics in `SECOND_REPOSITORY_AUDIT.md`. Their test support totals (28,404) and per-class support exactly match the local four-label test table, but the screenshots do not show the input file, split membership, model hash, feature count, or run manifest. They are historical evidence, not reproducible evaluation provenance.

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

The `drag` parser issue is addressed without editing source CSVs: readers explicitly use pandas nullable Boolean, and idle reconstruction writes missing values as nullable missing. Focused round-trip tests confirm True, False, missingness, and row count are preserved without a parser warning. See the finalization addendum in `SECOND_REPOSITORY_AUDIT.md` for evidence limits and remaining gates.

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

**BLOCKED for a reproducible fresh four-class evaluation today.** The mapping is approved, the model trainer and feature contract exist, and the available historical feature files pass disjoint-participant and cross-split vector checks. However, source provenance/consent is unresolved, the full fresh windowing pass did not finish, no generated feature/run hashes are available from that pass, and the supplied models have no training manifests. Do not train or overwrite models as part of this verification.

Before a new evaluation, the project needs: (1) owner/data-steward evidence that the anonymized combined archive is an approved canonical source, with collection and consent/privacy lineage; (2) a completed cleaning stage from original participant files or documented approval to use the supplied already-cleaned master without that stage; (3) a completed full generation/windowing run in a new run directory, preserving output hashes, feature order, label counts, timestamp units and participant/split manifests; (4) review of the resulting four-class supports and cross-split checks; then (5) an explicitly authorized fresh training/evaluation run into a new, empty run directory. Historical screenshots and models must remain untouched and clearly separate.

## Independent verification of condition-separated run — 2026-12-14

The existing run was verified in place; the expensive pipeline was not rerun. Using `generation_manifest_condition_separated.json`, SHA-256 and file-size checks passed for the cleaned source, idle-expanded output, participant split, train/test pipeline CSVs, feature schema, and all eight window feature/index CSVs. The ordered 46-feature list, schema-file hash, and participant assignments matched. The generated source was 709,849 rows; the window tables contain 105,219 train windows across 53 participants and 53,692 test windows across 13 participants. Train/test participant and participant/session/trial intersections were zero. Each output contains all four approved labels and retains original task and tremor condition in its index. Durations are 200–approximately 500 ms, with the recorded 500 ms nominal window and 100 ms stride. The previous 28,404-row test table used for existing-artifact evaluation is a different dataset file and must not be conflated with this fresh 53,692-window test output.

**Source/cleaning status remains BLOCKED:** `02_DATA_CLEANING/data/raw/` contains no participant CSVs. The supplied archive contains an anonymized cleaned/combined master rather than the cleaner's expected original participant files. No cleaner rerun or raw-source provenance claim is made.

## Shared ML schema and model identity addendum — 2026-12-14

The 46-feature order, approved title-case labels, source-task mapping and window settings are now represented in `05_ML_MODELS/models/ml_schema.json`. The schema loader verifies the SHA-256 of the referenced feature list (`e32473b077d5da4967593098503e23c211ee485e61369b09bf9c0ccb825eee94`); feature and label contract versions are both `1.0.0`. Existing feature formulas and original `task` values were not changed.

The four local model identities were rechecked by file size and SHA-256: KNN 39,023,248 bytes (`3f66f4e4…07a316`), Logistic Regression 4,281 bytes (`b8658d8a…9fc06b`), Random Forest 219,421,010 bytes (`493efeb4…ad377`), and SVM 5,621 bytes (`30148f43…e87890`). None has a sibling `run_manifest.json`. These checksums identify current bytes; they do not establish model provenance or approve deserialization. The shared inference service rejects these binaries until trusted manifests and approvals are supplied.

A non-destructive Random Forest `joblib` compression candidate was created only inside a temporary directory, using 2,000 rows from the existing condition-separated test features. The candidate was 57,671,565 bytes (26.28% of the 219,421,010-byte original) and yielded identical hard predictions on those rows. Original and candidate load times were 3.314 s and 0.873 s; compressed save took 2.699 s; original prediction took 0.076 s for 2,000 rows on this Windows host. The temporary candidate was not retained. This subset check is not a full evaluation, provenance verification, or approval to replace the original model.

One diagnostic load/predict pass over 2,000 rows of the existing condition-separated test features measured: Random Forest 1.361 s load / 0.062 s prediction; KNN 0.040 s / 0.417 s; Logistic Regression 0.003 s / 0.003 s; SVM 0.001 s / 0.003 s. These are single-run workstation timings (not a benchmark or latency guarantee); all four produced the approved four labels, serialized lowercase internally. The rows were used for timing, not to report fresh accuracy metrics. The new application inference service still rejects these artifacts without trusted manifests.
