# Data collection and provenance

> **Phase 2 update (2026-12-17):** This document's inventory and status tables are a 2026-12-14 snapshot. Since then, 66 CSVs matching the members of `raw data.zip` by SHA-256 are present in `02_DATA_CLEANING/data/raw/`, and the cleaner output has been independently inspected. See [`PHASE_2_CLEANING_AUDIT.md`](PHASE_2_CLEANING_AUDIT.md) for current counts, hashes, row reconciliation and remaining limitations. Earlier claims that the raw folder was empty or the ZIP remained unextracted are historical as of the snapshot date. Archive origin, participant identity mapping and collection/consent evidence remain unverified.

Status date: 2026-12-14. This document separates repository evidence from the project owner's account. It contains no participant names or raw identifiers.

## Provenance chain and evidence

| Transition | Evidence and result | Status |
|---|---|---|
| Collection website → browser event stream | `01_DATA_COLLECTION/backend/main.py` implements a browser-facing collection protocol and streams mouse events to the FastAPI server over WebSocket. The collector records timestamps, elapsed time, session/trial/task, action/event/button/drag, coordinates, target and screen fields. The task vocabulary includes nine task labels. The source uses server-generated session IDs and a separate random 256-bit WebSocket secret; it stores only the secret hash. | VERIFIED in repository source; no live deployment/browser exercise in this review |
| Website → per-session files | Source writes task CSVs and combines them into a session archive and combined CSV. Incomplete WebSocket disconnects flush buffered rows. | VERIFIED in repository source |
| Individual files → email → combined dataset | The project owner reports that participants used the website, their individual files were sent to the owner's email, then collected and combined. No email account or exported email attachments were inspected. | REPORTED BY PROJECT OWNER |
| Individual files supplied for inspection | `[local path removed] data.zip` was inspected without extraction. It is 24,984,071 bytes, SHA-256 `cece4b4ae281045d54dc9ecfccb3cf53d71ac564a6e7f9f8e46ff3c8a12e1b48`; it contains 66 CSV members, each with the same 25-column collector-like schema, 555,321 rows total, 66 distinct source IDs and 66 distinct member hashes. Archive paths are safe. Member filenames appear to contain personal names and should be treated as potentially identifying; the source identities themselves are not authenticated. | VERIFIED as archive structure and schema; source identity not independently authenticated |
| Participant CSVs → cleaned candidate | Compared against `03_SYNTHETIC_TREMOR_GENERATION/data/all_participants_cleaned.csv` (555,321 rows, 37 columns; current SHA-256 `85ba3ac2ed09fa0a6d6d68fb702dbc97b55a5b1cdf9469334e5520f778923c86`). The ZIP and candidate agree in marginal value counts for session ID, trial ID, task, action type, event, button, drag, x/y, screen dimensions, and target ID. Timestamp and elapsed-time distributions differ (59,971 and 91,913 unmatched marginal occurrences respectively). An exact 14-field row multiset comparison did not match. Thus the archive is a relevant participant-file package, but it does not establish exact event-level reconstruction of this cleaned candidate. | PARTIALLY VERIFIED; exact record reconciliation remains unresolved |
| Cleaning / transformation | `02_DATA_CLEANING/scripts/final_clean.py` expects one CSV per participant under `02_DATA_CLEANING/data/raw/`; it drops source user IDs in favor of assigned pseudonyms, sorts and removes exact duplicates, validates essential values/coordinates, and computes derived kinematics. It writes fixed output locations. The ZIP has collector-shaped rows, but the exact raw-to-cleaned run, timestamp differences, input order, and generated outputs are not bound by a run manifest. The cleaner was not run in this review. | PARTIALLY VERIFIED as documented code; historical execution not proven |
| Cleaned dataset → window features | The owner-corrected paths `05_ML_MODELS/data/windows/train_ml_features.csv` and `05_ML_MODELS/data/windows/test_ml_features.csv` both exist and were directly inspected/evaluated. The prior audit checked the wrong singular `data/window/` spelling. File statistics, feature schema, labels and diagnostic metrics are recorded in `LOCAL_DATASET_MANIFEST.md`. | VERIFIED for file/schema and diagnostic evaluation; provenance of the model training runs remains unverified |
| Feature dataset → existing model artifacts | Four local artifacts and their 46-feature/four-class compatibility are recorded in the repository audit. The exact training dataset hash, run, split, seed, date, and metric linkage are not proven. Each artifact lacks an adjacent `run_manifest.json`. | BLOCKED for training provenance and approval |

The archive was not extracted or modified. Event-level mismatches are reported as aggregate counts only; no participant identifiers or source rows are included here. Matching aggregate fields or row counts alone do not prove lineage.

## Canonical dataset verification

The canonical paths are the plural `05_ML_MODELS/data/windows/` locations. The previous report checked a singular path by mistake. Both files were verified and evaluated diagnostically; full hashes, schema, class counts, leakage checks, metrics and confusion matrices are in `docs/LOCAL_DATASET_MANIFEST.md`.

- Training: `05_ML_MODELS/data/windows/train_ml_features.csv` — 73,052,264 bytes; SHA-256 `0cd945372e428b6c98981d8948cce13fa23890fb4f4e9e2554d7d085aea33ab2`; 103,778 rows × 56 columns; 53 participants.
- Testing: `05_ML_MODELS/data/windows/test_ml_features.csv` — 19,978,061 bytes; SHA-256 `6f275b3774ccca1a479925dae8387587b5aec4b10c1fa28421340e602a4e30b6`; 28,404 rows × 56 columns; 13 participants.

The 46 ordered features match the central schema. All four approved classes occur, but CSV labels are lowercase. Test participants and participant/session/trial groups are disjoint from training. The owner-designated root pair predates the latest full-size generation: the test CSV is tracked from commit `d87e046`, while the train CSV is ignored and has no Git history. The newer output has a separate manifest and different counts/feature values; it was not promoted over the owner-designated pair. Diagnostic results do not establish the artifacts' training provenance or production approval.

## Owner-reported collection and consent facts

The project owner reports that participants used the collection website, individual data files were transferred to the owner's email, and those files were later combined for processing. This review did not access email records or external accounts.

The project owner reports that there was no written consent statement or checkbox. Participants were reportedly asked verbally whether their data could be used for training, storage, and related project purposes, and all reportedly agreed. The intended project use included research and training a model for distribution to other users. The exact spoken wording, dates, and participant-level records are not documented here. These are owner-reported facts, not independently verified consent records or a legal conclusion.

| Intended use | Evidence status |
|---|---|
| Collection, storage, research, model training | Verbal permission reportedly sought and agreed to; exact wording and records unavailable |
| Distribution of trained models to other users | Intended purpose reported by owner; explicit consent scope is not independently documented; review/confirmation required before distribution |
| Redistribution of participant datasets | Not established; treat separately from model distribution and do not redistribute pending an approved data policy |

## Existing model artifacts

Current artifact identities, verified by fresh local SHA-256 calculation:

| Model | Path | Bytes | SHA-256 | Run manifest |
|---|---|---:|---|---|
| KNN | `05_ML_MODELS/models/knn/knn.joblib` | 39,023,248 | `3f66f4e4cd978a65212959e1c76d8ebbd2f020dd8c65da98f66ff3d56407a316` | Absent |
| Logistic Regression | `05_ML_MODELS/models/logistic_regression/linear_regression_(logistic).joblib` | 4,281 | `b8658d8a50b06ce79dab797e715d3e6067dee93d51140f39d4db19bb179fc06b` | Absent |
| Random Forest | `05_ML_MODELS/models/random_forest/random_forest.joblib` | 219,421,010 | `493efeb421e786e3c6900f6aebcf25e0c971a0ec3e12f2e5754a2a03b07ad377` | Absent |
| SVM | `05_ML_MODELS/models/svm/svm.joblib` | 5,621 | `30148f432d990688ee2be892ef3a7dbe2523667b53ddfe44d1afb69090e87890` | Absent |

