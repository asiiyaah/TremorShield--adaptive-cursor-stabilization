"""Pass-through-only mouse capture adapter for Stage 6 calibration."""

from __future__ import annotations

from dataclasses import dataclass
from queue import Empty, Full, Queue
from threading import Event, Lock, Thread
from typing import Callable, Protocol

from ..runtime_factory import ensure_phase06_importable

ensure_phase06_importable()

from tremorshield_filter.calibration import (  # noqa: E402
    CalibrationConfig,
    CalibrationIncompleteError,
    CalibrationMetrics,
    CalibrationResult,
    CalibrationSession,
    CalibrationState,
    CalibrationTask,
)
from tremorshield_filter.types import MouseSample  # noqa: E402
from tremorshield_filter.windows_io.events import MouseIoEvent  # noqa: E402


class CalibrationInputSource(Protocol):
    def start(self, callback: Callable[[MouseIoEvent], bool]) -> None: ...
    def stop(self) -> None: ...


def create_passive_win32_source() -> CalibrationInputSource:
    """Create capture-only mouse hook; its callback always passes events through."""
    from tremorshield_filter.windows_io.win32 import Win32MouseInputSource

    return Win32MouseInputSource(hotkey_enabled=False)


@dataclass(frozen=True)
class CalibrationProgress:
    state: CalibrationState
    active_task: CalibrationTask | None
    active_sample_count: int
    active_minimum_samples: int | None
    completed_tasks: tuple[str, ...]
    required_tasks: tuple[str, ...]
    dropped_events: int
    error: str | None = None


