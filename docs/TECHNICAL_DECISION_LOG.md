# Technical Decision Log

## TD-2026-12-16-01 — Keep validation results in unique run folders

- **Context:** The default `04_DATA_VALIDATION/data/results/` contains historical CSVs, plots, and a report. The runner writes fixed filenames and would overwrite them.
- **Decision:** Execute with `--outdir` set to a new run-specific directory. Preserve every previous result directory; designate only `audit_run_repro_20261216T000000Z/` as the final audit reference.
- **Alternative considered:** Run with defaults. Rejected because it overwrites prior evidence.
- **Consequence:** The runner itself still does not create a run manifest; this audit adds an execution manifest alongside the outputs.

## TD-2026-12-16-02 — Include condition and task in trial selection

- **Context:** 116 test trial keys contain both clean and tremor rows. Original selection used participant/session/trial only, so signal and spatial calculations mixed both conditions.
- **Decision:** Select rows using participant, session, trial, task, and metadata `tremor_status` in both signal and spatial validation.
- **Alternative considered:** Change Phase 03 identifiers or rewrite test data. Rejected because source data and generation semantics must remain unchanged; selection can be corrected locally and minimally.
- **Consequence:** Corrected condition-specific signal and spatial metrics differ from the original reports. The old run folders remain preserved and are explicitly labeled superseded.

## TD-2026-12-16-03 — Do not assign cross-dataset similarity pass/fail

- **Context:** The prior report concluded RobustPDX spatial distributions were “comparable” merely if the reference loaded. The implemented comparisons have no practical margins, cluster-aware inference, or multiple-comparison adjustment; tasks and display scales are unmatched.
- **Decision:** Replace the unsupported conclusion with an explicit descriptive-only statement. Classify feature similarity as insufficient evidence, and amplitude/frequency cross-reference as not comparable.
- **Alternative considered:** Infer similarity from non-significant p-values, similar means, or small effect sizes. Rejected because those do not establish equivalence, and the tests' independence assumptions are not met.
- **Consequence:** Internal synthetic-consistency checks can pass while the scientific similarity conclusion remains insufficient evidence.

## TD-2026-12-16-04 — Report event checks narrowly

- **Context:** The generator intentionally perturbs move, press, release, and double-click events. The validation check tests rows outside that set for unchanged coordinates; older report wording said all non-move events were preserved.
- **Decision:** Report targeted event count and non-target rows checked separately. Do not claim event-count preservation or unchanged standard non-move actions.
- **Consequence:** The event check's zero violations has a precise, limited interpretation.

## TD-2026-12-16-05 — Run RobustPDX through its existing API

- **Context:** `src/validation_robustpdx.py` defines the RobustPDX feature extraction function but no CLI main. The supported orchestrator imports and calls it before statistics.
- **Decision:** Preserve the current architecture; invoke the public function independently for an isolated check and run the existing full entry point twice for end-to-end comparison. No new CLI or duplicate orchestration was added.
- **Evidence:** 261 raw records, 8,072 parsed points, and 718 eligible traces; module output hashes match full-run RobustPDX tables, and two complete output trees matched 18/18 files.
- **Consequence:** Execution is verified while scientific comparability remains limited by task/scale mismatches and repeated observations.

## TD-2026-12-16-06 — Keep validation artifacts local and commit hash evidence

- **Context:** Repository `.gitignore` excludes `04_DATA_VALIDATION/data/`, including the raw reference and derived run folders.
- **Decision:** Preserve all generated output folders locally; track documentation and a metadata-only execution manifest containing input/source/output hashes. Do not force-add raw reference data or generated plots/CSVs.
- **Consequence:** The committed evidence identifies local results by hashes; actual ignored artifacts remain available only in this checkout.

## TD-2026-12-16-07 — Preserve false tokens in RobustPDX point parsing

- **Context:** The point-field delimiter is `s`; encoded Boolean `false` contains the same letter. A direct parser check and full input token count showed 2,324 false flags were lost as missing. This understated false/outside-target counts and omitted some r1 centerline distances.
- **Decision:** Protect `false` case-insensitively before delimiter splitting and restore it before Boolean interpretation. Keep the raw field format, coordinate data, and statistical definitions unchanged.
- **Evidence:** After the correction all 8,072 point flags are parsed (5,748 true, 2,324 false, zero missing); corrected module outputs match the full run, and two complete runs match 18/18 output hashes. Four geometry comparison values/hashes are unchanged.
- **Consequence:** Percent-inside-target and r1 centerline summary outputs are corrected. Cross-dataset scientific similarity remains insufficiently evidenced.

