"""Replay one consented recording through all five filter comparison paths."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

FILTER_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FILTER_ROOT / "src"))

from tremorshield_filter.recorded import RecordedTrajectory  # noqa: E402
from tremorshield_filter.recorded_experiments import (  # noqa: E402
    compare_recorded_trajectory,
    write_recorded_comparison,
)
from tremorshield_filter.types import InteractionContext, ValidationError  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, required=True, help="timestamp-preserving observed trajectory CSV")
    parser.add_argument("--provenance", type=Path, required=True, help="consent and source metadata JSON")
    parser.add_argument("--output", type=Path, required=True, help="comparison report JSON")
    parser.add_argument("--max-gap-s", type=float, default=0.20)
    parser.add_argument("--context-script", type=Path, help="optional JSON list of supplied label records")
    args = parser.parse_args()

    contexts = ()
    if args.context_script:
        values = json.loads(args.context_script.read_text(encoding="utf-8"))
        if not isinstance(values, list):
            raise ValidationError("context script JSON must be a list.")
        contexts = tuple(InteractionContext(**item) for item in values)
        if any(context.source not in {"manual", "simulated"} for context in contexts):
            raise ValidationError("Recorded evaluation contexts must be explicit manual/simulated inputs.")

    dataset = RecordedTrajectory.from_csv(args.csv, args.provenance, max_gap_s=args.max_gap_s)
    result = compare_recorded_trajectory(dataset, contexts=contexts)
    result["replay_configuration"]["max_gap_s"] = args.max_gap_s
    write_recorded_comparison(args.output, result)
    print(f"Wrote recorded comparison to {args.output.resolve()}")


if __name__ == "__main__":
    main()
