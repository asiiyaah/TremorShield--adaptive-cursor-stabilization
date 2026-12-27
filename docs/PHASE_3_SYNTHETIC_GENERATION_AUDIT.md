# TREMORSHIELD Phase 3 Synthetic Generation Audit

Audit date: 2026-12-17 (Asia/Kolkata)  
Repository revision inspected: `747464f1b9c3c0b606f60e418259ec56ee7c9586` on `integration/ml-adaptive-kalman`  
Status: **BLOCKED for use as a validated downstream canonical dataset**. The run completed and its primary outputs are verified, but synthetic normalized coordinates exceed their declared range and the generator does not validate the tremor signal's spectral realization.

This report audits Phase 3 only. It does not approve the generated dataset for canonical ML training, approve any model, or mark Phases 4–7 ready.

## Evidence and scope

- Owner-provided execution transcript: `python -B 03_SYNTHETIC_TREMOR_GENERATION/scripts/run_pipeline.py --input 03_SYNTHETIC_TREMOR_GENERATION/data/all_participants_cleaned.csv --timestamp-unit seconds --outdir 03_SYNTHETIC_TREMOR_GENERATION/data/runs/run_20261216`.
- The pipeline was **not rerun** because it writes large datasets. Checks read the existing outputs and manifest. The focused contract tests were run with Python `-B`.
- Current worktree was already dirty before this audit. Existing user changes, deletions, untracked data/docs and patch files were preserved.
- The execution transcript reports the run and its progress. The run manifest plus persisted output hashes independently verify the input identity and the two combined output files; they do not fully prove every intermediate byte was produced by the exact source bytes now present.

## Code-defined flow

```text
02_DATA_CLEANING/data/final combine/all_participants_cleaned.csv
  [byte-identical Phase 3 input; 555,321 x 37]
        |
        v
scripts/run_pipeline.py
  ├─ subprocess: scripts/add_idle_rows.py (--timestamp-unit seconds)
  │    └─ run_20261216/all_participant_cleaned_idle_filled.csv (709,849 x 37)
  ├─ deterministic participant pseudonymization (seed 42; mapping only in memory)
  ├─ participant split (seed 43; 53 train / 13 test)
  ├─ training trial selection (seed 44; 325 tremor / 140 clean)
  ├─ test pairing: 115 clean TEST-A trials + 115 synthetic TEST-B renderings
  ├─ validation and component/combined CSV export
  └─ pipeline_manifest.json
        |
        v
run_20261216/{train,test}_{clean,synthetic_tremor,combined}.csv
        |
        └─ downstream windowing inputs (not executed or audited as a separate phase here)
```

`run_pipeline.py` does not invoke Phase 2 cleaning; it consumes an already-cleaned input. It invokes idle reconstruction before splitting and injection. Relative paths are resolved from the repository root. A non-empty run output directory is rejected. Timestamp units are explicit at the CLI and passed to the idle-reconstruction subprocess.

## Transformation and evidence table

| Stage | Input → output | Observed accounting | Status |
| --- | --- | --- | --- |
| Phase 2 output → Phase 3 input | 37-column cleaned CSV → same path under Phase 3 | SHA-256 on both: `fd12f6bce777a5ef2b11fb3d6d6f570e733cf9ca0dda37a33c7be29dcd406cdc`; 555,321 × 37 | VERIFIED for byte identity |
| Idle reconstruction | 555,321 × 37 → `all_participant_cleaned_idle_filled.csv` | 709,849 × 37; 154,528 rows added across 52 idle trials; transcript reports all original rows/order retained and non-idle content unchanged | PARTIALLY VERIFIED; output hash below, but there is no row-level persisted provenance marker for generated idle rows |
| Pseudonymization and participant split | Idle-filled input → train/test source partitions | 66 participants renamed to U1–U66 using seed 42; mapping not persisted; seed 43 split 53/13; 568,812 train source rows and 141,037 test source rows | PARTIALLY VERIFIED; deterministic settings and counts recorded, mapping and complete source-level assignment evidence are not persisted in the manifest |
| Training clean/tremor construction | Training participants/trials → clean and tremor outputs | 465 trials: 325 tremor, 140 clean; train clean 176,066 rows, synthetic tremor 392,746, combined 568,812 | PARTIALLY VERIFIED; counts verified; synthetic coordinate boundary issue and no spectral verification |
| Paired test construction | 115 held-out trials → TEST-A clean and TEST-B tremor | 141,037 rows in each condition; combined test 282,074 rows | PARTIALLY VERIFIED; paired trial keys and row counts verified; synthetic coordinate boundary issue |
| Combined outputs → downstream windowing | train/test combined CSVs | Files exist and match manifest hashes | NOT APPLICABLE to Phase 3 execution; downstream generation is a separate phase |

