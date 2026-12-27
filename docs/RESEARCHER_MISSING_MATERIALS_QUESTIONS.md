# Researcher Missing Materials and Questions

> Snapshot note: this dated researcher request describes prior/local inventories, not the current integration checkout. See AUDIT/PROJECT_AUDIT.md for current availability. Its unavailability here is not evidence that a reported run never existed.

Prepared 2026-12-16 from the repository state. This is a request for clarification and source materials, not a claim that every listed historical file was ever saved. No original evidence register was found at `docs/RESEARCH_EVIDENCE_REGISTER.md`; this document does not replace it.

## Current inventory snapshot

- Phase 03 now contains `all_participants_cleaned.csv`, idle-filled inputs, train/test combined and clean/synthetic CSVs, `tremor_metadata.csv`, `participant_split.csv`, and `run_config.json` under `03_SYNTHETIC_TREMOR_GENERATION/data/`. Some files are ignored/local-only. A current run manifest is not present alongside those `data/final` outputs; distinguish them from the manifests and outputs in `05_ML_MODELS/data/windows/window_generation_corrected_20261215T161742Z/`.
- Phase 04 archived output is present, including the 440-row trial table, frequency and amplitude summaries, plots, reports, and full-run manifests under `04_DATA_VALIDATION/data/results/robustpdx_full_20261216T1/` and `...T2/`. Both summary CSVs contain 440 tremor trials, 54 skipped frequency checks, mean absolute frequency error `0.1451128844 Hz`, amplitude/RMS correlation `0.9594940293`, and 311,239 clean rows with zero coordinate violations and zero maximum error. These are archived results tied by manifests to current inputs/code; they do not establish reproducibility of an older run whose manifest/sources are missing.
- The supplied request mentions 0.147 Hz and 0.919 correlation. Neither matches the present T1/T2 summary values. Please identify which archived run/source these figures came from. We should not silently substitute one result for another.
- Four-class ML datasets, a participant split table, four model artifacts, a 46-column JSON, pinned requirements, notebooks, training scripts, metadata, screenshots, and a historical provenance audit are present. Audits still say exact historical dataset hashes/split-to-model linkage and artifact training provenance are not established. Several other data generations and older five-class evaluation outputs coexist; do not combine them as a replacement historical training set.
- No LaTeX `.tex` or `.bib` source, manuscript PDF, or official conference template was found in the repository file inventory. The existing Springer Nature material is discussed as a candidate, not verified as the ICHCSC proceedings template.
- Stage 4 filter experiment source/configuration/result materials were not found in the repository inventory. Phase 06 and desktop implementation directories remain placeholders. Therefore the listed comparison defaults could not be verified against implementation source.
- Browser collection code uses `clientX`/`clientY` (CSS viewport coordinates). The cleaner derives normalized position from coordinate and screen dimensions; Phase 03 consumes normalized trajectory columns. A Windows physical-pixel event implementation, and documented handling for DPI scaling, browser zoom, or device pixel ratio, were not located. Offline feature generation has 46 columns, but equivalence to desktop input coordinates is unestablished.

## A. Essential files required for reproducibility

### A1. Phase 03 source and run provenance

- **What is missing?** A source/input manifest that binds the specific cleaned input, generation scripts/configuration, outputs, hashes, package versions, command, and run time for the archived Phase 03 files. The current outputs exist, but the older requested “original validation run manifest” was not located beside them.
- **Why is it needed?** To trace Phase 04 outputs to exact Phase 03 input bytes and distinguish archived evidence from a reproducible run.
- **Expected file/information:** Original `pipeline_manifest.json` (or equivalent), exact input and output SHA-256 values, script revision/hash, full command/arguments, seed/config, timestamp units, package versions, and any dirty-source snapshot.
- **Suggested location:** `03_SYNTHETIC_TREMOR_GENERATION/data/final/` or a clearly named immutable run directory under `03_SYNTHETIC_TREMOR_GENERATION/data/runs/<run-id>/`.
- **Can proceed without it?** Report current file identities and inspect available code/results; a new isolated run could be a new result if explicitly authorized later.
- **Blocked until supplied:** Claiming that an earlier Phase 04 archive is reproducible from its original Phase 03 run.

