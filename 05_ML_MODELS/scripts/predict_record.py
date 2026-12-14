"""Run one JSON feature record through the shared local inference service."""

import argparse
import json
import sys
from pathlib import Path

ML_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ML_ROOT))
from common.inference import predict_record


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--record", type=Path, required=True, help="JSON object containing the 46 ordered feature names")
    parser.add_argument("--probabilities", action="store_true", help="Include uncalibrated estimator probabilities when available")
    args = parser.parse_args()
    record = json.loads(args.record.read_text(encoding="utf-8"))
    if not isinstance(record, dict):
        raise ValueError("Record JSON must contain one object.")
    result = predict_record(args.model, record, include_probabilities=args.probabilities)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
