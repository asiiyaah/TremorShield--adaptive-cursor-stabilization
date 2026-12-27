# Owner Evidence Request — Dataset Lineage and Model Approval

This request is limited to evidence that is not already present and verified in the repository. **Do not re-upload `raw data.zip`, the combined ZIP, the anonymized CSV, the corrected generation, the local model manifests, or model artifacts**; their current local identities and hashes are already recorded. Do not put names, emails, raw participant IDs, or a re-identification crosswalk into Git or an ordinary audit response.

## Priority 1 — Establish the participant archive and the 43→37 conversion

| Please provide or confirm | Why it is needed | Essential? | Acceptable alternative if unavailable |
|---|---|---|---|
| Confirm whether the currently inspected `[local path removed] data.zip` is the original participant-file export relevant to this project, who/what system produced it, when it was received/exported, and whether its member set is complete. Give source/handoff evidence or a redacted export receipt; do not send participant names in the response. | The archive structure is verified, but its origin and relationship to the combined ZIP are not authenticated. | Essential for claiming participant-source lineage. | If the handoff record is unavailable, provide an owner statement identifying the archive and limits of that recollection. The link remains qualified; it does not establish record equivalence. |
| The exact historical conversion from the 43-column `all_cleaned_data_anonymized.csv` to the 37-column dataset: script/notebook snapshot, configuration, command, dependency/runtime version, input/output filenames, run date, and hashes if they exist. Include intermediate files if preserved. | No authoritative 43→37 conversion/run record was found. Only 20 column names are shared, and derived/time fields differ. | Essential to verify that link. | If the 37-column file was produced directly from individual CSVs instead, identify the exact input file set, cleaner revision/configuration, participant assignment procedure and output hash. If neither survives, mark the historical link unresolved rather than reconstructing a claimed past run. |
| A privacy-safe participant crosswalk or deterministic mapping method linking archive members → combined `user_id`/`source_file` → cleaned `participant_id`, kept by the owner in access-controlled storage. In this audit, provide only pseudonymous references and a statement that the mapping was checked. | The source package uses participant-specific files; the combined and cleaned identifiers differ. A stable crosswalk is required for participant-level row matching and split verification. | Essential for participant identity lineage. | If a crosswalk was never retained, do not infer one from names/order. Exact record-level source lineage remains blocked; a newly supplied source set can be given fresh pseudonyms and a new documented lineage. |
| A deterministic row-accounting result for the archive→combined and combined→cleaned edges: full ordered field schemas, matched occurrence counts, unmatched occurrences, duplicate multiplicities, exclusions with reasons, timestamp discrepancies and input/output hashes. | The archive and combined package have the same aggregate row total but strict row-multiset matching did not reconcile them. | Essential for verified transformation links. | If no earlier report exists, this can be produced later from the existing local files and conversion source once the identity/crosswalk information above is established. Do not substitute aggregate distributions or relaxed signatures for exact matches. |

## Priority 2 — Bind the idle, split and window outputs to exact runs

| Please provide or confirm | Why it is needed | Essential? | Acceptable alternative if unavailable |
|---|---|---|---|
| For the persisted idle-filled CSV and named `train_combined.csv` / `test_combined.csv`: any original command line, run log, manifest, output hash, source revision/dirty-source patch, timestamp unit and configuration used when they were generated. | Current code specifies a possible flow, but the historical named outputs are not bound to an exact execution. | Essential for historical output-to-input provenance. | If run records do not exist, report that plainly. A future run with new output paths and full manifests can establish a new lineage without changing these historical files. |
| The original dirty `05_ML_MODELS/common/windowing.py` bytes or patch corresponding to SHA-256 `0b489611cbe72275ff134a1280dc0cc76b38e4ebb4fa429fe4788f4e2f1f9c16`, if preserved in a backup or editor history. Do not recreate it from memory. | Corrected generation outputs match their manifest hashes, but the recorded generator hash differs from the current file and the Git blob at the manifest revision. | Essential to reproduce that exact generation implementation; optional if the goal is only to retain output identity with an explicit source limitation. | If unavailable, confirm it cannot be recovered. Keep the generation output hashes and record source recovery as blocked; do not claim exact code reproducibility. |
| Confirm whether the owner intends the corrected condition-separated generation to remain a candidate or to be selected for a future evaluation/training protocol. | The generation manifest says pending owner review; no canonical promotion is implied by this audit. | Essential before using it as an approved baseline. | A written decision naming the generation-manifest SHA-256 and exact train/test hashes is sufficient. This is a dataset selection, not model approval. |

