"""Verified, revision-pinned model bundle access for the Hugging Face Hub.

This module never deserializes a model. Callers must validate a bundle before
passing its artifact to a trusted local inference process.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

try:
    from .schema import load_ml_schema
except ImportError:  # Imported as a top-level module by scripts/tests.
    from schema import load_ml_schema


MODEL_FILES = {
    "model_metadata.json",
    "feature_columns.json",
    "run_manifest.json",
    "SHA256SUMS.txt",
}
SUPPORTED_MODELS = {
    "random_forest": "random_forest.joblib",
    "knn": "knn.joblib",
    "logistic_regression": "logistic_regression.joblib",
    "svm": "svm.joblib",
}
REVISION_RE = re.compile(r"^[0-9a-f]{40}$", re.IGNORECASE)
SHA256_RE = re.compile(r"^[0-9a-f]{64}$", re.IGNORECASE)
APPROVED_CLASS_LABELS = list(load_ml_schema().class_labels)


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
        raise ValueError(f"Cannot read valid JSON from {path.name}: {exc}") from exc


def _read_checksums(path: Path) -> dict[str, str]:
    result: dict[str, str] = {}
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        parts = line.split(maxsplit=1)
        if len(parts) != 2 or not SHA256_RE.fullmatch(parts[0]):
            raise ValueError(f"Invalid SHA256SUMS.txt line {line_number}.")
        filename = parts[1].lstrip(" *")
        if Path(filename).name != filename or filename in result:
            raise ValueError(f"Invalid or duplicate checksum filename: {filename}")
        result[filename] = parts[0].lower()
    return result


def validate_model_bundle(bundle_dir: Path) -> dict[str, Any]:
    """Validate files, provenance assertions, labels, feature order and hashes."""
    folder = Path(bundle_dir).expanduser().resolve()
    if not folder.is_dir():
        raise FileNotFoundError(f"Model bundle directory not found: {folder}")

    metadata_path = folder / "model_metadata.json"
    feature_path = folder / "feature_columns.json"
    manifest_path = folder / "run_manifest.json"
    sums_path = folder / "SHA256SUMS.txt"
    for path in (metadata_path, feature_path, manifest_path, sums_path):
        if not path.is_file():
            raise FileNotFoundError(f"Required model bundle file not found: {path.name}")

    metadata = _read_json(metadata_path)
    manifest = _read_json(manifest_path)
    feature_columns = _read_json(feature_path)
    schema = load_ml_schema()
    if not isinstance(metadata, dict) or not isinstance(manifest, dict):
        raise ValueError("Model metadata and run manifest must be JSON objects.")
    if not isinstance(feature_columns, list) or not feature_columns or not all(
        isinstance(name, str) and name for name in feature_columns
    ):
        raise ValueError("feature_columns.json must be a non-empty list of names.")
    if len(set(feature_columns)) != len(feature_columns):
        raise ValueError("Feature schema contains duplicate column names.")
    if feature_columns != list(schema.feature_columns):
        raise ValueError("Bundle feature order does not match the current central ML schema.")

    model_name = metadata.get("model_name")
    if model_name not in SUPPORTED_MODELS:
        raise ValueError(f"Unsupported model_name in metadata: {model_name!r}")
    artifact_name = metadata.get("artifact_filename")
    if artifact_name != SUPPORTED_MODELS[model_name]:
        raise ValueError("artifact_filename does not match model_name.")
    artifact_path = folder / artifact_name
    if not artifact_path.is_file():
        raise FileNotFoundError(f"Model artifact not found: {artifact_name}")
    allowed_files = set(MODEL_FILES) | {artifact_name}
    actual_files = {path.name for path in folder.iterdir() if path.is_file()}
    if actual_files != allowed_files or any(path.is_dir() for path in folder.iterdir()):
        raise ValueError(
            "Model bundle must contain only the model artifact and four required metadata/checksum files."
        )

    if metadata.get("approval_status") != "APPROVED":
        raise ValueError("Only an explicitly APPROVED model bundle may be uploaded.")
    if metadata.get("provenance_status") != "VERIFIED":
        raise ValueError("Model provenance must be VERIFIED before use or upload.")
    if metadata.get("canonical_data_verified") is not True:
        raise ValueError("Canonical training data must be verified before use or upload.")
    if metadata.get("class_mapping_approval") != "APPROVED":
        raise ValueError("The four-class mapping must be approved before use or upload.")

    labels = metadata.get("class_labels")
    if labels != APPROVED_CLASS_LABELS:
        raise ValueError("Model metadata must declare exactly the approved four labels.")
    manifest_labels = manifest.get("class_labels")
    if manifest_labels != APPROVED_CLASS_LABELS:
        raise ValueError("Run manifest labels do not match model metadata.")
    if manifest.get("mapping_approval") != "APPROVED":
        raise ValueError("Run manifest does not record approved class mapping.")
    feature_order = manifest.get("feature_order") or manifest.get("feature_columns")
    if feature_order != feature_columns:
        raise ValueError("Run manifest feature order does not match feature_columns.json.")
    for key in ("training_sha256", "test_sha256"):
        if not isinstance(manifest.get(key), str) or not SHA256_RE.fullmatch(manifest[key]):
            raise ValueError(f"Run manifest must contain a valid {key}.")
    if not metadata.get("model_version") or not metadata.get("feature_schema_version"):
        raise ValueError("Model version and feature schema version are required.")
    if metadata.get("feature_schema_version") != schema.feature_schema_version:
        raise ValueError("Model feature schema version does not match the central schema.")
    if manifest.get("feature_schema_version") != schema.feature_schema_version:
        raise ValueError("Run manifest feature schema version does not match the central schema.")
    if manifest.get("label_schema_version") != schema.label_schema_version:
        raise ValueError("Run manifest label schema version does not match the central schema.")
    if manifest.get("feature_schema_sha256") != schema.feature_columns_sha256:
        raise ValueError("Run manifest feature schema hash does not match the central schema.")
    for key in (
        "training_configuration", "random_seed", "evaluation", "package_versions",
        "training_date_utc", "training_dataset_identity", "training_dataset_sha256",
    ):
        if key not in metadata or metadata[key] in (None, "", "UNKNOWN", "UNVERIFIED"):
            raise ValueError(f"Approved model metadata must provide verified {key}.")
    if not SHA256_RE.fullmatch(metadata["training_dataset_sha256"]):
        raise ValueError("training_dataset_sha256 must be a valid SHA-256 hash.")

    artifact_hash = sha256_file(artifact_path)
    if metadata.get("artifact_sha256") != artifact_hash:
        raise ValueError("Artifact SHA-256 does not match model_metadata.json.")
    if metadata.get("artifact_size_bytes") != artifact_path.stat().st_size:
        raise ValueError("Artifact size does not match model_metadata.json.")

    expected_files = (set(MODEL_FILES) - {"SHA256SUMS.txt"}) | {artifact_name}
    checksums = _read_checksums(sums_path)
    if set(checksums) != expected_files:
        raise ValueError("SHA256SUMS.txt must list exactly the bundle files (excluding itself).")
    for filename in expected_files:
        if sha256_file(folder / filename) != checksums[filename]:
            raise ValueError(f"SHA-256 verification failed for {filename}.")

    return metadata


def _hub_api():
    try:
        from huggingface_hub import HfApi
    except ImportError as exc:
        raise RuntimeError(
            "Install the pinned ML requirements to use Hugging Face model storage."
        ) from exc
    return HfApi()


def upload_model_bundle(repo_id: str, bundle_dir: Path) -> str:
    """Upload a verified bundle under a new version path to a private repo."""
    metadata = validate_model_bundle(bundle_dir)
    model_name = metadata["model_name"]
    version = metadata.get("model_version")
    if not isinstance(version, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", version):
        raise ValueError("model_version must be a short path-safe immutable version string.")
    if not repo_id or repo_id.count("/") != 1 or "your-organization" in repo_id:
        raise ValueError("Pass the actual owner-approved Hugging Face repo ID as owner/name.")

    api = _hub_api()
    try:
        api.create_repo(repo_id=repo_id, repo_type="model", private=True, exist_ok=True)
        info = api.model_info(repo_id=repo_id)
    except Exception as exc:
        raise RuntimeError(
            "Cannot access the Hugging Face repository; check authentication, repository name, and network."
        ) from exc
    if not getattr(info, "private", False):
        raise PermissionError("Refusing to upload model artifacts to a public repository.")

    path_in_repo = f"{model_name}/{version}"
    try:
        existing = api.list_repo_files(repo_id=repo_id, repo_type="model", revision="main")
    except Exception as exc:
        raise RuntimeError(
            "Cannot inspect the Hugging Face repository; check authentication, access, and network."
        ) from exc
    if any(path == path_in_repo or path.startswith(path_in_repo + "/") for path in existing):
        raise FileExistsError(f"Model version already exists in the Hub repository: {path_in_repo}")

    try:
        commit = api.upload_folder(
            repo_id=repo_id,
            repo_type="model",
            folder_path=str(Path(bundle_dir).resolve()),
            path_in_repo=path_in_repo,
            commit_message=f"Publish {model_name} {version}",
        )
    except Exception as exc:
        raise RuntimeError(
            "Hugging Face upload failed; check authentication, repository access, and network."
        ) from exc
    commit_id = getattr(commit, "oid", None)
    if not isinstance(commit_id, str) or not REVISION_RE.fullmatch(commit_id):
        raise RuntimeError("Hub upload returned no immutable 40-character commit revision.")
    return commit_id


def download_model_bundle(
    repo_id: str,
    model_name: str,
    version: str,
    revision: str,
    cache_dir: Path | None = None,
    local_files_only: bool = False,
) -> Path:
    """Get one bundle at an immutable commit and verify it before returning."""
    if model_name not in SUPPORTED_MODELS:
        raise ValueError(f"Unsupported model name: {model_name}")
    if not isinstance(revision, str) or not REVISION_RE.fullmatch(revision):
        raise ValueError("revision must be an immutable 40-character Hub commit hash.")
    if not isinstance(version, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", version):
        raise ValueError("version must be a short path-safe version string.")
    try:
        from huggingface_hub import snapshot_download
    except ImportError as exc:
        raise RuntimeError(
            "Install the pinned ML requirements to use Hugging Face model storage."
        ) from exc

    prefix = f"{model_name}/{version}/"
    try:
        snapshot = Path(snapshot_download(
            repo_id=repo_id,
            repo_type="model",
            revision=revision,
            cache_dir=str(cache_dir) if cache_dir else None,
            allow_patterns=[prefix + "*"],
            local_files_only=local_files_only,
        ))
    except Exception as exc:
        mode = "offline cache" if local_files_only else "Hub repository/revision/authentication/network"
        raise RuntimeError(f"Model bundle download failed; check {mode}.") from exc

    bundle_dir = snapshot / model_name / version
    validate_model_bundle(bundle_dir)
    return bundle_dir