Hashes identify current bytes; they do not establish who created them or what data trained them. Existing audit evidence records that the artifacts loaded in the pinned environment, accepted the ordered 46-feature contract, and exposed the approved four classes modulo legacy casing. That is interface evidence, not training provenance or performance validation. The current inference service intentionally refuses them without a verified manifest. This review did not bypass that gate or retrain.

## Website security and operating policy

Implemented in application source: separate per-session secret; hash-only secret storage; authentication before WebSocket event handling; task/session CSV and ZIP creation; optional email through Brevo HTTPS API; admin download/test-email endpoints protected by configured admin token; bounded WebSocket message validation as documented in deployment instructions.

Not established by repository source alone: production HTTPS configuration, reverse-proxy rate limits, deployed resource/concurrency limits, live host storage persistence, actual email delivery/configuration, deletion/backup policy, recipient approval, or retention policy. `01_DATA_COLLECTION/DEPLOY.md` identifies HTTPS, proxy limits, resource limits and data-handling decisions as deployment requirements. Before additional real collection, the owner must approve retention, email recipient/transfer controls, backups and access policy, and verify deployed HTTPS/rate limits. The future Windows application can remain offline; it is a separate architecture from this network-facing collection site.

## Remaining evidence and readiness

- The corrected canonical CSVs now exist and were verified. Remaining blockers are trusted artifact-to-training-run provenance, exact lineage of input features and split creation, external model redistribution scope, and deployment/data handling controls. The diagnostic evaluation is not production approval.
- Reconcile timestamp/elapsed-time differences between the 66-file archive and cleaned candidate, including the authoritative timestamp semantics and transformation/run records.
- Provide authentic training-run evidence for each model: source dataset hash, feature/window generation identity, split participants, seed, preprocessing, parameters, date, dependency versions, and evaluation outputs. Do not fabricate manifests.
- If available, provide surviving consent wording/notes and confirm whether participants were explicitly told about distributing trained models. Seek appropriate review before model redistribution; dataset redistribution requires a separate decision.
- Verify deployment controls and approve retention/email transfer policy before collecting more participants.

Current readiness: the root pair remains the **owner-designated diagnostic reference** for the existing metrics. This designation is verified as an owner instruction, but does not make the pair's full upstream provenance verified. Trusted training lineage and production model approval remain blocked. The corrected condition-separated output is a candidate for a future canonical dataset decision, not a promoted dataset.


## Dataset generation reconciliation — 2026-12-14

The root owner-designated feature pair used for the existing diagnostic evaluation is older than the full-size run. The test CSV is tracked from `d87e046` (2026-12-12); the root training CSV is ignored by Git and has no Git history. The 2026-12-13 output under `window_generation_20261213T090609Z/` has two stages: an intermediate clean test (28,955 rows) and a corrected condition-separated test (53,692 rows). Both manifests use the same 46-feature schema and 500 ms / 100 ms / 5-event / 200 ms settings, the same 53/13 participants and seed-42 split. The corrected test consists of 26,846 paired clean and 26,846 tremor windows; it excludes 2,109 unpaired non-Idle windows from the intermediate clean output. Train stays at 105,219 windows.

The root train/test are not byte-identical or numerically identical to the generated files: root IDs are contained in intermediate outputs, but 10,824 train rows and 3,233 test rows differ in feature values. The root pair has 1,441 fewer train Idle windows and 551 fewer test Idle windows. The intermediate and condition-separated train feature rows match; the corrected condition-separated test has different IDs/features from intermediate clean rows even when participant/session/trial/task/time metadata keys align. The generation manifests say their source worktree was dirty and record different windowing code hashes. A precise explanation for root-row feature differences and the missing root Idle windows is unavailable.

The previous owner instruction designates the root pair as the reference for existing model diagnostics. The newer outputs are not explicitly promoted as replacement canonical model inputs. Preserve both and keep their metrics separate. See `docs/LOCAL_DATASET_MANIFEST.md` for hashes, class counts, exact comparisons, and missing-feature analysis.

## Final dataset and model provenance readiness — 2026-12-14

This assessment distinguishes direct repository/file checks from the owner's statements. It does not treat matching aggregate counts, feature medians, or a current owner designation as proof of historical lineage.

### Evidence matrix

| Question | Evidence class | Current finding |
|---|---|---|
| Which pair is used for existing diagnostic results? | OWNER-REPORTED / owner-designated; files independently checked | Root `data/windows/{train,test}_ml_features.csv` remains the reference for the existing diagnostic metrics. Hashes and schema are verified locally; full upstream provenance is not. |
| What is in `raw data.zip`? | VERIFIED archive inspection | 24,984,071 bytes; SHA-256 `cece4b4ae281045d54dc9ecfccb3cf53d71ac564a6e7f9f8e46ff3c8a12e1b48`; 66 CSV members with safe archive paths. The archive/member identities are not independently authenticated as the original email attachments. |
| Do those files reconstruct the cleaned candidate exactly? | VERIFIED comparison result; unresolved lineage | Aggregate fields broadly agree, but timestamp/elapsed-time values differ and exact 14-field row-multiset comparison failed. Therefore raw-to-cleaned lineage is not established. |
| Is the corrected window output traceable to a particular generator? | VERIFIED for windowing file hash; PARTIALLY VERIFIED for complete pipeline | Corrected manifest hash matches the source at commit `5e2c30d`; it records the cleaned-input hash, idle-expanded input hash, window inputs, settings, split, and outputs. The full upstream cleaner/idle/split source state and dirty diff are not retained in the run manifest. |
| Are existing models linked to a training dataset/run? | STRONG SUPPORTING EVIDENCE plus BLOCKED provenance | Stored imputer medians match the root training feature medians (46/46), which supports a relationship. It does not prove exact training rows, split, fit boundary, or artifact export. No trusted per-model training manifest exists. |
| Are the current artifacts production-inference approved? | VERIFIED gate behavior; BLOCKED approval | The inference service requires verified manifests, exact schema/artifact hashes, training/evaluation identity and clean source revision. All four existing artifacts lack the required sibling manifests and remain rejected. |
| Is the corrected condition-separated dataset canonical? | UNRESOLVED / owner decision pending | It is a manifest-backed candidate, has both clean and tremor test conditions and a recoverable windowing source identity. It has not been promoted, evaluated with the four models, or fully linked to authenticated raw participant files. |

### Evidence required for each lineage link