## Priority 3 — Clarify consent and intended-use scope

Repository evidence includes a collection notice and an earlier owner report of verbal permission, but no consent record. Please provide only contemporaneous evidence or an honest account of what is remembered; **do not create a retrospective form or invent dates/wording**.

For each scope below, state what participants were actually told, how/when it was communicated, which cohort it applied to, and what surviving evidence exists. Mark unknown if not known.

| Separate permission scope | Specific owner evidence/confirmation requested |
|---|---|
| Collect mouse movement and click/task data | Was the collection purpose and data type explained before collection? Which notice/invitation/version was used? |
| Store participant data | Were server storage, access, retention or deletion details stated? What storage statement was communicated? |
| Research use | Was use for research/analysis explicitly described? Identify any limits. |
| ML model training | Was model training stated explicitly, or was only general data analysis stated? |
| Distribute a trained model | Were participants told that a trained tremor-assistance model might be distributed to other users? Provide the actual surviving wording or say unknown. |
| Redistribute raw or processed datasets | Were external sharing, publication, repository hosting, or transfer to other organizations discussed? Provide the scope or say no evidence/unknown. |

Useful materials, if they already exist: dated invitation text, participant information sheet, consent form, email exchange, ethics/committee approval or exemption reference, data-use agreement, or a contemporaneous collection protocol. Redact direct identifiers and provide the document owner/reference where originals must remain private. If only verbal permission existed and no record survives, say so; do not represent it as independently verified. Appropriate review may be needed before any model or dataset distribution decision.

## Priority 4 — Confirm actual storage and operations

The repository implements local filesystem CSV/archive storage and optional outbound Brevo email. It does not establish a live deployment. Please provide a short deployment factsheet, with **all secrets removed**, answering:

1. Was the collector actually deployed? If yes, which provider and approximate deployment period?
2. What filesystem/data volume held records, and was it persistent across restart/redeploy?
3. Was Brevo email configured and enabled during collection? Were archives sent outside the collector host, and to what role/address category (no personal address needed here)?
4. Was any separate database or object-storage service used outside this repository? If yes, provide a redacted schema/service description and export procedure, not credentials.
5. What retention period, backup schedule, access controls, and deletion/request procedure were applied? If none was set, state “not configured/unknown.”
6. Did collected `user_id` values contain participant names or owner-assigned pseudonyms? Do not send the actual values.

This resolves the difference between code-supported behavior and actual deployment/storage practice. A redacted configuration with variable names and non-sensitive settings is acceptable; never send API keys, tokens, connection strings, or passwords.

## Priority 5 — Close model provenance and approval without changing artifacts

The latest local run directory already contains four per-model manifests, dataset hashes, metrics, preprocessing metadata and artifact hashes. **Do not send those files again.** The four models remain `approval_status=UNVERIFIED` and `provenance_status=UNVERIFIED`.

Please provide, if preserved:

1. The exact source snapshot or dirty-worktree patch used by local run `local_corrected_20261215T175528Z` at revision `7888ed6b65e15ca5ead710a634d41691ea2f6df1`. This is essential to reproduce the executed code; if it cannot be recovered, confirm that limitation.
2. Any independent run review tying the reported metrics to the existing exact model hashes and the approved test hashes. Historical screenshots or outputs can be supplied as supporting evidence, but they do not replace run data/code provenance.
3. The identity and scope of the authorized model approver, plus an explicit future approval decision for each exact artifact SHA-256 and intended deployment/distribution use. Approval is not requested by this audit and must not be inferred from this evidence request.
4. Licensing/source and redistribution terms for any third-party data, code or artifacts included in a bundle, if applicable.

If training source or provenance is missing, preserve `UNVERIFIED` status. Do not manually fabricate a manifest or bypass the inference gate.

## Preferred response format

Reply by priority with:

- `Available` / `Unavailable` / `Unknown`;
- file or record name and date, if known;
- storage location for any material that must remain private;
- whether the information is contemporaneous evidence, an owner recollection, or a new confirmation;
- for uncertain details, the exact uncertainty.

The highest-priority missing material is the **historical 43→37 conversion/input evidence plus the privacy-safe participant crosswalk and row-accounted reconciliation**. If those historical records do not exist, the next valid milestone is a new, explicitly authorized lineage run using preserved inputs and a fresh manifest—not a claim that the historical chain has been verified.
