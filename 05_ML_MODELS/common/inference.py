"""Checksum-gated local inference shared by CLI and future application code."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

import joblib
import numpy as np
import pandas as pd
import sklearn

try:
    from .schema import MLSchema, canonical_class_label, load_ml_schema
except ImportError:  # Script/test import from common directory.
    from schema import MLSchema, canonical_class_label, load_ml_schema


class InferenceContractError(ValueError):
    """A model bundle or request does not meet the inference contract."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _manifest_for(model_path: Path) -> tuple[dict[str, Any], dict[str, Any]]:
    manifest_path = model_path.parent / "run_manifest.json"
    if not manifest_path.is_file():
        raise InferenceContractError("Model run_manifest.json is missing.")
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise InferenceContractError("Model run_manifest.json is unreadable.") from exc
    if not isinstance(manifest, dict):
        raise InferenceContractError("Model run manifest must be an object.")
    artifacts = manifest.get("model_artifacts")
    if not isinstance(artifacts, dict) or model_path.name not in artifacts:
        raise InferenceContractError("Run manifest does not inventory this model artifact.")
    record = artifacts[model_path.name]
    return manifest, record if isinstance(record, dict) else {}


def load_approved_model(
    model_path: Path, schema: MLSchema | None = None
) -> tuple[Any, dict[str, Any], MLSchema]:
    """Validate trust and compatibility metadata before deserializing joblib."""
    path = Path(model_path).expanduser().resolve()
    if not path.is_file():
        raise FileNotFoundError(f"Model artifact not found: {path}")
    contract = schema or load_ml_schema()
    manifest, artifact = _manifest_for(path)
    if manifest.get("approval_status") != "APPROVED":
        raise InferenceContractError("Model approval_status is not APPROVED.")
    if manifest.get("provenance_status") != "VERIFIED":
        raise InferenceContractError("Model provenance_status is not VERIFIED.")
    if manifest.get("feature_schema_version") != contract.feature_schema_version:
        raise InferenceContractError("Feature schema version mismatch.")
    if manifest.get("label_schema_version") != contract.label_schema_version:
        raise InferenceContractError("Label schema version mismatch.")
    if manifest.get("feature_schema_sha256") != contract.feature_columns_sha256:
        raise InferenceContractError("Feature schema hash mismatch.")
    if manifest.get("feature_order") != list(contract.feature_columns):
        raise InferenceContractError("Feature order does not match the central schema.")
    if manifest.get("class_labels") != list(contract.class_labels):
        raise InferenceContractError("Class labels do not match the approved schema.")
    required = (
        "manifest_version", "training_run_id", "dataset_identifier",
        "training_dataset_sha256", "training_sha256", "test_sha256",
        "training_configuration", "evaluation", "package_versions",
        "created_utc", "source_revision", "working_tree_dirty",
    )
    missing = [key for key in required if key not in manifest or manifest[key] in (None, "", {}, "UNKNOWN", "UNVERIFIED")]
    if missing:
        raise InferenceContractError(f"Run manifest is missing verified provenance fields: {missing}")
    for key in ("training_dataset_sha256", "training_sha256", "test_sha256"):
        digest = manifest.get(key)
        if not isinstance(digest, str) or len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest.lower()):
            raise InferenceContractError(f"Run manifest has invalid {key}.")
    source_revision = manifest.get("source_revision")
    if not isinstance(source_revision, str) or not re.fullmatch(r"[0-9a-fA-F]{40}", source_revision):
        raise InferenceContractError("Run manifest source_revision must be a full Git commit hash.")
    if manifest.get("working_tree_dirty") is not False:
        raise InferenceContractError("Approved model provenance must reference a clean source tree.")
    if manifest.get("manifest_version") != "2.0.0":
        raise InferenceContractError("Unsupported model run-manifest version.")
    if not isinstance(manifest.get("training_configuration"), dict) or not isinstance(manifest.get("evaluation"), dict):
        raise InferenceContractError("Training configuration and evaluation metadata must be objects.")
    versions = manifest.get("package_versions")
    if not isinstance(versions, dict):
        raise InferenceContractError("Run manifest package_versions must be an object.")
    if (
        versions.get("scikit-learn") != sklearn.__version__
        or versions.get("numpy") != np.__version__
        or versions.get("joblib") != joblib.__version__
    ):
        raise InferenceContractError("Model package versions do not match the inference environment.")
    if not manifest.get("model_name") or not manifest.get("model_version"):
        raise InferenceContractError("Run manifest model identity/version is missing.")
    if artifact.get("model_name") is None or artifact.get("model_version") != manifest.get("model_version"):
        raise InferenceContractError("Artifact model identity/version is missing or inconsistent.")
    if artifact.get("sha256") != sha256_file(path):
        raise InferenceContractError("Model artifact SHA-256 mismatch.")
    if artifact.get("size_bytes") != path.stat().st_size:
        raise InferenceContractError("Model artifact size mismatch.")

    # joblib/pickle can execute code while loading; only load after all trust gates pass.
    model = joblib.load(path)
    if getattr(model, "n_features_in_", None) != len(contract.feature_columns):
        raise InferenceContractError("Loaded estimator feature count is incompatible.")
    if list(getattr(model, "feature_names_in_", contract.feature_columns)) != list(contract.feature_columns):
        raise InferenceContractError("Loaded estimator feature order is incompatible.")
    model_classes = getattr(model, "classes_", None)
    if model_classes is None or {
        canonical_class_label(value, contract) for value in model_classes
    } != set(contract.class_labels):
        raise InferenceContractError("Loaded estimator classes do not match approved labels.")
    manifest = dict(manifest)
    manifest["selected_model_name"] = artifact["model_name"]
    return model, manifest, contract


