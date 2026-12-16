# Development Process Log

## 2026-12-16 — Phase 04 data validation audit

- Audited and ran the complete `04_DATA_VALIDATION/scripts/run_validation.py` pipeline against the persisted Phase 03 train/test/metadata CSVs and the local RobustPDX raw CSV. No source dataset, model, or synthetic generation logic was changed.
- Preserved old validation results by writing all executions to unique subdirectories under `04_DATA_VALIDATION/data/results/`.
- Found that condition-separated clean/tremor rows in the test split share trial identifiers, while signal and spatial validation selected by key only. Added task/status-aware trial selection to avoid mixing conditions. Adjusted generated report wording to distinguish target events, describe spatial perturbation correctly, and avoid claiming RobustPDX similarity without a threshold.
- Final reproducible output: `04_DATA_VALIDATION/data/results/audit_run_repro_20261216T000000Z/`, including a hash manifest. Two condition-correct runs produced byte-identical CSV and PNG artifacts; only report prose differed because it was refined between the runs.
- Outcome: pipeline **WORKING WITH LIMITATIONS**; cross-dataset scientific similarity **INSUFFICIENT EVIDENCE**. See `04_DATA_VALIDATION/docs/VALIDATION_RESULTS_REPORT.md`, `VALIDATION_METHODOLOGY.md`, and `VALIDATION_EXECUTION_LOG.md`.
- Constraints preserved: no package installation, no ML training, no upstream synthetic algorithm changes, and no Git push.

## 2026-12-16 — RobustPDX execution and reproducibility follow-up

- Verified the earlier complete run had executed the RobustPDX module: the orchestrator calls its public function and the earlier manifest records its consumed raw CSV and outputs. The module is not independently CLI-runnable, so it was invoked directly as a function and also via the full runner.
- Re-executed the module alone and then the complete pipeline twice into new ignored run folders. The parser returned 8,072 points/718 eligible traces; 65 session-round pairs below the three-point minimum were excluded. Two complete runs matched all 18 generated files by SHA-256.
- Documented the selected raw file, ignored pre-extracted candidate, exact comparisons, exclusions, limitations, and handoff instructions. Raw data and generated outputs remain out of the commit scope; output hashes and run metadata are preserved in the documentation manifest.
- No path or source correction was required. No packages were installed, no dataset/model was changed, and no push occurred.

## 2026-12-16 — RobustPDX parser correction

- A focused parser test found that splitting encoded points on `s` fragmented the word `false`. The raw data contains 2,324 false flags; the old parser emitted all as missing, affecting in-target percentages and r1 centerline-distance summaries.
- Protected and restored the `false` token during splitting. Full-data checks now account for all 5,748 true and 2,324 false flags, with zero parsed Boolean missing values. No source data changed.
- Re-ran the module alone and full validation twice in new folders. The corrected full outputs match all 18/18 hashes. The 12 geometry comparisons remain byte-identical because these features do not use the Boolean field; corrected RobustPDX feature outputs changed.
- Current run evidence is `robustpdx_full_20261216T4/` and its repeat `robustpdx_full_20261216T3/`; manifests and detailed findings are recorded in Phase 04 docs. Existing pre-fix runs remain preserved.
