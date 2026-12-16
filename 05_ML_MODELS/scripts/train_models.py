"""Train and evaluate the four approved classifiers on corrected window data."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ML_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ML_ROOT))

from common.training import DEFAULT_GENERATION, DEFAULT_RUNS_ROOT, run_training


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--generation-dir", type=Path, default=DEFAULT_GENERATION)
    parser.add_argument("--run-id", default=None, help="Unique output folder name; existing folders are never overwritten.")
    parser.add_argument("--output-root", type=Path, default=DEFAULT_RUNS_ROOT)
    parser.add_argument("--notebook", type=Path, default=None, help="Notebook whose code identity is recorded in model manifests.")
    args = parser.parse_args()
    run_id = args.run_id or "local_corrected_" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    result = run_training(
        generation_dir=args.generation_dir,
        run_id=run_id,
        output_root=args.output_root,
        notebook_path=args.notebook,
    )
    print("EXPERIMENT_RESULT_JSON=" + json.dumps(result, ensure_ascii=False, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