1. **Raw participant files → combined raw dataset:** provide the exact original per-participant files as received from the collector/email export, without spreadsheet re-save or normalization. For each file, record an opaque participant key, original filename in a restricted inventory, byte size, SHA-256, row count, column list, and collection/session identifiers. Provide a combine script/version and run record that lists included file hashes, row ordering, encoding/delimiter, duplicate handling, rejected files/rows, and the resulting combined-file hash. Include a source-to-pseudonym crosswalk only in an access-controlled location; do not put names, email addresses, or the crosswalk in Git. If the supplied ZIP is asserted to be those originals, provide evidence of its handoff/origin and reconcile its per-file hashes to the original export. The current ZIP contains 66 participant CSV members, but exact row reconciliation with the cleaned candidate failed, so the ZIP alone does not close this link.
2. **Combined raw → cleaned dataset:** identify the precise combined input hash and the exact cleaner source revision/hash, configuration/arguments, environment, and execution time. Supply row-level accounting: input/output counts, duplicate removals, validation rejects and reasons, changed/derived columns, timestamp-unit handling, participant pseudonym assignment method, and output SHA-256. A restricted mapping record should demonstrate stable participant pseudonyms without exposing identities. Explain the observed timestamp and elapsed-time discrepancies and show deterministic reproduction or a documented, reviewable transformation that accounts for them.
3. **Cleaned dataset → window generation:** bind the cleaned input SHA-256 to the run; retain hashes or an immutable source snapshot for idle reconstruction, synthetic generation, split creation and windowing. Record exact commands/arguments, dependencies, timestamp units, class mapping, condition grouping, window/minimum-event rules, split algorithm/seed and participant assignments, intermediate file hashes/counts, final output hashes/counts, and clean Git revision/dirty diff. For the corrected generation, the windowing file hash is recoverable at `5e2c30d`; this alone does not prove the entire upstream path or make the intermediate generation reproducible.
4. **Training dataset → saved model:** for every artifact, provide the exact train and validation/test dataset hashes, schema/order hash, training script/notebook hash and full revision, split assignments and seed, fit-only-on-training evidence for preprocessing, hyperparameters, class mapping approval, training timestamp, package/runtime versions, evaluation outputs and their dataset hash, and the saved artifact's SHA-256/size. Then produce a manifest from those contemporaneous records and obtain explicit approval. Do not reconstruct missing historical fields from current artifacts or screenshots.

### Dataset and evaluation decision

The root pair can remain the **diagnostic reference for its already reported results**, provided reports call it owner-designated and avoid saying its complete raw-to-feature lineage or model training linkage is verified. The existing metrics apply only to the recorded root test-file hash and are diagnostic; they are not evidence for the corrected generation.

The corrected condition-separated generation is a reasonable **candidate for future canonical selection**, not yet a verified canonical dataset. Its full-size outputs, hashes, 46-feature order, approved four-class labels, split assignments, and condition-paired test construction are documented. The raw-to-cleaned link remains unresolved, and the broader generation run has incomplete source-state capture. Do not replace the root pair or transfer its scores to this candidate.

Before an explicitly diagnostic evaluation of the existing four models on the corrected test output, the owner should select and authorize the exact dataset/test hash and the report must state that the model training provenance is unknown. Freeze the model hashes, dataset hashes and feature schema; record environment and the evaluation script/hash; report all metrics against that exact test output; label results diagnostic and keep them separate from historical results. The production inference API must continue rejecting unmanifested artifacts; this assessment does not authorize bypassing that gate. Before canonical retraining, additionally close the raw-to-clean lineage above, approve the candidate dataset, freeze a participant-level train/validation/test protocol, verify no participant overlap and training-only preprocessing, and preserve a new run manifest with all source/input/output hashes and evaluation evidence.

### Remaining inference blockers

The interface contract's requirements remain appropriate and unchanged. For all four existing artifacts, the missing approved/verified run manifest blocks loading. Specifically unresolved are the exact training data and split, preprocessing fit boundary, training configuration/date/runtime, source revision and clean-worktree evidence, evaluation-to-test identity, and explicit artifact approval. Dataset provenance and redistribution/consent scope are also unresolved. The model byte hashes and successful historical loading/prediction are identity/interface evidence only. Do not lower or bypass the inference validation requirements to make these artifacts load.

**Recommended next milestone:** obtain and inventory the exact original participant files plus their source/handoff evidence, then reconcile them to the combined and cleaned hashes with a deterministic row-accounted transformation. Only after this dataset chain is documented should the owner decide whether to promote the corrected generation and authorize evaluation or a new training run.

## Read-only participant-file reconciliation plan — 2026-12-14

This section is a future workflow specification, not a claim that reconciliation is complete. No archive member was extracted and no cleaner or generation pipeline was run for this assessment.

### Current inventory

The supplied `[local path removed] data.zip` is 24,984,071 bytes, SHA-256 `cece4b4ae281045d54dc9ecfccb3cf53d71ac564a6e7f9f8e46ff3c8a12e1b48`. It contains 66 CSV members, 66 distinct member hashes, all UTF-8 without a byte-order mark and the same 25-column schema; total 555,321 rows, 4,356–19,838 rows per member. It has 66 distinct `user_id` values, one distinct `session_id`, and 9 distinct session/trial pairs. ZIP paths are safe. Inspection found zero exact duplicate rows within files and zero repetitions of candidate key `(user_id, session_id, trial_id, timestamp, event, x, y)` across the archive. This is only a collision check, not a guaranteed event identifier; retain row multiplicity during matching. Archive filenames appear to contain personal names and must not be printed in reports.

| Role | Path | Verified identity / shape | Meaning |
|---|---|---|---|
| Participant package | `[local path removed] data.zip` | 24,984,071 bytes; hash above; 66 CSV / 555,321 rows | Participant-shaped package; origin not authenticated; not extracted. |
| Imported combined comparison file | `01_DATA_COLLECTION/data/imported_combined/all_cleaned_data_anonymized.csv` | 269,019,967 bytes; SHA-256 `d28fb15ecce6cdee3b3a80b11967a5ee15cd2be67985a036f9ec11eafcf10865`; 555,321 × 43 | Anonymized/audit-enriched table (`master_row_id`, `source_file`, audit fields), not untouched raw combined data. |
| Cleaned candidate | `03_SYNTHETIC_TREMOR_GENERATION/data/all_participants_cleaned.csv` | 263,681,503 bytes; SHA-256 `85ba3ac2ed09fa0a6d6d68fb702dbc97b55a5b1cdf9469334e5520f778923c86`; 555,321 × 37 | Existing cleaned candidate; exact raw-to-clean lineage unresolved. |
| Cleaner input | `02_DATA_CLEANING/data/raw/` | No CSVs; only `.gitkeep` and README | Configured cleaner input is currently empty. |
| Cleaner output | `02_DATA_CLEANING/data/final clean/`, `02_DATA_CLEANING/data/final combine/all_participants_cleaned.csv` | No historical output at configured locations found | Does not prove the current candidate was generated by this cleaner run. |

The ZIP columns, in order, are `timestamp`, `elapsed_sec`, `dt`, `user_id`, `session_id`, `trial_id`, `task`, `action_type`, `event`, `button`, `drag`, `x`, `y`, `dx`, `dy`, `velocity`, `acceleration`, `direction_change`, `target_x`, `target_y`, `target_width`, `target_height`, `target_id`, `screen_width`, `screen_height`. Reports must use opaque participant references and exclude filenames, source IDs, emails, and raw rows.

### Relevant source and cleaner behavior

- `01_DATA_COLLECTION/backend/main.py` documents the collector event/session format; it does not prove this ZIP came from that source revision or deployment.
- `02_DATA_CLEANING/scripts/final_clean.py` reads sorted `*.csv` from `02_DATA_CLEANING/data/raw/`; assigns `Participant_01`… by sorted filename; prints filenames; reads with default pandas inference; skips a whole file if required columns are absent; removes `user_id`, inserts participant ID, and applies `to_numeric(errors="coerce")` to timestamp, x/y, screen dimensions and optional target geometry. It sorts session/trial/timestamp, then removes only full-row duplicates after conversion/anonymization. It has no partial-duplicate rule. It drops missing timestamp/x/y/screen/session/trial, nonfinite timestamp/x/y/screen, nonpositive screen dimensions, negative coordinates, and coordinates outside `[0,width)` / `[0,height)`. It recalculates `dt_raw`, `elapsed_sec` (timestamp minus the first sorted timestamp per session/trial), displacement, velocity, acceleration, direction and normalized values. It retains timestamp without unit scaling; optional target numeric failures can remain null. It outputs only its declared projection columns that exist. Importing/running the cleaner creates directories, writes participant/combined CSVs, and prints source filenames, so it is not suitable to run as a read-only check.
- `03_SYNTHETIC_TREMOR_GENERATION/scripts/run_pipeline.py`, `scripts/add_idle_rows.py`, and `src/splitting.py` are downstream generation/split scripts, not raw-to-clean scripts; idle-expanded and train/test files are not raw/clean inputs.

