# TREMORSHIELD: Fix List Before Adaptive Kalman Filter and Desktop Phases

This is an actionable readiness checklist based on the current repository snapshot. Complete it in order, recording evidence for each item. It covers consistency and reproducibility through ML, plus the interfaces the next phases will need. It does **not** specify or implement a Kalman filter, EMA, or stabilization algorithm.

Status labels:

- **Confirmed** — directly visible in repository files/artifacts.
- **Blocked verification** — source/input/runtime needed to determine the final fix.
- **Decision needed** — the project owner must choose and record the intended contract.

## P0 — Restore a reproducible data-to-ML baseline

These are phase-entry blockers: without them, later integration would be built against uncertain data and model contracts.

- [ ] **Provide and identify the canonical raw collection dataset.** **Confirmed:** no collection CSV is present in the checkout. Preserve originals read-only; record source, collection date/version, schema, row count, participant count, task counts, timestamp units, and a cryptographic hash in a data manifest. Do not commit sensitive participant data unless its consent and data policy allow it.
- [ ] **Run the cleaning stage against the canonical input.** **Blocked verification:** `02_DATA_CLEANING/scripts/final_clean.py` expects `02_DATA_CLEANING/data/raw/*.csv`, but the data folder contains only a placeholder. Save outputs to a clean, documented location and record input/output hashes and per-file row counts.
- [ ] **Reconcile the collection → cleaner schema.** **Confirmed risk:** the browser collector emits `elapsed_sec`, `dt`, target fields, etc.; cleaning expects `screen_width`/`screen_height` and creates a 37-column contract. Compare actual exported headers from real collection sessions with cleaner required columns. Document optional fields, units, event names, and whether each task/trial identifier is stable.
- [ ] **Make participant pseudonyms stable across reruns.** **Confirmed:** the cleaner assigns `Participant_XX` by sorted input filenames, so adding/removing a file can renumber people. Use a stable anonymized-ID manifest stored securely outside source control, or a deterministic keyed mapping with an explicit key-management policy. Never commit a mapping that reveals identities.
- [ ] **Make idle reconstruction honor its caller's paths.** **Confirmed:** `run_pipeline.py` accepts `--input` and `--outdir`, but `add_idle_rows.py` uses fixed CWD-relative input/output constants; the pipeline launches it without passing paths. Refactor the standalone script to accept explicit arguments and pass resolved paths from the pipeline. Verify output is separate from the raw/clean source and repeat runs do not modify originals.
- [ ] **Use repository-anchored or explicit paths throughout the pipeline.** **Confirmed:** the generator, idle script, windowing command, and trainer mix paths relative to CWD. Resolve paths from the script/repository or require CLI paths, and fail early with actionable messages. Test invocation from repository root and from another working directory.
- [ ] **Create a clean, canonical four-label window dataset.** **Confirmed:** current `common/windowing.py` defines navigation/clicking/dragging/idle and folds `target_selection` into clicking. Existing comparison artifacts have five labels, including `target_selection`, and tracked feature tables are described as an older schema. Regenerate windows only from the verified split outputs and record their source hashes/configuration.
- [ ] **Regenerate and independently verify model metrics on that four-label dataset.** **Confirmed:** checked-in RF metrics (accuracy 0.7651, balanced accuracy 0.7304, macro F1 0.7305) belong to artifacts with a five-label target distribution. Mark old reports/results as historical, retain them, and place new run results in a distinct, dated/versioned run directory. Do not claim the old scores represent the current four-label task.

## P1 — Lock down data semantics and split integrity

