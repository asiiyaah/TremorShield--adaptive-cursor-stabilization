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