## Run identity and artifact inventory

Input: `03_SYNTHETIC_TREMOR_GENERATION/data/all_participants_cleaned.csv`, 264,236,798 bytes, SHA-256 `fd12f6bce777a5ef2b11fb3d6d6f570e733cf9ca0dda37a33c7be29dcd406cdc`, 555,321 × 37. This is byte-identical to the Phase 2 combined output.

Run directory: `03_SYNTHETIC_TREMOR_GENERATION/data/runs/run_20261216/`.

| Output | Shape / size | SHA-256 |
| --- | --- | --- |
| `all_participant_cleaned_idle_filled.csv` | 709,849 × 37; 286,491,937 bytes | `93712ac6740142cf9d3c62dce2f3f4206c9e6a137b1d02b9de6942086d735510` |
| `participant_split.csv` | 66 × 2; 726 bytes | `73294847f4300376f2fba13bc6a4ee888c8afae95c5fd7846b5e3cb62ce055b2` |
| `train_clean.csv` | 176,066 × 52; 101,150,760 bytes | `b792a183d89bf09dd08c5cb7d95563138de9afbea1d7f776b3ca96b637ca5249` |
| `train_synthetic_tremor.csv` | 392,746 × 52; 238,271,609 bytes | `f4c3825c813dc10e85d33f4bffbec5acb30d6313532c8dadc1f2da2bb1c23676` |
| `train_combined.csv` | 568,812 × 52; 339,421,725 bytes | `ca0e23cead7929441eee9683b21ea6eb1fdb160229576662f6d35d2836cc54f2` |
| `test_clean.csv` | 141,037 × 52; 78,985,858 bytes | `63854cfd3e754dd025d5206fbab4445a773869a70b22acd6d8b47d77b9ca48da` |
| `test_synthetic_tremor.csv` | 141,037 × 52; 85,013,732 bytes | `eefe03964a8eeb390c1578e57c51884ce53dfbb5dee8607350d94763a593480c` |
| `test_combined.csv` | 282,074 × 52; 163,998,946 bytes | `ff5f6a515b6fb2b81d0ab7d9483b36e67e5338735447cc733fddc616862499f2` |
| `tremor_metadata.csv` | 695 × 10; 36,581 bytes | `8c29ded39b25ea4d59057fda07ef49e2a70ede40c85ab15bfb2940c0da04a60c` |
| `run_config.json` | present | `62fa5f52a41f751df28b3d941992c8d6bc05e030406f29eaba661d197e438c1f` |
| `pipeline_manifest.json` | present | `8f8adbf3a69e17c581926c41a3475a9f53c88d3aff74e0442849c6fba049dabd` |

The manifest records creation time `2026-12-16T16:56:51.357501+00:00`, Python 3.12.10, pandas 3.0.5, timestamp unit `seconds`, source revision `2c70d0f8d190b3b8836bed7796324dca02b3a01f`, dirty worktree `true`, input hash, seeds/configuration, participant-set hashes, and the two combined train/test output hashes. Both combined file hashes and row counts match the manifest.

The manifest does **not** hash the idle-filled CSV, component outputs, split CSV, tremor metadata, run configuration, or source files. It records a dirty worktree but not the dirty patch or the SHA-256 of the actual executed scripts. The current `run_pipeline.py` and the version at the manifest revision differ only in the pre-existing usage docstring, based on the inspected Git diff; this supports source similarity but cannot establish exact execution bytes. No pseudonym mapping is saved. Therefore the manifest supports partial reproducibility, not a complete byte-for-byte replay.

