from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import PurePosixPath
import re
from typing import Protocol


ML_INTEGRATION_CONTRACT_VERSION = "1.0.0"

# Exact ordering observed in 05_ML_MODELS/models/feature_columns.json.
# Opt-in runtime extraction is provided by services/live_features.py.
FEATURE_COLUMNS_V1: tuple[str, ...] = (
    "window_duration_sec", "n_events", "n_move_events", "n_press_events",
    "n_release_events", "n_double_click_events", "velocity_mean", "velocity_std",
    "velocity_median", "velocity_p10", "velocity_p90", "velocity_max",
    "vx_mean", "vx_std", "vy_mean", "vy_std", "dx_mean", "dx_std",
    "dy_mean", "dy_std", "acceleration_mean", "acceleration_std",
    "acceleration_median", "acceleration_p90", "acceleration_max",
    "direction_change_mean", "direction_change_std", "direction_change_median",
    "direction_change_p90", "path_length", "net_displacement", "path_straightness",
    "pause_ratio", "x_std", "y_std", "x_range", "y_range", "held_fraction",
    "held_at_start", "held_at_end", "n_button_changes", "hold_duration_end",
    "time_since_press_end", "time_since_release_end", "path_while_held",
    "held_move_ratio",
)
CANONICAL_CLASS_LABELS: tuple[str, ...] = (
    "navigation", "clicking", "dragging", "idle",
)
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$", re.IGNORECASE)
_REVISION_RE = re.compile(r"^[0-9a-f]{40}$", re.IGNORECASE)
_REPO_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]*/[A-Za-z0-9][A-Za-z0-9_.-]*$")
_SAFE_VERSION_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")


class MLIntegrationError(RuntimeError):
    """A configured model or inference boundary cannot be used safely."""


class ModelIntegrityError(MLIntegrationError):
    """A model cache or downloaded artifact failed trusted verification."""


class ModelUnavailableError(MLIntegrationError):
    """No compatible local model is available under the requested policy."""


@dataclass(frozen=True)
class FeatureVector:
    """One ordered window feature row from the live or offline feature pipeline."""

    feature_schema_version: str
    window_end_s: float
    values: tuple[float, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.feature_schema_version, str) or not self.feature_schema_version:
            raise ValueError("feature_schema_version must be a nonempty string.")
        _finite("window_end_s", self.window_end_s)
        if self.window_end_s < 0:
            raise ValueError("window_end_s must be nonnegative monotonic seconds.")
        if not isinstance(self.values, tuple) or len(self.values) != len(FEATURE_COLUMNS_V1):
            raise ValueError(f"values must contain exactly {len(FEATURE_COLUMNS_V1)} ordered features.")
        for index, value in enumerate(self.values):
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"feature {FEATURE_COLUMNS_V1[index]} must be numeric.")
            if math.isinf(float(value)):
                raise ValueError(f"feature {FEATURE_COLUMNS_V1[index]} cannot be infinite.")

    @classmethod
    def from_named(cls, schema_version: str, window_end_s: float, names, values):
        if tuple(names) != FEATURE_COLUMNS_V1:
            raise ValueError("Feature names or ordering differ from the canonical contract.")
        return cls(schema_version, window_end_s, tuple(values))

    def as_mapping(self) -> dict[str, float]:
        return {name: float(value) for name, value in zip(FEATURE_COLUMNS_V1, self.values)}


@dataclass(frozen=True)
class TrustedArtifact:
    """A relative Hub path and digest obtained from a trusted deployment source."""

    filename: str
    sha256: str

    def __post_init__(self) -> None:
        _validate_relative_filename(self.filename)
        if not isinstance(self.sha256, str) or not _SHA256_RE.fullmatch(self.sha256):
            raise ValueError(f"Trusted SHA-256 for {self.filename!r} must be 64 hexadecimal characters.")
        object.__setattr__(self, "sha256", self.sha256.lower())