- [ ] **Approve and publish the task-to-context mapping.** **Decision needed:** the current mapping combines `normal`, `fast`, `slow` as `navigation`; `click`, `double_click`, `precision`, `target_selection` as `clicking`; `drag` as `dragging`; and `idle` as `idle`. Confirm whether precision selection truly belongs inside clicking, whether idle is an ML context, and whether any task should be excluded. Use the same mapping in collector docs, windowing, reports, and desktop integration.
- [ ] **Define one schema contract for every stage.** Add versioned schemas for collection rows, cleaned rows, synthetic rows, windows/features, model inputs, and predictions. Include required/optional columns, data types, units, null rules, event vocabulary, label vocabulary, coordinate frame, and schema version. Validate each input before processing.
- [ ] **Verify timestamps and units using real samples.** Confirm timestamp source (monotonic vs wall clock), seconds vs milliseconds, timezone relevance, precision, duplicate timestamps, ordering, gaps, and clock resets. The window code guesses seconds/milliseconds from median deltas; replace guesswork with declared units or a validated explicit configuration.
- [ ] **Document and verify duplicate handling.** The cleaner removes exact duplicate full rows. Confirm that this is the intended rule using actual data and report removed counts. Do not deduplicate based on coordinates alone: repeated stationary positions can be valid time samples. Also inspect equal timestamps with differing positions/events and specify whether/how those are retained.
- [ ] **Specify invalid-row and outlier policy.** Document current removal of missing essential values, nonfinite core values, invalid screen bounds and out-of-screen coordinates. Decide how to handle nonfinite derived values, impossible speeds/accelerations, long gaps, and zero/negative time deltas. Preserve raw values and report counts before any correction/removal.
- [ ] **Check synthetic data is distinguishable from observed data.** Clearly label original vs generated rows and synthetic-vs-clean conditions. Ensure generated idle rows do not become fake movement events. Explain that configured pixel tremor amplitudes are simulation parameters, not clinical measurements.
- [ ] **Assert participant and session separation in ML inputs.** Participant-wise split is implemented upstream, which is appropriate for generalization to unseen users. **Confirmed gap:** trainer does not verify that participants/sessions do not overlap between its supplied train and test files. Add preflight checks and save split membership/manifest with each run. Ensure all windows from a participant remain in exactly one split.
- [ ] **Review window overlap and evaluation independence.** Windows overlap by 400 ms at 500 ms duration / 100 ms stride. Keep them within participant split; report participant-level performance or uncertainty where feasible, because windows are correlated and are not independent subjects.
- [ ] **Check leakage explicitly.** Maintain an allowlist of model features and a denylist of target, participant/session/trial/window IDs, source task, split, timestamps/bounds, and synthetic-condition metadata unless an approved experiment explicitly studies them. Add a validation assertion that no target-derived/provenance column enters X.

## P1 — Make the ML artifact usable and reproducible

- [ ] **Make trainer configuration explicit.** Replace implicit CWD inputs/outputs with CLI options or a config file. Validate target presence, expected label set, no empty splits, numeric feature set, identical train/test feature schemas, finite/NaN handling, and classes present in train/test. Log final feature names and their exact order.
- [ ] **Record the experimental protocol.** Store random seeds, participant split, window size/stride/minimum-event parameters, task mapping, feature list/order, preprocessing, classifier hyperparameters, package versions, source revision and input hashes next to each result.
- [ ] **Save the fitted pipeline if downstream inference requires it.** **Confirmed:** the trainer evaluates in memory but writes no serialized model. Persist the full preprocessing-plus-classifier pipeline (imputer and classifier; include scaler where relevant) under a versioned artifact name. Include a manifest with expected schema, feature order, labels, package versions, and training data provenance. Never overwrite a prior artifact silently.
- [ ] **Add a separate load-and-predict entry point.** It should load the saved pipeline, validate the incoming feature schema/order, return class label and—if needed—probabilities only when the chosen estimator supports them, and report the model version. Test round-trip predictions from the in-memory model against the reloaded artifact. The desktop app should call this stable interface rather than copy training logic.
- [ ] **Use clear model names.** Rename presentation text “Linear Regression (Logistic)” to “Logistic Regression”; it is not linear regression. Keep result filenames traceable and do not conflate classifier comparisons with the selected production model.
- [ ] **Publish class-level evaluation, not only aggregate scores.** Save label order, per-class precision/recall/F1/support, raw and normalized confusion matrix, balanced accuracy, macro F1, and overall metrics. Verify all four classes occur in the intended test set. Describe class imbalance and limitations. Do not select the model based solely on accuracy.
- [ ] **Choose and document probability/confidence behavior.** **Decision needed:** determine whether downstream context selection uses hard labels, class probabilities, or another confidence representation. Random Forest supports class probabilities, while current Linear SVM does not expose calibrated probabilities by default. Define behavior for low confidence/unseen classes before desktop integration; do not invent an ICS implementation as part of this checklist.
- [ ] **Set an inference latency and input-window contract.** Agree on required feature window duration/stride, event buffering, warm-up behavior, and acceptable prediction latency for desktop integration. Measure on the target machine after the environment is available.

## P1 — Harden collection and file handling

- [ ] **Validate collection identifiers.** **Confirmed security issue:** the server uses client-supplied `user_id` in filesystem paths and filenames without a safe-character/length policy. Validate it against an allowlist and keep generated storage names separate from display IDs; verify resolved output paths remain under the collector data directory.
- [ ] **Remove the default admin credential.** **Confirmed:** `ADMIN_TOKEN` falls back to `changeme`. Require a strong configured secret in deployed environments, fail closed if absent, compare safely, and document secret provisioning. Do not expose admin endpoints without authentication/rate limits and HTTPS.
- [ ] **Validate incoming WebSocket messages.** Check required keys, types, finite coordinates/times, known task/event values, payload sizes, and session ownership. Handle malformed messages predictably and prevent unbounded in-memory buffering or arbitrary session/task writes.
- [ ] **Verify session lifecycle and timestamp continuity.** Test task transitions, repeated finish/disconnect, partial batch loss, event ordering, and combine/ZIP behavior. Ensure two sessions cannot reuse or overwrite files and that outputs have stable encoding/schema.
- [ ] **Document privacy, retention, and consent.** Collection involves participant movement data and may involve email transfer. Specify consent, anonymization limits, storage access, retention/deletion, transfer encryption, and what participant identifiers mean before collecting real study data.

