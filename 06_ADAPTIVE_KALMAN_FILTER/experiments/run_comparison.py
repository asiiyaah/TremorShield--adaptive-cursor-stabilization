"""Run the seeded Stage 2 baseline comparison and write JSON results."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

FILTER_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FILTER_ROOT / "src"))

from tremorshield_filter.experiments import (  # noqa: E402
    default_stage2_parameters,
    run_reference_suite,
    write_reference_results,
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=FILTER_ROOT / "experiments" / "results" / "stage2_reference_comparison.json",
    )
    parser.add_argument("--seed", type=int, default=2027)
    args = parser.parse_args()
    params = default_stage2_parameters()
    reports = run_reference_suite(params, seed=args.seed)
    write_reference_results(args.output, reports, params, seed=args.seed)
    print(f"Wrote {len(reports)} scenario reports to {args.output.resolve()}")


if __name__ == "__main__":
    main()
