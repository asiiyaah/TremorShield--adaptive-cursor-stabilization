"""Make hard-label task predictions from window feature rows."""

import argparse
import json
from pathlib import Path

import joblib
import pandas as pd


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True, type=Path, help="Fitted .joblib pipeline")
    parser.add_argument("--features", required=True, type=Path, help="Window ML feature CSV")
    parser.add_argument("--output", required=True, type=Path, help="New prediction CSV path")
    args = parser.parse_args()

    model_path = args.model.expanduser().resolve()
    features_path = args.features.expanduser().resolve()
    output_path = args.output.expanduser().resolve()
    manifest_path = model_path.parent / "run_manifest.json"
    if not model_path.is_file():
        raise FileNotFoundError(f"Model artifact not found: {model_path}")
    if not features_path.is_file():
        raise FileNotFoundError(f"Feature CSV not found: {features_path}")
    if output_path.exists():
        raise FileExistsError(f"Refusing to overwrite prediction file: {output_path}")
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Expected run manifest beside model: {manifest_path}")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    feature_order = manifest.get("feature_order")
    expected_labels = set(manifest.get("provisional_labels", []))
    if not feature_order or not expected_labels:
        raise ValueError("Run manifest is missing feature order or label vocabulary.")

    frame = pd.read_csv(features_path)
    missing = [column for column in feature_order if column not in frame.columns]
    if missing:
        raise ValueError(f"Feature CSV is missing model inputs: {missing}")
    if any(not pd.api.types.is_numeric_dtype(frame[column]) for column in feature_order):
        raise ValueError("Every model feature must be numeric.")

    model = joblib.load(model_path)
    features = frame[feature_order].replace([float("inf"), -float("inf")], float("nan"))
    predictions = model.predict(features)
    unexpected = set(predictions) - expected_labels
    if unexpected:
        raise ValueError(f"Model returned labels outside the manifest: {sorted(unexpected)}")

    id_columns = [
        column for column in
        ("window_id", "participant_id", "session_id", "trial_id", "window_start_sec", "window_end_sec")
        if column in frame.columns
    ]
    output = frame[id_columns].copy()
    output["predicted_label"] = predictions
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output.to_csv(output_path, index=False)
    print(f"Predictions written: {output_path}")
    print(f"Model run: {model_path.parent.name}")
    print("Output contains hard labels only; no probability/confidence score is produced.")


if __name__ == "__main__":
    main()
