# Project Progress

Updated 2026-12-16 (Asia/Kolkata).

## Phase status

- **04_DATA_VALIDATION:** Executed end to end on persisted inputs. Pipeline status: **WORKING WITH LIMITATIONS**. Internal generation checks pass under their stated rules, after correcting condition-aware trial selection. RobustPDX spatial comparison is descriptive and the scientific similarity conclusion is **INSUFFICIENT EVIDENCE**; no clinical validity claim is supported.
- **RobustPDX follow-up (2026-12-16):** Confirmed prior execution and fixed a parser defect that dropped 2,324 false flags. Corrected parser yields 5,748 true and 2,324 false flags, no missing Booleans. Corrected module-only run and two full runs completed; all 18 outputs match. Results remain descriptive with similarity **INSUFFICIENT EVIDENCE**.
- **ML:** Existing experimental dataset and model statuses remain as previously recorded. This validation task did not retrain models or change ML datasets.
- **Adaptive Kalman / real-time / desktop:** Still in progress; this task did not implement or change those components.

## Current validation references

- Latest corrected full results: `04_DATA_VALIDATION/data/results/robustpdx_full_20261216T4/`; byte-identical repeat: `robustpdx_full_20261216T3/`
- Isolated corrected RobustPDX outputs: `04_DATA_VALIDATION/data/results/robustpdx_module_only_20261216T2/`
- Exact execution/input/output evidence: `04_DATA_VALIDATION/docs/ROBUSTPDX_EXECUTION_MANIFEST.json` and local manifests in each ignored run folder.
- Results interpretation: `04_DATA_VALIDATION/docs/VALIDATION_RESULTS_REPORT.md`
- Methods: `04_DATA_VALIDATION/docs/VALIDATION_METHODOLOGY.md`
- Chronology: `04_DATA_VALIDATION/docs/VALIDATION_EXECUTION_LOG.md`

## Open work

1. Establish a source-bound Phase 03 generation manifest with input/output hashes and code revision.
2. Resolve/document mixed typing in `drag` at the upstream source when authorized; Phase 04 does not consume that field.
3. For any future RobustPDX similarity claim, match task and screen scale, aggregate by participant, use cluster-aware intervals/tests, correct multiplicity, and define practical margins before analyzing outcomes.
4. Keep synthetic validation separate from clinical validation and cursor-stabilization efficacy testing.
