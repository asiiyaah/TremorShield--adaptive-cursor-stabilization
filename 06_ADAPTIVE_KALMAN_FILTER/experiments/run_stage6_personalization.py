"""Run seeded synthetic calibration/profile and six-method validation."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

FILTER_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FILTER_ROOT / "src"))

from tremorshield_filter.calibration_experiments import (  # noqa: E402
    run_stage6_validation,
    write_stage6_validation,
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", type=Path,
        default=FILTER_ROOT / "experiments" / "results" / "stage6_personalization_validation.json",
    )
    parser.add_argument("--seed", type=int, default=2027)
    args = parser.parse_args()
    payload = run_stage6_validation(args.seed)
    write_stage6_validation(payload, args.output)
    print(f"Wrote {len(payload['scenarios'])} synthetic scenarios to {args.output.resolve()}")


if __name__ == "__main__":
    main()