The cleaner declares no timestamp unit. Do not silently scale seconds/milliseconds to force a match. Equal 555,321 row counts do not establish equivalence: documented timestamp/elapsed mismatches and failed exact 14-field row-multiset comparison remain. The 43-column imported table is an audit-enriched comparison candidate, not untouched raw data.

### Deterministic read-only procedure

1. Freeze inputs; record SHA-256 and byte size before parsing. Validate ZIP member paths, read errors, member counts and hashes; do not extract or overwrite. Use opaque file references and keep names/crosswalk in restricted owner-held storage.
2. Inventory encoding/BOM, delimiter, ordered header, row count, field-count errors and pseudonymous participant/session/trial references. Preserve original field text and source row ordinal.
3. Compare individual member rows to the claimed combined raw dataset as a **multiset** of full ordered raw field values, including duplicate multiplicity. Treat dropping `user_id`, pseudonym assignment and sorting as separate hypotheses. Report unmatched row occurrences, not only set membership or aggregate distributions.
4. In memory, replay the documented cleaner transformations using recorded exact source/configuration, without invoking its side-effecting script. Compare expected output row multisets to cleaned rows. Account each exclusion by reason: missing required field/file, numeric coercion, missing essential value, nonfinite value, screen size, coordinate bounds, or exact duplicate. Keep original values separate from derived columns.
5. Audit timestamp token, parsed numeric timestamp, original `elapsed_sec`, recomputed elapsed, `dt`, and recomputed `dt_raw` per opaque participant/session/trial. Exact token/decimal comparison is primary. A scale hypothesis (e.g. ×1000) is a separate diagnostic with counts; do not apply it silently. Any near-match tolerance must be predeclared per field and reported separately.
6. Account for every occurrence on both sides as matched once, duplicate occurrence, excluded with reason, or unmatched. Reconcile per pseudonym and total. Same hashes/configuration should yield identical report data apart from declared run ID/time fields.
7. Write no report into raw, cleaner, or generation folders. A separate audit output location must be agreed before any report is written. This task creates neither an executable tool nor a reconciliation result.

Use an unambiguous lossless row fingerprint (fixed column order, explicit null marker, length-prefixed UTF-8 tokens) for exact multisets. Candidate event key includes opaque participant, session, trial, timestamp, task/event/action, button/drag, coordinates and target fields. It is a collision diagnostic, not a guaranteed event ID; retain row ordinals and do not collapse collisions. Preserve source files; normalized values exist only in memory as separately labeled comparison values.

### Proposed machine-readable report shape

```json
{
  "report_version": "1.0.0",
  "run_id": "opaque-run-id",
  "generated_utc": "ISO-8601",
  "mode": "read_only",
  "tool_versions": {"python": "...", "pandas": "..."},
  "scripts": [{"path": "02_DATA_CLEANING/scripts/final_clean.py", "sha256": "...", "git_revision": "...", "worktree_dirty": false}],
  "inputs": [{"file_ref": "opaque-ref", "sha256": "...", "size_bytes": 0, "encoding": "utf-8", "bom": false, "schema_sha256": "...", "row_count": 0, "participant_ref": "opaque-ref"}],
  "stages": [{"name": "participant_to_combined", "input_refs": [], "output_sha256": "...", "row_count": 0, "config_sha256": "..."}],
  "reconciliation": {"comparison": "raw_multiset|cleaner_expected_multiset", "matched_occurrences": 0, "unmatched_left": 0, "unmatched_right": 0, "duplicate_occurrences": 0, "candidate_key_collisions": 0, "exclusions_by_reason": {}, "timestamp": {"unit_declared": "unknown", "exact_matches": 0, "scale_hypotheses": [], "discrepancy_count": 0}},
  "outputs": [{"role": "combined_or_cleaned", "sha256": "...", "size_bytes": 0, "row_count": 0, "column_count": 0, "schema_sha256": "..."}],
  "privacy": {"contains_names_or_emails": false, "participant_refs_are_pseudonymous": true, "crosswalk_location_recorded": false},
  "conclusion": {"link_status": "UNVERIFIED", "unexplained_rows": 0, "limitations": []}
}
```

Never include names, emails, raw user IDs, raw row contents, or the crosswalk. A link remains unverified if any occurrence, participant mapping, transformation, timestamp conversion, or exclusion is unexplained.

### Minimum evidence for a verified link

| Link | Minimum evidence | Current status |
|---|---|---|
| Participant files → combined raw | Authenticated handoff; complete expected inventory and hashes; deterministic combine specification; exact row-multiset and multiplicity accounting; all exclusions/duplicates/mappings accounted; output hash. | BLOCKED: ZIP structure verified, source identity and combined raw linkage absent. |
| Combined raw → cleaned | Exact input hash; cleaner source/config; stable restricted pseudonym mapping; deterministic transformation replay; every row matched or excluded by named rule; derived-time discrepancies resolved; cleaned hash. | BLOCKED: row totals match, exact multiset does not, timestamp fields differ. |
| Cleaned → windows | Cleaned hash; all generation scripts/config/dependencies and source state; split assignments; intermediate/final hashes and counts; schema/mapping; reproducible accounting. | PARTIALLY VERIFIED for corrected run's recorded inputs/window source/outputs; upstream state and raw lineage incomplete. |

This workflow is a specification only. The original files have not been authenticated against an original handoff, and the combined-to-cleaned link has not been reconciled. No reconciliation completion is claimed.
## End-to-end dataset lineage verification — 2026-12-14

### Scope and evidence labels

The eight-stage order below is the **owner-reported intended sequence**. It is a hypothesis for checking, not evidence that the transformations ran as described. “Verified” here means the stated file identity, in-memory comparison, code behavior, or internal accounting was independently checked. It does not authenticate the original collection handoff. No data was extracted to disk, modified, regenerated, or evaluated. Python inspection commands used `-B`.

Owner-reported sequence: `raw data.zip` → `01_DATA_COLLECTION/data/imported_combined/combined data (2).zip` → `all_cleaned_data_anonymized.csv` → `all_participant_cleaned_idle_filled.csv` → `final/train_combined.csv` and `final/test_combined.csv` → `05_ML_MODELS/data/final/windows/train_ml_features.csv` and `test_ml_features.csv`.

### Inventory of available files

Sizes and SHA-256 values below were computed from the files in place. CSV row/column counts use parsed records and headers. Participant counts are counts of distinct pseudonymous values; raw `user_id` values, source member filenames, and participant names are deliberately omitted. The ZIP files were inspected in place, not extracted.

