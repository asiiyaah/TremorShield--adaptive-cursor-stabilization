"""Approved sklearn pipeline backend for explicitly enabled observational inference."""
from __future__ import annotations

from dataclasses import dataclass
from contextlib import nullcontext
from importlib import metadata
import json
import math
from pathlib import Path
import platform
import warnings

from .ml_contract import (
    CANONICAL_CLASS_LABELS, FEATURE_COLUMNS_V1, FeatureVector, InferencePrediction,
    ModelUnavailableError,
)


def check_runtime(deployment):
    """Require exact release pins before importing or loading executable artifacts."""
    pins = dict(deployment.dependency_versions)
    required = {"numpy", "scipy", "pandas", "scikit-learn", "joblib"}
    if len(pins) != len(deployment.dependency_versions) or not required <= pins.keys():
        raise ModelUnavailableError("Complete, unique dependency pins are required.")
    if platform.python_version() != deployment.supported_python:
        raise ModelUnavailableError("Python version differs from the approved deployment.")
    for package, expected in pins.items():
        try:
            actual = metadata.version(package)
        except metadata.PackageNotFoundError as exc:
            raise ModelUnavailableError(f"Missing dependency {package}.") from exc
        if actual != expected:
            raise ModelUnavailableError(f"{package}: expected {expected}, found {actual}.")


@dataclass(frozen=True)
class PipelineContract:
    estimator: str
    scaled: bool
    probability: bool

    @classmethod
    def read(cls, bundle):
        deployment = bundle.deployment
        from .local_model import LocalRFConfig
        if isinstance(deployment, LocalRFConfig):
            return cls("RandomForestClassifier", False, True)
        filename = "model_metadata.json"
        if filename not in {entry.filename for entry in deployment.trusted_artifacts}:
            raise ModelUnavailableError("A trusted model_metadata.json is required.")
        data = json.loads((Path(bundle.directory) / filename).read_text(encoding="utf-8"))
        if (data.get("model_version") != deployment.model_version
            or data.get("label_schema_version") != "1.0.0"
            or data.get("feature_schema_version") != "1.0.0"
            or deployment.feature_schema_version != "1.0.0"
            or data.get("feature_order") != list(FEATURE_COLUMNS_V1)
            or set(data.get("class_labels", [])) != set(deployment.supported_labels)
            or set(deployment.supported_labels) != set(CANONICAL_CLASS_LABELS)):
            raise ModelUnavailableError("Model metadata does not match the desktop contract.")
        estimator = data.get("estimator")
        if estimator not in {"LogisticRegression", "KNeighborsClassifier", "LinearSVC", "RandomForestClassifier"}:
            raise ModelUnavailableError("Unsupported estimator metadata.")
        scaled = estimator != "RandomForestClassifier"
        probability = estimator != "LinearSVC"
        expected_steps = ["SimpleImputer"] + (["StandardScaler"] if scaled else []) + [estimator]
        if data.get("pipeline_steps") != expected_steps or data.get("probability") is not probability:
            raise ModelUnavailableError("Unexpected preprocessing or probability metadata.")
        return cls(estimator, scaled, probability)


def canonical_label(value):
    if not isinstance(value, str):
        raise ValueError("Model must return named string classes.")
    label = value.strip().lower()
    if label not in CANONICAL_CLASS_LABELS:
        raise ValueError(f"Unknown model class {value!r}.")
    return label


def prediction_warning_context():
    """Keep an empty warning filter list from confusing sklearn's parallel wrapper."""
    if warnings.filters:
        return nullcontext()
    return _nonempty_warning_context()


def _nonempty_warning_context():
    from contextlib import contextmanager

    @contextmanager
    def context():
        with warnings.catch_warnings():
            warnings.simplefilter("always")
            yield
    return context()