### A2. Cleaned source trajectory inputs and source history

- **What is missing?** Original cleaned trajectory input(s) and complete upstream row-accounted cleaning lineage. A cleaned combined candidate exists, but the original participant files and consent/source history are not established.
- **Why is it needed?** To independently recreate synthetic generation from its canonical inputs and verify preservation against the intended clean trajectories.
- **Expected file/information:** Exact cleaned CSV used by the claimed run, any per-participant source CSVs if retained, hashes, cleaner version/command, row-removal/deduplication counts, timestamp units, and source-to-clean provenance.
- **Suggested location:** `03_SYNTHETIC_TREMOR_GENERATION/data/source/` (with access/permission notes kept separately in the restricted project records).
- **Can proceed without it?** Analyze the available generated files and their embedded ground truth, with provenance limitations stated.
- **Blocked until supplied:** Independent end-to-end generation from original inputs and full upstream lineage claims.

### A3. Phase 04 source run identity

- **What is missing?** If a historical run distinct from current `robustpdx_full_20261216T1/T2` is intended, its exact manifest, source snapshot, and inputs are missing or unidentified.
- **Why is it needed?** The current archived manifests identify current run inputs and environment, while older narrative values may belong to different code or inputs.
- **Expected file/information:** The named historical run's `execution_manifest.json`, exact output directory/archive, validation source hashes/commit, and associated Phase 03 input hashes.
- **Suggested location:** `04_DATA_VALIDATION/data/results/<original-run-id>/`.
- **Can proceed without it?** Describe and check current archived runs as separate runs.
- **Blocked until supplied:** Attributing older reported values to the current run or claiming byte-for-byte historical reproduction.

## B. Historical experiment evidence

### B1. Identity of tremor validation metrics

- **What is missing?** The identity/source for the stated 0.147 Hz mean error and 0.919 amplitude/RMS correlation; newest report states 0.1451 Hz and provides its own archived result. Per-trial frequency skips are listed in result files, but the historical source for the alternate figures is unclear.
- **Why is it needed?** These values differ and may refer to different run inputs/code or rounding.
- **Expected file/information:** Run ID or report/table containing 0.147 and 0.919, its `execution_manifest.json`, and the precise rule/column used for each statistic.
- **Suggested location:** Existing `04_DATA_VALIDATION/data/results/<run-id>/` archive.
- **Can proceed without it?** Report the newest archived run’s values with its own manifest and keep older values explicitly unresolved.
- **Blocked until supplied:** Reproducing or reconciling the alternate historical claims.

### B2. 440 trials, 54 skipped checks, RMS correlation, clean preservation

- **What is missing?** No currently missing table for the latest archive: a 440-row trial CSV, frequency table, amplitude table, summary, reports, and run manifest exist. The original historical inputs/manifest may differ from this archive.
- **Why is it needed?** Row-level outputs establish what was archived; exact original inputs and code snapshot establish whether it can be independently repeated.
- **Expected file/information:** If referring to an earlier result, its inputs and manifest as in A3. Otherwise confirm the latest `robustpdx_full_20261216T2` archive is the intended reference and clarify the 0.147/0.919 values.
- **Suggested location:** Current run directory or its immutable source archive.
- **Can proceed without it?** State that the latest archive reports 440 trials, 54 skips, 0.1451 Hz, and 311,239 clean rows, while separately identifying what its manifest ties to. The archived calculations can be inspected; this question alone does not authorize rerunning them.
- **Blocked until supplied:** Independent reproduction of a different historical run or resolution of the discrepant metrics.

### B3. Stage 4 filtering experiment package

- **What is missing?** Scenario-generation code, scenario configurations, original and rerun JSON results, calculation code/results for RMS, lag and overshoot, filter parameter/configuration files, calibration settings, experiment seeds, and run manifests were not found. Existing filter directories are placeholders.
- **Why is it needed?** To identify original versus rerun results, verify equations/defaults, and reproduce comparisons. Local processing time alone cannot establish end-to-end performance.
- **Expected file/information:** Original and rerun archives (including `*.json` results), scenario generator/configs, source commit/hash, seeds, filter init/calibration configs, metrics implementation, environment, command and per-run manifest. Please include the source documenting `q=600 px²/s³`, `r=4 px²`, EMA `alpha=0.30`, reference interval `1/60 s`, and accepted `dt=1–200 ms`.
- **Suggested location:** `06_ADAPTIVE_KALMAN_FILTER/experiments/<original|rerun>/<run-id>/`.
- **Can proceed without it?** Preserve any existing separately archived files if provided and describe source-code availability. No such result package was located here.
- **Blocked until supplied:** Verifying the defaults against actual code, computing or reproducing the metrics, and reporting reproducible end-to-end performance.