Current source hashes inspected (SHA-256; these identify current checkout bytes, not necessarily the exact dirty run-time bytes):

| Source | SHA-256 |
| --- | --- |
| `scripts/run_pipeline.py` | `5286d67e8f30466eb8f65ab680320f52e9b586661201337e15d3c97f3b818790` |
| `scripts/add_idle_rows.py` | `aac136d271eea57ce20981ee77223d3699ef313414173b1fa88606ae2a45cb9d` |
| `src/config.py` | `3e6b3ef86ca8f06ac447ff0668898f296011316c93e9b4a46b04338934fba138` |
| `src/anonymize.py` | `6139288bfe045b1a552952cc9c011dc3f67a11af62867ae7af5c2d353179a202` |
| `src/splitting.py` | `4bb72b1f5c70ee1cbf10e8d979b2b55172958e941ddde3000b02d6ca48e2e1f1` |
| `src/tremor_model/injection.py` | `25900002d5e0a365a42feea12d9ff9426f405f248f797c872cd8fefa07486d59` |
| `src/tremor_model/tremor_model.py` | `4c5a8f52bd168aeaca0a7ba562960e87c6c1dc0238e79b388d5e28c848dc70d7` |
| `src/features.py` | `47e0e960c86484cda4253d107017af22357d9650887798f37e9660c473189ae5` |
| `src/validation.py` | `08165f7ee576fbaabf85f5b3abb3ee2120b01a7dfcfc5bb1320d359191d189c6` |
| `src/io_writer.py` | `fc05d1b3453b09d07059a0af24fd73506cf762d9e026d82e9f230a7aa42c66d9` |

Configuration recorded: seed 42; participant train fraction 0.8; training tremor fraction 0.7; test tremor fraction 1.0; frequencies 4, 6, 8, 10 Hz; amplitudes 2, 4, 6, 8 px. Participant split uses seed 43; training-trial selection uses seed 44. Test trials receive both clean and tremor renderings. Task counts in training are 53 trials each for the eight non-idle tasks and 41 idle trials; test has 13 each for the eight non-idle tasks and 11 idle trials. Original task labels remain in the generated tables; Phase 3 does not apply the four-class ML mapping. `tremor_status` is condition metadata, not an interaction target.

## Correctness and data-quality checks

### Split and accounting

- Train/test participant overlap: zero (53 vs 13 participants).
- Train/test trial-key overlap: zero (465 training trials vs 115 held-out trial keys).
- Test clean and tremor outputs contain the same 115 trial keys and the same per-trial row counts.
- Combined condition rows: training clean 176,066 / tremor 392,746; testing clean 141,037 / tremor 141,037.
- Tremor metadata reports 695 rows, while selected train/test trial assignments total 440 tremor trials (325 + 115). The run code also emits metadata for source trials beyond the selected tremor assignments; metadata row count is therefore not the count of generated tremor trials.
- Missing numeric values: 1,062,459 in train and 708,729 in test; infinities: zero. These are aggregate cell counts, not affected-row counts.
- The log's “duplicate rows” (2,237 train, 1,058 test) are repeated `(participant_id, session_id, trial_id, elapsed_sec, tremor_status)` keys, not demonstrated duplicate full records. Multiple events may share these keys. Do not interpret these as exact duplicate rows without a full-row comparison.

### Synthetic coordinate bounds — unresolved blocker

The injection code adds tremor displacement to normalized ground-truth positions. Its clipping lines are commented out (`src/tremor_model/injection.py` contains a tentative `#clipping (not sure)` comment). Read-only chunk checks of the persisted combined outputs found tremor rows with any observed coordinate outside the normalized `[0,1]` range:

| Output | Tremor rows outside range on x or y |
| --- | ---: |
| `train_combined.csv` | 510 |
| `test_combined.csv` | 160 |
| Total | 670 |

Clean-condition rows were not implicated. This is 670 rows with at least one axis outside the range; it is not the number of individual coordinate components. The current validator does not reject these values. Clipping could alter the injected signal, so the correct policy and whether to regenerate are an owner decision. Until resolved, treat these outputs as experimental and do not call their coordinate contract validated.