class SklearnPipelineBackend:
    """Load only manager-verified, release-approved pipelines on the inference worker."""
    def __init__(self, manager, *, ttl_s=0.5, forest_jobs=1):
        if not math.isfinite(ttl_s) or ttl_s <= 0:
            raise ValueError("ttl_s must be positive and finite.")
        self.manager = manager
        if forest_jobs not in (None, 1, 2, 4):
            raise ValueError("Unsupported experimental forest worker count.")
        self.forest_jobs = forest_jobs
        self.ttl_s = ttl_s
        self._pipeline = None
        self._bundle = None
        self._contract = None
        self._sequence = 0

    def load(self, bundle):
        stage = self.metrics.stage if getattr(self, "metrics", None) else lambda name: nullcontext()
        with stage("artifact_integrity"):
            self.manager.verify_bundle(bundle)
        with stage("dependency_verification"):
            check_runtime(bundle.deployment)
        with stage("manifest_validation"):
            contract = PipelineContract.read(bundle)
        with stage("model_deserialization"):
            import joblib
            from sklearn.pipeline import Pipeline
            pipeline = joblib.load(bundle.artifact_path)
        with stage("model_compatibility"):
            self._validate_pipeline(pipeline, contract, bundle, Pipeline)
            from .local_model import LocalRFConfig
            if isinstance(bundle.deployment, LocalRFConfig) and self.forest_jobs is not None:
                # Single window inference avoids a new parallel tree workload
                # inside the already asynchronous worker. Only this loaded copy changes.
                pipeline.steps[-1][1].set_params(n_jobs=self.forest_jobs)
        self._pipeline, self._bundle, self._contract = pipeline, bundle, contract
        self._sequence = 0

    def _validate_pipeline(self, pipeline, contract, bundle, Pipeline):
        expected = ["SimpleImputer"] + (["StandardScaler"] if contract.scaled else []) + [contract.estimator]
        if not isinstance(pipeline, Pipeline) or [type(step).__name__ for _, step in pipeline.steps] != expected:
            raise ModelUnavailableError("Loaded pipeline steps differ from approved metadata.")
        if (getattr(pipeline.steps[0][1], "strategy", None) != "median"
            or getattr(pipeline, "n_features_in_", None) != len(FEATURE_COLUMNS_V1)
            or tuple(getattr(pipeline, "feature_names_in_", ())) != FEATURE_COLUMNS_V1
            or {canonical_label(c) for c in pipeline.classes_} != set(CANONICAL_CLASS_LABELS)
            or callable(getattr(pipeline, "predict_proba", None)) != contract.probability):
            raise ModelUnavailableError("Loaded pipeline differs from the approved input/output contract.")
        from .local_model import LocalRFConfig
        if isinstance(bundle.deployment, LocalRFConfig):
            forest = pipeline.steps[-1][1]
            if (forest.n_estimators != 300 or forest.random_state != 42
                or forest.class_weight != "balanced_subsample"):
                raise ModelUnavailableError("Local forest parameters differ from the approved run.")

    def predict(self, features: FeatureVector):
        if self._pipeline is None:
            raise ModelUnavailableError("Model is not loaded.")
        if features.feature_schema_version != self._bundle.deployment.feature_schema_version:
            raise ValueError("Feature schema mismatch.")
        if not any(math.isfinite(v) for v in features.values):
            raise ValueError("All features are missing.")
        import pandas as pd
        row = pd.DataFrame([features.values], columns=FEATURE_COLUMNS_V1, dtype="float64")
        from .local_model import LocalRFConfig
        local_rf = isinstance(self._bundle.deployment, LocalRFConfig)
        label = None if local_rf else canonical_label(self._pipeline.predict(row)[0])
        confidence = None
        if self._contract.probability:
            with prediction_warning_context():
                probabilities = self._pipeline.predict_proba(row)[0]
            labels = [canonical_label(c) for c in self._pipeline.classes_]
            # RandomForestClassifier.predict uses the argmax of predict_proba.
            if local_rf:
                label = labels[max(range(len(probabilities)), key=probabilities.__getitem__)]
            confidence = float(probabilities[labels.index(label)])
            if (not math.isfinite(confidence) or not 0 <= confidence <= 1
                or any(not math.isfinite(float(p)) or not 0 <= p <= 1 for p in probabilities)
                or not math.isclose(float(sum(probabilities)), 1.0, abs_tol=1e-6)):
                raise ValueError("Invalid probability output.")
        self._sequence += 1
        return InferencePrediction(label, self._sequence, features.window_end_s,
            features.window_end_s + self.ttl_s, self._bundle.deployment.model_version,
            features.feature_schema_version, confidence=confidence)

    def close(self):
        self._pipeline = self._bundle = self._contract = None