## C. ML training provenance

### C1. Canonical four-class train/test generation and split

- **What is missing?** The exact historical training and testing CSV bytes used to fit the candidate Random Forest and the matching participant-level split manifest are not linked conclusively to a model artifact. Current and historical feature tables and generation families coexist.
- **Why is it needed?** Identical row counts/supports do not establish exact dataset identity; combining generations would change the historical experiment.
- **Expected file/information:** Canonical `train_ml_features.csv`, `test_ml_features.csv`, SHA-256 values, generation manifest, participant assignment table, source dataset/run ID, mapping/label version, and confirmation these are the files used for the model under discussion.
- **Suggested location:** `05_ML_MODELS/data/canonical_four_class/<run-id>/`.
- **Can proceed without it?** Inspect existing candidate datasets, artifacts, and archived evaluations separately.
- **Blocked until supplied:** Historical training/evaluation reproduction and attribution of candidate performance to a canonical split.

### C2. Original training code, notebook state, and run logs

- **What is missing?** Definitive original executable training source/state and complete logs bound to the exact dataset and saved Random Forest artifact. Candidate scripts/notebooks are present, but provenance audit flags identity/linkage questions.
- **Why is it needed?** A notebook or script in the repository does not by itself prove it created the supplied artifact or screenshot metrics.
- **Expected file/information:** Original `.ipynb` (including outputs) or `.py`, executed cell state, exact command, full console/training logs, run date, environment lock, and run manifest linking input hashes, source hash, model hash, and metrics.
- **Suggested location:** `05_ML_MODELS/experiments/provenance/<run-id>/`.
- **Can proceed without it?** Report artifact compatibility and existing archived metrics without asserting training reproduction.
- **Blocked until supplied:** Claiming independent reproduction of historical training.

### C3. Model artifact and preprocessing contract

- **What is missing?** Local artifacts and a 46-feature JSON exist, but a trusted original model hash/run binding, complete preprocessing configuration as used historically, and artifact-adjacent training manifest are absent or unverified.
- **Why is it needed?** A locally calculated hash identifies the file but does not establish who produced it or which run it represents.
- **Expected file/information:** Confirm the canonical artifact path (currently `05_ML_MODELS/models/random_forest/random_forest.joblib`), trusted source hash, artifact provenance, `feature_columns.json`, preprocessing/label mapping config, and sibling `run_manifest.json` or equivalent.
- **Suggested location:** `05_ML_MODELS/models/random_forest/` with a manifest naming dataset and source hashes.
- **Can proceed without it?** State local loadability/interface facts and clearly label historical provenance unverified.
- **Blocked until supplied:** Verifying training origin or asserting the artifact's historical evaluation lineage.

### C4. Training environment and permission records

- **What is missing?** Historical package versions may be partly inferable from metadata/locks, but the exact executed environment and authoritative dataset source/consent/redistribution permission records are not established.
- **Why is it needed?** Environment supports computational repeatability; permission records support lawful/ethical use and sharing.
- **Expected file/information:** Exact Python and package lock/export, OS/runtime, dataset source/owner and collection date, consent/IRB or exemption status as applicable, license/redistribution terms, and permission scope for research, publication, and repository inclusion.
- **Suggested location:** `05_ML_MODELS/experiments/provenance/<run-id>/environment.txt`; permission records may be summarized in `docs/DATA_COLLECTION_AND_PROVENANCE.md` without exposing sensitive documents.
- **Can proceed without it?** Keep existing dataset/model local and describe technical compatibility only.
- **Blocked until supplied:** Reproduction under the claimed historical environment and claims about consent, authorization, or redistribution rights.

## D. Manuscript and conference requirements

