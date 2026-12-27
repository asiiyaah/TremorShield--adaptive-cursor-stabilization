"""Connect experimental inference to the existing filter context policy."""
from dataclasses import dataclass
from threading import Event, Lock, Thread
from time import perf_counter

from .experimental_inference import ExperimentalInference
from .live_features import ViewportFrame
from .inactivity import InactivityContext

from ..runtime_factory import ensure_phase06_importable

ensure_phase06_importable()
from tremorshield_filter.types import InteractionContext


@dataclass(frozen=True)
class LiveContextStatus:
    state: str
    source: str = "fallback"
    confidence: float | None = None
    error: str | None = None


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
            self._status = LiveContextStatus("loading")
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
                return LiveContextStatus("unavailable")
            return self._status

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
                self._status = LiveContextStatus("unavailable")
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
            try:
                geometry = read_geometry()
                if len(geometry.topology.monitors) != 1:
                    raise RuntimeError("Experimental context requires one monitor.")
                r = geometry.topology.virtual
                session = self.session_factory(self.manager, ViewportFrame(
                    r.left, r.top, r.width, r.height, r.width, r.height))
                session.start(allow_download=False)
                next_geometry = perf_counter() + 2
                while not self._closing.is_set():
                    with self._lock:
                        if not self._enabled or generation != self._generation:
                            break
                        self._session = session
                    if not self._runtime_enabled():
                        self.disable()
                        break
                    session.poll_capture(self._source)
                    state, prediction, failure = session.snapshot()
                    if failure or state.error or not self._source.input_alive:
                        raise RuntimeError(failure or state.error or "Physical capture stopped.")
                    if perf_counter() >= next_geometry:
                        if read_geometry() != geometry:
                            raise RuntimeError("Display geometry changed.")
                        next_geometry = perf_counter() + 2
                    context = None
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
                            if (context is not None and context.source == "inactivity"
                                    and self._last_physical_s is not None
                                    and context.observed_at_s <= self._last_physical_s):
                                context = None
                            self._context = context
                            source = context.source if context else "fallback"
                            phase = ("idle" if source == "inactivity" else "available" if context else
                                     "loading" if state.state.value != "ready" else "unavailable")
                            self._status = LiveContextStatus(phase, source,
                                context.confidence_score if context else None)
                    self._wake.wait(.1)
                    self._wake.clear()
            except Exception as exc:
                error = f"{type(exc).__name__}: {exc}"
            finally:
                with self._lock:
                    self._session = None
                    self._context = None
                    if error and self._enabled and generation == self._generation:
                        self._status = LiveContextStatus("failed", error=error)
                if session is not None:
                    # Keep ownership until workers finish. The filter never waits here.
                    while not session.stop(timeout_s=1):
                        pass


class ContextRuntime:
    """Own the bridge alongside the existing mouse runtime."""
    def __init__(self, runtime, bridge):
        self._runtime = runtime
        self.bridge = bridge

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