## TD-2026-12-16-08 — Make the existing offline extractor the API calculation authority

- **Date:** 2026-12-16 (new API work date; prior implementation history is not restated as a new historical decision).
- **Decision:** Add `05_ML_MODELS/common/feature_extraction.py` as a versioned facade that delegates feature calculation to the existing optimized offline extractor. Route the existing window generator through that facade while preserving the original DataFrame extractor as the regression reference.
- **Reason:** The offline formulas and corrected dataset schema are the current ML reference. A separately rewritten formula set could drift and make matching column names misleading.
- **Alternatives considered:** Reimplement all 46 formulas in a new module; refactor formula ownership in one broad change; or leave no reusable API. A duplicate implementation was rejected; a broad refactor was avoided to keep the parity surface narrow; no API would leave the offline generator disconnected from the proposed ML boundary.
- **Consequence:** Offline code now shares one row extraction calculation through the public API boundary. The API accepts already enriched offline trial rows; raw desktop-event enrichment remains unimplemented.
- **Evidence:** `windowing._extract_window_features_from_arrays()` remains the calculation source; `test_feature_extraction.py` compares the facade to static legacy DataFrame outputs, and `tests/test_data_ml_contracts.py` exercises the generator in temporary output directories.
- **Status:** FINAL for the offline facade and current offline semantics; this is not a desktop compatibility decision.

## TD-2026-12-16-09 — Keep labels, conditions, and metadata outside feature values

- **Date:** 2026-12-16.
- **Decision:** `FeatureWindow.values` contains exactly the approved ordered 46 feature values. It carries schema/window/coordinate provenance separately and does not infer a class or include `tremor_status` in the vector.
- **Reason:** The ML schema separates features from target labels and clean/tremor condition metadata; leaking metadata into model inputs would change the approved feature contract.
- **Alternatives considered:** Return a combined row containing features, labels and condition; add condition to the feature vector; infer labels from task names. Rejected because these alter the model input/target semantics and blur inference with training metadata.
- **Consequence:** The caller maintains labels and condition metadata separately; runtime inference receives only the ordered vector plus schema/window metadata.
- **Evidence:** `ml_schema.json`, `feature_columns.json`, `training_metadata.json`, and exact-order assertions in `05_ML_MODELS/tests/test_feature_extraction.py`.
- **Status:** FINAL for API output shape.

## TD-2026-12-16-10 — Leave the desktop raw-event adapter blocked pending compatibility decisions

- **Date:** 2026-12-16.
- **Decision:** Do not convert `MouseIoEvent` into model features in this change. Record coordinate and event requirements in the ML handoff, but do not choose a coordinate scale or button/double-click mapping.
- **Reason:** Offline training uses enriched browser-collected events; desktop supplies physical-pixel mouse-hook events and may coalesce moves. No proven conversion or parity fixtures currently authorize equivalence.
- **Alternatives considered:** Normalize by screen dimensions, scale desktop pixels, copy formulas into desktop, or map every native press to the generic press event. Rejected because each would silently choose unverified model-input semantics and cross the ML/desktop ownership boundary.
- **Consequence:** Desktop live feature generation remains BLOCKED; no Phase 06/07 code or event contract is changed.
- **Evidence:** `07_DESKTOP_APPLICATION/ML_INTEGRATION_CONTRACT.md`, `07_DESKTOP_APPLICATION/src/tremorshield_desktop/runtime_factory.py`, `06_ADAPTIVE_KALMAN_FILTER/src/tremorshield_filter/windows_io/events.py`, and the missing shared raw-event golden fixtures.
- **Status:** BLOCKED pending ML/data owner and desktop developer decisions.

## TD-2026-12-16-11 — Keep API output explicit when no accepted window exists

- **Date:** 2026-12-16.
- **Decision:** Return `FeatureExtractionResult(status="incomplete", windows=(), reason=...)` when empty input or offline window acceptance produces no windows; raise `FeatureInputError` for missing required columns and mixed trial/condition boundaries.
- **Reason:** Insufficient data must not be represented by fabricated zero features or passed to inference as a valid vector.
- **Alternatives considered:** Return a zero-filled 46-vector; return a vector of NaNs; silently omit the reason. Rejected because downstream imputation could make an incomplete event window look valid.
- **Consequence:** Callers must check `status` and only submit complete windows to inference. Existing offline window acceptance rules remain authoritative.
- **Evidence:** Empty/insufficient/short-trial and mixed-condition tests in `05_ML_MODELS/tests/test_feature_extraction.py`.
- **Status:** FINAL for the current API contract.
