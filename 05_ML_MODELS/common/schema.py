"""Versioned, shared TREMORSHIELD feature and label schema contract."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


DEFAULT_SCHEMA_PATH = Path(__file__).resolve().parents[1] / "models" / "ml_schema.json"
SUPPORTED_SCHEMA_MANIFEST_VERSION = "1.0.0"
APPROVED_CLASS_LABELS = ("Navigation", "Clicking", "Dragging", "Idle")
REQUIRED_TASK_MAPPING = {
    "fast": "Navigation",
    "normal": "Navigation",
    "slow": "Navigation",
    "click": "Clicking",
    "double_click": "Clicking",
    "precision": "Clicking",
    "target_selection": "Clicking",
    "drag": "Dragging",
    "idle": "Idle",
}


class SchemaContractError(ValueError):
    """Raised when a schema file is malformed or incompatible."""


@dataclass(frozen=True)
class MLSchema:
    schema_manifest_version: str
    feature_schema_version: str
    feature_columns_file: str
    feature_columns_sha256: str
    label_schema_version: str
    feature_columns: tuple[str, ...]
    class_labels: tuple[str, ...]
    task_mapping: dict[str, str]
    windowing: dict[str, int]
    schema_path: Path


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SchemaContractError(f"Cannot read schema JSON {path}: {exc}") from exc


def load_ml_schema(schema_path: Path | None = None) -> MLSchema:
    """Load the schema manifest and verify its referenced feature-list hash."""
    path = Path(schema_path or DEFAULT_SCHEMA_PATH).expanduser().resolve()
    raw = _read_json(path)
    if not isinstance(raw, dict):
        raise SchemaContractError("ML schema manifest must be a JSON object.")

    if raw.get("schema_manifest_version") != SUPPORTED_SCHEMA_MANIFEST_VERSION:
        raise SchemaContractError(
            "Unsupported schema manifest version: "
            f"{raw.get('schema_manifest_version')!r}."
        )
    for field in ("feature_schema_version", "label_schema_version"):
        value = raw.get(field)
        if not isinstance(value, str) or not value.strip():
            raise SchemaContractError(f"Schema manifest requires {field}.")

    feature_name = raw.get("feature_columns_file")
    if not isinstance(feature_name, str) or Path(feature_name).name != feature_name:
        raise SchemaContractError("feature_columns_file must be a filename in the schema directory.")
    feature_path = (path.parent / feature_name).resolve()
    if feature_path.parent != path.parent:
        raise SchemaContractError("Feature schema path must remain within the models directory.")
    feature_columns = _read_json(feature_path)
    if (
        not isinstance(feature_columns, list)
        or not feature_columns
        or not all(isinstance(name, str) and name.strip() for name in feature_columns)
    ):
        raise SchemaContractError("Feature columns must be a non-empty JSON list of names.")
    if len(set(feature_columns)) != len(feature_columns):
        raise SchemaContractError("Feature schema contains duplicate names.")
    expected_hash = raw.get("feature_columns_sha256")
    actual_hash = sha256_file(feature_path)
    if not isinstance(expected_hash, str) or expected_hash.lower() != actual_hash:
        raise SchemaContractError("feature_columns.json does not match the schema manifest SHA-256.")

    labels = raw.get("class_labels")
    if tuple(labels or ()) != APPROVED_CLASS_LABELS:
        raise SchemaContractError(
            f"class_labels must be exactly {list(APPROVED_CLASS_LABELS)} in approved order."
        )
    mapping = raw.get("task_mapping")
    if not isinstance(mapping, dict) or mapping != REQUIRED_TASK_MAPPING:
        raise SchemaContractError("task_mapping does not match the approved source-task mapping.")
    windowing = raw.get("windowing")
    expected_windowing = {
        "window_ms": 500,
        "stride_ms": 100,
        "min_events": 5,
        "min_duration_ms": 200,
    }
    if not isinstance(windowing, dict) or windowing != expected_windowing:
        raise SchemaContractError("windowing settings do not match the current approved contract.")

    return MLSchema(
        schema_manifest_version=raw["schema_manifest_version"],
        feature_schema_version=raw["feature_schema_version"],
        feature_columns_file=feature_name,
        feature_columns_sha256=actual_hash,
        label_schema_version=raw["label_schema_version"],
        feature_columns=tuple(feature_columns),
        class_labels=APPROVED_CLASS_LABELS,
        task_mapping=dict(mapping),
        windowing=dict(windowing),
        schema_path=path,
    )


def canonical_class_label(value: Any, schema: MLSchema | None = None) -> str:
    """Map case variants of one approved label to its canonical display name."""
    contract = schema or load_ml_schema()
    normalized = str(value).strip().casefold()
    labels = {label.casefold(): label for label in contract.class_labels}
    try:
        return labels[normalized]
    except KeyError as exc:
        raise SchemaContractError(f"Unapproved class label: {value!r}.") from exc
