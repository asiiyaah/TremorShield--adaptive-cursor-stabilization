"""Predict window rows through the checksum-gated local inference service."""

import argparse
import sys
from pathlib import Path

import pandas as pd

ML_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ML_ROOT))
from common.inference import predict_frame
from common.schema import load_ml_schema


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True, type=Path, help="Approved .joblib artifact")
    parser.add_argument("--features", required=True, type=Path, help="Window feature CSV")
    parser.add_argument("--output", required=True, type=Path, help="New prediction CSV path")
    parser.add_argument("--probabilities", action="store_true", help="Include explicitly uncalibrated estimator probabilities")
    args = parser.parse_args()

    model_path = args.model.expanduser().resolve()
    features_path = args.features.expanduser().resolve()
    output_path = args.output.expanduser().resolve()
    if not features_path.is_file():
        raise FileNotFoundError(f"Feature CSV not found: {features_path}")
    if output_path.exists():
        raise FileExistsError(f"Refusing to overwrite prediction file: {output_path}")
    schema = load_ml_schema()
    frame = pd.read_csv(features_path)
    missing = [column for column in schema.feature_columns if column not in frame.columns]
    if missing:
        raise ValueError(f"Feature CSV is missing schema inputs: {missing}")
    responses = predict_frame(model_path, frame, include_probabilities=args.probabilities)

    id_columns = [column for column in (
        "window_id", "participant_id", "session_id", "trial_id",
        "window_start_sec", "window_end_sec"
    ) if column in frame.columns]
    output = frame[id_columns].copy()
    output["predicted_label"] = [response["predicted_class"] for response in responses]
    output["schema_version"] = [response["schema_version"] for response in responses]
    output["prediction_id"] = [response["prediction_id"] for response in responses]
    output["timestamp"] = [response["timestamp"] for response in responses]
    output["model_name"] = [response["model_name"] for response in responses]
    output["model_version"] = [response["model_version"] for response in responses]
    if args.probabilities:
        output["probability_status"] = [response["probability_status"] for response in responses]
        for label in schema.class_labels:
            output[f"probability_{label}"] = [
                response.get("class_probabilities", {}).get(label) for response in responses
            ]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output.to_csv(output_path, index=False)
    print(f"Predictions written: {output_path}")
    print("Model approval and artifact checks passed before deserialization.")


if __name__ == "__main__":
    main()
