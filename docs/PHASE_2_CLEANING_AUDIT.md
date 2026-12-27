# TREMORSHIELD Phase 2 Cleaning Audit

Audit date: 2026-12-17 (Asia/Kolkata)  
Repository revision inspected: `747464f1b9c3c0b606f60e418259ec56ee7c9586` on `integration/ml-adaptive-kalman`  
Status: **READY WITH LIMITATIONS** for the observed cleaning output; raw-source provenance and reproducibility are **PARTIALLY VERIFIED**.

This is a Phase 2 audit, not a claim that Phases 1–5 or live ML integration are complete. The archive's origin/consent were not established. No raw CSV contents or personal names are reproduced here.

## Evidence sources

- Owner-reported command: `python 02_DATA_CLEANING/scripts/final_clean.py`.
- Owner-provided console output reports 66 successful participants, zero failed participants, 555,321 combined rows and 37 columns. The supplied excerpt includes the end of the run, not a complete retained log.
- The cleaner was **not rerun** during this audit because it writes to fixed output paths and can overwrite files.
- Independent checks read the archive, raw CSVs, cleaned outputs, current source, and downstream manifests. Python checks used the repository venv with `-B`.

## Input and output inventory

| Item | Path | Verified identity / dimensions |
| --- | --- | --- |
| Participant package | `01_DATA_COLLECTION/data/raw/raw data.zip` | 24,984,071 bytes; SHA-256 `cece4b4ae281045d54dc9ecfccb3cf53d71ac564a6e7f9f8e46ff3c8a12e1b48`; 66 CSV members; all member CRC checks passed |
| Cleaner inputs | `02_DATA_CLEANING/data/raw/*.csv` | 66 CSV files; each has the same ordered 25-column schema; every file's basename and SHA-256 matches one archive member; 555,321 rows total; 4,356–19,838 rows per file |
| Per-participant outputs | `02_DATA_CLEANING/data/final clean/Participant_XX_cleaned.csv` | 66 files; each has 37 columns; per-file row counts equal corresponding sorted input file counts |
| Combined output | `02_DATA_CLEANING/data/final combine/all_participants_cleaned.csv` | 264,236,798 bytes; SHA-256 `fd12f6bce777a5ef2b11fb3d6d6f570e733cf9ca0dda37a33c7be29dcd406cdc`; 555,321 × 37; 66 pseudonymous participants; one distinct session ID; 580 participant/session/trial groups; zero exact full-row duplicates |
| Phase 3 cleaned candidate | `03_SYNTHETIC_TREMOR_GENERATION/data/all_participants_cleaned.csv` | Same size and SHA-256 as the Phase 2 combined output; byte-identical in this checkout |

The Phase 3 `run_20261216/pipeline_manifest.json` records the Phase 3 input path and the same input SHA-256 (`fd12…06cdc`). This verifies the bytes consumed by that recorded run match the current Phase 2 output; it does not authenticate the earlier archive's origin or prove that every transformation in later phases was correct. The Phase 3 manifest itself records `working_tree_dirty: true`.

The combined output's original task distribution is: `fast` 117,589; `normal` 105,700; `slow` 104,661; `target_selection` 83,249; `drag` 69,522; `precision` 27,947; `click` 24,069; `double_click` 20,140; `idle` 2,444. Phase 2 preserves these source task labels; it does not create the four ML labels.

## Row and value accounting

Independent checks of the current input files found:

- 555,321 input rows and 555,321 cleaned output rows.
- All 66 per-file row counts match their cleaned pseudonymous output row counts.
- Zero exact duplicates after the cleaner's selected numeric coercions and pseudonym insertion.
- Zero missing or nonnumeric required numeric values; zero non-finite core values; zero nonpositive screen dimensions; zero negative or out-of-screen x/y coordinates.
- The combined output has 555,321 rows and zero exact duplicate full rows.
- Cleaned `drag` is Boolean with 450,070 False and 105,251 True values; no missing values.
- Normalized position ranges are within [0,1]: x 0–0.9996366; y 0–0.9990741.

A multiset comparison of the original observation fields (task/event/button/drag/target, session/trial, position/screen fields and timestamp), with numeric parsing normalized to 15 significant digits, matched 555,311 of 555,321 row occurrences. Ten occurrences remained different at that precision, in timestamp values; the other compared source fields matched. An independent timestamp-value multiset check found 8,486 occurrences whose parsed floating-point values differed, with a maximum paired difference of `4.547473508864641e-13` timestamp units. These small differences are consistent with floating-point CSV round-trip precision, but the precise cause cannot be proven without a contemporaneous run record and exact historical environment. Exact raw-to-clean equality is therefore not claimed.

The 37-column combined output contains missing values in derived first-event/delta/velocity/acceleration/direction fields and in optional target fields. These are present in the current output, not evidence of dropped rows. `drag` itself has no missing values at this phase.

## Implementation findings

Current cleaner: [`final_clean.py`](../02_DATA_CLEANING/scripts/final_clean.py), 22,957 bytes, SHA-256 `824cc60599efd82a35f419b3ad0fa37b47c2ecdfb48bac97172ceebfde00ca9f`. It is tracked at the inspected revision; the last source-history entry is commit `ee7ae3247617ad0e0e54d27670c3559237335652` (`data cleaning`, 2026-11-01).

