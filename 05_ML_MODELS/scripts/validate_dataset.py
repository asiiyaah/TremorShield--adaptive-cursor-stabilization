"""Validate the manifest-backed corrected generation without writing data."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ML_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ML_ROOT))

from common.training import DEFAULT_GENERATION, validate_generation


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--generation-dir", type=Path, default=DEFAULT_GENERATION)
    args = parser.parse_args()
    result = validate_generation(args.generation_dir)
    safe = {key: value for key, value in result.items() if key not in {"frames", "manifest", "ml_schema"}}
    print(json.dumps(safe, indent=2, ensure_ascii=False, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
