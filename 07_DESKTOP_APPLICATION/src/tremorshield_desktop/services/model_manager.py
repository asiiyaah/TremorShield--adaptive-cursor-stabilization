from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
from threading import Event, Lock
from typing import Callable, Optional, Protocol
from urllib.parse import quote
from urllib.request import Request, urlopen

from ..settings import default_config_directory
from .ml_contract import (
    ModelDeploymentConfig,
    ModelIntegrityError,
    ModelUnavailableError,
    VerifiedModelBundle,
)


class ModelStatus(str, Enum):
    NOT_CONFIGURED = "not_configured"
    NOT_AVAILABLE = "not_available"
    # Backward-compatible name used by existing callers and tests.
    NOT_DOWNLOADED = "not_available"
    DOWNLOADING = "downloading"
    VERIFYING = "verifying"
    LOADING = "loading"
    READY = "ready"
    VERIFICATION_FAILED = "verification_failed"
    ERROR = "error"


@dataclass(frozen=True)
class ModelManagerSnapshot:
    status: ModelStatus
    model_version: Optional[str]
    feature_schema_version: Optional[str]
    cache_directory: Optional[str]
    source: Optional[str] = None
    bytes_received: int = 0
    bytes_total: Optional[int] = None
    error: Optional[str] = None


class ArtifactDownloader(Protocol):
    def download_file(
        self,
        repository_id: str,
        revision: str,
        filename: str,
        destination: Path,
        *,
        progress: Optional[Callable[[int, Optional[int]], None]] = None,
        cancel_event: Optional[Event] = None,
    ) -> None: ...


class HuggingFaceHttpDownloader:
    """Small stdlib downloader for pinned Hub resolve URLs; no HF package import."""

    def __init__(self, *, token_provider: Optional[Callable[[], Optional[str]]] = None, timeout_s: float = 30.0):
        if timeout_s <= 0:
            raise ValueError("timeout_s must be positive.")
        self.token_provider = token_provider
        self.timeout_s = float(timeout_s)

    def download_file(
        self,
        repository_id: str,
        revision: str,
        filename: str,
        destination: Path,
        *,
        progress: Optional[Callable[[int, Optional[int]], None]] = None,
        cancel_event: Optional[Event] = None,
    ) -> None:
        owner, repo = repository_id.split("/", 1)
        encoded_name = quote(filename, safe="/")
        url = f"https://huggingface.co/{quote(owner)}/{quote(repo)}/resolve/{revision}/{encoded_name}"
        headers = {"User-Agent": "TREMORSHIELD-desktop-model-manager/1"}
        token = self.token_provider() if self.token_provider is not None else None
        if token:
            headers["Authorization"] = f"Bearer {token}"
        destination.parent.mkdir(parents=True, exist_ok=True)
        request = Request(url, headers=headers)
        received = 0
        with urlopen(request, timeout=self.timeout_s) as response:
            raw_total = response.headers.get("Content-Length")
            total = int(raw_total) if raw_total and raw_total.isdigit() else None
            with destination.open("wb") as output:
                while True:
                    if cancel_event is not None and cancel_event.is_set():
                        raise InterruptedError("Model download was cancelled.")
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    output.write(chunk)
                    received += len(chunk)
                    if progress is not None:
                        progress(received, total)
                output.flush()
                os.fsync(output.fileno())
        if progress is not None:
            progress(received, total)