class CalibrationCaptureService:
    """Collect task observations without ever consuming native mouse events.

    The low-level hook callback only queues an immutable event and always
    returns ``False``. A bounded background pump feeds the Stage 6 session.
    Calibration capture cannot invoke cursor output or the filter runtime.
    """

    MAX_SAMPLES_PER_TASK = 12_000

    def __init__(
        self,
        source_factory: Callable[[], CalibrationInputSource] = create_passive_win32_source,
        *,
        config: CalibrationConfig = CalibrationConfig(),
        queue_capacity: int = 8192,
    ):
        if not callable(source_factory):
            raise TypeError("source_factory must be callable.")
        if isinstance(queue_capacity, bool) or not isinstance(queue_capacity, int) or queue_capacity < 2:
            raise ValueError("queue_capacity must be an integer of at least 2.")
        self._source_factory = source_factory
        self.config = config
        self._queue: Queue[MouseIoEvent | None] = Queue(maxsize=queue_capacity)
        self._lock = Lock()
        self._accepting = Event()
        self._stop_pump = Event()
        self._overflowed = Event()
        self._source: CalibrationInputSource | None = None
        self._pump: Thread | None = None
        self._session: CalibrationSession | None = None
        self._dropped_events = 0
        self._error: str | None = None

    def begin(self) -> CalibrationProgress:
        with self._lock:
            if self._session is not None and self._session.state not in {
                CalibrationState.COMPLETED,
                CalibrationState.FAILED,
            }:
                raise RuntimeError("A calibration session is already in progress.")
            self._queue = Queue(maxsize=self._queue.maxsize)
            self._stop_pump.clear()
            self._overflowed.clear()
            self._accepting.clear()
            self._dropped_events = 0
            self._error = None
            session = CalibrationSession(self.config)
            session.start()
            session.start_task(CalibrationTask.BASELINE)
            self._session = session
            try:
                source = self._source_factory()
            except Exception as exc:
                session.fail(f"input_initialization_failed:{type(exc).__name__}")
                self._error = f"{type(exc).__name__}: {exc}"
                raise
            self._source = source
            self._pump = Thread(target=self._pump_events, name="TremorShieldCalibrationPump", daemon=True)
            self._pump.start()
            self._accepting.set()
        try:
            source.start(self._on_native_event)
        except Exception as exc:
            self._accepting.clear()
            cleanup_error = None
            try:
                source.stop()
            except Exception as stop_exc:
                cleanup_error = stop_exc
            else:
                with self._lock:
                    if self._source is source:
                        self._source = None
            self._stop_event_pump()
            with self._lock:
                if self._session is not None:
                    self._session.fail(f"input_initialization_failed:{type(exc).__name__}")
                detail = f"{type(exc).__name__}: {exc}"
                if cleanup_error is not None:
                    detail += f"; cleanup failed: {type(cleanup_error).__name__}: {cleanup_error}"
                self._error = detail
            raise
        return self.progress()

    def progress(self) -> CalibrationProgress:
        with self._lock:
            if self._session is None:
                return CalibrationProgress(
                    CalibrationState.CREATED, None, 0, None, (),
                    tuple(task.value for task in CalibrationSession.REQUIRED_TASKS),
                    self._dropped_events, self._error,
                )
            raw = self._session.progress
            return CalibrationProgress(
                state=self._session.state,
                active_task=self._session.active_task,
                active_sample_count=int(raw["active_sample_count"]),
                active_minimum_samples=raw["active_minimum_samples"],
                completed_tasks=tuple(raw["completed_tasks"]),
                required_tasks=tuple(raw["required_tasks"]),
                dropped_events=self._dropped_events,
                error=self._error,
            )

    def end_task(self) -> CalibrationMetrics:
        self._accepting.clear()
        self._queue.join()
        with self._lock:
            session = self._require_session()
            try:
                metrics = session.end_task()
            except CalibrationIncompleteError:
                self._accepting.set()
                raise
            completed = set(session.progress["completed_tasks"])
            next_tasks = [task for task in session.REQUIRED_TASKS if task.value not in completed]
            if next_tasks:
                session.start_task(next_tasks[0])
                self._accepting.set()
            return metrics

    def finalize(self) -> CalibrationResult:
        self._accepting.clear()
        self._queue.join()
        with self._lock:
            session = self._require_session()
            validation = session.validate()
            if not validation.ready:
                self._accepting.set()
                raise CalibrationIncompleteError(
                    f"Calibration is not ready: {', '.join(validation.issues)}."
                )
        stop_error = None
        try:
            self._stop_source()
        except Exception as exc:
            stop_error = exc
        finally:
            self._stop_event_pump()
        if stop_error is not None:
            with self._lock:
                self._error = f"Input hook cleanup failed: {type(stop_error).__name__}: {stop_error}"
                if session.state not in {CalibrationState.COMPLETED, CalibrationState.FAILED}:
                    session.fail("input_hook_cleanup_failed")
            raise RuntimeError(self._error) from stop_error
        with self._lock:
            return session.finalize()

    def cancel(self, reason: str = "cancelled_by_user") -> None:
        self._accepting.clear()
        stop_error = None
        try:
            self._stop_source()
        except Exception as exc:
            stop_error = exc
        finally:
            self._stop_event_pump()
        with self._lock:
            if stop_error is not None:
                self._error = f"Input hook cleanup failed: {type(stop_error).__name__}: {stop_error}"
            if self._session is not None and self._session.state not in {
                CalibrationState.COMPLETED,
                CalibrationState.FAILED,
            }:
                self._session.fail(reason)
        if stop_error is not None:
            raise RuntimeError(self._error) from stop_error

    def _on_native_event(self, event: MouseIoEvent) -> bool:
        if event.injected or not self._accepting.is_set():
            return False
        try:
            self._queue.put_nowait(event)
        except Full:
            # Stop intake on the native callback thread immediately. It still
            # returns False, so mouse input is never consumed by calibration.
            self._accepting.clear()
            self._dropped_events += 1
            self._overflowed.set()
        return False

    def _pump_events(self) -> None:
        while not self._stop_pump.is_set():
            try:
                event = self._queue.get(timeout=0.05)
            except Empty:
                if self._overflowed.is_set():
                    self._fail_overflowed_session()
                    return
                continue
            try:
                if event is None:
                    return
                if self._overflowed.is_set():
                    # Mark failure before task_done lets Queue.join() release.
                    self._fail_overflowed_session()
                    continue
                with self._lock:
                    session = self._session
                    if session is None or session.active_task is None:
                        continue
                    if session.progress["active_sample_count"] >= self.MAX_SAMPLES_PER_TASK:
                        self._error = "Calibration task sample limit reached; cancel and restart with a shorter task."
                        session.fail("sample_limit_exceeded")
                        self._accepting.clear()
                        return
                    try:
                        session.add_sample(event.as_sample())
                    except Exception as exc:
                        self._error = f"Calibration sample rejected: {type(exc).__name__}: {exc}"
                        session.fail("invalid_capture_order")
                        self._accepting.clear()
                        return
            finally:
                self._queue.task_done()

    def _stop_source(self) -> None:
        with self._lock:
            source = self._source
        if source is not None:
            source.stop()
            with self._lock:
                if self._source is source:
                    self._source = None

    def _fail_overflowed_session(self) -> None:
        with self._lock:
            self._error = "Calibration capture queue overflowed; collected measurements were discarded."
            if self._session is not None and self._session.state not in {
                CalibrationState.COMPLETED,
                CalibrationState.FAILED,
            }:
                self._session.fail("capture_queue_overflow")

    def _stop_event_pump(self) -> None:
        self._stop_pump.set()
        try:
            self._queue.put_nowait(None)
        except Full:
            pass
        pump = self._pump
        if pump is not None and pump.is_alive():
            pump.join(timeout=1.5)
            if pump.is_alive():
                raise TimeoutError("Calibration sample worker did not stop cleanly.")
        self._pump = None

    def _require_session(self) -> CalibrationSession:
        if self._session is None:
            raise RuntimeError("Start calibration before requesting this operation.")
        if self._error is not None:
            raise RuntimeError(self._error)
        return self._session
