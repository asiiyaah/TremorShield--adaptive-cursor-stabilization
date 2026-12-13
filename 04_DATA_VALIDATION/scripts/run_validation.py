"""
TREMORSHIELD — validation stage entry point.

Runs, in order:

    1. Part 1 — mathematical/signal validation
       (src/validation_signal.py)

    2. Part 2a — spatial validation using TREMORSHIELD data
       (src/validation_spatial.py)

    3. Part 2b — RobustPDX spatial reference
       (src/validation_robustpdx.py)

    4. Statistical comparison
       (src/validation_statistics.py)

    5. validation_report.md
       (src/validation_report.py)

This stage does NOT re-run the tremor injection pipeline.
It only reads the CSVs already produced by run_pipeline.py.

By default, the runner uses the RobustPDX raw CSV in this phase's data
folder and the synthetic datasets produced by Phase 03. Command-line paths
can override those defaults.
"""


import argparse
import sys
from pathlib import Path

import pandas as pd

# Resolve this stage's source package and the shared generation package from
# the repository layout, independent of the caller's current working folder.
VALIDATION_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = Path(__file__).resolve().parents[2]
VALIDATION_DATA_ROOT = VALIDATION_ROOT / "data"
SYNTHETIC_DATA_ROOT = (
    REPO_ROOT
    / "03_SYNTHETIC_TREMOR_GENERATION"
    / "data"
    / "final"
)
ROBUSTPDX_RAW_PATH = (
    VALIDATION_DATA_ROOT
    / "robustpdx"
    / "raw"
    / "01_raw_dataset (1).csv"
)

if str(VALIDATION_ROOT) not in sys.path:
    sys.path.insert(0, str(VALIDATION_ROOT))

from src.config import TremorConfig
from src.validation_signal import run_signal_validation
from src.validation_spatial import run_spatial_validation
from src.validation_robustpdx import (
    RobustPDXColumnMap,
    run_robustpdx_validation,
)
from src.validation_statistics import run_statistical_comparison
from src.validation_report import generate_report