### D1. Canonical manuscript source and assets

- **What is missing?** No exact LaTeX source corresponding to the supplied nine-page PDF, original figure files, bibliography, build instructions, or build log were found in the repository.
- **Why is it needed?** To identify the canonical manuscript and ensure any future editing/build corresponds to the supplied paper rather than a reconstructed approximation.
- **Expected file/information:** Exact `.tex` source, figure assets, `.bib`, class/style files, build command/engine, dependency notes, and successful or original build log; identify which PDF/source version is canonical.
- **Suggested location:** `manuscript/source/` (or `docs/manuscript/source/` if that is the established project convention).
- **Can proceed without it?** Inventory scientific evidence gaps and request materials.
- **Blocked until supplied:** Reproducible build or source-level manuscript revision.

### D2. Official ICHCSC proceedings template

- **What is missing?** Official conference template/formatting instructions and confirmation of the applicable proceedings requirements. Existing Springer Nature files are not verified as the official ICHCSC template.
- **Why is it needed?** Conference-specific class, page limits, reference style, and submission rules can differ from a generic publisher template.
- **Expected file/information:** Official current template archive or URL, author instructions, page limit, anonymization rules, and confirmation of proceedings publisher/track.
- **Suggested location:** `manuscript/template/official_ichcsc/` plus a short source/version note.
- **Can proceed without it?** Preserve manuscript source and identify formatting uncertainties.
- **Blocked until supplied:** Applying a conference template or claiming compliance.

## E. Technical implementation clarifications

### E1. Coordinate-system provenance and conversion

- **What is missing?** Browser implementation is visible and uses CSS viewport `clientX/clientY`; cleaner normalizes coordinate/screen-dimension values; Phase 03 operates on normalized coordinates. A Windows physical-pixel event implementation and a conversion contract were not found. DPI, zoom, and device-pixel-ratio handling are undocumented.
- **Why is it needed?** Direct comparison or training on browser and desktop cursor features requires coordinate units and scaling to be equivalent or explicitly transformed.
- **Expected file/information:** Windows collector source/version, OS API coordinate semantics, monitor scaling/DPI behavior, browser zoom and `devicePixelRatio` handling, meaning/source of stored screen width/height, and any historically used conversion code. If no conversion existed, confirm that.
- **Suggested location:** `07_DESKTOP_APPLICATION/docs/coordinate_system.md` and source under `07_DESKTOP_APPLICATION/`.
- **Can proceed without it?** Describe the browser and offline normalization paths independently and mark cross-platform equivalence unestablished.
- **Blocked until supplied:** Claiming 46 offline features are comparable to desktop features or silently applying a conversion.

### E2. Offline feature equivalence

- **What is missing?** A validated input contract showing that desktop coordinates, timestamps, events, and preprocessing produce the same semantics as the 46 offline feature pipeline.
- **Why is it needed?** Matching feature names/counts do not prove matching units or calculations.
- **Expected file/information:** Desktop-to-feature pipeline/interface code, feature definitions and units, window boundaries, event mapping, normalization and calibration metadata, and any cross-implementation parity record.
- **Suggested location:** `07_DESKTOP_APPLICATION/integration/` and `05_ML_MODELS/common/` with a shared contract reference.
- **Can proceed without it?** Inspect the offline feature extractor and report its internal schema.
- **Blocked until supplied:** Claiming desktop/offline feature parity or model input compatibility beyond names/order.

### E3. Filter initialization, calibration, and context policy

- **What is missing?** No implementation or documentation was found establishing filter initialization, offline calibration procedure, context-policy bounds, or confirmation logic.
- **Why is it needed?** These details affect safety behavior, transient response, and reproducibility of the reported filter experiment.
- **Expected file/information:** Original implementation/config and methods note for initial state/covariance, warm-up, calibration samples and thresholds, policy bounds, confirmation sequence/timeouts, and fallback behavior.
- **Suggested location:** `06_ADAPTIVE_KALMAN_FILTER/configuration/` and `docs/`.
- **Can proceed without it?** State these as undocumented/unimplemented in the inspected tree.
- **Blocked until supplied:** Reproducing filter behavior or describing these rules as established implementation.

### E4. Method adaptations and research mapping

