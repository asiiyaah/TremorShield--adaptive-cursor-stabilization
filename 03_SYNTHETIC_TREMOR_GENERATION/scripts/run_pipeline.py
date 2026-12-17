"""
TREMORSHIELD — pipeline entry point.

Pipeline:

    1. Load original cleaned data
    2. Run idle stationary-row reconstruction
    3. Load idle-filled dataset
    4. Rename/anonymize participants
    5. Participant-level train/test split
    6. Training trial-level tremor/clean split
    7. Build training condition
    8. Build TEST-A clean condition
    9. Build TEST-B tremor condition
   10. Validate dataset
   11. Save outputs

Idle reconstruction is performed BEFORE participant splitting
and tremor injection.

The original source CSV is never modified.

Usage:

   python -B 03_SYNTHETIC_TREMOR_GENERATION/scripts/run_pipeline.py --input 03_SYNTHETIC_TREMOR_GENERATION/data/all_participants_cleaned.csv --timestamp-unit seconds --outdir 03_SYNTHETIC_TREMOR_GENERATION/data/runs/<new-run-folder>
"""

import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
from pathlib import Path
from datetime import datetime, timezone

import pandas as pd
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(errors="replace")
PROJECT_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)
REPO_ROOT = Path(__file__).resolve().parents[2]

sys.path.insert(0, PROJECT_DIR)
from src.config import TremorConfig, TRIAL_KEYS
from src.data_loader import load_data
from src.anonymize import rename_participants
from src.splitting import (
    split_participants,
    split_training_trials,
    assign_test_trials,
    _trial_table,
)
from src.pipeline import build_condition
from src.validation import validate_dataset
from src.io_writer import save_outputs


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def manifest_path(path):
    path = Path(path).resolve()
    try:
        return str(path.relative_to(REPO_ROOT))
    except ValueError:
        return path.name


