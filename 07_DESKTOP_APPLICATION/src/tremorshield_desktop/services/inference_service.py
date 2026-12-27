from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import math
from queue import Empty, Full, Queue
from threading import Event, Lock, Thread
from time import perf_counter
from typing import Callable, Optional, Protocol

from .ml_contract import (
    FeatureVector,
    InferenceBackend,
    ModelIntegrityError,
    ModelUnavailableError,
)
from .model_manager import ModelManager
from .prediction_adapter import PredictionAdapter
from .local_model import LocalRFManager


class InferenceState(str, Enum):
    NOT_CONFIGURED = "not_configured"
    NOT_AVAILABLE = "not_available"
    NOT_DOWNLOADED = "not_available"
    DOWNLOADING = "downloading"
    VERIFYING = "verifying"
    LOADING = "loading"
    READY = "ready"
    VERIFICATION_FAILED = "verification_failed"
    STOPPING = "stopping"
    STOPPED = "stopped"
    ERROR = "error"


@dataclass(frozen=True)
class InferenceSnapshot:
    state: InferenceState
    model_version: Optional[str]
    feature_schema_version: Optional[str]
    model_source: Optional[str]
    bytes_received: int
    bytes_total: Optional[int]
    dropped_feature_count: int
    worker_alive: bool
    error: Optional[str]
    invalid_windows: int = 0
    expired_windows: int = 0
    inference_failures: int = 0
    last_latency_s: Optional[float] = None
    last_confidence: Optional[float] = None
    replaced_requests: int = 0
    last_rejection_reason: Optional[str] = None
    last_queue_wait_s: Optional[float] = None


class _BackendFactory(Protocol):
    def __call__(self) -> InferenceBackend: ...


