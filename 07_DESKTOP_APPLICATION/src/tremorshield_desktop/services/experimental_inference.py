"""Opt-in observational bridge. No filter, cursor output or UI dependencies."""
from __future__ import annotations

from threading import Event, Lock, Thread
from time import perf_counter

from .inference_service import AsyncInferenceService
from .live_features import LiveFeatureBuffer, LiveFeatureWorker, ViewportFrame
from .model_manager import ModelManager
from .prediction_adapter import PredictionAdapter
from .sklearn_backend import SklearnPipelineBackend


class ExperimentalInference:
    def __init__(self, manager: ModelManager, frame: ViewportFrame, *, ttl_s=0.5):
        if manager.deployment is None:
            raise ValueError("An approved deployment is required.")
        deployment = manager.deployment
        self.features = LiveFeatureWorker(LiveFeatureBuffer(frame, browser_double_click=False))
        self.predictions = PredictionAdapter(model_version=deployment.model_version,
            feature_schema_version=deployment.feature_schema_version)
        self.inference = AsyncInferenceService(manager,
            lambda: SklearnPipelineBackend(manager, ttl_s=ttl_s), self.predictions,
            max_window_age_s=ttl_s)
        self._stop = Event()
        self._lock = Lock()
        self._thread = None
        self.error = None

    def start(self, *, allow_download=False):
        if self._thread is not None:
            raise RuntimeError("Create a new experimental session after stopping.")
        self.features.start()
        try:
            self.inference.start(allow_download=allow_download)
            self._thread = Thread(target=self._forward, name="TremorShieldObservation", daemon=True)
            self._thread.start()
        except Exception:
            self.features.stop()
            self.inference.stop()
            raise

    def offer(self, event):
        # Hook callback only enqueues; never consumes native input.
        if not self._stop.is_set():
            self.features.offer(event)
        return False

    def _forward(self):
        while not self._stop.wait(0.01):
            if self.features.error or self.features.dropped_events:
                self.error = self.features.error or "Feature input overflow; session stopped."
                self._stop.set()
                self.inference.stop(timeout_s=0)
                return
            window = self.features.latest()
            if window is not None:
                self.inference.submit(window.vector)

    def snapshot(self):
        return (self.inference.snapshot, self.predictions.latest(perf_counter()), self.error)

    def stop(self, timeout_s=2.0):
        self._stop.set()
        inference_stopped = self.inference.stop(timeout_s)
        if self._thread is not None:
            self._thread.join(timeout_s)
        features_stopped = self.features.stop(timeout_s)
        return inference_stopped and features_stopped and (self._thread is None or not self._thread.is_alive())
