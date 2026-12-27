"""Re-evaluate one generated experimental run into a new, non-overwriting folder."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ML_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ML_ROOT))

from common.training import DEFAULT_GENERATION, evaluate_saved_run


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--generation-dir", type=Path, default=DEFAULT_GENERATION)
    parser.add_argument("--output-dir", type=Path, default=None)
    args = parser.parse_args()
    output = args.output_dir or args.run_dir.parent / (
        "reevaluation_" + args.run_dir.name + "_" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    )
    result = evaluate_saved_run(args.run_dir, output, args.generation_dir)
    print("EVALUATION_RESULT_JSON=" + json.dumps(result, ensure_ascii=False, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