## P2 — Reconcile documentation, dependencies, and repository artifacts

- [ ] **Correct phase status everywhere.** State that phases 01–05 contain source code but are not reproducible in this checkout without source data/runtime. State that 06 is placeholder documentation, 07 is placeholder documentation, and 08 is a static preview. Avoid wording that implies working stabilization or desktop integration.
- [ ] **Separate current implementation from intended architecture.** Document only implemented collection/cleaning/synthetic generation/validation/windowing/classification as current. Keep Kalman, EMA, intent estimation, ICS and stabilized cursor output clearly marked planned unless verified code is added in a later phase.
- [ ] **Consolidate setup instructions.** Provide one root-level environment/setup guide with supported Python version and phase-specific requirements. Resolve conflicting/broad vs heavily pinned requirement files; use a lock/constraints file generated from a tested environment. Avoid claiming versions are tested until installed and run.
- [ ] **Inventory generated files and provenance.** Keep raw data immutable, generated outputs in ignored/output locations with manifests, and research results with run provenance. Identify which copies under `05_ML_MODELS/data/windows` are canonical, generated, or archival. Preserve notebooks/results until their purpose/provenance is understood.
- [ ] **Review archives and ignored files safely.** Do not delete old CSVs, plots, notebook, or model/result artifacts based only on age/name. Archive only after confirming provenance and dependency, and retain a clear index. Remove only verified cache/temp products; never remove raw data or the only model artifact.
- [ ] **Review model licensing and use constraints.** Record data/model licenses and whether the current synthetic/RobustPDX-derived research artifacts may be redistributed or included in a desktop application.

## P2 — Validation and phase handoff

- [ ] **Install a reproducible Python environment on the intended Windows development machine.** **Blocked verification:** this audit environment had no discoverable Python executable. Record `python --version`, dependency resolution, and OS details.
- [ ] **Run non-destructive stage checks.** Use temporary output directories to test: Python syntax/imports; collection backend startup and schema; cleaner on representative copied raw files; duplicate semantics; idle reconstruction invariants; deterministic rerun hashes; generation output/schema; participant leakage assertions; window boundary/timestamp/zero-dt cases; all four labels; feature ordering; training/evaluation; model save/load/predict parity.
- [ ] **Run an end-to-end fresh pipeline.** With canonical data, execute from repository root and a different CWD, using explicit paths. Compare run manifests and ensure original raw inputs and previously saved artifacts remain unchanged.
- [ ] **Set acceptance gates for ML phase exit.** At minimum: valid four-label dataset; no participant leakage; reproducible split and features; model artifact loads; inference output schema is stable; per-class results reviewed; no unresolved high-severity data/security defects; tests and environment recorded.
- [ ] **Define phase interfaces before implementation begins.** Document how the desktop phase obtains cursor samples, timestamps, current context/model output, confidence (if used), and cursor output; specify coordinate system, rate, error handling, and safe fallback. Define ownership boundaries between the ML inference adapter and the desktop runtime. Do not implement filtering here.
- [ ] **Only after the preceding gates pass, begin the Adaptive Kalman Filter and desktop application phases.** Keep filtering algorithm evaluation separate from task-classification evaluation, and preserve an unfiltered baseline for later comparison.

## Confirmed versus still unverified

### Confirmed in this checkout

- Current windowing label map has four outputs; saved comparison artifacts include `target_selection` as a fifth output.
- Participant-level splitting exists in synthetic generation; the trainer does not itself assert disjoint participant sets.
- Trainer path/output behavior depends on the current working directory.
- Generator's idle reconstruction script uses fixed paths despite pipeline input/output arguments.
- No serialized estimator or standalone prediction loader is present.
- Collector uses unsanitized client `user_id` in paths and a default `changeme` admin token.
- The canonical raw collection and cleaned input datasets are not present in the repository snapshot.

### Must be verified once data/runtime is supplied

- Real collection CSV schema consistency, data loss, timestamps, labels, missing/invalid values, outliers, duplicates and coordinate bounds.
- Whether current cleaning rules preserve all valid sessions and whether any historical saved result was generated from the intended participant split.
- Fresh four-label per-class model performance and suitability for downstream use.
- Actual script syntax/import/runtime behavior, dependency compatibility, Windows collector behavior, and desktop inference latency.

## Ready-for-next-phase decision

Do not call the repository ready for Adaptive Kalman Filter/desktop implementation until all P0 items and the P1 data split, schema, artifact, and security gates are complete or explicitly accepted as documented limitations. This checklist is a plan; its checked/unchecked state must be updated with actual evidence as work is performed.