class AsyncInferenceService:
    """Load and run an application-supplied backend on a dedicated worker.

    ``submit`` is nonblocking and keeps at most one pending feature window.
    Slow inference therefore cannot build an unbounded queue. The service has
    no cursor/runtime reference and never performs cursor I/O.
    """

    def __init__(
        self,
        model_manager: ModelManager,
        backend_factory: _BackendFactory,
        prediction_adapter: PredictionAdapter,
        *,
        clock: Callable[[], float] = perf_counter,
        max_window_age_s: float | None = None,
        metrics=None,
        on_publish=None,
    ) -> None:
        if not isinstance(model_manager, ModelManager):
            raise TypeError("model_manager must be ModelManager.")
        if not callable(backend_factory):
            raise TypeError("backend_factory must be callable.")
        if not isinstance(prediction_adapter, PredictionAdapter):
            raise TypeError("prediction_adapter must be PredictionAdapter.")
        if not callable(clock):
            raise TypeError("clock must be callable.")
        self.model_manager = model_manager
        self.backend_factory = backend_factory
        self.prediction_adapter = prediction_adapter
        if max_window_age_s is not None and (isinstance(max_window_age_s, bool) or not math.isfinite(max_window_age_s) or max_window_age_s <= 0):
            raise ValueError("max_window_age_s must be positive and finite.")
        self.max_window_age_s = max_window_age_s
        self.clock = clock
        self.metrics = metrics
        self.on_publish = on_publish
        self._queue = Queue(maxsize=1)
        self._lock = Lock()
        self._stopping = Event()
        self._ready = Event()
        self._thread: Optional[Thread] = None
        self._state = (
            InferenceState.NOT_CONFIGURED
            if model_manager.deployment is None
            else InferenceState.NOT_AVAILABLE
        )
        self._error: Optional[str] = None
        self._dropped_features = 0
        self._invalid_windows = self._expired_windows = self._failures = 0
        self._replaced_requests = 0
        self._last_rejection_reason = None
        self._queue_wait = None
        self._latency = self._confidence = None

    @property
    def snapshot(self) -> InferenceSnapshot:
        with self._lock:
            manager = self.model_manager.snapshot
            state = self._state
            if manager.status.value in {
                "downloading", "verifying", "verification_failed",
            }:
                state = InferenceState(manager.status.value)
            return InferenceSnapshot(
                state=state,
                model_version=manager.model_version,
                feature_schema_version=manager.feature_schema_version,
                model_source=manager.source,
                bytes_received=manager.bytes_received,
                bytes_total=manager.bytes_total,
                dropped_feature_count=self._dropped_features,
                worker_alive=self._thread is not None and self._thread.is_alive(),
                error=self._error or manager.error,
                invalid_windows=self._invalid_windows, expired_windows=self._expired_windows,
                inference_failures=self._failures, last_latency_s=self._latency,
                last_confidence=self._confidence,
                replaced_requests=self._replaced_requests,
                last_rejection_reason=self._last_rejection_reason,
                last_queue_wait_s=self._queue_wait,
            )

    def start(self, *, allow_download: bool = False) -> None:
        if not isinstance(allow_download, bool):
            raise TypeError("allow_download must be bool.")
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                raise RuntimeError("Inference service is already running.")
            self._stopping.clear()
            self._ready.clear()
            self._error = None
            self._dropped_features = self._invalid_windows = self._expired_windows = self._failures = 0
            self._replaced_requests = 0
            self._last_rejection_reason = None
            self._queue_wait = None
            self._latency = self._confidence = None
            self.prediction_adapter.reset()
            self._state = InferenceState.LOADING
            self._queue = Queue(maxsize=1)
            self._thread = Thread(
                target=self._worker_main,
                args=(allow_download,),
                name="TremorShieldInference",
                daemon=True,
            )
            self._thread.start()

    def submit(self, features: FeatureVector) -> bool:
        if not isinstance(features, FeatureVector):
            raise TypeError("features must be FeatureVector.")
        with self._lock:
            if self._state != InferenceState.READY:
                if self.metrics: self.metrics.count("requests_before_ready_discarded")
                return False
            if self.metrics: self.metrics.count("inference_requests")
            request = (features, self.clock())
            try:
                self._queue.put_nowait(request)
                if self.metrics: self.metrics.peak("inference_queue_peak", 1)
                return True
            except Full:
                pass
            replaced = False
            try:
                self._queue.get_nowait()
                replaced = True
            except Empty:
                pass
            try:
                self._queue.put_nowait(request)
            except Full:
                self._dropped_features += 1
                return False
            if replaced:
                self._dropped_features += 1
                self._replaced_requests += 1
                if self.metrics: self.metrics.count("pending_requests_replaced")
            return True

    @property
    def ready(self):
        return self._ready.is_set() and self._state == InferenceState.READY and not self._stopping.is_set()

    def wait_until_ready(self, timeout_s: float) -> bool:
        """Test/support helper; desktop callers should observe snapshots instead."""
        if isinstance(timeout_s, bool) or not isinstance(timeout_s, (int, float)) or not math.isfinite(timeout_s) or timeout_s < 0:
            raise ValueError("timeout_s must be finite and nonnegative.")
        self._ready.wait(float(timeout_s))
        return self.snapshot.state == InferenceState.READY

    def stop(self, timeout_s: float = 2.0) -> bool:
        if isinstance(timeout_s, bool) or not isinstance(timeout_s, (int, float)) or not math.isfinite(timeout_s) or timeout_s < 0:
            raise ValueError("timeout_s must be finite and nonnegative.")
        with self._lock:
            thread = self._thread
            if thread is None or not thread.is_alive():
                self.prediction_adapter.reset()
                if self._state not in {InferenceState.ERROR, InferenceState.VERIFICATION_FAILED}:
                    self._state = InferenceState.STOPPED
                return True
            self._stopping.set()
            self.prediction_adapter.reset()
            self._state = InferenceState.STOPPING
            try:
                self._queue.put_nowait(None)
            except Full:
                try:
                    discarded = self._queue.get_nowait()
                    if discarded is not None and self.metrics:
                        self.metrics.count("pending_requests_cancelled")
                except Empty:
                    pass
                try:
                    self._queue.put_nowait(None)
                except Full:
                    pass
        thread.join(timeout=float(timeout_s))
        if thread.is_alive():
            with self._lock:
                self._error = "Inference worker did not stop before the requested timeout."
                self._state = InferenceState.STOPPING
            return False
        return True

    def _worker_main(self, allow_download: bool) -> None:
        backend: Optional[InferenceBackend] = None
        failed = False
        first_prediction = True
        try:
            self._set_state(InferenceState.LOADING)
            if isinstance(self.model_manager, LocalRFManager):
                bundle = self.model_manager.bundle_for_verified_load(self._stopping)
            else:
                bundle = self.model_manager.prepare(allow_download=allow_download,
                    progress=self._on_download_progress, cancel_event=self._stopping)
            if self._stopping.is_set():
                return
            self._set_state(InferenceState.LOADING)
            backend = self.backend_factory()
            if self.metrics: backend.metrics = self.metrics
            if not isinstance(self.model_manager, LocalRFManager):
                self.model_manager.verify_bundle(bundle)
            backend.load(bundle)
            if self._stopping.is_set():
                return
            self._set_state(InferenceState.READY)
            self._ready.set()
            while not self._stopping.is_set():
                try:
                    request = self._queue.get(timeout=0.05)
                except Empty:
                    continue
                if request is None:
                    break
                features, queued_at = request
                if features.feature_schema_version != bundle.deployment.feature_schema_version:
                    failed = True
                    self._set_error(
                        "FeatureVector schema version does not match the loaded model deployment."
                    )
                    break
                now = self.clock()
                queue_wait = max(0.0, now - queued_at)
                if self.metrics:
                    self.metrics.sample("queue_wait", max(0, now - queued_at))
                    self.metrics.sample("window_age_at_inference_start", now - features.window_end_s)
                if self.max_window_age_s is not None:
                    if features.window_end_s > now or not any(math.isfinite(v) for v in features.values):
                        with self._lock:
                            self._invalid_windows += 1
                            self._last_rejection_reason = "invalid_timing_or_values"
                        if self.metrics: self.metrics.count("invalid_timing_or_values")
                        continue
                    if now - features.window_end_s >= self.max_window_age_s:
                        with self._lock:
                            self._expired_windows += 1
                            self._last_rejection_reason = "expired_before_inference"
                        if self.metrics: self.metrics.count("expired_before_inference")
                        continue
                try:
                    prediction = backend.predict(features)
                except Exception as exc:
                    failed = True
                    with self._lock:
                        self._failures += 1
                    self._set_error(f"Inference failed: {type(exc).__name__}: {exc}")
                    break
                # A slow result completing during shutdown must not be delivered.
                if self._stopping.is_set():
                    break
                finished = self.clock()
                if self.metrics:
                    self.metrics.count("completed_predictions")
                    self.metrics.sample("inference_latency", max(0, finished - now))
                    self.metrics.sample("prediction_age_at_completion", finished - features.window_end_s)
                    if first_prediction:
                        self.metrics.sample("first_inference", finished - now)
                        first_prediction = False
                    self.metrics.count("class_" + prediction.label.lower())
                    activity = self.metrics.activity_at(features.window_end_s)
                    self.metrics.count("activity_" + activity + "_completed_" + prediction.label.lower())
                with self._lock:
                    if self._stopping.is_set():
                        break
                    self._latency = max(0.0, finished - now)
                    self._queue_wait = queue_wait
                    if self.max_window_age_s is not None and finished - features.window_end_s >= self.max_window_age_s:
                        self._expired_windows += 1
                        self._last_rejection_reason = "expired_after_inference"
                        if self.metrics: self.metrics.count("expired_after_inference")
                        continue
                    accepted = self.prediction_adapter.publish(prediction, now_s=finished)
                    self._last_rejection_reason = None if accepted else "publication_rejected"
                    self._confidence = getattr(prediction, "confidence", None) if accepted else None
                    if self.metrics:
                        if accepted:
                            self.metrics.count("published_predictions")
                            self.metrics.count("published_" + prediction.label.lower())
                            activity = self.metrics.activity_at(features.window_end_s)
                            self.metrics.count("activity_" + activity + "_ml_" + prediction.label.lower())
                            self.metrics.sample("prediction_age_at_publication", finished - features.window_end_s)
                        else:
                            self.metrics.count("publication_rejected_" + self.prediction_adapter.status)
                    if not accepted:
                        self._invalid_windows += 1
                        self._error = self.prediction_adapter.last_error
                # Wake the background consumer after releasing the service lock.
                if accepted and self.on_publish is not None:
                    self.on_publish()
        except Exception as exc:
            failed = True
            if isinstance(exc, ModelIntegrityError):
                with self._lock:
                    self._state = InferenceState.VERIFICATION_FAILED
                    self._error = f"Model verification failed: {exc}"
            elif isinstance(exc, ModelUnavailableError):
                self._set_error(f"Model unavailable: {exc}")
            else:
                self._set_error(f"{type(exc).__name__}: {exc}")
        finally:
            self.prediction_adapter.reset()
            self._ready.set()
            if backend is not None:
                try:
                    backend.close()
                except Exception as exc:
                    failed = True
                    self._set_error(f"Inference backend cleanup failed: {type(exc).__name__}: {exc}")
            with self._lock:
                if self._stopping.is_set():
                    self._state = InferenceState.STOPPED if not failed else InferenceState.ERROR
                elif failed and self._state != InferenceState.VERIFICATION_FAILED:
                    self._state = InferenceState.ERROR

    def _on_download_progress(self, received: int, total: Optional[int]) -> None:
        if received < 0 or (total is not None and total < 0):
            self._set_error("Model downloader reported invalid progress values.")
            return
        with self._lock:
            if not self._stopping.is_set():
                self._state = InferenceState.DOWNLOADING

    def _set_state(self, state: InferenceState) -> None:
        with self._lock:
            self._state = state

    def _set_error(self, error: str) -> None:
        with self._lock:
            self._error = error
            self._state = InferenceState.ERROR
