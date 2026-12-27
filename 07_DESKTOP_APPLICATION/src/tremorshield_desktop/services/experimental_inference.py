"""Opt-in observational bridge. No filter, cursor output or UI dependencies."""
from __future__ import annotations

from threading import Event, Lock, Thread
from time import perf_counter
from contextlib import nullcontext
from dataclasses import replace

from .inference_service import AsyncInferenceService
from .live_features import LiveFeatureBuffer, LiveFeatureWorker, ViewportFrame
from .model_manager import ModelManager
from .prediction_adapter import PredictionAdapter
from .sklearn_backend import SklearnPipelineBackend
from .inactivity import InactivityContext, InactivityMonitor, probe_windows_capture


class ExperimentalInference:
    def __init__(self, manager: ModelManager, frame: ViewportFrame, *, ttl_s=0.5, metrics=None):
        if manager.deployment is None:
            raise ValueError("An approved deployment is required.")
        deployment = manager.deployment
        self.metrics = metrics
        self.inactivity = InactivityMonitor(metrics=metrics)
        self.features = LiveFeatureWorker(LiveFeatureBuffer(frame, browser_double_click=False, metrics=metrics))
        self.predictions = PredictionAdapter(model_version=deployment.model_version,
            feature_schema_version=deployment.feature_schema_version)
        self.inference = AsyncInferenceService(manager,
            lambda: SklearnPipelineBackend(manager, ttl_s=ttl_s), self.predictions,
            max_window_age_s=ttl_s, metrics=metrics)
        self._stop = Event()
        self._lock = Lock()
        self._thread = None
        self._last_submitted_end = None
        self.min_request_interval_s = 0.2
        self.error = None

    def start(self, *, allow_download=False):
        if self._thread is not None:
            raise RuntimeError("Create a new experimental session after stopping.")
        stage = self.metrics.stage if self.metrics else lambda name: nullcontext()
        with stage("feature_worker_initialization"):
            self.features.start()
        try:
            with stage("worker_initialization"):
                self.inference.start(allow_download=allow_download)
            self._thread = Thread(target=self._forward, name="TremorShieldObservation", daemon=True)
            self._thread.start()
        except Exception:
            self.features.stop()
            self.inference.stop()
            raise

    def set_prediction_notifier(self, notify):
        """Signal the background bridge after publication, before session start."""
        if self._thread is not None:
            raise RuntimeError("Configure notification before starting.")
        self.inference.on_publish = notify

    def offer(self, event):
        # Hook callback only enqueues; never consumes native input.
        if self.inference.ready:
            self.inactivity.activity(event)
        if not self._stop.is_set() and self.inference.ready:
            self.features.offer(event)
        elif self.metrics:
            self.metrics.count("raw_events_before_ready_or_stopped")
        return False

    def poll_capture(self, source, *, probe=probe_windows_capture):
        checked = perf_counter()
        reason = None
        try:
            healthy, buttons, position = probe(source)
            if position is not None:
                self.features.buffer.frame.normalize(*position)
        except (OSError, AttributeError, ValueError) as exc:
            healthy, buttons, position = False, None, None
            reason = "capture_invalid_position" if isinstance(exc, ValueError) else "capture_probe_error"
        self.inactivity.check(healthy=healthy, buttons_down=buttons,
                              position=position, checked_at=checked, reason=reason)
        return perf_counter() - checked

    def _forward(self):
        while not self._stop.wait(0.01):
            if self.features.error or self.features.dropped_events:
                self.error = self.features.error or "Feature input overflow; session stopped."
                self._stop.set()
                self.inference.stop(timeout_s=0)
                return
            window = self.features.latest()
            if window is not None:
                end = window.vector.window_end_s
                if self._last_submitted_end is not None and end - self._last_submitted_end < self.min_request_interval_s - 1e-6:
                    if self.metrics: self.metrics.count("requests_skipped_cadence")
                    continue
                if self.inference.submit(window.vector):
                    self._last_submitted_end = end

    def snapshot(self):
        now = perf_counter()
        state = self.inference.snapshot
        idle = self.inactivity.current(now)
        if idle is not None:
            return replace(state, last_confidence=None, last_latency_s=None), idle, self.error
        if self.inactivity.capture_available(now) is False:
            return replace(state, last_confidence=None, last_latency_s=None), None, self.error
        prediction = self.predictions.latest(now)
        if prediction is not None and not self.inactivity.accepts(prediction.observed_at_s):
            return replace(state, last_confidence=None, last_latency_s=None), None, self.error
        return state, prediction, self.error

    def diagnostic_reason(self, state, prediction, now):
        """Called by the background bridge, never by the input hook."""
        if state.state.value != "ready":
            return "model_" + state.state.value
        if prediction is not None:
            return "inactivity" if isinstance(prediction, InactivityContext) else "fresh_prediction"
        if self.inactivity.capture_available(now) is False:
            return self.inactivity.health_reason(now)
        if self.predictions.status == "stale":
            return "prediction_expired"
        rejection = getattr(state, "last_rejection_reason", None)
        if rejection:
            return rejection
        end = self.features.last_window_end_s
        if end is None or now - end >= .5:
            reason = self.features.buffer.last_rejection_reason
            return "no_fresh_feature_window" + ("_" + reason if reason else "")
        return "waiting_for_prediction"

    def capture_diagnostics(self):
        return self.inactivity.diagnostic_health()

    def shutdown_status(self):
        return dict(feature=not self.features.alive,
                    inference=not self.inference.snapshot.worker_alive,
                    forward=self._thread is None or not self._thread.is_alive())

    def stop(self, timeout_s=2.0):
        deadline = perf_counter() + max(0, timeout_s)
        self._stop.set()
        self.features.stop(0)
        inference_stopped = self.inference.stop(max(0, deadline - perf_counter()))
        if self._thread is not None:
            self._thread.join(max(0, deadline - perf_counter()))
        features_stopped = self.features.stop(max(0, deadline - perf_counter()))
        return inference_stopped and features_stopped and (self._thread is None or not self._thread.is_alive())