1. It discovers only top-level `*.csv` files in `02_DATA_CLEANING/data/raw/` and assumes one participant per CSV. This matches the present 66-file layout. It assigns IDs in sorted-filename order and does not persist the filename-to-ID mapping.
2. It removes `user_id`, inserts a pseudonymous `participant_id`, converts selected numeric fields with `errors="coerce"`, sorts by session/trial/timestamp, removes exact full-row duplicates, filters missing/nonfinite essentials and invalid coordinates/screens, then recalculates time and movement fields.
3. It computes `elapsed_sec` by subtracting the first timestamp within each session/trial, but performs no timestamp-unit conversion or validation. `dt_raw`, normalized-feature `dt`, and derived rates inherit the input timestamp unit. The later Phase 3 run manifest declares seconds; the cleaner output itself does not declare the unit.
4. It calculates `x_normalized=x/screen_width` and `y_normalized=y/screen_height`, while retaining raw x/y and screen dimensions. It recalculates displacement, velocity, acceleration, and direction change from normalized positions.
5. Its 37-column projection silently keeps only requested columns that exist. All current outputs have 37 columns, but another input missing optional columns could produce a narrower file without a hard failure.
6. It writes to fixed output directories and does not refuse existing output files. A rerun can overwrite outputs. It catches per-file exceptions and continues; missing-required-column files return `None` without incrementing the failure counter. Validate processed-file counts, not just the final success banner, on future runs.
7. It prints input filenames while processing. Archive member filenames may identify participants; do not share unredacted console output. Cleaned contents use pseudonymous IDs, but a reversible mapping is not persisted. This is pseudonymization, not proof of anonymization.

## Cross-phase consistency

- **Phase 1 → Phase 2:** The extracted files correspond byte-for-byte to ZIP members. Archive source/collection identity and consent remain owner-reported or unresolved; hashes prove identity within this workspace, not who collected the records.
- **Phase 2 → Phase 3:** The current combined Phase 2 output and Phase 3 input candidate are byte-identical. The handoff is a file copy/path transition, not an automatic cleaner-to-generator call.
- **Labels:** Phase 2 retains nine original `task` values. The current ML schema separately defines the approved four-class mapping. Mapping belongs downstream; do not overwrite `task`.
- **Coordinates:** Phase 2 retains raw coordinates and creates dimensionless normalized positions. The Windows runtime consumes signed physical screen pixels. No approved runtime conversion or feature-parity proof follows from this cleaning output; live inference remains blocked on the coordinate contract.
- **Features/models:** Phase 2 emits 37 event-level columns, not the 46-window-feature model matrix. It neither trains nor approves models. Existing approval/provenance gates remain unchanged and UNVERIFIED where previously recorded.

## Phase status matrix

| Area | Status | Evidence / remaining gap |
| --- | --- | --- |
| ZIP member → cleaner input files | VERIFIED (byte identity) | 66/66 SHA-256 matches; all archive members read successfully. Archive origin remains unauthenticated. |
| Cleaner input → current output accounting | PARTIALLY VERIFIED | Counts and retained fields reconcile closely; 10 residual timestamp row occurrences and no historical run manifest. |
| Output schema | VERIFIED for these files | All 66 participant outputs and the combined output are 37 columns; silent projection can vary for other inputs. |
| Timestamp unit | PARTIALLY VERIFIED | Current Phase 3 manifest declares seconds; cleaner does not encode or validate the unit itself. |
| Four-class labels | NOT APPLICABLE at this stage | Original task labels are preserved; mapping is downstream. |
| Desktop coordinate compatibility | BLOCKED downstream | Normalized dataset positions and signed Windows pixels differ; no approved conversion/parity test. |
| Cleaner reproducibility | PARTIALLY VERIFIED | Code and inputs are present and command is owner-reported; no run manifest, persisted pseudonym mapping, dependency lock for this exact run, or complete log. |

## Execution and testing record

Owner-reported command from repository root:

```powershell
python 02_DATA_CLEANING/scripts/final_clean.py
```

Environment associated with the current root venv: Python 3.12.10, pandas 3.0.5, NumPy 2.5.3. The exact environment at the historical invocation was not logged. The script was not rerun because doing so writes and may overwrite fixed outputs. Phase 2 has no dedicated cleaner test suite; no unit test suite was run for this audit. Read-only checks covered archive/member hashes, schema, row counts, input validity, duplicates, output validity, and output-to-Phase-3 hash identity.

## Documentation and Git record

Updated only documentation in the owner-managed Phase 1–5 areas. No source code, raw/cleaned/generated data, model, Phase 6/7 file, or historical result was changed by this audit. Nothing was staged or committed. Existing unrelated work remains untouched. Review `git status --short` before any later commit; the pre-audit worktree already contained user changes, deletions and untracked files.

Recommended future corrections, subject to approval: add an explicit timestamp-unit setting and manifest; persist a privacy-protected deterministic ID mapping reference; fail when any input is skipped or fails; require exactly 37 output columns; and refuse overwriting an existing run. Add fixture tests for timestamp units, duplicate behavior, missing values, bounds filtering and output schema before changing code.