def predict_record(
    model_path: Path,
    record: dict[str, Any],
    *,
    include_probabilities: bool = False,
) -> dict[str, Any]:
    """Return one versioned prediction record; probabilities are uncalibrated."""
    return predict_batch(model_path, [record], include_probabilities=include_probabilities)[0]


def predict_batch(
    model_path: Path,
    records: list[dict[str, Any]],
    *,
    include_probabilities: bool = False,
) -> list[dict[str, Any]]:
    """Validate and predict records while loading the trusted model only once."""
    schema = load_ml_schema()
    matrix = []
    for record in records:
        missing = [name for name in schema.feature_columns if name not in record]
        if missing:
            raise InferenceContractError(f"Missing feature fields: {missing}")
        row = []
        for name in schema.feature_columns:
            if isinstance(record[name], (bool, np.bool_)):
                raise InferenceContractError(f"Feature {name!r} may not be Boolean.")
            try:
                numeric = float(record[name])
            except (TypeError, ValueError) as exc:
                raise InferenceContractError(f"Feature {name!r} must be numeric or null.") from exc
            if np.isinf(numeric):
                raise InferenceContractError(f"Feature {name!r} may not be infinite.")
            row.append(numeric)
        matrix.append(row)
    if not records:
        raise InferenceContractError("At least one feature record is required.")
    frame = pd.DataFrame(matrix, columns=schema.feature_columns)
    return predict_frame(model_path, frame, include_probabilities=include_probabilities)


def predict_frame(
    model_path: Path,
    features: pd.DataFrame,
    *,
    include_probabilities: bool = False,
) -> list[dict[str, Any]]:
    """Predict a feature table without expanding it into Python row dictionaries."""
    model, manifest, schema = load_approved_model(model_path)
    missing = [name for name in schema.feature_columns if name not in features.columns]
    if missing:
        raise InferenceContractError(f"Missing feature fields: {missing}")
    if features.empty:
        raise InferenceContractError("At least one feature row is required.")
    expected_order = list(schema.feature_columns)
    actual_order = [name for name in features.columns if name in set(expected_order)]
    if actual_order != expected_order:
        raise InferenceContractError("Feature columns are not in the central schema order.")
    boolean_columns = [
        name for name in schema.feature_columns
        if pd.api.types.is_bool_dtype(features[name].dtype)
    ]
    if boolean_columns:
        raise InferenceContractError(f"Boolean model features are not allowed: {boolean_columns}")
    try:
        frame = features.loc[:, schema.feature_columns].apply(pd.to_numeric, errors="raise")
        numeric_values = frame.to_numpy(dtype=float)
    except (TypeError, ValueError) as exc:
        raise InferenceContractError("Every model feature must be numeric or null.") from exc
    if np.isinf(numeric_values).any():
        raise InferenceContractError("Model features may not contain infinity.")
    config_text = json.dumps(manifest.get("training_configuration", {})).casefold()
    if np.isnan(numeric_values).any() and "imput" not in config_text:
        raise InferenceContractError("Missing features require recorded imputation preprocessing.")
    predicted = [canonical_class_label(value, schema) for value in model.predict(frame)]
    probability_method = getattr(model, "predict_proba", None)
    probability_rows = probability_method(frame) if include_probabilities and callable(probability_method) else None
    results = []
    for index, label in enumerate(predicted):
        result: dict[str, Any] = {
            "schema_version": "1.0.0",
            "prediction_id": str(uuid4()),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "predicted_class": label,
            "model_name": manifest.get("selected_model_name", manifest.get("model_name", Path(model_path).stem)),
            "model_version": manifest.get("model_version", manifest.get("run_id", "unversioned")),
            "feature_schema_version": schema.feature_schema_version,
            "label_schema_version": schema.label_schema_version,
            "inference_status": "PREDICTION_RETURNED",
            "warnings": [],
        }
        if include_probabilities:
            if probability_rows is None:
                result["warnings"].append("Estimator does not provide predict_proba.")
                result["probability_status"] = "NOT_AVAILABLE"
            else:
                result["class_probabilities"] = {
                    canonical_class_label(class_name, schema): float(score)
                    for class_name, score in zip(model.classes_, probability_rows[index])
                }
                result["probability_status"] = "UNCALIBRATED_ESTIMATOR_OUTPUT"
        results.append(result)
    return results
