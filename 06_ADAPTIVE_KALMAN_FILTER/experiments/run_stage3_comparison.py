"""Run Stage 3 raw/EMA/KF/RSA-KF/context-aware comparisons."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

FILTER_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FILTER_ROOT / "src"))

from tremorshield_filter.stage3_experiments import run_stage3_suite, write_stage3_results  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=FILTER_ROOT / "experiments" / "results" / "stage3_reference_comparison.json",
    )
    parser.add_argument("--seed", type=int, default=2027)
    args = parser.parse_args()
    reports = run_stage3_suite(seed=args.seed)
    write_stage3_results(args.output, reports, seed=args.seed)
    print(f"Wrote {len(reports)} Stage 3 scenario reports to {args.output.resolve()}")


if __name__ == "__main__":
    main()