| File | Size (bytes) | SHA-256 | Rows × columns | Notes |
|---|---:|---|---:|---|
| `raw data.zip` (external supplied archive) | 24,984,071 | `cece4b4ae281045d54dc9ecfccb3cf53d71ac564a6e7f9f8e46ff3c8a12e1b48` | 555,321 across 66 CSV members; 25 each | 66 distinct source participant IDs; 9 session/trial pairs; UTF-8, no BOM; same ordered 25-column schema; no exact duplicate rows or candidate-key collisions found. |
| `01_DATA_COLLECTION/data/imported_combined/combined data (2).zip` | 43,506,107 | `5414f6098504118b7ba3f8eaa047483abf4d16263d187af3d35cd92354d45821` | 3 archive members | Safe member paths. Contains an audit-enriched CSV, an audit CSV, and a text summary. |
| Main CSV member of combined ZIP | 269,019,967 uncompressed | `d28fb15ecce6cdee3b3a80b11967a5ee15cd2be67985a036f9ec11eafcf10865` | 555,321 × 43 | Byte-identical to the standalone anonymized CSV. |
| `01_DATA_COLLECTION/data/imported_combined/all_cleaned_data_anonymized.csv` | 269,019,967 | `d28fb15ecce6cdee3b3a80b11967a5ee15cd2be67985a036f9ec11eafcf10865` | 555,321 × 43 | 66 distinct `user_id` values; audit and recalculation columns included. |
| `03_SYNTHETIC_TREMOR_GENERATION/data/all_participants_cleaned.csv` | 263,681,503 | `85ba3ac2ed09fa0a6d6d68fb702dbc97b55a5b1cdf9469334e5520f778923c86` | 555,321 × 37 | 66 pseudonymous participants; 9 trials. A separate 37-column candidate; not hash- or record-identical to the anonymized CSV. |
| `03_SYNTHETIC_TREMOR_GENERATION/data/all_participant_cleaned_idle_filled.csv` | 282,267,043 | `eec678e5e9a798ea3a29ff6f7864b309d96a2dd7e8c329fa0f4b47bd5e33bd22` | 691,165 × 37 | 66 participants; 9 trials; 135,844 more rows than the 555,321-row cleaned candidate. |
| `03_SYNTHETIC_TREMOR_GENERATION/data/final/all_participant_cleaned_idle_filled.csv` | 282,267,043 | `eec678e5e9a798ea3a29ff6f7864b309d96a2dd7e8c329fa0f4b47bd5e33bd22` | 691,165 × 37 | Byte-identical copy of the preceding idle-filled CSV. |
| `03_SYNTHETIC_TREMOR_GENERATION/data/final/train_combined.csv` | 335,132,351 | `014321da185277c9d9dc8266a10fca689f43bfb6353e2ab27c520bf0e7e1f0a7` | 554,320 × 52 | 53 participants; includes clean and generated tremor-condition rows. |
| `03_SYNTHETIC_TREMOR_GENERATION/data/final/test_combined.csv` | 159,551,034 | `98f2cd218ad5395cb7d551086f2efcea2ba72ae63141142cec4aedf2b2731127` | 273,690 × 52 | 13 participants; equal clean/tremor counts (136,845 each). |
| `05_ML_MODELS/data/final/windows/train_ml_features.csv` | 73,052,264 | `0cd945372e428b6c98981d8948cce13fa23890fb4f4e9e2554d7d085aea33ab2` | 103,778 × 56 | 53 participants; 46 model features plus 10 metadata/label fields. Byte-identical to root `data/windows/train_ml_features.csv`. |
| `05_ML_MODELS/data/final/windows/test_ml_features.csv` | 19,978,061 | `6f275b3774ccca1a479925dae8387587b5aec4b10c1fa28421340e602a4e30b6` | 28,404 × 56 | 13 participants; byte-identical to root `data/windows/test_ml_features.csv`. |

Raw member filenames are not reproduced because they may identify people. The member-level inventory was checked: 66 CSVs, each 4,356–19,838 rows, all 25 columns in the shared schema, UTF-8 without BOM, and distinct member hashes. The source schema, in order, is `timestamp, elapsed_sec, dt, user_id, session_id, trial_id, task, action_type, event, button, drag, x, y, dx, dy, velocity, acceleration, direction_change, target_x, target_y, target_width, target_height, target_id, screen_width, screen_height`.

The audit-enriched 43-column schema is `master_row_id` followed by the source columns except `user_id` replaced by its anonymized output identity, plus `dt_original, dx_original, dy_original, velocity_original, acceleration_original, direction_change_original_audit, dt_recalculated, dx_recalculated, dy_recalculated, vx_recalculated, vy_recalculated, velocity_recalculated, acceleration_recalculated, direction_change_recalculated_audit, vx, vy, source_file`. Its exact header was inspected; row values in `source_file` were not printed. The 37-column cleaned schema is `participant_id, session_id, trial_id, task, action_type, event, button, drag, target_id, timestamp, elapsed_sec, dt, x, y, screen_width, screen_height, dt_raw, dx_raw, dy_raw, velocity_x_raw, velocity_y_raw, velocity_raw, dv_raw, acceleration_raw, x_normalized, y_normalized, dx, dy, velocity_x, velocity_y, velocity, acceleration, direction_change, target_x_normalized, target_y_normalized, target_width_normalized, target_height_normalized`.

The 52-column train/test schema is that 37-column schema plus `ground_truth_x, ground_truth_y, tremor_status, tremor_frequency_hz, tremor_amplitude_px, tremor_phase_rad, observed_x, observed_y, dx_observed, dy_observed, vx_observed, vy_observed, velocity_observed, acceleration_observed, direction_change_observed`. The feature table has ten metadata/target fields followed by the 46 ordered feature columns; order agrees within the feature tables and their `feature_columns.json` sidecar. The feature CSVs contain 53/13 participants respectively, four mapped labels, lower-case in the stored label column, and preserve `original_task`.

Missingness and duplicate checks: raw member records have no exact full-row duplicate and the candidate `(user_id, session_id, trial_id, timestamp, event, x, y)` key has no collisions. The 43-column CSV has 580 missing values in each of `dt, dx, dy, dt_recalculated, dx_recalculated, dy_recalculated`; 3,346 in velocity/acceleration and `vx/vy` variants; 6,683 in `dv`/acceleration fields; 56,994 in recalculated direction-change audit; and 2,534 in each target field. No exact duplicate records were found in that CSV. In the 37-column candidate, target ID/geometry fields are missing in 2,534 rows; several derivative columns have 580, 3,346, 6,683, or 1,157 missing values as recorded by the inspected output. The idle-filled CSV adds 135,844 missing values in `action_type,event,button,drag`, and has 138,378 missing target fields (2,534 existing plus generated idle rows); no exact duplicate rows were found. The train/test combined output composition is accounted for by its clean and tremor component tables; exact duplicate rows are expected between clean and synthetic-condition copies in test because these represent the paired clean/tremor evaluation construction, not accidental duplicate evidence. Feature output `path_straightness` is missing for 11,980 train and 2,840 test windows; other model features have no missing values. These counts do not independently prove the transformation links.

### Transformation evidence table

| Stage | Input hash | Output hash | Input rows | Output rows | Source version | Verification status |
|---|---|---|---:|---:|---|---|
| Supplied raw ZIP → combined ZIP | `cece4b4a…` | `5414f609…` | 555,321 | 555,321 in main CSV | No trusted combine manifest/version tied to both archives | **BLOCKED** |
| Combined ZIP main CSV → standalone anonymized CSV | `d28fb15e…` (archive member) | `d28fb15e…` | 555,321 | 555,321 | Exact byte identity | **VERIFIED** (packaging identity only) |
| Anonymized CSV → named idle-filled CSV | `d28fb15e…` | `eec678e5…` | 555,321 | 691,165 | Unique event/time keys account for every source row; exact conversion/input run is absent | **PARTIALLY VERIFIED** |
| Idle-filled CSV → named train/test combined CSVs | `eec678e5…` | `014321da…` and `98f2cd21…` | 691,165 | 554,320 + 273,690 | Current split/generator code inspected; no manifest binds these named files | **PARTIALLY VERIFIED** (internal composition/split, not full source-to-output accounting) |
| Named train/test CSVs → named ML feature CSVs | `014321da…` and `98f2cd21…` | `0cd94537…` and `6f275b37…` | 554,320 + 273,690 | 103,778 + 28,404 windows | Current `windowing.py` inspected; no pair-specific generation manifest | **PARTIALLY VERIFIED** (feature/index integrity, not input binding) |

