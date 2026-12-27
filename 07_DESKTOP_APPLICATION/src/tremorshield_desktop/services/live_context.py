"""Connect experimental inference to the existing filter context policy."""
from dataclasses import dataclass, replace
import logging
from threading import Event, Lock, Thread
from time import perf_counter

from .experimental_inference import ExperimentalInference
from .live_features import ViewportFrame
from .inactivity import InactivityContext
from .context_diagnostics import ContextDiagnostics

from ..runtime_factory import ensure_phase06_importable

ensure_phase06_importable()
from tremorshield_filter.types import InteractionContext


@dataclass(frozen=True)
class LiveContextStatus:
    state: str
    source: str = "fallback"
    confidence: float | None = None
    error: str | None = None
    model_state: str = "not_available"
    reason: str = "disabled"
    raw_label: str | None = None


class LiveContextBridge:
    """Only immutable context snapshots cross into the filter worker."""
    def __init__(self, manager, *, geometry_reader=None, session_factory=ExperimentalInference):
        self.manager = manager
        self.geometry_reader = geometry_reader
        self.session_factory = session_factory
        self._lock = Lock()
        self._wake = Event()
        self._closing = Event()
        self._enabled = False
        self._generation = 0
        self._cutoff = 0.0
        self._last_physical_s = None
        self._context = None
        self._session = None
        self._thread = None
        self._source = None
        self._status = LiveContextStatus("disabled")
        self._diagnostics = ContextDiagnostics()
        self.policy_reader = None

    def start(self, source, is_enabled=lambda: True):
        if self._thread is not None:
            raise RuntimeError("Context bridge already started.")
        self._source = source
        self._runtime_enabled = is_enabled
        self._thread = Thread(target=self._run, name="TremorShieldLiveContext", daemon=True)
        self._thread.start()

    def enable(self):
        with self._lock:
            self._generation += 1
            self._enabled = True
            self._cutoff = perf_counter()
            self._last_physical_s = None
            self._context = None
            self._status = LiveContextStatus("loading", model_state="loading", reason="model_loading")
            self._diagnostics = ContextDiagnostics()
        self._wake.set()

    def disable(self):
        with self._lock:
            self._enabled = False
            self._generation += 1
            self._context = None
            self._status = LiveContextStatus("disabled")
        self._wake.set()

    def reset(self):
        # Filter resets do not reset or wait for inference workers.
        with self._lock:
            self._context = None
            self._cutoff = perf_counter()

    @property
    def status(self):
        with self._lock:
            if self._context is not None and perf_counter() >= self._context.valid_until_s:
                return replace(self._status, state="unavailable", source="fallback",
                               confidence=None, raw_label=None, reason="prediction_expired")
            return self._status

    def diagnostic_summary(self):
        with self._lock:
            return self._diagnostics.summary()

    def latest(self, now_s):
        with self._lock:
            context = self._context
            if (not self._enabled or context is None or now_s < context.observed_at_s
                    or now_s >= context.valid_until_s):
                return None
            return context

    def offer(self, event):
        if event.injected:
            return False
        with self._lock:
            if not self._enabled:
                return False
            self._last_physical_s = event.timestamp_s
            if self._context is not None and self._context.source == "inactivity":
                self._context = None
                self._cutoff = event.timestamp_s
                self._status = replace(self._status, state="unavailable", source="fallback",
                                       confidence=None, raw_label=None, reason="waiting_for_prediction")
            session = self._session
        if session is not None:
            session.offer(event)
        return False

    def discontinuity(self):
        with self._lock:
            self._context = None
            self._cutoff = perf_counter()
            session = self._session
        if session is not None:
            session.features.discontinuity()

    def stop(self, timeout_s=2):
        self.disable()
        self._closing.set()
        self._wake.set()
        if self._thread is not None:
            self._thread.join(max(0, timeout_s))
        return self._thread is None or not self._thread.is_alive()

    def _run(self):
        from .coordinate_diagnostics import read_windows_geometry
        read_geometry = self.geometry_reader or read_windows_geometry
        handled = -1
        while not self._closing.is_set():
            self._wake.clear()
            with self._lock:
                enabled, generation = self._enabled, self._generation
            if not enabled or generation == handled:
                self._wake.wait(.1)
                continue
            handled = generation
            session = None
            error = None
            with self._lock:
                diagnostics = self._diagnostics
            try:
                geometry = read_geometry()
                if len(geometry.topology.monitors) != 1:
                    raise RuntimeError("Experimental context requires one monitor.")
                r = geometry.topology.virtual
                session = self.session_factory(self.manager, ViewportFrame(
                    r.left, r.top, r.width, r.height, r.width, r.height))
                set_notifier = getattr(session, "set_prediction_notifier", None)
                if set_notifier is not None:
                    set_notifier(self._wake.set)
                session.start(allow_download=False)
                next_geometry = perf_counter() + 2
                next_capture = 0.0
                while not self._closing.is_set():
                    # Clear before reading the latest prediction so a concurrent
                    # publication either appears in this read or wakes the wait.
                    self._wake.clear()
                    with self._lock:
                        if not self._enabled or generation != self._generation:
                            break
                        self._session = session
                    if not self._runtime_enabled():
                        self.disable()
                        break
                    if perf_counter() >= next_capture:
                        probe_duration = session.poll_capture(self._source)
                        if probe_duration is not None:
                            diagnostics.sample("capture_probe_wall_s", probe_duration)
                        next_capture = perf_counter() + .1
                    state, prediction, failure = session.snapshot()
                    if failure or state.error or not self._source.input_alive:
                        raise RuntimeError(failure or state.error or "Physical capture stopped.")
                    if perf_counter() >= next_geometry:
                        if read_geometry() != geometry:
                            raise RuntimeError("Display geometry changed.")
                        next_geometry = perf_counter() + 2
                    context = None
                    now = perf_counter()
                    reason_reader = getattr(session, "diagnostic_reason", None)
                    reason = (reason_reader(state, prediction, now) if reason_reader
                              else "fresh_prediction" if prediction else "waiting_for_prediction")
                    decision, resets = self.policy_reader() if self.policy_reader else (None, 0)
                    if isinstance(prediction, InactivityContext):
                        context = InteractionContext("idle", "inactivity", prediction.observed_at_s,
                                                     prediction.valid_until_s)
                    elif prediction is not None and state.last_confidence is not None:
                        context = prediction  # PredictionAdapter supplies the validated probability.
                        if context.confidence_score is None:
                            context = None
                    with self._lock:
                        if self._enabled and generation == self._generation:
                            if context is not None and context.observed_at_s < self._cutoff:
                                context = None
                                reason = "before_session_cutoff"
                            if (context is not None and context.source == "inactivity"
                                    and self._last_physical_s is not None
                                    and context.observed_at_s <= self._last_physical_s):
                                context = None
                                reason = "inactivity_precedes_activity"
                            self._context = context
                            source = context.source if context else "fallback"
                            phase = ("idle" if source == "inactivity" else "available" if context else
                                     "loading" if state.state.value != "ready" else "unavailable")
                            self._status = LiveContextStatus(phase, source,
                                context.confidence_score if context else None,
                                model_state=state.state.value, reason=reason,
                                raw_label=context.label if context else None)
                            moving = (self._last_physical_s is not None
                                      and 0 <= now - self._last_physical_s < .5)
                            diagnostics.observe(now, reason=reason, context=context,
                                moving=moving, decision=decision, policy_resets=resets, state=state,
                                features=getattr(session, "features", None) if reason_reader else None,
                                published_at=session.predictions.diagnostic_published_at()
                                if reason_reader else None)
                # Publication wakes the bridge immediately. The timeout also
                # services capture health, idle expiry and geometry checks.
                    self._wake.wait(max(0, next_capture - perf_counter()))
            except Exception as exc:
                error = f"{type(exc).__name__}: {exc}"
            finally:
                with self._lock:
                    self._session = None
                    self._context = None
                    if error and self._enabled and generation == self._generation:
                        self._status = LiveContextStatus("failed", error=error,
                            model_state="error", reason=error)
                if session is not None:
                    # Keep ownership until workers finish. The filter never waits here.
                    while not session.stop(timeout_s=1):
                        pass
                    summary = diagnostics.summary()
                    health_reader = getattr(session, "capture_diagnostics", None)
                    if health_reader:
                        summary["capture_health"] = health_reader()
                    logging.getLogger("tremorshield.desktop").info(
                        "ML context session summary: %s", summary)


class ContextRuntime:
    """Own the bridge alongside the existing mouse runtime."""
    def __init__(self, runtime, bridge):
        self._runtime = runtime
        self.bridge = bridge
        pipeline = getattr(runtime, "pipeline", None)
        self.bridge.policy_reader = getattr(pipeline, "context_diagnostics", None)

    def __getattr__(self, name):
        return getattr(self._runtime, name)

    def start(self):
        self._runtime.start()
        try:
            self.bridge.start(self._runtime.input_source, lambda: self._runtime.enabled)
        except Exception:
            self._runtime.stop()
            raise

    def enable(self, **kwargs):
        self._runtime.enable(**kwargs)
        self.bridge.enable()

    def disable_ml_context(self):
        self.bridge.disable()

    def emergency_bypass(self, reason="emergency_bypass"):
        self.bridge.disable()
        self._runtime.emergency_bypass(reason)

    def disable(self):
        self.bridge.disable()
        self._runtime.disable()

    def stop(self, timeout_s=2):
        self.bridge.disable()
        try:
            clean = self._runtime.stop(timeout_s)
        finally:
            bridge_clean = self.bridge.stop(timeout_s)
        return bridge_clean and clean is not False
