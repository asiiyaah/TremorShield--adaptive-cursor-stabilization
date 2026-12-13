# TREMORSHIELD Repository Audit

> **Superseded for current-state claims by [SECOND_REPOSITORY_AUDIT.md](SECOND_REPOSITORY_AUDIT.md), dated 2026-12-13.** This first audit records an earlier repository/workspace state. The cleaned dataset and four-label window tables are present in the current local checkout but ignored by Git; the owner-provided Random Forest artifact has also been restored. Use the second audit for current readiness and artifact inventory.

Audit updated: 2026-12-13
Scope: current repository through ML training and prediction; later phases checked only for status.

## Executive summary

The repository has a runnable synthetic-generation pipeline and a locally available cleaned dataset. The pipeline was run from an unrelated working directory into a temporary output location after the path and timestamp fixes. It processed 555,321 input rows from 66 participants, reconstructed 154,528 stationary idle rows, and split participants 53/13. The original CSV was not modified.

Windowing, model training, serialization, and prediction have focused temporary-fixture checks. A full real-data model training run did not complete within the validation session, so there are **no newly verified real-data accuracy or F1 results**. Historical saved results include a fifth `target_selection` label and must not be represented as current four-class metrics.

The local cleaned CSV is ignored by Git and its source provenance, collection date/version, consent, and canonical status are unknown. Raw collection CSVs are absent. The current four-class mapping is retained provisionally at the user's direction, but is not approved as the final research target. Collector path/message/admin protections have been improved and directly checked with temporary paths; real browser/deployment behavior remains unverified.

**Readiness decision: NOT READY for Adaptive Kalman Filter or desktop implementation.** The project still needs source-data provenance and consent, a verified cleaner run on real raw files, final label approval, a full current four-class model evaluation, latency/confidence decisions, and deployment/browser security review. No adaptive filtering or real-time cursor processing was implemented in this remediation.

## Repository flow and status

| Phase | Role and current evidence |
| --- | --- |
| 01 Data Collection | FastAPI and browser collector. Server-side validation and admin token behavior were improved and direct checks passed; FastAPI dependencies were installed into the existing local venv. Browser and deployment tests remain outstanding. |
| 02 Data Cleaning | Cleaner source exists and uses anchored paths. Its configured raw directory has no participant CSVs, so cleaning and row-removal counts could not be verified. Pseudonym stability remains unresolved. |
| 03 Synthetic Generation | Pipeline supports explicit paths, resolves relative CLI paths from repo root, and writes to a new run folder by default. Full pipeline ran successfully from an unrelated working directory to temporary output. |
| 04 Data Validation | Source and RobustPDx reference files are present; earlier validation outputs exist. Their reproducibility and licensing are not established by this remediation. |
| 05 ML | Windowing supports explicit train/test paths and fresh outputs. Trainer validates participant separation, features, and provisional labels; it writes run artifacts and models. A separate hard-label prediction command is available. Synthetic smoke checks passed; no full real-data evaluation completed. |
| 06 Adaptive Kalman Filter | In progress; no filter implementation. Not touched. |
| 07 Desktop Application | In progress; real-time processing is not completed. No desktop cursor integration. Not touched. |
| 08 Website | Static preview; not integrated with a runtime application. Not touched. |

## Dataset status

The local cleaned input is described in [LOCAL_DATASET_MANIFEST.md](LOCAL_DATASET_MANIFEST.md). It is 263,681,503 bytes, SHA-256 `85ba3ac2ed09fa0a6d6d68fb702dbc97b55a5b1cdf9469334e5520f778923c86`, has 555,321 rows, 66 participants, and 37 columns. It is ignored by Git. These facts identify the local file but do not verify where it came from or whether it is the approved canonical dataset. The raw collection files required to validate cleaning are unavailable.

The interface contract is documented in [DATA_AND_ML_SCHEMA_CONTRACT.md](DATA_AND_ML_SCHEMA_CONTRACT.md). The existing mapping (`navigation`, `clicking`, `dragging`, `idle`) is provisional; `target_selection` and `precision` are grouped into `clicking`.

## Implemented corrections

- Idle reconstruction now takes explicit input/output paths, detects seconds versus milliseconds, uses 10 ms sample intervals in either unit, refuses to overwrite an output, and compares original numeric values consistently when pandas promotes integer columns to floats.
- The synthetic runner anchors defaults and relative paths to the repository, passes resolved paths to idle reconstruction, and protects non-empty output folders.
- It writes `pipeline_manifest.json` with source/generated CSV hashes, row counts, participant split hashes/counts, configuration, and Python/pandas versions.
- Windowing has repository-anchored, unique output defaults and refuses to overwrite non-empty output directories.
- ML training requires explicit train/test files, checks disjoint participant IDs, exact four-label presence, matching numeric feature schemas, and target/provenance exclusion. It records input hashes and run settings, saves per-class reports and confusion matrices, fitted pipelines, and a manifest in a fresh run directory.
- A standalone hard-label prediction script loads a fitted pipeline and checks the manifest feature contract. It does not produce probabilities or calibrated confidence.
- Collector file paths use server-generated session IDs. WebSocket size, batch, total-session, task/event, measurement, coordinate, and timestamp checks were added. Admin access has no default token, uses constant-time comparison and an HTTP header, and rejects download path traversal.
- Setup, stage commands, schema notes, data manifest, and remediation status were updated. No raw data, historical result, notebook, model, or later-phase file was removed.

## Validation summary

- `python -B` AST parsing of all 33 repository Python files outside the virtual environment: passed with 0 syntax failures. `git diff --check` passed; Git reported only line-ending normalization warnings for two Markdown files.
- Full synthetic pipeline using the local cleaned CSV from an unrelated working directory and a temporary output folder: passed; source unchanged.
- Pipeline manifest helper smoke test: passed with temporary CSVs.
- Idle reconstruction fixtures with seconds and millisecond timestamps, using temporary files: passed; both produced 3,000 rows with final elapsed time 29.99 seconds, and the input remained unchanged.
- Windowing fixture with all nine source tasks, both timestamp units, and disjoint train/test participant IDs: passed; four final labels and matching feature columns were produced.
- ML smoke fixture: four model artifacts, per-class report, raw/normalized confusion matrices, and manifest created; reloaded Random Forest predictions matched in-memory predictions for 8 test rows. This is a code-path check only, not a project performance result.
- Collector direct route/message checks with temporary data paths: passed for opaque storage names, missing/wrong admin tokens, traversal rejection, task validation, valid event handling, and disconnect flush. The FastAPI TestClient was unavailable because `httpx` is not in the declared backend requirements; no live browser test was run.
- Full real-data windowing + four-model training was attempted but interrupted after a prolonged run. No fresh full-dataset metrics are claimed.

See [ML_PHASE_REMEDIATION_REPORT.md](ML_PHASE_REMEDIATION_REPORT.md) for status by checklist item, blockers, and remaining decisions.