The abbreviated values in the table are prefixes of the full SHA-256 values in the inventory above. `BLOCKED` means available files/code do not establish the transformation; it does not mean the transformation did not occur. `PARTIALLY VERIFIED` means a local property was checked, but the full edge was not proven.

### Link-by-link findings

#### A. Raw ZIP → combined ZIP: BLOCKED

Both main datasets have 555,321 rows, but equality of row totals is insufficient. The raw archive has a 25-column schema while the combined CSV has 43 columns. Raw participant IDs and combined `user_id` values have no direct value overlap (66 distinct values on each side), and combined `source_file` values do not match the ZIP member names. Strict full-row multiset comparison found zero exact matches. A numeric-normalized fingerprint that also omitted participant ID matched only 7,675 occurrences, leaving 547,646 unmatched on each side. A looser event/coordinate signature matched 447,701 occurrences, with 107,620 unmatched on each side; requiring exact timestamp reduced this to 398,704, a 48,997-occurrence difference in timestamp agreement. These relaxed signatures are not a valid identity crosswalk. Thus the claim that the combined archive preserves every original record is not established. The archive may reflect substantial anonymization/recalculation, but exact transformation and identity mapping evidence is absent.

#### B. Combined ZIP → anonymized CSV: VERIFIED as a copy

The main CSV member and standalone CSV have identical byte length and SHA-256, so the standalone file is an exact byte copy of the member. This establishes packaging identity; it does not validate the archive’s upstream relationship to the supplied raw ZIP. The audit CSV and text summary are additional archive members, not source-row files.

#### C. Anonymized CSV → idle-filled CSV: PARTIALLY VERIFIED

`02_DATA_CLEANING/scripts/final_clean.py` was inspected and not executed because it writes data and logs. It reads sorted `*.csv` from `02_DATA_CLEANING/data/raw/`, assigns `Participant_01…` based on sorted filenames, removes `user_id`, coerces selected numeric fields, sorts by session/trial/time, drops exact full-row duplicates after conversion/anonymization, then rejects missing required timestamp/coordinates/screen/session/trial values, nonfinite values, invalid screens and out-of-bounds coordinates. It recalculates elapsed time and kinematics and emits the 37-column schema. It does not implement partial-duplicate removal. The configured raw input directory is empty. The imported 43-column CSV cannot be passed directly to the idle reconstruction script, which requires the exact ordered 37-column schema and `participant_id`.

`03_SYNTHETIC_TREMOR_GENERATION/scripts/add_idle_rows.py` was inspected, not run. It accepts an exact 37-column schema, not the imported 43-column table. The output’s added rows follow its generated-idle signature, but have no provenance flag. Directly comparing the anonymized CSV with the idle output on the 20 common fields gives 26,911 exact full-common-field row occurrences. A unique event/time identity key `(session_id, trial_id, task, action_type, event, button, drag, x, y, timestamp)` matches all 555,321 anonymized source occurrences one-to-one in the idle output; neither side has duplicate keys. The idle output has 135,844 additional rows. On matched event/time keys, `dt`, target_id and screen dimensions agree for all rows; `elapsed_sec` agrees for 449,991 and differs for 105,330; `dx`, `dy`, velocity, acceleration and direction_change differ on many records. Thus core event/time record correspondence and an added-idle pattern are strongly supported, while a conversion/recalculation step and the actual file passed to the script are unverified. The separate current 37-column candidate is not the exact input: after omitting participant ID, only 90 of its full 36-field record occurrences match the persisted output; its event/position signature without time matches 555,321, but with time matches 546,835 (8,486 timestamp discrepancies). That candidate would fail the current script’s original-row preservation check against this output.

#### D. Idle-filled CSV → train/test CSVs: PARTIALLY VERIFIED

The present `run_pipeline.py` code was inspected. It reconstructs idle rows, anonymizes participants in memory with a seeded mapping, splits participants 80/20 (seed 42 plus one; current assignments are 53 train and 13 test), assigns tremor to a task-stratified 70% of training participants, and creates clean and tremor-condition rows for test participants. The 52-column train output is an exact multiset union of 174,394 clean plus 379,926 tremor rows. Test is an exact multiset union of 136,845 clean plus 136,845 tremor rows. Train/test participants are disjoint; participant disjointness implies no shared participant/session/trial across these outputs. The split sidecar is 66 rows and its hash is `73294847f4300376f2fba13bc6a4ee888c8afae95c5fd7846b5e3cb62ce055b2`.

The idle input’s full 37-column records do not all reappear unchanged in train plus unique clean-test rows: 569,856 full base-row hashes matched and 121,309 were unmatched on each side. The identity/event/task/coordinate signature with participant remapping matched 663,285 with timestamps and all 691,165 when timestamp was omitted; therefore 27,880 timestamp discrepancies remain, and the strict full-row mismatch is not explained. Most importantly, these named outputs do not match the newest manifest-backed generation: its input idle file is hash `b40c97c1c6825a304d973abcb28da98c292b74be168e26d634710fc2b95881ca` with 709,849 rows, and its outputs are hashes `7a39a8a8e9bae857c05f135eb5ed2362cc65f066774862d55530e6fd59db61ce` (567,853 rows) and `b9153785db329c433d7d1292a433594bed1023484802adf8a4bc537c63b02d33` (283,992 rows). The split hash happens to match but does not bind these other files to the manifest run. The named stage outputs have no complete run manifest. Exact transformation from the named idle file is not verified.

#### E. Train/test CSVs → ML features: PARTIALLY VERIFIED

The current feature CSVs have 46 model features in the order declared by the feature sidecar, plus ten metadata/label columns. Existing feature generation uses 500 ms nominal windows, 100 ms stride, at least five events and at least 200 ms observed duration; the four target labels map the original task values to Navigation, Clicking, Dragging, and Idle while preserving `original_task`. Train/test outputs have 53/13 participants and no participant overlap. Window IDs are unique. Window-index sidecars have the same ID sets as their feature files and all 11 per-window metadata values compared equal. The stride observations and nominal window span are consistent with configuration; accepted window duration is observed as 200–500 ms. Train/test exact feature tables are byte-identical to root `05_ML_MODELS/data/windows/` tables. However, no generation manifest ties these tables to the named 52-column train/test CSV hashes or to the source code/configuration used for this specific pair. This supports internal feature-table integrity, not exact regeneration lineage.

### Comparison with previously investigated datasets

The available stage distributions are:

| Artifact/stage | Task or class distribution | Condition distribution |
|---|---|---|
| 555,321-row cleaned candidate | Fast 117,589; Normal 105,700; Slow 104,661; target_selection 83,249; drag 69,522; click 24,069; precision 27,947; double_click 20,140; idle 2,444 | No tremor condition column in this 37-column schema. |
| 691,165-row idle-filled input | Same non-idle task counts; idle 138,288 | No tremor condition column in this 37-column schema. |
| Train combined (554,320 rows) | Fast 95,098; Normal 85,652; Slow 84,523; target_selection 67,322; drag 55,306; click 19,114; precision 24,297; double_click 15,840; idle 107,168. Four-class map: Navigation 265,273; Clicking 126,573; Dragging 55,306; Idle 107,168. | clean/status 0: 174,394; tremor/status 1: 379,926. |
| Test combined (273,690 rows) | Each condition has Idle 31,120; Fast 22,491; Normal 20,048; Slow 20,138; target_selection 15,927; drag 14,216; click 4,955; double_click 4,300; precision 3,650. Per condition mapped: Navigation 62,677; Clicking 28,832; Dragging 14,216; Idle 31,120. | clean/status 0: 136,845; tremor/status 1: 136,845. |
| Root/final train ML windows (103,778) | Navigation 45,490; Clicking 35,271; Dragging 12,538; Idle 10,479. | status 0: 31,739; status 1: 72,039. |
| Root/final test ML windows (28,404) | Navigation 11,287; Clicking 10,631; Dragging 3,461; Idle 3,025. | status 0: 28,404; no status 1 windows. |

