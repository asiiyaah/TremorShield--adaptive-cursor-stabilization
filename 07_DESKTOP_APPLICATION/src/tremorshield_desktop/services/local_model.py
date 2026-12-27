"""Explicitly authorized local experimental model, independent of Hub deployment."""
from dataclasses import dataclass
import hashlib
from pathlib import Path
import sys

from .ml_contract import CANONICAL_CLASS_LABELS, ModelIntegrityError, VerifiedModelBundle
from .model_manager import ModelManager, ModelManagerSnapshot, ModelStatus

RF_SHA256 = "072a70b25278044b60437ac13327b2f2c42679ba50f6ffe0b19ccdcd3d89fed8"
RF_SIZE = 221854034


@dataclass(frozen=True)
class LocalRFConfig:
    model_version: str = "actual_final_windows_4model_actualFinalML"
    feature_schema_version: str = "1.0.0"
    supported_python: str = "3.12.10"
    dependency_versions: tuple = (("scikit-learn", "1.9.1"), ("numpy", "2.5.3"),
        ("pandas", "3.0.5"), ("joblib", "1.6.0"), ("scipy", "1.18.1"))
    supported_labels: tuple = CANONICAL_CLASS_LABELS
    fingerprint: str = RF_SHA256


def local_rf_path():
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS) / "models" / "random_forest.joblib"
    return (Path(__file__).resolve().parents[4] /
            "05_ML_MODELS/models/random_forest/random_forest.joblib")


class LocalRFManager(ModelManager):
    """Verify the one authorized file in place. Never download or copy it."""

    def __init__(self, path=None):
        super().__init__(None)
        self.path = Path(path or local_rf_path()).resolve()
        self.deployment = LocalRFConfig()
        self._set_status(ModelStatus.NOT_AVAILABLE, None, source="local")

    @property
    def cache_directory(self):
        return self.path.parent

    def prepare(self, *, allow_download=False, progress=None, cancel_event=None):
        if cancel_event is not None and cancel_event.is_set():
            raise InterruptedError("Model preparation canceled.")
        bundle = VerifiedModelBundle(str(self.path.parent), str(self.path), self.deployment,
                                     self.deployment.fingerprint)
        self.verify_bundle(bundle)
        return bundle

    def bundle_for_verified_load(self, cancel_event):
        """Construct a candidate for a backend that verifies immediately before loading."""
        if cancel_event.is_set():
            raise InterruptedError("Model preparation canceled.")
        return VerifiedModelBundle(str(self.path.parent), str(self.path), self.deployment,
                                   self.deployment.fingerprint)

    def verify_bundle(self, bundle):
        try:
            if (not isinstance(bundle, VerifiedModelBundle)
                or bundle.deployment != self.deployment
                or bundle.deployment_fingerprint != RF_SHA256
                or Path(bundle.artifact_path) != self.path
                or Path(bundle.directory) != self.path.parent
                or self.path.is_symlink() or not self.path.is_file()
                or self.path.stat().st_size != RF_SIZE):
                raise ModelIntegrityError("Authorized local model is missing or has an unexpected size.")
            self._set_status(ModelStatus.VERIFYING, None)
            with self.path.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            if digest != RF_SHA256:
                raise ModelIntegrityError("Authorized local model SHA-256 mismatch.")
            self._set_status(ModelStatus.READY, None, source="authorized_local")
        except (OSError, ModelIntegrityError) as exc:
            self._set_status(ModelStatus.VERIFICATION_FAILED, str(exc))
            raise ModelIntegrityError(str(exc)) from exc
