"""Portable worker/controller for optional Windows mouse adapters."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import math
import logging
from threading import Event, Lock, Thread
from statistics import median
from time import perf_counter, perf_counter_ns, thread_time_ns
from typing import Optional, Protocol

from ..types import FilterParameters, ValidationError
from .events import MouseIoEvent
from .queue import BoundedMouseEventQueue
from .coordinates import CoordinateOutOfBoundsError
from .display_geometry import DisplayGeometryUnavailable


INJECTION_TAG = 0x54534849454C4401
_LOG = logging.getLogger("tremorshield.desktop")


class MouseInputSource(Protocol):
    def start(self, callback) -> None: ...
    def stop(self) -> None: ...


class CursorOutput(Protocol):
    def move_to(self, x_px: int, y_px: int) -> None: ...
    def button_event(self, kind: str) -> None: ...


class SamplePipeline(Protocol):
    def update(self, sample, parameters): ...


@dataclass(frozen=True)
class MouseIoDiagnostics:
    started: bool
    input_alive: Optional[bool]
    enabled: bool
    bypass_reason: Optional[str]
    native_event_count: int
    intercepted_event_count: int
    injected_event_count: int
    callback_mean_us: Optional[float]
    callback_max_us: Optional[float]
    queue_wait_mean_ms: Optional[float]
    processing_mean_ms: Optional[float]
    input_to_output_mean_ms: Optional[float]
    input_to_output_max_ms: Optional[float]
    queue_depth: int
    queue_max_depth: int
    queue_capacity: int
    overflow_count: int
    coalesced_move_count: int
    dropped_movement_count: int
    rejected_transition_count: int
    cancelled_transition_count: int
    stale_sample_count: int
    processing_delay_count: int
    output_failure_count: int
    coordinate_fallback_count: int
    invalid_raw_count: int
    direction_guard_count: int
    output_faulted: bool
    last_output_error: Optional[str]
    raw_restoration_success_count: int
    raw_restoration_failure_count: int
    dropped_after_output_fault_count: int
    uncertain_button_state: bool
    input_order_error_count: int
    worker_alive: bool
    shutdown_clean: Optional[bool]
    shutdown_error: Optional[str]


class MouseIoRuntime:
    """Queue native records, invoke the existing pipeline on a worker, output.

    The runtime starts disabled. Only movement and supported button events are
    intercepted while enabled. Injected events are never requeued. Any stale
    event, slow filter update, queue overflow or output/pipeline failure enters
    bypass. Output failures latch a fault and discard queued intercepted
    records; future native events pass directly to Windows. Raw restoration is
    best-effort and its result is recorded rather than assumed.
    """

    def __init__(
        self,
        input_source: MouseInputSource,
        output: CursorOutput,
        pipeline: SamplePipeline,
        parameters: FilterParameters,
        *,
        queue_capacity: int = 512,
        max_sample_age_s: float = 0.10,
        max_processing_s: float = 0.025,
        hotkey_enabled: bool = True,
        raw_event_sink=None,
        motion_trace=None,
    ) -> None:
        for name, value in (("max_sample_age_s", max_sample_age_s), ("max_processing_s", max_processing_s)):
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
                raise ValidationError(f"{name} must be finite and positive.")
        if not hasattr(input_source, "start") or not hasattr(input_source, "stop"):
            raise ValidationError("input_source must implement start(callback) and stop().")
        if not callable(getattr(output, "move_to", None)) or not callable(getattr(output, "button_event", None)):
            raise ValidationError("output must implement move_to() and button_event().")
        if not callable(getattr(pipeline, "update", None)):
            raise ValidationError("pipeline must implement update(sample, parameters).")
        if not isinstance(parameters, FilterParameters):
            raise ValidationError("parameters must be FilterParameters.")
        self.input_source, self.output, self.pipeline = input_source, output, pipeline
        # Optional opt-in sink must only enqueue without blocking.
        self.raw_event_sink = raw_event_sink
        self.motion_trace = motion_trace
        self._latency_probe = None
        self.parameters = parameters
        self.max_sample_age_s = float(max_sample_age_s)
        self.max_processing_s = float(max_processing_s)
        if not isinstance(hotkey_enabled, bool):
            raise ValidationError("hotkey_enabled must be bool.")
        self.hotkey_enabled = bool(hotkey_enabled)
        self.queue = BoundedMouseEventQueue(queue_capacity)
        self._lock = Lock()
        # Bypass may wait for an in-flight OS output call, never for filtering.
        self._output_gate = Lock()
        self._enabled = False
        self._enabled_since_s: Optional[float] = None
        self._worker_busy = False
        self._started = False
        self._stopping = Event()
        self._worker: Optional[Thread] = None
        self._bypass_reason: Optional[str] = "disabled_by_default"
        self._native = self._intercepted = self._injected = 0
        self._stale = self._slow = self._output_failures = 0
        self._coordinate_fallbacks = 0
        self._invalid_raw_count = 0
        self._direction_guards = 0
        self._boundary_sequence = -1
        self._boundary_reset_pending = False
        self._boundary_passthrough = False
        self._boundary_cleanup_event = None
        self._boundary_log_event = None
        self._boundary_reason = "raw position outside active monitors"
        self._last_boundary_log_s = 0.0
        self._output_faulted = False
        self._last_output_error: Optional[str] = None
        self._raw_restore_success = self._raw_restore_failure = 0
        self._dropped_after_output_fault = 0
        self._uncertain_button_state = False
        self._input_order_errors = 0
        self._last_input_sequence: Optional[int] = None
        self._last_input_timestamp_s: Optional[float] = None
        self._last_processed_sequence: Optional[int] = None
        self._cancelled_transitions = 0
        self._latest_buttons: set[str] = set()
        self._latest_position: Optional[tuple[int, int]] = None
        self._output_buttons: set[str] = set()
        self._callback_ns = deque(maxlen=2048)
        self._queue_wait_ns = deque(maxlen=2048)
        self._processing_ns = deque(maxlen=2048)
        self._latency_ns = deque(maxlen=2048)
        self._shutdown_clean: Optional[bool] = None
        self._shutdown_error: Optional[str] = None

    @property
    def enabled(self) -> bool:
        with self._lock:
            return self._enabled

    def start(self) -> None:
        with self._lock:
            if self._started:
                return
            self._stopping.clear()
            self._shutdown_clean = None
            self._shutdown_error = None
            self.queue = BoundedMouseEventQueue(self.queue.capacity)
            if self.motion_trace is not None:
                from .latency_probe import LatencyProbe
                self._latency_probe = LatencyProbe()
                self._latency_probe.start()
            self._worker = Thread(target=self._worker_main, name="TremorShieldMouseWorker", daemon=True)
            self._worker.start()
            self._started = True
        try:
            self.input_source.start(self.handle_native_event)
        except Exception as startup_error:
            self.emergency_bypass("input_initialization_failed")
            cleanup_errors = []
            try:
                self.input_source.stop()
            except Exception as exc:
                cleanup_errors.append(f"input source cleanup: {type(exc).__name__}: {exc}")
            self._shutdown_worker()
            if self._latency_probe is not None:
                self._latency_probe.stop()
            with self._lock:
                self._started = False
                worker_alive = self._worker is not None and self._worker.is_alive()
                self._shutdown_clean = not cleanup_errors and not worker_alive
                if worker_alive:
                    cleanup_errors.append("mouse worker did not terminate")
                self._shutdown_error = "; ".join(cleanup_errors) or None
                if self._shutdown_error:
                    try:
                        startup_error.add_note(f"Shutdown cleanup was incomplete: {self._shutdown_error}")
                    except AttributeError:  # Python versions before BaseException.add_note
                        pass
            raise

    def enable(self, *, acknowledge_output_recovery: bool = False) -> None:
        if not isinstance(acknowledge_output_recovery, bool):
            raise ValidationError("acknowledge_output_recovery must be bool.")
        with self._output_gate:
            with self._lock:
                if not self._started or (self._worker is not None and not self._worker.is_alive()):
                    raise RuntimeError("Start the I/O runtime successfully before enabling interception.")
                if self._worker_busy or self.queue.snapshot().depth:
                    raise RuntimeError("Wait for bypassed events to drain before re-enabling filtering.")
                if self._output_faulted and not acknowledge_output_recovery:
                    raise RuntimeError("Output fault is latched; explicitly acknowledge output recovery before reactivation.")
                if self._uncertain_button_state:
                    raise RuntimeError("Output button state is uncertain; restart with a verified output adapter before reactivation.")
                reset = getattr(self.pipeline, "reset", None)
                if callable(reset):
                    reset()
                if acknowledge_output_recovery:
                    self._output_faulted = False
                self._bypass_reason = None
                self._notify_raw_discontinuity()
                self._enabled_since_s = perf_counter()
                self._enabled = True

    def disable(self) -> None:
        self.emergency_bypass("disabled_by_operator")

    def emergency_bypass(self, reason: str = "emergency_bypass") -> None:
        """Disable filtering without waiting for filter computation to finish."""
        with self._output_gate:
            with self._lock:
                self._enabled = False
                self._notify_raw_discontinuity()
                if not self._output_faulted:
                    self._bypass_reason = reason

    def _notify_raw_discontinuity(self) -> None:
        if self.raw_event_sink is not None:
            try:
                self.raw_event_sink.discontinuity()
            except Exception:
                # Optional feature capture must never affect stabilization.
                self.raw_event_sink = None

    def handle_native_event(self, event: MouseIoEvent) -> bool:
        """Hook callback: return True only when a record was safely queued."""
        started_ns = perf_counter_ns()
        order_error = False
        overflow = False
        accepted = False
        with self._lock:
            self._native += 1
            if self.motion_trace is not None:
                self.motion_trace.record(stage="hook", kind=event.kind, timestamp_s=event.timestamp_s,
                    sequence=event.sequence, raw=[event.x_px, event.y_px],
                    injected=event.injected or event.extra_info == INJECTION_TAG)
            if event.injected or event.extra_info == INJECTION_TAG:
                self._injected += 1
                self._callback_ns.append(perf_counter_ns() - started_ns)
                return False
            if (
                self._last_input_sequence is not None
                and event.sequence <= self._last_input_sequence
            ) or (
                self._last_input_timestamp_s is not None
                and event.timestamp_s <= self._last_input_timestamp_s
            ):
                self._input_order_errors += 1
                self._notify_raw_discontinuity()
                order_error = True
                if self._last_input_sequence is None or event.sequence > self._last_input_sequence:
                    self._last_input_sequence = event.sequence
                if self._last_input_timestamp_s is None or event.timestamp_s > self._last_input_timestamp_s:
                    self._last_input_timestamp_s = event.timestamp_s
            if not order_error:
                self._latest_buttons = set(event.buttons)
                self._latest_position = (event.x_px, event.y_px)
                self._last_input_sequence = event.sequence
                self._last_input_timestamp_s = event.timestamp_s
            elif event.is_transition:
                # Preserve the native button transition through fail-open, but
                # never let its possibly stale coordinates become a worker
                # restore target.
                self._latest_buttons = set(event.buttons)
            validator = getattr(self.input_source, "position_in_desktop", None)
            invalid_position = callable(validator) and not validator(event.x_px, event.y_px)
            if not order_error and (invalid_position or self._boundary_passthrough):
                if self.motion_trace is not None:
                    self.motion_trace.record(kind=event.kind, timestamp_s=event.timestamp_s,
                        sequence=event.sequence, raw=[event.x_px, event.y_px], injected=False,
                        decision="native_boundary_passthrough")
                if invalid_position:
                    self._invalid_raw_count += 1
                    self._boundary_log_event = event
                    self._boundary_reason = "raw position outside active monitors or geometry unavailable"
                # Keep a held gesture native until its release. A button-up
                # passed to Windows also releases any corresponding output down.
                self._boundary_passthrough = bool(event.buttons)
                if event.is_transition and event.kind.endswith("_up"):
                    self._output_buttons.discard(event.kind.rsplit("_", 1)[0])
                self._latest_position = None
                self._boundary_sequence = event.sequence
                self._boundary_reset_pending = True
                self._boundary_cleanup_event = event
                self._notify_raw_discontinuity()
                self._callback_ns.append(perf_counter_ns() - started_ns)
                # Let Windows handle this event and its button transition directly.
                return False
            if order_error or not self._enabled or self._output_faulted:
                self._callback_ns.append(perf_counter_ns() - started_ns)
            else:
                if self.raw_event_sink is not None:
                    try:
                        self.raw_event_sink.offer(event)
                    except Exception:
                        # Feature capture must never interrupt mouse handling.
                        self.raw_event_sink = None
                accepted = self.queue.put(event)
                if accepted:
                    self._intercepted += 1
                else:
                    overflow = True
        elapsed_ns = perf_counter_ns() - started_ns
        with self._lock:
            self._callback_ns.append(elapsed_ns)
        if order_error:
            self.emergency_bypass("input_order_error")
            # Stale movement must not rewind the cursor. Transitions still pass
            # through so an ordering fault cannot strand a physical button.
            return not event.is_transition
        if overflow:
            self.emergency_bypass("queue_overflow_fail_open")
            return False
        return accepted

    def diagnostics(self) -> MouseIoDiagnostics:
        with self._lock:
            callback = tuple(self._callback_ns)
            queue_wait = tuple(self._queue_wait_ns)
            processing = tuple(self._processing_ns)
            latency = tuple(self._latency_ns)
            native_callback = getattr(self.input_source, "native_callback_durations_ns", None)
            if native_callback is not None:
                callback = tuple(native_callback)
            worker_alive = bool(self._worker and self._worker.is_alive())
            input_alive = getattr(self.input_source, "input_alive", None)
            queue = self.queue.snapshot()
            return MouseIoDiagnostics(
                started=self._started,
                input_alive=input_alive,
                enabled=self._enabled,
                bypass_reason=self._bypass_reason,
                native_event_count=self._native,
                intercepted_event_count=self._intercepted,
                injected_event_count=self._injected,
                callback_mean_us=_mean(callback, 1e3),
                callback_max_us=(max(callback) / 1e3 if callback else None),
                queue_wait_mean_ms=_mean(queue_wait, 1e6),
                processing_mean_ms=_mean(processing, 1e6),
                input_to_output_mean_ms=_mean(latency, 1e6),
                input_to_output_max_ms=(max(latency) / 1e6 if latency else None),
                queue_depth=queue.depth,
                queue_max_depth=queue.max_depth,
                queue_capacity=queue.capacity,
                overflow_count=queue.overflow_count,
                coalesced_move_count=queue.coalesced_move_count,
                dropped_movement_count=queue.rejected_move_count,
                rejected_transition_count=queue.rejected_transition_count,
                cancelled_transition_count=self._cancelled_transitions,
                stale_sample_count=self._stale,
                processing_delay_count=self._slow,
                output_failure_count=self._output_failures,
                coordinate_fallback_count=self._coordinate_fallbacks,
                invalid_raw_count=self._invalid_raw_count,
                direction_guard_count=self._direction_guards,
                output_faulted=self._output_faulted,
                last_output_error=self._last_output_error,
                raw_restoration_success_count=self._raw_restore_success,
                raw_restoration_failure_count=self._raw_restore_failure,
                dropped_after_output_fault_count=self._dropped_after_output_fault,
                uncertain_button_state=self._uncertain_button_state,
                input_order_error_count=self._input_order_errors,
                worker_alive=worker_alive,
                shutdown_clean=self._shutdown_clean,
                shutdown_error=self._shutdown_error,
            )

    def stop(self, timeout_s: float = 2.0) -> bool:
        self.emergency_bypass("shutdown")
        stop_error = None
        try:
            self.input_source.stop()
        except Exception as exc:
            stop_error = exc
        self._shutdown_worker(timeout_s)
        if self._latency_probe is not None:
            self._latency_probe.stop()
        with self._lock:
            self._started = False
            worker_alive = self._worker is not None and self._worker.is_alive()
            self._shutdown_clean = stop_error is None and not worker_alive
            error_parts = []
            if stop_error is not None:
                error_parts.append(f"input source cleanup: {type(stop_error).__name__}: {stop_error}")
            if worker_alive:
                error_parts.append("mouse worker did not terminate before timeout")
            self._shutdown_error = "; ".join(error_parts) or None
        if stop_error is not None:
            error = RuntimeError(f"Mouse input source failed to stop cleanly: {stop_error}")
            raise error from stop_error
        if worker_alive:
            raise TimeoutError("Mouse I/O worker did not stop cleanly before timeout.")
        if self.motion_trace is not None:
            try:
                self.motion_trace.dump()
                _LOG.info("Motion trace saved to %s", self.motion_trace.path)
            except (OSError, ValueError, TypeError):
                _LOG.exception("Could not save motion trace to %s", self.motion_trace.path)
        return bool(self._shutdown_clean)

    def _shutdown_worker(self, timeout_s: float = 2.0) -> None:
        self._stopping.set()
        self.queue.close()
        worker = self._worker
        if worker is not None:
            worker.join(timeout=max(0.0, timeout_s))

    def _worker_main(self) -> None:
        last_filter_time = None
        last_enable_time = None
        reset_after_output = False
        previous_raw = None
        last_emitted_position = None
        last_worker_timestamp = None
        cadence = deque(maxlen=32)
        while True:
            self._log_boundary_event()
            self._release_boundary_buttons()
            item = self.queue.get(timeout_s=0.05)
            if item is None:
                if self._stopping.is_set():
                    return
                continue
            event, enqueued_at = item
            started = perf_counter()
            queue_wait_ns = int((started - enqueued_at) * 1e9)
            with self._lock:
                if event.sequence <= self._boundary_sequence:
                    continue
                native_boundary_reset = self._boundary_reset_pending
                reset_boundary = native_boundary_reset or reset_after_output
                self._boundary_reset_pending = False
                reset_after_output = False
                enable_time = self._enabled_since_s
                self._worker_busy = True
                self._queue_wait_ns.append(queue_wait_ns)
                if self._output_faulted:
                    self._dropped_after_output_fault += 1
                    if event.is_transition:
                        self._cancelled_transitions += 1
                    self._worker_busy = False

                    continue
                sequence_error = (
                    self._last_processed_sequence is not None
                    and event.sequence <= self._last_processed_sequence
                )
                if self._last_processed_sequence is None or event.sequence > self._last_processed_sequence:
                    self._last_processed_sequence = event.sequence
                active = (
                    self._enabled
                    and self._enabled_since_s is not None
                    and event.timestamp_s >= self._enabled_since_s
                )
                if sequence_error:
                    self._input_order_errors += 1
                    self._enabled = False
                    self._bypass_reason = "input_order_error"
            if sequence_error:
                active = False
            new_enable = enable_time != last_enable_time
            if reset_boundary or new_enable:
                last_filter_time = None
                last_enable_time = enable_time
            if native_boundary_reset or new_enable:
                last_emitted_position = None
                last_worker_timestamp = None
                cadence.clear()
            interval = None if last_worker_timestamp is None else event.timestamp_s - last_worker_timestamp
            typical_interval = median(cadence) if len(cadence) >= 3 else None
            cadence_gap = (typical_interval is not None and interval is not None
                           and interval > 2 * typical_interval)
            if interval is not None and 0 < interval <= self.parameters.max_dt_s and not cadence_gap:
                cadence.append(interval)
            last_worker_timestamp = event.timestamp_s
            stale = started - event.timestamp_s > self.max_sample_age_s
            processed = None
            processing_ns = 0
            cpu_ns = None
            cycle_delta = None
            gc_overlap_ms = None
            stage_times = {} if self.motion_trace is not None else None
            kalman_details = {} if self.motion_trace is not None else None
            delay_bypassed = False
            trace = self.motion_trace
            debug_state = getattr(self.pipeline, "motion_debug_state", None) if trace else None
            prior_state = debug_state() if callable(debug_state) and not reset_boundary else None
            actual_dt = None if last_filter_time is None else event.timestamp_s - last_filter_time
            raw_delta = None if previous_raw is None else [event.x_px-previous_raw[0], event.y_px-previous_raw[1]]
            previous_raw = (event.x_px, event.y_px)
            final_position = None
            output_decision = "no_output"
            # Preserve native transitions without feeding intervals below the
            # filter's existing minimum into its strictly timed motion analyzer.
            too_close = (last_filter_time is not None and
                         event.timestamp_s - last_filter_time < self.parameters.min_dt_s)
            if active and not stale and not sequence_error and not too_close:
                try:
                    filter_started = perf_counter_ns()
                    cpu_started = thread_time_ns() if trace is not None else None
                    probe = self._latency_probe
                    cycle_start = probe.cycles() if probe is not None else None
                    reset = getattr(self.pipeline, "resynchronize_motion", None)
                    if not callable(reset):
                        reset = getattr(self.pipeline, "reset", None)
                    if reset_boundary and callable(reset):
                        reset()
                    if stage_times is not None:
                        stage_times["motion_reset_ms"] = (perf_counter_ns() - filter_started) / 1e6
                    sample = event.as_sample()
                    timed_update = getattr(self.pipeline, "update_timed", None)
                    detailed_update = getattr(self.pipeline, "update_detailed", None)
                    if kalman_details is not None and callable(detailed_update):
                        processed = detailed_update(sample, self.parameters, stage_times, kalman_details)
                    elif stage_times is not None and callable(timed_update):
                        processed = timed_update(sample, self.parameters, stage_times)
                    else:
                        processed = self.pipeline.update(sample, self.parameters)
                    last_filter_time = event.timestamp_s
                    filter_ended = perf_counter_ns()
                    processing_ns = filter_ended - filter_started
                    if probe is not None:
                        cycle_end = probe.cycles()
                        if cycle_start is not None and cycle_end is not None:
                            cycle_delta = cycle_end - cycle_start
                        if processing_ns > 5_000_000:
                            gc_overlap_ms = probe.overlap(filter_started, filter_ended)
                    if cpu_started is not None:
                        cpu_ns = thread_time_ns() - cpu_started
                except Exception:
                    _LOG.exception("Mouse pipeline failed for sequence=%s kind=%s timestamp=%s",
                                   event.sequence, event.kind, event.timestamp_s)
                    self.emergency_bypass("pipeline_failure")
            # A sample can become stale while a slow filter update is running.
            # Recheck immediately before it can reach output.
            if not stale and perf_counter() - event.timestamp_s > self.max_sample_age_s:
                stale = True
            if stale:
                with self._lock:
                    self._stale += 1
                self.emergency_bypass("stale_sample_bypass")
            elif processing_ns and processing_ns / 1e9 > self.max_processing_s:
                delay_bypassed = True
                with self._lock:
                    self._slow += 1
                self.emergency_bypass("processing_delay_bypass")
                _LOG.warning("Filter processing delay sequence=%s wall_ms=%.3f thread_cpu_ms=%s limit_ms=%.3f queue_wait_ms=%.3f stages_ms=%s kalman_details_ms=%s thread_cycles=%s gc_overlap_ms=%s",
                             event.sequence, processing_ns / 1e6,
                             None if cpu_ns is None else round(cpu_ns / 1e6, 3), self.max_processing_s * 1000,
                             queue_wait_ns / 1e6, {key: round(value, 3) for key, value in (stage_times or {}).items()},
                             None if kalman_details is None else {k: round(v, 3) for k, v in kalman_details.items()},
                             cycle_delta, gc_overlap_ms)
            with self._lock:
                if processing_ns:
                    self._processing_ns.append(processing_ns)
                use_filtered = (
                    active and self._enabled and not self._output_faulted and not stale
                    and not sequence_error
                    and processing_ns <= self.max_processing_s * 1e9
                    and processed is not None
                )
                latest_position = self._latest_position
                desired_buttons = set(self._latest_buttons)
            restore_x, restore_y = latest_position or (event.x_px, event.y_px)
            position_output_succeeded = False
            output_started = perf_counter_ns() if trace is not None else None
            output_times = {} if trace is not None else None
            try:
                # The gate makes bypass linearizable with output: a slow filter
                # may finish later, but cannot emit filtered output afterwards.
                with self._output_gate:
                    if output_times is not None:
                        output_times["output_gate_wait_ms"] = (perf_counter_ns() - output_started) / 1e6
                    with self._lock:
                        if event.sequence <= self._boundary_sequence:
                            continue
                        use_filtered = (
                            use_filtered and self._enabled and not self._output_faulted
                        )
                        replay_transition = use_filtered or (
                            too_close and active and self._enabled and not self._output_faulted
                            and not stale and not sequence_error
                        )
                        latest_position = self._latest_position
                        desired_buttons = set(self._latest_buttons)
                    restore_x, restore_y = latest_position or (event.x_px, event.y_px)
                    if event.kind == "move" or event.is_transition:
                        if use_filtered:
                            try:
                                x, y = _round_coordinate(processed.x_px), _round_coordinate(processed.y_px)
                                guarded_move = getattr(self.output, "move_filtered_to", None)
                                if (cadence_gap and last_emitted_position is not None and _motion_requires_raw(
                                        last_emitted_position, (event.x_px, event.y_px), (x, y))):
                                    # A prediction must not move farther than the
                                    # observed displacement or against its direction.
                                    # Rejoin the valid raw sample and restart motion state.
                                    self.output.move_to(event.x_px, event.y_px)
                                    final_position = [event.x_px, event.y_px]
                                    output_decision = "direction_guard_raw"
                                    reset_after_output = True
                                    with self._lock:
                                        self._direction_guards += 1
                                else:
                                    if callable(guarded_move):
                                        timed_move = getattr(self.output, "move_filtered_timed", None)
                                        if output_times is not None and callable(timed_move):
                                            timed_move(x, y, event.x_px, event.y_px, output_times)
                                        else:
                                            guarded_move(x, y, event.x_px, event.y_px)
                                    else:
                                        self.output.move_to(x, y)
                                    final_position = [x, y]
                                    output_decision = "filtered"
                            except CoordinateOutOfBoundsError as prediction_error:
                                # A prediction can exceed a desktop edge even
                                # when its captured raw point is valid. Retry
                                # the latest raw point through normal bounds
                                # validation; never clamp the prediction.
                                try:
                                    # Restore this sample's position. A later raw
                                    # point can be ahead of the filter timestamp.
                                    self.output.move_to(event.x_px, event.y_px)
                                    final_position = [event.x_px, event.y_px]
                                    output_decision = "raw_boundary_fallback"
                                except CoordinateOutOfBoundsError as raw_error:
                                    raise CoordinateOutOfBoundsError(
                                        f"Filtered position rejected ({prediction_error}); "
                                        f"latest raw position rejected ({raw_error})"
                                    ) from raw_error
                                with self._lock:
                                    self._coordinate_fallbacks += 1
                                reset_after_output = True
                        elif not (too_close and active and self._enabled and not stale):
                            self.output.move_to(restore_x, restore_y)
                            final_position = [restore_x, restore_y]
                            output_decision = "raw"
                        else:
                            output_decision = "subminimum_hold"
                        # A subminimum sample must not move the cursor to raw
                        # while the filter remains at its previous state.
                        position_output_succeeded = True
                        if final_position is not None:
                            last_emitted_position = tuple(final_position)
                    if event.is_transition:
                        if replay_transition:
                            self.output.button_event(event.kind)
                            self._record_output_button(event.kind)
                        else:
                            # A bypass reconciles to final observed state. It
                            # never replays stale queued clicks in FIFO after
                            # newer raw input has already passed through.
                            self._cancelled_transitions += 1
                            self._reconcile_buttons(desired_buttons)
            except (DisplayGeometryUnavailable, CoordinateOutOfBoundsError) as exc:
                if isinstance(exc, DisplayGeometryUnavailable) or getattr(self.output, "display_cache", None) is not None:
                    output_decision = "display_skip"
                    # No valid output mapping exists for this sample. Drop queued
                    # positions and keep held gestures native until release.
                    with self._lock:
                        self._boundary_sequence = max(event.sequence, self._last_input_sequence or 0)
                        self._boundary_reset_pending = True
                        self._boundary_passthrough = bool(self._latest_buttons)
                        self._boundary_cleanup_event = event
                        self._latest_position = None
                        self._boundary_log_event = event
                        self._boundary_reason = str(exc)
                else:
                    self._handle_output_failure(event, exc, attempt_raw_restore=use_filtered,
                                                raw_move_failed=not use_filtered and not position_output_succeeded)
            except Exception as exc:
                self._handle_output_failure(
                    event,
                    exc,
                    attempt_raw_restore=use_filtered,
                    raw_move_failed=(not use_filtered and not position_output_succeeded),
                )
            finally:
                if trace is not None:
                    state = debug_state() if callable(debug_state) else None
                    predicted = None
                    if (prior_state is not None and actual_dt is not None
                            and 0 <= actual_dt <= self.parameters.max_dt_s and processed is not None):
                        predicted = [prior_state[0] + prior_state[2]*actual_dt,
                                     prior_state[1] + prior_state[3]*actual_dt]
                    trace.record(stage="worker", sequence=event.sequence, kind=event.kind, timestamp_s=event.timestamp_s,
                        raw=[event.x_px, event.y_px], raw_delta=raw_delta, injected=False,
                        raw_direction_rad=None if raw_delta is None or not any(raw_delta) else math.atan2(raw_delta[1], raw_delta[0]),
                        actual_dt_s=actual_dt, effective_dt_s=getattr(getattr(processed, "metrics", None), "dt_s", None),
                        predicted=predicted, filtered=None if processed is None else [processed.x_px, processed.y_px],
                        velocity=None if state is None else state[2:], final_injected=final_position,
                        decision=output_decision, reset=reset_boundary, reset_scheduled=reset_after_output,
                        processing_ms=processing_ns / 1e6,
                        thread_cpu_ms=None if cpu_ns is None else cpu_ns / 1e6,
                        pipeline_stages_ms=stage_times, queue_wait_ms=queue_wait_ns / 1e6,
                        kalman_details_ms=kalman_details,
                        thread_cycles=cycle_delta, gc_overlap_ms=gc_overlap_ms,
                        output_stages_ms=output_times,
                        output_gate_and_io_ms=(perf_counter_ns() - output_started) / 1e6,
                        cadence_ms=None if typical_interval is None else typical_interval * 1000,
                        cadence_gap=cadence_gap,
                        base_q=self.parameters.process_noise, base_r=self.parameters.measurement_noise_px2,
                        selected_q=None if processed is None else processed.parameters.process_noise,
                        selected_r=None if processed is None else processed.parameters.measurement_noise_px2)
                    if delay_bypassed:
                        trace.freeze("processing_delay_bypass", event.sequence)
                with self._lock:
                    self._latency_ns.append(max(0, int((perf_counter() - event.timestamp_s) * 1e9)))
                    self._worker_busy = False

    def _log_boundary_event(self) -> None:
        now = perf_counter()
        with self._lock:
            event = self._boundary_log_event
            if event is None or now - self._last_boundary_log_s < 1:
                return
            self._boundary_log_event = None
            self._last_boundary_log_s = now
            reason = self._boundary_reason
        _LOG.warning("Display boundary protection: %s; "
                     "position=(%s, %s) sequence=%s kind=%s desktop=%s", reason,
                     event.x_px, event.y_px, event.sequence, event.kind,
                     getattr(self.input_source, "desktop_bounds", None))

    def _release_boundary_buttons(self) -> None:
        """Release synthetic downs whose physical ups passed through at an edge."""
        with self._lock:
            if self._boundary_cleanup_event is None:
                return
            if self._output_faulted:
                self._boundary_cleanup_event = None
                return
        with self._output_gate:
            with self._lock:
                event = self._boundary_cleanup_event
                if event is None:
                    return
                release = self._output_buttons - self._latest_buttons
                if not self._boundary_passthrough:
                    self._boundary_cleanup_event = None
            for button in sorted(release):
                try:
                    self.output.button_event(f"{button}_up")
                    self._output_buttons.discard(button)
                except Exception as exc:
                    # The failure handler also takes the output gate.
                    failure = exc
                    break
            else:
                return
        self._handle_output_failure(event, failure, attempt_raw_restore=False, raw_move_failed=False)

    def _handle_output_failure(
        self,
        event: MouseIoEvent,
        error: Exception,
        *,
        attempt_raw_restore: bool,
        raw_move_failed: bool,
    ) -> None:
        primary_error = f"{type(error).__name__}: {error}"
        with self._lock:
            self._output_failures += 1
            self._output_faulted = True
            self._enabled = False
            self._bypass_reason = "output_failure"
            self._last_output_error = primary_error
            latest_position = self._latest_position or (event.x_px, event.y_px)
            if event.is_transition:
                self._cancelled_transitions += 1
            buttons_to_release = set(self._output_buttons)
            if event.is_transition:
                button = event.kind.rsplit("_", 1)[0]
                if button in {"left", "right", "middle", "x1", "x2"}:
                    buttons_to_release.add(button)
            self._uncertain_button_state = False

        with self._output_gate:
            if raw_move_failed:
                with self._lock:
                    self._raw_restore_failure += 1
            elif attempt_raw_restore:
                try:
                    self.output.move_to(*latest_position)
                except Exception as restore_error:
                    with self._lock:
                        self._raw_restore_failure += 1
                        self._output_failures += 1
                    self._last_output_error = (
                        f"{primary_error}; raw restoration failed: "
                        f"{type(restore_error).__name__}: {restore_error}"
                    )
                else:
                    with self._lock:
                        self._raw_restore_success += 1

            # A failed button call may have been rejected or may have failed
            # after partial delivery. Best-effort release each possibly held
            # synthetic button; failures leave the state explicitly uncertain.
            for button in sorted(buttons_to_release):
                try:
                    self.output.button_event(f"{button}_up")
                except Exception as release_error:
                    with self._lock:
                        self._output_failures += 1
                        self._uncertain_button_state = True
                        self._last_output_error = (
                            f"{self._last_output_error}; button release failed: "
                            f"{type(release_error).__name__}: {release_error}"
                        )
                else:
                    self._output_buttons.discard(button)

    def _reconcile_buttons(self, desired: set[str]) -> None:
        """Reconcile intercepted button state to the latest native state."""
        transitions = {
            ("left", True): "left_down", ("left", False): "left_up",
            ("right", True): "right_down", ("right", False): "right_up",
            ("middle", True): "middle_down", ("middle", False): "middle_up",
        }
        for button in ("left", "right", "middle"):
            should_be_down = button in desired
            is_down = button in self._output_buttons
            if should_be_down != is_down:
                self.output.button_event(transitions[(button, should_be_down)])
                self._record_output_button(transitions[(button, should_be_down)])

    def _record_output_button(self, kind: str) -> None:
        button, down = kind.rsplit("_", 1)
        if down == "down":
            self._output_buttons.add(button)
        else:
            self._output_buttons.discard(button)


def _mean(values, divisor: float):
    return (sum(values) / len(values) / divisor) if values else None


def _motion_requires_raw(previous, raw, candidate):
    """Reject a gap extrapolation that reverses or exceeds observed travel."""
    rx, ry = raw[0] - previous[0], raw[1] - previous[1]
    dx, dy = candidate[0] - previous[0], candidate[1] - previous[1]
    return dx * rx + dy * ry < 0 or dx * dx + dy * dy > rx * rx + ry * ry


def _round_coordinate(value: float) -> int:
    if not math.isfinite(value):
        raise ValueError("Filtered cursor coordinate is not finite.")
    return int(math.floor(value + 0.5)) if value >= 0 else int(math.ceil(value - 0.5))