@dataclass(frozen=True)
class ModelDeploymentConfig:
    """Release-supplied immutable Hub target and independent trust manifest."""

    repository_id: str
    revision: str
    model_version: str
    feature_schema_version: str
    artifact_filename: str
    trusted_artifacts: tuple[TrustedArtifact, ...]
    supported_python: str
    dependency_versions: tuple[tuple[str, str], ...] = ()
    supported_labels: tuple[str, ...] = CANONICAL_CLASS_LABELS

    def __post_init__(self) -> None:
        if not isinstance(self.repository_id, str) or not _REPO_RE.fullmatch(self.repository_id):
            raise ValueError("repository_id must be an owner/name Hugging Face repository ID.")
        if any(part in {".", ".."} for part in self.repository_id.split("/")):
            raise ValueError("repository_id cannot contain dot path components.")
        if not isinstance(self.revision, str) or not _REVISION_RE.fullmatch(self.revision):
            raise ValueError("revision must be an immutable 40-character Hub commit hash.")
        for name in ("model_version", "feature_schema_version"):
            if not isinstance(getattr(self, name), str) or not _SAFE_VERSION_RE.fullmatch(getattr(self, name)):
                raise ValueError(f"{name} must be a short path-safe version string.")
        _validate_relative_filename(self.artifact_filename)
        if not isinstance(self.supported_python, str) or not self.supported_python:
            raise ValueError("supported_python must describe the supported Python version.")
        if not isinstance(self.trusted_artifacts, tuple) or not self.trusted_artifacts:
            raise ValueError("trusted_artifacts must be a nonempty tuple.")
        if not all(isinstance(item, TrustedArtifact) for item in self.trusted_artifacts):
            raise ValueError("trusted_artifacts must contain TrustedArtifact records.")
        names = [item.filename for item in self.trusted_artifacts]
        if len(set(names)) != len(names) or self.artifact_filename not in names:
            raise ValueError("Trusted artifacts must have unique names and include artifact_filename.")
        if ".tremorshield-deployment.json" in names:
            raise ValueError("Artifact path collides with the manager's local deployment manifest.")
        if not isinstance(self.dependency_versions, tuple) or any(
            not isinstance(item, tuple) or len(item) != 2 or not all(isinstance(v, str) and v for v in item)
            for item in self.dependency_versions
        ):
            raise ValueError("dependency_versions must be (package, version) string pairs.")
        if (
            not isinstance(self.supported_labels, tuple)
            or not self.supported_labels
            or any(not isinstance(label, str) for label in self.supported_labels)
            or len(set(self.supported_labels)) != len(self.supported_labels)
            or any(label not in CANONICAL_CLASS_LABELS for label in self.supported_labels)
        ):
            raise ValueError("supported_labels must be unique canonical interaction labels.")

    @property
    def fingerprint(self) -> str:
        payload = {
            "repository_id": self.repository_id,
            "revision": self.revision.lower(),
            "model_version": self.model_version,
            "feature_schema_version": self.feature_schema_version,
            "artifact_filename": self.artifact_filename,
            "trusted_artifacts": sorted((item.filename, item.sha256) for item in self.trusted_artifacts),
            "supported_python": self.supported_python,
            "dependency_versions": sorted(self.dependency_versions),
            "supported_labels": sorted(self.supported_labels),
        }
        return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()

    @property
    def cache_key(self) -> str:
        return f"{self.model_version}-{self.revision.lower()}"


@dataclass(frozen=True)
class VerifiedModelBundle:
    """Manager-issued paths after all configured trusted hashes were verified."""

    directory: str
    artifact_path: str
    deployment: ModelDeploymentConfig
    deployment_fingerprint: str


@dataclass(frozen=True)
class InferencePrediction:
    """Versioned prediction envelope published by an application-side backend adapter."""

    label: str
    prediction_sequence: int
    observed_at_s: float
    valid_until_s: float
    model_version: str
    feature_schema_version: str
    confidence: float | None = None

    def __post_init__(self) -> None:
        if self.confidence is not None:
            _finite("confidence", self.confidence)
            if not 0 <= self.confidence <= 1:
                raise ValueError("confidence must be a probability in [0, 1].")
        if not isinstance(self.label, str) or not self.label:
            raise ValueError("label must be a nonempty string.")
        if isinstance(self.prediction_sequence, bool) or not isinstance(self.prediction_sequence, int) or self.prediction_sequence < 0:
            raise ValueError("prediction_sequence must be a nonnegative integer.")
        _finite("observed_at_s", self.observed_at_s)
        _finite("valid_until_s", self.valid_until_s)
        if self.observed_at_s < 0 or self.valid_until_s <= self.observed_at_s:
            raise ValueError("Prediction expiry must follow observed_at_s in monotonic seconds.")
        if not self.model_version or not self.feature_schema_version:
            raise ValueError("Prediction must identify its model and feature schema versions.")


class InferenceBackend(Protocol):
    """App-owned wrapper boundary; not a claim about the teammate's model API."""

    def load(self, bundle: VerifiedModelBundle) -> None: ...
    def predict(self, features: FeatureVector) -> InferencePrediction: ...
    def close(self) -> None: ...


def _finite(name: str, value: float) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name} must be finite.")


def _validate_relative_filename(filename: str) -> None:
    if not isinstance(filename, str) or not filename or "\\" in filename:
        raise ValueError("Artifact paths must be nonempty relative POSIX paths.")
    path = PurePosixPath(filename)
    if (
        path.is_absolute()
        or path.as_posix() != filename
        or any(part in {"", ".", ".."} for part in path.parts)
    ):
        raise ValueError("Artifact paths must not escape the model bundle directory.")