- **What is missing?** Exact source notes for adaptations of reference-paper equations and original experimental methodology are not fully established by repository source alone.
- **Why is it needed?** To separate published equations from project-specific adaptations and avoid attributing novel choices to the source paper.
- **Expected file/information:** Reference paper/version/page/equation identifiers, adaptation rationale, original protocol, outcome definitions, exclusions, and analysis plan/version.
- **Suggested location:** `docs/research_methods/` with citations and versioned protocol notes.
- **Can proceed without it?** Attribute only what source documents demonstrate and flag unverified adaptations.
- **Blocked until supplied:** Definitive account of historical protocol or exact equation adaptation lineage.

## F. Dataset and ethics documentation

### F1. Collection and cleaning history

- **What is missing?** Full collection history, original participant-level files, source-to-clean row accounting, and stable pseudonym mapping policy. Current archive/candidate comparison supports data identity on inspected fields, not provenance.
- **Why is it needed?** To explain how observations entered the research dataset and whether filtering/deduplication changed the sample.
- **Expected file/information:** Collection protocol/date/device/browser/app versions, raw file inventory/hashes, cleaning script version/command, counts at each exclusion/deduplication step, and timestamp/coordinate conventions.
- **Suggested location:** `docs/DATA_COLLECTION_AND_PROVENANCE.md` with restricted raw-data inventory stored separately.
- **Can proceed without it?** Report present files and observed counts while keeping lineage unresolved.
- **Blocked until supplied:** Complete collection/cleaning reproducibility and source provenance claims.

### F2. Consent, redistribution, anonymization, and participant identity

- **What is missing?** Authoritative consent and redistribution permission records, anonymization protocol, and confirmation whether pseudonymous participant/session identifiers can be linked back to individuals.
- **Why is it needed?** Mouse trajectories and pseudonymous IDs can remain sensitive; publication/repository sharing requires known permissions and privacy controls.
- **Expected file/information:** Consent or exemption basis, data-use/license terms, approved sharing scope, anonymization/key custody description, re-identification risk review, retention/deletion policy, and whether any linkage key exists.
- **Suggested location:** Non-sensitive summary in `docs/DATA_COLLECTION_AND_PROVENANCE.md`; confidential records in the approved restricted institutional location, not Git.
- **Can proceed without it?** Avoid claims of consent or public redistribution authorization; do not publish or newly share the data.
- **Blocked until supplied:** Assertions of permission, consent adequacy, or irreversibility of anonymization.

### F3. Labels and task semantics

- **What is missing?** Historical label definitions and confirmation of the exact mapping used to create each canonical ML dataset. Current project documentation describes an approved four-class mapping, while historical five-class results also exist.
- **Why is it needed?** Class semantics and mapping affect the scientific interpretation and prevent conflating separate dataset generations.
- **Expected file/information:** Original label codebook, source task-to-class mapping table/version, treatment of `precision`, `target_selection`, and idle, and approval provenance/date.
- **Suggested location:** `05_ML_MODELS/docs/label_codebook.md` or the canonical dataset manifest.
- **Can proceed without it?** Describe the currently documented mapping and distinguish it from old five-class outputs.
- **Blocked until supplied:** Claiming historical label intent or mapping for an unlinked training run.

## First questions for the researcher

Please answer these first, in this order. “Never existed” is a useful answer; we will record it as such rather than reconstructing it as original evidence.

1. **Phase 04 reference:** Are `04_DATA_VALIDATION/data/results/robustpdx_full_20261216T2/` and its manifest the run you want treated as the current archived result? The present T1/T2 summary files report **0.1451129 Hz** and **0.9594940**. Where did the alternate **0.147 Hz** and **0.919** values come from, if you have that earlier report/run?
2. **Phase 03 provenance:** Do you have the exact cleaned trajectory file(s) and original `pipeline_manifest.json`/run archive for the Phase 03 data used by the historical Phase 04 run? If not, did no such manifest get saved?
3. **Stage 4 package:** Do you have the original and rerun Stage 4 result folders/JSON, code/configuration, seeds, and calibration/parameter records elsewhere? If the experiment files were never saved, please say so.

After your reply, the evidence register can be updated with your disposition. No register was present to update at inspection time.