### Signal validation

The generation run checks participant/trial separation, missing/infinite values, and key collisions, but the spectral validation plots are not invoked in this runner. The output frequency/amplitude metadata is not independent proof that the resulting observed trajectories realize the intended spectral properties. Phase 4 validation results must be tied to this exact run and condition-specific inputs before making signal-validity claims.

## Cross-phase compatibility

- Phase 3 consumes event-level 37-column cleaned input and writes 52-column condition-tagged tables; it does not create the 46-feature ML window schema.
- The run preserves the nine original task labels. The approved four-class mapping is downstream and must retain `task` rather than replace it. `tremor_status` is not an ML feature or target.
- Dataset positions include normalized coordinates; desktop runtime events use signed physical pixels. Phase 3 does not create a desktop conversion or prove feature parity. Phase 6/7 remain outside this audit and unmodified.
- Downstream windowing should consume explicit `train_combined.csv` and `test_combined.csv` paths and keep `tremor_status` in grouping/condition metadata. No claim is made here that a particular window-feature run used these outputs.

## Reproducibility and documentation findings

The owner-provided command is valid and uses `-B`, explicit seconds, and a run-specific output directory. The run is partially reproducible from the recorded input hash, parameters, environment versions, seed values, and source revision. Missing source/intermediate hashes and the dirty worktree prevent exact run reconstruction. A rerun would be a new output, not proof of the historical execution.

The `run_pipeline.py` usage docstring currently modified in the worktree gives an example that omits required `--timestamp-unit` and points to a fixed run directory. That conflicts with CLI requirements and overwrite protections; this audit preserves the user's source edit and documents the discrepancy rather than changing it.

The Phase 3 README's statement that the runner auto-detects seconds versus milliseconds is inaccurate for the current entry point: the runner requires `--timestamp-unit` and forwards it to idle reconstruction. The README was corrected to explain the explicit CLI behavior and distinguish the run recorded here from historical unverified data.

## Test record

Executed: `& '.\venv\Scripts\python.exe' -B -m unittest discover -s tests -p 'test_data_ml_contracts.py' -v` — **13 tests passed**. These cover timestamp/window contracts, idle reconstruction unit handling, nullable drag behavior, and approved label behavior. They do not validate the full 709,849-row generation or establish historical provenance. No full pipeline, training, model evaluation, or data regeneration was performed.

## Status and next action

| Area | Status | Evidence / remaining issue |
| --- | --- | --- |
| Execution and primary output accounting | VERIFIED | Owner transcript, saved run files, shapes and manifest hashes agree for combined outputs |
| Phase 2 → Phase 3 input identity | VERIFIED | Exact SHA-256 match |
| Participant/trial split separation | VERIFIED | Persisted train/test identifiers and paired-condition tables show no overlap |
| Idle-row preservation | PARTIALLY VERIFIED | Run transcript and output schema/accounting; synthetic-row lineage is not marked row by row |
| Synthetic signal and coordinate validity | BLOCKED | 670 tremor rows outside normalized bounds; no spectral validation in generation run |
| Exact historical rerun reproducibility | PARTIALLY VERIFIED | Dirty worktree, incomplete source/output hashes, and unpersisted ID mapping |
| Four-class labels/model readiness | NOT APPLICABLE here | Phase 3 retains original tasks and exports event-level data |
| Live desktop compatibility | BLOCKED downstream | Normalized offline positions do not establish compatibility with signed physical-pixel runtime input |

Next milestone: project owner decides how to handle out-of-bounds synthetic tremor coordinates and commissions condition-specific signal validation against this run. Any regeneration must use a new run directory and record hashes for every input, source file and output, plus the pseudonym mapping in an appropriately protected reproducibility artifact. Do not overwrite this run or promote it based only on successful execution.

## Files changed by this audit

Documentation only: this audit report and the Phase 3 README review notes. The run output, manifest, datasets, source code, models, Phases 6/7, and existing user modifications were not changed. No Git staging, commit, or push was performed.