def write_pipeline_manifest(input_path, output_dir, cfg, original_df, train_users,
                            test_users, train_combined, test_combined,
                            timestamp_unit, validation_results):
    """Record data, source, configuration, output, and validation evidence."""
    output_dir = Path(output_dir)
    source_paths = [Path(__file__).resolve(), IDLE_SCRIPT.resolve()]
    source_paths.extend(sorted((Path(PROJECT_DIR) / "src").glob("*.py")))
    source_files = {
        manifest_path(path): {"sha256": sha256_file(path), "size_bytes": path.stat().st_size}
        for path in source_paths if path.is_file()
    }
    output_files = {
        path.name: {"sha256": sha256_file(path), "size_bytes": path.stat().st_size}
        for path in sorted(output_dir.iterdir()) if path.is_file() and path.name != "pipeline_manifest.json"
    }
    config = dict(cfg.__dict__)
    config_payload = json.dumps(config, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    try:
        source_revision = subprocess.check_output(
            ["git", "-c", f"safe.directory={REPO_ROOT.as_posix()}", "rev-parse", "HEAD"],
            cwd=REPO_ROOT, text=True, stderr=subprocess.DEVNULL
        ).strip()
        status_output = subprocess.check_output(
            ["git", "-c", f"safe.directory={REPO_ROOT.as_posix()}", "status", "--porcelain=v1", "--untracked-files=all"],
            cwd=REPO_ROOT, text=True, stderr=subprocess.DEVNULL
        )
        working_tree_entries = [line for line in status_output.splitlines() if line.strip()]
        working_tree_dirty = bool(working_tree_entries)
    except (OSError, subprocess.CalledProcessError):
        source_revision = None
        working_tree_dirty = None
        working_tree_entries = None
    manifest = {
        "manifest_version": "2.0.0",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "python_version": platform.python_version(),
        "pandas_version": pd.__version__,
        "source_revision": source_revision,
        "working_tree_dirty": working_tree_dirty,
        "working_tree_status_entries": working_tree_entries,
        "source_files": source_files,
        "input_path": manifest_path(input_path),
        "input_sha256": sha256_file(input_path),
        "input_size_bytes": Path(input_path).stat().st_size,
        "timestamp_unit": timestamp_unit,
        "input_rows": int(len(original_df)),
        "participant_count": int(len(train_users) + len(test_users)),
        "train_participant_count": len(train_users),
        "test_participant_count": len(test_users),
        "train_participant_set_sha256": hashlib.sha256(
            "\n".join(sorted(train_users)).encode("utf-8")
        ).hexdigest(),
        "test_participant_set_sha256": hashlib.sha256(
            "\n".join(sorted(test_users)).encode("utf-8")
        ).hexdigest(),
        "train_output_rows": int(len(train_combined)),
        "test_output_rows": int(len(test_combined)),
        "outputs": output_files,
        "configuration": config,
        "configuration_sha256": hashlib.sha256(config_payload.encode("utf-8")).hexdigest(),
        "validation": validation_results,
    }
    manifest_file_path = output_dir / "pipeline_manifest.json"
    with manifest_file_path.open("w", encoding="utf-8") as manifest_file:
        json.dump(manifest, manifest_file, indent=2)
    return manifest_file_path


# ============================================================
# IDLE RECONSTRUCTION CONFIGURATION
# ============================================================

IDLE_SCRIPT = Path(__file__).resolve().with_name("add_idle_rows.py")


# ============================================================
# RUN IDLE RECONSTRUCTION
# ============================================================

def run_idle_reconstruction(
    input_file,
    output_file,
    timestamp_unit,
):
    """
    Run add_idle_rows.py before the main TREMORSHIELD pipeline.

    The existing add_idle_rows.py is a standalone script, so
    we execute it first and then load its generated output.

    The script itself performs its own safety checks:
        - 37-column schema
        - original-row preservation
        - stationary generated rows
        - no fake events
        - chronological insertion
        - idle-only additions
    """

    print("\n" + "=" * 70)
    print("STEP 2 — IDLE STATIONARY ROW RECONSTRUCTION")
    print("=" * 70)

    print(
        f"Input : {input_file}"
    )

    print(
        f"Output: {output_file}"
    )

    # --------------------------------------------------------
    # Verify the idle reconstruction script exists
    # --------------------------------------------------------

    input_file = Path(input_file).expanduser().resolve()
    output_file = Path(output_file).expanduser().resolve()

    if not IDLE_SCRIPT.is_file():

        raise FileNotFoundError(
            f"Idle reconstruction script not found:\n"
            f"{IDLE_SCRIPT}"
        )

    # --------------------------------------------------------
    # Run the existing add_idle_rows.py
    # --------------------------------------------------------

    result = subprocess.run(
        [
            sys.executable,
            "-B",
            str(IDLE_SCRIPT),
            "--input",
            str(input_file),
            "--output",
            str(output_file),
            "--timestamp-unit",
            timestamp_unit,
        ],
        check=True,
    )

    # --------------------------------------------------------
    # Verify output was created
    # --------------------------------------------------------

    if not os.path.exists(output_file):

        raise FileNotFoundError(
            "Idle reconstruction completed, "
            "but expected output file was not created:\n"
            f"{output_file}"
        )

    print(
        "\n✓ Idle reconstruction completed successfully."
    )


# ============================================================
# MAIN
# ============================================================

def main():

    parser = argparse.ArgumentParser(
        description=(
            "TREMORSHIELD synthetic tremor "
            "injection pipeline"
        )
    )

    parser.add_argument(
        "--input",
        default=str(REPO_ROOT / "03_SYNTHETIC_TREMOR_GENERATION" / "data" / "all_participants_cleaned.csv"),
    )

    parser.add_argument(
        "--timestamp-unit",
        required=True,
        choices=("seconds", "milliseconds"),
        help="Declared unit for timestamps in the cleaned input CSV.",
    )

    parser.add_argument(
        "--outdir",
        default=None,
        help="Output folder. Defaults to a new timestamped folder under generation data/runs.",
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=42,
    )

    parser.add_argument(
        "--train-frac",
        type=float,
        default=0.80,
    )

    parser.add_argument(
        "--train-tremor-frac",
        type=float,
        default=0.70,
    )

    parser.add_argument(
        "--test-tremor-frac",
        type=float,
        default=1.00,
    )

    args = parser.parse_args()

    input_path = Path(args.input).expanduser()
    if not input_path.is_absolute():
        input_path = REPO_ROOT / input_path
    input_path = input_path.resolve()

    if args.outdir is None:
        output_dir = (
            REPO_ROOT / "03_SYNTHETIC_TREMOR_GENERATION" / "data" / "runs"
            / datetime.now(timezone.utc).strftime("run_%Y%m%dT%H%M%S%fZ")
        )
    else:
        output_dir = Path(args.outdir).expanduser()
        if not output_dir.is_absolute():
            output_dir = REPO_ROOT / output_dir
    output_dir = output_dir.resolve()
    idle_filled_file = output_dir / "all_participant_cleaned_idle_filled.csv"
    if not input_path.is_file():
        raise FileNotFoundError(f"Input cleaned CSV does not exist: {input_path}")
    if input_path == idle_filled_file:
        raise ValueError("Pipeline input and idle-reconstruction output must differ.")
    if output_dir.exists() and any(output_dir.iterdir()):
        raise FileExistsError(
            f"Refusing to overwrite a non-empty output directory: {output_dir}. "
            "Choose a new --outdir."
        )
    args.input = str(input_path)
    args.outdir = str(output_dir)

    # ========================================================
    # CONFIGURATION
    # ========================================================

    cfg = TremorConfig(
        seed=args.seed,
        train_frac=args.train_frac,
        train_tremor_frac=args.train_tremor_frac,
        test_tremor_frac=args.test_tremor_frac,
    )

    # ========================================================
    # STEP 1 — LOAD ORIGINAL CLEANED DATA
    # ========================================================

    print("\n" + "=" * 70)
    print("STEP 1 — LOAD CLEANED DATA")
    print("=" * 70)

    print(
        f"Loading: {args.input}"
    )

    # We load here only to report the original size.
    # The actual dataframe used downstream will be the
    # idle-filled dataframe produced in Step 2.

    df_original = load_data(
        args.input
    )

    print(
        f"Original rows: "
        f"{len(df_original):,}"
    )

    # ========================================================
    # STEP 2 — ADD IDLE STATIONARY ROWS
    # ========================================================

    run_idle_reconstruction(
        args.input,
        idle_filled_file,
        args.timestamp_unit,
    )

    # ========================================================
    # LOAD IDLE-FILLED DATASET
    # ========================================================

    print("\n" + "=" * 70)
    print("LOADING IDLE-FILLED DATASET")
    print("=" * 70)

    df_idle_filled = load_data(
        str(idle_filled_file)
    )

    print(
        f"Rows after idle reconstruction: "
        f"{len(df_idle_filled):,}"
    )

    rows_added = (
        len(df_idle_filled)
        - len(df_original)
    )

    print(
        f"Stationary rows added: "
        f"{rows_added:,}"
    )

    # ========================================================
    # STEP 3 — ANONYMIZE PARTICIPANTS
    # ========================================================

    print("\n" + "=" * 70)
    print("STEP 3 — ANONYMIZE PARTICIPANTS")
    print("=" * 70)

    df, _mapping = rename_participants(
        df_idle_filled,
        cfg.seed,
    )

    # ========================================================
    # STEP 4 — PARTICIPANT-LEVEL SPLIT
    # ========================================================

    print("\n" + "=" * 70)
    print("STEP 4 — PARTICIPANT-LEVEL SPLIT")
    print("=" * 70)

    train_users, test_users, participant_split = (
        split_participants(
            df,
            cfg.seed,
            cfg.train_frac,
        )
    )

    df_train = df[
        df.participant_id.isin(train_users)
    ].copy()

    df_test = df[
        df.participant_id.isin(test_users)
    ].copy()

    print(
        f"Train participants: "
        f"{len(train_users)}"
    )

    print(
        f"Test participants : "
        f"{len(test_users)}"
    )

    print(
        f"Train rows: "
        f"{len(df_train):,}"
    )

    print(
        f"Test rows : "
        f"{len(df_test):,}"
    )

    # ========================================================
    # STEP 5 — TRAINING TRIAL SPLIT
    # ========================================================

    print("\n" + "=" * 70)
    print("STEP 5 — TRAINING TRIAL SPLIT")
    print("=" * 70)

    train_assignment = split_training_trials(
        df_train,
        cfg.seed,
        cfg.train_tremor_frac,
    )

    # ========================================================
    # STEP 6 — BUILD TRAINING CONDITION
    # ========================================================

    print("\n" + "=" * 70)
    print("STEP 6 — BUILD TRAINING CONDITION")
    print("=" * 70)

    train_combined, train_meta = build_condition(
        df_train,
        train_assignment,
        cfg,
        seed_offset=cfg.seed + 100,
    )

    train_clean = train_combined[
        train_combined.tremor_status == 0
    ].reset_index(drop=True)

    train_tremor = train_combined[
        train_combined.tremor_status == 1
    ].reset_index(drop=True)

    # ========================================================
    # STEP 7 — TEST-A CLEAN
    # ========================================================

    print("\n" + "=" * 70)
    print("STEP 7 — BUILD TEST-A CLEAN")
    print("=" * 70)

    test_trials_all = _trial_table(
        df_test
    )

    test_trials_all["tremor_status"] = 0

    test_clean, test_clean_meta = build_condition(
        df_test,
        test_trials_all,
        cfg,
        seed_offset=cfg.seed + 200,
    )

    # ========================================================
    # STEP 8 — TEST-B TREMOR
    # ========================================================

    print("\n" + "=" * 70)
    print("STEP 8 — BUILD TEST-B TREMOR")
    print("=" * 70)

    tremor_selection = assign_test_trials(
        df_test,
        cfg.test_tremor_frac,
    )

    tremor_selection = tremor_selection.copy()

    tremor_selection["tremor_status"] = 1

    test_tremor, test_tremor_meta = build_condition(
        df_test,
        tremor_selection,
        cfg,
        seed_offset=cfg.seed + 300,
    )

    # ========================================================
    # COMBINE TEST CONDITIONS
    # ========================================================

    test_combined = pd.concat(
        [
            test_clean,
            test_tremor,
        ],
        ignore_index=True,
    )

    test_meta = pd.concat(
        [
            test_clean_meta,
            test_tremor_meta,
        ],
        ignore_index=True,
    )

    # ========================================================
    # STEP 9 — VALIDATION
    # ========================================================

    print("\n" + "=" * 70)
    print("STEP 9 — VALIDATION")
    print("=" * 70)

    validation_results = validate_dataset(
        train_users,
        test_users,
        train_combined,
        test_combined,
        train_meta,
        test_meta,
        cfg,
        args.outdir,
    )

    tremor_metadata_all = pd.concat(
        [
            train_meta,
            test_meta,
        ],
        ignore_index=True,
    )

    # ========================================================
    # STEP 10 — SAVE OUTPUTS
    # ========================================================

    print("\n" + "=" * 70)
    print("STEP 10 — SAVE OUTPUTS")
    print("=" * 70)

    save_outputs(
        args.outdir,
        train_clean,
        train_tremor,
        train_combined,
        test_clean,
        test_tremor,
        test_combined,
        participant_split,
        tremor_metadata_all,
        cfg,
    )

    pipeline_manifest_path = write_pipeline_manifest(
        args.input,
        args.outdir,
        cfg,
        df_original,
        train_users,
        test_users,
        train_combined,
        test_combined,
        args.timestamp_unit,
        validation_results,
    )

    # ========================================================
    # FINAL SUMMARY
    # ========================================================

    print("\n" + "=" * 70)
    print("TREMORSHIELD PIPELINE SUMMARY")
    print("=" * 70)

    print(
        f"Original input rows       : "
        f"{len(df_original):,}"
    )

    print(
        f"Idle-filled input rows   : "
        f"{len(df_idle_filled):,}"
    )

    print(
        f"Stationary rows added    : "
        f"{rows_added:,}"
    )

    print(
        f"Participants             : "
        f"{len(train_users)} train / "
        f"{len(test_users)} test "
        f"(of "
        f"{len(train_users) + len(test_users)} total)"
    )

    print(
        f"Training trials          : "
        f"{len(train_meta)} "
        f"("
        f"{(train_meta.tremor_status == 1).sum()} tremor, "
        f"{(train_meta.tremor_status == 0).sum()} clean)"
    )

    print(
        f"Test trials (distinct)   : "
        f"{test_meta[TRIAL_KEYS].drop_duplicates().shape[0]}"
    )

    print(
        f"Test metadata rows       : "
        f"{len(test_meta)} "
        f"(TEST-A clean + TEST-B tremor)"
    )

    print(
        f"train_combined           : "
        f"{len(train_combined):,} rows"
    )

    print(
        f"test_combined            : "
        f"{len(test_combined):,} rows"
    )

    print(
        f"Outputs                  : "
        f"{os.path.abspath(args.outdir)}"
    )

    print(
        f"Run manifest             : "
        f"{pipeline_manifest_path}"
    )

    print(
        "\nSource file was not modified."
    )

    print(
        "Idle reconstruction was completed "
        "before participant splitting and "
        "tremor injection."
    )

    print("=" * 70)


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":
    main()