def main():

    # ============================================================
    # COMMAND-LINE ARGUMENTS
    # ============================================================

    parser = argparse.ArgumentParser(
        description=(
            "TREMORSHIELD synthetic-tremor validation"
        )
    )

    parser.add_argument(
        "--train",
        default=str(SYNTHETIC_DATA_ROOT / "train_combined.csv"),
        help="Training combined dataset.",
    )

    parser.add_argument(
        "--test",
        default=str(SYNTHETIC_DATA_ROOT / "test_combined.csv"),
        help="Testing combined dataset.",
    )

    parser.add_argument(
        "--metadata",
        default=str(SYNTHETIC_DATA_ROOT / "tremor_metadata.csv"),
        help="Tremor metadata CSV.",
    )

    parser.add_argument(
        "--outdir",
        default=str(VALIDATION_DATA_ROOT / "results"),
        help="Directory for validation outputs.",
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed used by validation.",
    )

    # ------------------------------------------------------------
    # RobustPDX
    # ------------------------------------------------------------
    #
    # The actual RobustPDX dataset has a known structure:
    #
    #   Session_ID
    #   status
    #   r1points
    #   r2points
    #   r3points
    #
    # Therefore we DO NOT ask the user for generic x/y/trace/group
    # column names anymore.
    #

    parser.add_argument(
        "--robustpdx",
        default=str(ROBUSTPDX_RAW_PATH),
        help=(
            "Path to the RobustPDX raw CSV "
            f"(default: {ROBUSTPDX_RAW_PATH})."
        ),
    )

    args = parser.parse_args()

    # ============================================================
    # OUTPUT DIRECTORY
    # ============================================================

    outdir = Path(
        args.outdir
    )

    outdir.mkdir(
        parents=True,
        exist_ok=True
    )

    # ============================================================
    # CONFIGURATION
    # ============================================================

    cfg = TremorConfig()

    # The configuration is used here for the expected
    # tremor frequencies and amplitudes during validation.
    #
    # It does NOT re-run tremor injection.

    print("=" * 70)
    print("TREMORSHIELD VALIDATION")
    print("=" * 70)

    # ============================================================
    # LOAD TREMORSHIELD DATA
    # ============================================================

    print(
        "\n[run_validation] Loading TREMORSHIELD datasets..."
    )

    train_df = pd.read_csv(
        args.train
    )

    test_df = pd.read_csv(
        args.test
    )

    meta_df = pd.read_csv(
        args.metadata
    )

    # Combine train and test only for validation.
    #
    # This does NOT merge participants back into the training
    # process. It simply gives the validation stage access to
    # all generated trials.

    rows_df = pd.concat(
        [
            train_df,
            test_df,
        ],
        ignore_index=True
    )

    # ============================================================
    # DATASET SUMMARY
    # ============================================================

    dataset_summary = {
        "train rows":
            f"{len(train_df):,}",

        "test rows":
            f"{len(test_df):,}",

        "total rows validated":
            f"{len(rows_df):,}",

        "trials in metadata":
            len(meta_df),

        "tremor trials in metadata":
            int(
                (
                    meta_df["tremor_status"] == 1
                ).sum()
            ),

        "clean trials in metadata":
            int(
                (
                    meta_df["tremor_status"] == 0
                ).sum()
            ),
    }

    print(
        f"\n[run_validation] "
        f"{dataset_summary}\n"
    )

    # ============================================================
    # 1. MATHEMATICAL / SIGNAL VALIDATION
    # ============================================================

    print("=" * 70)
    print("1. MATHEMATICAL / SIGNAL VALIDATION")
    print("=" * 70)

    signal_summary = run_signal_validation(
        rows_df,
        meta_df,
        cfg.frequencies_hz,
        cfg.amplitudes_px,
        outdir,
        seed=args.seed,
    )

    # ============================================================
    # 2a. OWN-DATA SPATIAL VALIDATION
    # ============================================================

    print("\n" + "=" * 70)
    print("2a. OWN-DATA SPATIAL VALIDATION")
    print("=" * 70)

    spatial_df = run_spatial_validation(
        rows_df,
        meta_df,
        outdir,
    )

    # ============================================================
    # 2b. ROBUSTPDX SPATIAL REFERENCE
    # ============================================================

    print("\n" + "=" * 70)
    print("2b. ROBUSTPDX SPATIAL REFERENCE")
    print("=" * 70)

    # ------------------------------------------------------------
    # The CLI defaults to the local RobustPDX raw CSV. The option remains
    # overrideable for a different compatible raw dataset.
    # ------------------------------------------------------------

    robustpdx_colmap = RobustPDXColumnMap(
        path=args.robustpdx
    )

    robustpdx_df = run_robustpdx_validation(
        robustpdx_colmap,
        outdir,
    )

    # ============================================================
    # 3. STATISTICAL COMPARISON
    # ============================================================

    print("\n" + "=" * 70)
    print("3. STATISTICAL COMPARISON")
    print("=" * 70)

    comparison_df = run_statistical_comparison(
        spatial_df,
        robustpdx_df,
        outdir,
    )

    # ============================================================
    # 4. FINAL VALIDATION REPORT
    # ============================================================

    print("\n" + "=" * 70)
    print("4. VALIDATION REPORT")
    print("=" * 70)

    generate_report(
        outdir,
        dataset_summary,
        signal_summary,
        spatial_df,
        robustpdx_df,
        comparison_df,
        cfg,
    )

    # ============================================================
    # COMPLETE
    # ============================================================

    print("\n" + "=" * 70)
    print("VALIDATION COMPLETE")
    print("=" * 70)

    print(
        f"Outputs written to: "
        f"{outdir.resolve()}"
    )


if __name__ == "__main__":
    main()