The window test pair therefore does not represent the clean/tremor paired condition construction found in the separate corrected generation. These are observed counts in the named files, not evidence they were generated from the named stage-5 tables.

The named `05_ML_MODELS/data/final/windows/` pair is the older root diagnostic pair, not the timestamped generation output. It is byte-identical to root `data/windows/`: root/final train is 103,778 rows, hash `0cd94537…`; test is 28,404 rows, hash `6f275b37…`. The intermediate generation under `data/windows/window_generation_20261213T090609Z/windows/` has 105,219 train windows (hash `6fb28f4d…`) and 28,955 clean-test windows (hash `1db28b1d…`). The corrected condition-separated generation has 105,219 train windows (hash `38433060…`) and 53,692 test windows (hash `340eccdb…`), comprising 26,846 clean/tremor pairs. The corrected train output equals the intermediate train output; corrected test is paired and excludes 2,109 unpaired non-idle clean windows. These are distinct datasets: matching IDs do not imply matching feature values. The corrected generation is associated with a separate 709,849-row idle input and the manifest-backed split outputs noted above, not the named 691,165-row input and 554,320/273,690-row files.

No datasets were promoted or replaced. The owner-designated root pair remains usable as a historical diagnostic reference, but its upstream lineage is not fully verified. The corrected condition-separated output remains a candidate only; this investigation did not evaluate it or alter historical metrics.

### Reproducibility and remaining evidence

The named intermediate stages do not have a complete run manifest binding source revision, exact input hashes, configuration, assignment maps, and output hashes. Exact record accounting is unavailable for the raw-to-combined relation, combined-to-cleaned transform, idle generation, and the 52-column split/condition generation. For the window pair, indexes allow row-level IDs/metadata inspection, but lack a run manifest binding these windows to the named input files and exact generator snapshot. The generation manifests for other versions cannot be substituted because their input/output hashes and row counts differ.

Future manifests should capture: immutable hashes/size/schema/row counts for every input; archive member hashes and opaque member references; source commit plus dirty-file diff or immutable source snapshot; script hashes; exact CLI arguments and configuration; dependency/runtime versions; pseudonymization algorithm/seed and a restricted crosswalk reference (never the crosswalk itself); cleaning exclusion and duplicate counts by reason; timestamp units and normalization; idle-row provenance/counts; participant and condition assignments; split seed and grouping policy; feature schema bytes/hash and ordered names; per-window source row references; each output’s hash/size/count/schema; generation timestamp/timezone; and privacy-safe reconciliation totals including matched multiplicities, exclusions and discrepancies.

### Final link status

| Link | Status | Reason |
|---|---|---|
| Raw participant archive → combined ZIP | **BLOCKED** | Equal totals but zero strict row matches, no identity crosswalk, and many unmatched records even with relaxed keys. |
| Combined ZIP CSV → standalone anonymized CSV | **VERIFIED** | Exact member-to-file byte identity; this is a packaging/copy link only. |
| Anonymized CSV → idle-filled CSV | **PARTIALLY VERIFIED** | Every anonymized row has a unique matching event/time key in the output, and 135,844 additional rows match the generated-idle signature. Direct script input is schema-incompatible and most derived shared values differ; the conversion and run binding are absent. |
| Idle-filled CSV → named train/test CSVs | **PARTIALLY VERIFIED** | Split, component composition and participant separation checked; exact input row accounting fails and hashes differ from latest manifest-backed run. |
| Named train/test CSVs → named feature CSVs | **PARTIALLY VERIFIED** | Feature/index consistency and schema/config observations verified; no pair-specific input/source manifest. |

## Focused idle-filling input/output investigation — 2026-12-14

### Scope and file identities

This section investigates only whether the anonymized combined table can be traced to the persisted idle-filled CSV. No idle script was executed and no source/data file was changed. File contents were read in place; Python inspections used `-B`.

| File/source | Current identity |
|---|---|
| Imported anonymized combined CSV | `01_DATA_COLLECTION/data/imported_combined/all_cleaned_data_anonymized.csv`; 555,321 × 43; SHA-256 `d28fb15ecce6cdee3b3a80b11967a5ee15cd2be67985a036f9ec11eafcf10865`. |
| Available schema-compatible cleaned candidate | `03_SYNTHETIC_TREMOR_GENERATION/data/all_participants_cleaned.csv`; 555,321 × 37; SHA-256 `85ba3ac2ed09fa0a6d6d68fb702dbc97b55a5b1cdf9469334e5520f778923c86`. |
| Persisted idle-filled output | `03_SYNTHETIC_TREMOR_GENERATION/data/all_participant_cleaned_idle_filled.csv`; 691,165 × 37; SHA-256 `eec678e5e9a798ea3a29ff6f7864b309d96a2dd7e8c329fa0f4b47bd5e33bd22`. `data/final/all_participant_cleaned_idle_filled.csv` is byte-identical. |
| Idle script inspected | `03_SYNTHETIC_TREMOR_GENERATION/scripts/add_idle_rows.py`; SHA-256 `aac136d271eea57ce20981ee77223d3699ef313414173b1fa88606ae2a45cb9d`; current `HEAD` `7888ed6b65e15ca5ead710a634d41691ea2f6df1`. |
| Pipeline wrapper inspected | `03_SYNTHETIC_TREMOR_GENERATION/scripts/run_pipeline.py`; SHA-256 `f7a3d4aea9930f2c6a3029619ff0791b9533d6f70263d2d0717f5986f2b9b17d`. |

The cleaned-candidate hash above supersedes an incorrect hash transcribed in the prior inventory addendum; it was re-hashed from the current file bytes. Its size and row count remain the same.

### Exact schema comparison

The idle script declares `EXPECTED_COLUMNS` as an exact ordered schema and rejects any different set or order. The available cleaned candidate and idle-filled output have that same 37-column order. The imported anonymized table does not.

The two schemas share these 20 exact names: `timestamp, elapsed_sec, dt, session_id, trial_id, task, action_type, event, button, drag, x, y, dx, dy, velocity, acceleration, direction_change, target_id, screen_width, screen_height`.

Anonymized-table-only names (23): `master_row_id, user_id, target_x, target_y, target_width, target_height, dt_original, dx_original, dy_original, velocity_original, acceleration_original, direction_change_original, dt_recalculated, dx_recalculated, dy_recalculated, vx_recalculated, vy_recalculated, velocity_recalculated, acceleration_recalculated, direction_change_recalculated_audit, vx, vy, source_file`.

Cleaned/idle-schema-only names (17): `participant_id, dt_raw, dx_raw, dy_raw, velocity_x_raw, velocity_y_raw, velocity_raw, dv_raw, acceleration_raw, x_normalized, y_normalized, velocity_x, velocity_y, target_x_normalized, target_y_normalized, target_width_normalized, target_height_normalized`.