class PassiveObservation:
    """Manage a passive native hook outside the UI thread. Each start creates a session."""

    def __init__(self, manager, *, geometry_reader=None, source_factory=None):
        self.manager = manager
        self._geometry_reader = geometry_reader
        self._source_factory = source_factory
        self._stop = Event()
        self._lock = Lock()
        self._thread = None
        self._pending_session = None
        self._hook_shutdown_failed = False
        self._status = ("Stopped", None, None, None, None)

    @property
    def active(self):
        return self._thread is not None and self._thread.is_alive()

    def snapshot(self):
        with self._lock:
            return self._status

    def start(self):
        if self.active or self._hook_shutdown_failed:
            return False
        if self._pending_session is not None:
            if not self._pending_session.stop(timeout_s=0):
                return False
            self._pending_session = None
        self._stop.clear()
        with self._lock:
            self._status = ("Starting", None, None, None, None)
        self._thread = Thread(target=self._run, name="TremorShieldPassiveObservation", daemon=True)
        self._thread.start()
        return True

    def stop(self):
        self._stop.set()

    def _run(self):
        from .coordinate_diagnostics import read_windows_geometry
        from .live_features import ViewportFrame
        from tremorshield_filter.windows_io.win32 import Win32MouseInputSource

        read_geometry = self._geometry_reader or read_windows_geometry
        make_source = self._source_factory or (lambda: Win32MouseInputSource(hotkey_enabled=False))
        source = session = None
        error = None
        try:
            geometry = read_geometry()
            if len(geometry.topology.monitors) != 1:
                raise ValueError("Passive observation currently requires one monitor.")
            r = geometry.topology.virtual
            session = ExperimentalInference(self.manager, ViewportFrame(
                r.left, r.top, r.width, r.height, r.width, r.height))
            session.start(allow_download=False)
            source = make_source()
            source.start(session.offer)
            next_geometry = perf_counter() + 1
            while not self._stop.wait(0.2):
                session.poll_capture(source)
                state, prediction, failure = session.snapshot()
                if failure or state.error or not source.input_alive:
                    raise RuntimeError(failure or state.error or "Mouse observer stopped.")
                if perf_counter() >= next_geometry:
                    if read_geometry() != geometry:
                        raise RuntimeError("Display geometry changed. Restart observation.")
                    next_geometry = perf_counter() + 1
                with self._lock:
                    self._status = (state.state.value, prediction, state.last_confidence, state.last_latency_s, None)
        except Exception as exc:
            error = f"{type(exc).__name__}: {exc}"
        finally:
            if source is not None:
                try:
                    source.stop()
                except Exception as exc:
                    self._hook_shutdown_failed = True
                    error = error or f"Mouse observer shutdown failed: {exc}"
            if session is not None and not session.stop(timeout_s=5):
                self._pending_session = session
                error = error or f"Workers still stopping: {session.shutdown_status()}"
            with self._lock:
                self._status = ("Failed" if error else "Stopped", None, None, None, error)