class ModelManager:
    """Verify, cache and return pinned model bundles without deserializing them.

    The trusted artifact digests must come from a release-authenticated source
    independent of the Hub model repository. This manager never trusts a
    downloaded SHA256SUMS file as its root of trust.
    """

    _LOCAL_MANIFEST = ".tremorshield-deployment.json"

    def __init__(
        self,
        deployment: ModelDeploymentConfig | None,
        *,
        model_directory: str | Path | None = None,
        downloader: ArtifactDownloader | None = None,
    ) -> None:
        if deployment is not None and not isinstance(deployment, ModelDeploymentConfig):
            raise TypeError("deployment must be ModelDeploymentConfig or None.")
        self.deployment = deployment
        self.model_directory = Path(model_directory) if model_directory is not None else default_model_directory()
        self.downloader = downloader or HuggingFaceHttpDownloader()
        self._prepare_lock = Lock()
        self._status_lock = Lock()
        self._snapshot = ModelManagerSnapshot(
            status=ModelStatus.NOT_CONFIGURED if deployment is None else ModelStatus.NOT_AVAILABLE,
            model_version=None if deployment is None else deployment.model_version,
            feature_schema_version=None if deployment is None else deployment.feature_schema_version,
            cache_directory=None if deployment is None else str(self.cache_directory),
        )

    @property
    def cache_directory(self) -> Path:
        if self.deployment is None:
            raise ModelUnavailableError("No model deployment has been configured.")
        return self.model_directory / self.deployment.cache_key

    @property
    def snapshot(self) -> ModelManagerSnapshot:
        with self._status_lock:
            return self._snapshot

    def prepare(
        self,
        *,
        allow_download: bool = True,
        progress: Optional[Callable[[int, Optional[int]], None]] = None,
        cancel_event: Optional[Event] = None,
    ) -> VerifiedModelBundle:
        if not isinstance(allow_download, bool):
            raise TypeError("allow_download must be bool.")
        if self.deployment is None:
            self._set_status(ModelStatus.NOT_CONFIGURED, "No model deployment has been configured.")
            raise ModelUnavailableError("No model deployment has been configured.")
        with self._prepare_lock:
            try:
                bundle = self._load_compatible_cache()
                if bundle is not None:
                    self._set_status(
                        ModelStatus.READY,
                        None,
                        source="offline_cache" if not allow_download else "verified_cache",
                    )
                    return bundle
                if not allow_download:
                    self._set_status(ModelStatus.NOT_AVAILABLE, "No compatible cached model is available offline.")
                    raise ModelUnavailableError("No compatible cached model is available for offline use.")
                if cancel_event is not None and cancel_event.is_set():
                    raise InterruptedError("Model preparation was cancelled.")
                self.model_directory.mkdir(parents=True, exist_ok=True)
                self._set_status(ModelStatus.DOWNLOADING, None, bytes_received=0, bytes_total=None)
                bundle = self._download_and_publish(progress=progress, cancel_event=cancel_event)
                self._set_status(ModelStatus.READY, None, source="downloaded")
                return bundle
            except ModelUnavailableError:
                raise
            except Exception as exc:
                status = ModelStatus.VERIFICATION_FAILED if isinstance(exc, ModelIntegrityError) else ModelStatus.ERROR
                self._set_status(status, f"{type(exc).__name__}: {exc}")
                raise

    def verify_bundle(self, bundle: VerifiedModelBundle) -> None:
        """Recheck the manager-issued bundle immediately before backend load."""
        try:
            if not isinstance(bundle, VerifiedModelBundle) or self.deployment is None:
                raise ModelIntegrityError("Only a verified bundle from the configured deployment may be loaded.")
            expected_directory = self.cache_directory
            expected_artifact = expected_directory.joinpath(*self.deployment.artifact_filename.split("/"))
            if (
                bundle.deployment_fingerprint != self.deployment.fingerprint
                or Path(bundle.directory) != expected_directory
                or Path(bundle.artifact_path) != expected_artifact
            ):
                raise ModelIntegrityError("Verified model bundle does not match the configured cache path.")
            self._set_status(ModelStatus.VERIFYING, None)
            self._verify_directory(expected_directory)
            self._set_status(ModelStatus.READY, None, source="verified_cache")
        except ModelIntegrityError as exc:
            self._set_status(ModelStatus.VERIFICATION_FAILED, f"{type(exc).__name__}: {exc}")
            raise

    def _load_compatible_cache(self) -> VerifiedModelBundle | None:
        folder = self.cache_directory
        if not folder.exists():
            return None
        self._set_status(ModelStatus.VERIFYING, None)
        self._verify_directory(folder)
        return self._bundle(folder)

    def _download_and_publish(
        self,
        *,
        progress: Optional[Callable[[int, Optional[int]], None]],
        cancel_event: Optional[Event],
    ) -> VerifiedModelBundle:
        assert self.deployment is not None
        staging = Path(tempfile.mkdtemp(prefix=".tremorshield-staging-", dir=self.model_directory))
        received_by_file: dict[str, int] = {}
        totals_by_file: dict[str, Optional[int]] = {}
        expected = self.deployment.trusted_artifacts
        try:
            for entry in expected:
                destination = staging.joinpath(*entry.filename.split("/"))
                destination.parent.mkdir(parents=True, exist_ok=True)

                def update_file_progress(received: int, total: Optional[int], name=entry.filename) -> None:
                    received_by_file[name] = received
                    totals_by_file[name] = total
                    current_total = None if any(value is None for value in totals_by_file.values()) else sum(totals_by_file.values())
                    current = sum(received_by_file.values())
                    self._set_status(
                        ModelStatus.DOWNLOADING,
                        None,
                        bytes_received=current,
                        bytes_total=current_total,
                    )
                    if progress is not None:
                        progress(current, current_total)

                self.downloader.download_file(
                    self.deployment.repository_id,
                    self.deployment.revision,
                    entry.filename,
                    destination,
                    progress=update_file_progress,
                    cancel_event=cancel_event,
                )
                if cancel_event is not None and cancel_event.is_set():
                    raise InterruptedError("Model preparation was cancelled.")
                self._set_status(ModelStatus.VERIFYING, None)
                self._verify_artifact(destination, entry)
            self._write_local_manifest(staging)
            self._set_status(ModelStatus.VERIFYING, None)
            self._verify_directory(staging)
            final = self.cache_directory
            if final.exists():
                # Another manager may have completed the same immutable deployment.
                self._verify_directory(final)
                return self._bundle(final)
            os.replace(staging, final)
            return self._bundle(final)
        finally:
            if staging.exists():
                shutil.rmtree(staging)

    def _write_local_manifest(self, folder: Path) -> None:
        assert self.deployment is not None
        manifest_path = folder / self._LOCAL_MANIFEST
        payload = {
            "integration_contract_version": "1.0.0",
            "deployment_fingerprint": self.deployment.fingerprint,
            "repository_id": self.deployment.repository_id,
            "revision": self.deployment.revision.lower(),
            "model_version": self.deployment.model_version,
            "feature_schema_version": self.deployment.feature_schema_version,
        }
        manifest_path.write_text(json.dumps(payload, sort_keys=True, indent=2), encoding="utf-8")

    def _verify_directory(self, folder: Path) -> None:
        assert self.deployment is not None
        if not folder.is_dir() or folder.is_symlink():
            raise ModelIntegrityError("Model cache path is not a regular directory.")
        manifest_path = folder / self._LOCAL_MANIFEST
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise ModelIntegrityError(f"Cached deployment manifest is missing or corrupt: {exc}") from exc
        if manifest.get("deployment_fingerprint") != self.deployment.fingerprint:
            raise ModelIntegrityError("Cached model deployment does not match the trusted deployment metadata.")
        expected_files = {entry.filename for entry in self.deployment.trusted_artifacts}
        actual_files = {
            path.relative_to(folder).as_posix()
            for path in folder.rglob("*")
            if path.is_file()
        }
        if any(path.is_symlink() for path in folder.rglob("*")):
            raise ModelIntegrityError("Model cache cannot contain symbolic links.")
        if actual_files != expected_files | {self._LOCAL_MANIFEST}:
            raise ModelIntegrityError("Cached model bundle has missing or unexpected files.")
        for entry in self.deployment.trusted_artifacts:
            self._verify_artifact(folder.joinpath(*entry.filename.split("/")), entry)

    @staticmethod
    def _verify_artifact(path: Path, entry: TrustedArtifact) -> None:
        if path.is_symlink() or not path.is_file():
            raise ModelIntegrityError(f"Expected model artifact is missing or not a regular file: {entry.filename}")
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        if digest.hexdigest() != entry.sha256:
            raise ModelIntegrityError(f"Trusted SHA-256 verification failed for {entry.filename}.")

    def _bundle(self, folder: Path) -> VerifiedModelBundle:
        assert self.deployment is not None
        artifact = folder.joinpath(*self.deployment.artifact_filename.split("/"))
        return VerifiedModelBundle(
            directory=str(folder),
            artifact_path=str(artifact),
            deployment=self.deployment,
            deployment_fingerprint=self.deployment.fingerprint,
        )

    def _set_status(
        self,
        status: ModelStatus,
        error: Optional[str],
        *,
        source: Optional[str] = None,
        bytes_received: int = 0,
        bytes_total: Optional[int] = None,
    ) -> None:
        deployment = self.deployment
        with self._status_lock:
            self._snapshot = ModelManagerSnapshot(
                status=status,
                model_version=None if deployment is None else deployment.model_version,
                feature_schema_version=None if deployment is None else deployment.feature_schema_version,
                cache_directory=None if deployment is None else str(self.cache_directory),
                source=source,
                bytes_received=bytes_received,
                bytes_total=bytes_total,
                error=error,
            )


def default_model_directory() -> Path:
    """Per-user model storage: %APPDATA%\\TREMORSHIELD\\models on Windows."""
    return default_config_directory() / "models"