Thus `43 − 37 = 6` is only the difference in column totals. It is **not** six extra columns that can simply be dropped: 23 names occur only in the imported table and 17 only in the 37-column schema. Same-named fields may also have different meanings or derivation histories; name intersection does not prove equivalence. The imported master has `user_id`, whereas the expected schema requires `participant_id`; no crosswalk was found. Absolute imported target geometry and audit/recalculation columns do not directly satisfy the normalized/raw-derived fields in the expected schema. No repository script was found that maps this imported 43-column file into the exact ordered 37-column input contract.

### Types, missingness, and generated-row signature

In the imported table, identifiers/labels are text, row/session/trial and screen/coordinate fields are integer-like, and measured/recalculated quantities are numeric. `drag` contains Boolean values (`False` 450,070; `True` 105,251) with no missing values. Missing values include 580 each in `dt, dx, dy`; 3,346 in velocity/`vx`/`vy` variants; 6,683 in acceleration variants; 56,994 in the recalculated direction-change audit field; and 2,534 in each target field. The 37-column candidate and idle output share types/schema when read with the idle script’s nullable Boolean handling for `drag`; the candidate has no null `drag` values. It has 580 missing values in `dt`/raw and dx/dy fields, 3,346 in velocity fields, 6,683 in `dv_raw`/acceleration fields, 1,157 in `direction_change`, and 2,534 in target ID/normalized geometry fields. The idle output adds 135,844 nulls each in `action_type,event,button,drag`; target ID/normalized geometry are null in 138,378 rows (the original 2,534 plus 135,844). It retains the candidate’s other missing-value counts.

The script’s `make_stationary_row` copies a preceding row, advances `timestamp` and `elapsed_sec`, sets `dt`/`dt_raw` to 10 ms in the declared time unit, keeps x/y fixed, clears action/event/button and sets nullable `drag` missing, sets raw and normalized movement/velocity/acceleration/direction-change fields to zero, and derives normalized x/y from screen dimensions. It creates rows only for `task == idle`, on a 100 Hz grid, filling a 30-second task interval. It adds no source/generated flag. Existing and generated rows are assembled with idle trials sorted chronologically. The current script calls `verify_original_rows` before writing; the check requires every input row, across all 37 fields, to occur in the output in the same relative order. The CLI refuses an existing output path.

In the persisted idle output, 135,844 rows are Idle with all four event metadata fields (`action_type,event,button,drag`) missing; no source-candidate row has that four-field signature, and no non-Idle output row has it. This equals both the total row increase and the increase in Idle rows (2,444 to 138,288). This is **strong supporting evidence / INFERRED** that these rows follow the generator’s pattern, but it is not a durable provenance marker: the schema cannot distinguish them from other records with those missing fields. No individual generated row is explicitly labeled.

Both candidate and output have 66 pseudonymous participants, one distinct session ID, and nine trials. Neither has exact duplicate full rows. These facts do not independently identify the actual input.

### Record-level comparison and historical input discovery

For the available 37-column candidate versus the persisted idle output, a multiset comparison excluding only `participant_id` and normalizing numeric representations found **90 exact 36-field row occurrences** in common. A relaxed event/position signature `(session_id, trial_id, task, action_type, event, button, drag, target_id, x, y)`, excluding participant and time, matched all 555,321 source occurrences; adding exact timestamp matched 546,835, leaving 8,486 timestamp discrepancies. For the 43-column anonymized CSV versus idle output, the shared 20-field exact row multiset has 26,911 matches. A narrower unique event/time key `(session_id, trial_id, task, action_type, event, button, drag, x, y, timestamp)` matches all 555,321 anonymized occurrences one-to-one; it is unique in both files. It establishes a strong record correspondence without participant IDs, but not field-for-field equivalence: among those matched keys, `dt`, `target_id`, `screen_width`, and `screen_height` agree on every row; `elapsed_sec` differs on 105,330; `dx/dy/velocity/acceleration/direction_change` differ on many rows. The shared-key outputs plus the 135,844 generated-signature rows account for the idle output by this key-level view. This does not recover the actual 37-column input or the missing conversion/run history. Both candidate and idle output have zero exact duplicate full rows.

Historical evidence discovered:

- Current `add_idle_rows.py` defaults to `03_SYNTHETIC_TREMOR_GENERATION/data/all_participants_cleaned.csv` and writes by default to `data/final/all_participant_cleaned_idle_filled.csv`. `run_pipeline.py` also defaults to that candidate and passes explicit `--input`/`--output` paths. This establishes configured defaults, not the actual invocation; the CLI permits alternate paths.
- Git history contains multiple revisions of the idle script. Examined recent revisions retain the same default input path and a 37-column expected schema/original-row check. Git history contains scripts but no tracked version of the named ignored input/output CSVs or run manifest tying their hashes together.
- Repository notebooks, scripts, documentation, and available execution/log files contain no command record or manifest for the specific persisted 691,165-row output. Notebook searches found no execution reference binding that output to an input hash.
- A prior full synthetic-generation run from the 555,321-row cleaned candidate reported **temporary** output of 709,849 rows (154,528 idle rows added), a 53/13 participant split and exit status 0. This was a separate run, not the present 691,165-row output (135,844 added); its temporary output hash was not bound to this persisted file. These historical run facts are retained here; the current audit does not claim the pipeline was reproduced in this checkout.
- The current default candidate is the most plausible **configured** input. The record mismatch means it is not verified as the actual input for this persisted output. An older version at the same path, alternate 37-column input, prior script version, or later output transformation is possible but **INFERRED only**; available evidence does not distinguish these possibilities.

### Verification status and exact missing evidence

**Transformation status: PARTIALLY VERIFIED.** The anonymized file and idle output have a unique event/time key correspondence for all 555,321 source rows, and 135,844 output-only rows match the generated-idle signature. The actual historical input remains **BLOCKED**: the anonymized CSV itself fails the script’s 37-column contract, the available 37-column candidate fails full-row preservation against this output, and no conversion or run record identifies the exact 37-column file used.

To verify the link, obtain the exact historical 37-column input used for the 691,165-row output (or a contemporaneous immutable input hash and recoverable file), the exact output hash, and a run record containing command/arguments, timestamp unit, script hash or source revision, environment, and exit status. Perform a full-row multiset/order reconciliation against those immutable files, accounting for every source occurrence as preserved, excluded with reason, or unmatched, and every output occurrence as source or generated. If the actual input was converted from the 43-column anonymized CSV, also obtain the exact conversion script/version/configuration and pseudonym mapping evidence (restricted crosswalk reference only), with per-column transformations and row accounting. A durable generated-row marker or per-trial generated-row counts captured at run time is needed to prove original-versus-generated identity beyond the current null-field signature.

| Claim | Status | Evidence |
|---|---|---|
| Current script’s expected input schema and behavior | **VERIFIED** | Exact schema guard and helper functions inspected; script not executed. |
| Imported 43-column file is directly acceptable to current idle script | **VERIFIED: NO** | Exact ordered schema fails; 23/17 name differences as listed. |
| Current default input path | **VERIFIED** | Script and wrapper both default to `data/all_participants_cleaned.csv`. |
| That path/file was actually used for persisted idle output | **BLOCKED** | No run binding; current candidate fails full-row preservation comparison against the output. |
| Anonymized-source records correspond to output rows | **PARTIALLY VERIFIED** | All 555,321 have unique matching event/time keys; many derived values differ and source IDs have no crosswalk. |
| 135,844 output rows follow generated idle-row signature | **PARTIALLY VERIFIED / INFERRED** | Count equals row delta and Idle increase; all four metadata values are missing, as code specifies, but no provenance flag exists. |
| Exact input bytes and historical transformation execution | **BLOCKED** | The actual 37-column input and contemporaneous run record are unavailable. |

No broader repository audit is implied by this focused finding.
