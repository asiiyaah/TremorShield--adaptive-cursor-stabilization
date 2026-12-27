"""Thread-safe lifecycle adapter over the existing mouse I/O runtime.

This module does not construct native adapters. Callers inject a factory, which
allows the desktop UI and tests to control when native I/O is initialized.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from threading import Lock, RLock
from typing import Callable, Protocol


class RuntimeStatus(str, Enum):
    OFF = "off"
    STARTING = "starting"
    ON = "on"
    BYPASS = "bypass"
    ERROR = "error"


class RuntimeLike(Protocol):
    enabled: bool
    def start(self) -> None: ...
    def enable(self, *, acknowledge_output_recovery: bool = False) -> None: ...
    def emergency_bypass(self, reason: str = "emergency_bypass") -> None: ...
    def disable(self) -> None: ...
    def stop(self, timeout_s: float = 2.0) -> bool: ...


@dataclass(frozen=True)
class RuntimeSnapshot:
    status: RuntimeStatus
    detail: str | None = None
    recovery_required: bool = False


class RuntimeController:
    """Explicit runtime lifecycle; OFF is the initial and failure-safe state."""

    def __init__(self, runtime_factory: Callable[[], RuntimeLike]):
        if not callable(runtime_factory):
            raise TypeError("runtime_factory must be callable.")
        self._factory = runtime_factory
        self._runtime: RuntimeLike | None = None
        self._snapshot = RuntimeSnapshot(RuntimeStatus.OFF)
        self._lock = RLock()
        self._operation_lock = Lock()
        self._activation_gate = Lock()
        self._generation = 0
        self._shutdown_pending = False

    @property
    def snapshot(self) -> RuntimeSnapshot:
        with self._lock:
            return self._snapshot

    def refresh_health(self) -> RuntimeSnapshot:
        """Reconcile ON with enabled state and the runtime worker's health."""
        with self._lock:
            runtime = self._runtime
            snapshot = self._snapshot
        if snapshot.status != RuntimeStatus.ON or runtime is None:
            return snapshot
        output_faulted = False
        uncertain_buttons = False
        worker_alive = None
        input_alive = None
        started = None
        diagnostics_enabled = True
        health_read_failed = False
        try:
            reader = getattr(runtime, "diagnostics", None)
            diagnostics = reader() if callable(reader) else None
            runtime_enabled = bool(runtime.enabled)
            worker_alive = getattr(diagnostics, "worker_alive", None)
            input_alive = getattr(diagnostics, "input_alive", None)
            started = getattr(diagnostics, "started", None)
            diagnostics_enabled = getattr(diagnostics, "enabled", runtime_enabled)
            output_faulted = bool(getattr(diagnostics, "output_faulted", False))
            uncertain_buttons = bool(getattr(diagnostics, "uncertain_button_state", False))
            reason = getattr(diagnostics, "bypass_reason", None)
            output_error = getattr(diagnostics, "last_output_error", None)
            if (
                runtime_enabled
                and not output_faulted
                and not uncertain_buttons
                and worker_alive is not False
                and input_alive is not False
                and started is not False
                and diagnostics_enabled is not False
            ):
                return snapshot
            if output_faulted or uncertain_buttons:
                status = RuntimeStatus.ERROR
                cause = output_error or reason or "Output state is uncertain."
                detail = f"{cause} Filtering is off and raw cursor input is passing through; explicit recovery is required."
            elif not runtime_enabled or worker_alive is False or input_alive is False or started is False or diagnostics_enabled is False:
                status = RuntimeStatus.BYPASS
                if worker_alive is False:
                    detail = "Filtering stopped because the runtime worker is no longer running; raw cursor input is passing through. Turn stabilization on to reinitialize the runtime."
                elif input_alive is False:
                    detail = "Filtering stopped because the native input hook is no longer running; raw cursor input is passing through. Turn stabilization on to reinitialize the runtime."
                elif started is False:
                    detail = "The input runtime is no longer active; raw cursor input is passing through. Turn stabilization on to reinitialize the runtime."
                else:
                    detail = (
                        f"Filtering stopped safely ({reason}); raw cursor input is passing through."
                        if reason else "Filtering stopped safely; raw cursor input is passing through."
                    )
            else:
                return snapshot
        except Exception as exc:
            status = RuntimeStatus.ERROR
            detail = f"Filtering stopped, but runtime health could not be read: {type(exc).__name__}: {exc}"
            health_read_failed = True

        with self._lock:
            if self._runtime is runtime and self._snapshot.status == RuntimeStatus.ON:
                try:
                    still_disabled = not runtime.enabled
                except Exception:
                    still_disabled = True
                if (
                    still_disabled
                    or worker_alive is False
                    or input_alive is False
                    or started is False
                    or diagnostics_enabled is False
                    or output_faulted
                    or uncertain_buttons
                    or health_read_failed
                ):
                    self._snapshot = RuntimeSnapshot(status, detail, output_faulted or uncertain_buttons)
            return self._snapshot

    @property
    def runtime(self) -> RuntimeLike | None:
        """Expose the runtime for diagnostics and controlled integration tests."""
        with self._lock:
            return self._runtime

    def activate(self, *, acknowledge_output_recovery: bool = False) -> RuntimeSnapshot:
        if not self._operation_lock.acquire(blocking=False):
            raise RuntimeError("Another runtime lifecycle action is already in progress.")
        try:
            with self._lock:
                if self._shutdown_pending:
                    raise RuntimeError("Complete the previous runtime shutdown before activating again.")
                if self._snapshot.status == RuntimeStatus.ON:
                    return self._snapshot
                if self._snapshot.status == RuntimeStatus.STARTING:
                    raise RuntimeError(f"Cannot activate while runtime status is {self._snapshot.status.value}.")
                self._generation += 1
                generation = self._generation
                self._snapshot = RuntimeSnapshot(RuntimeStatus.STARTING)
                runtime = self._runtime
            try:
                if runtime is None:
                    runtime = self._factory()
                    with self._lock:
                        if self._generation != generation or self._snapshot.status != RuntimeStatus.STARTING:
                            cancelled = True
                        else:
                            cancelled = False
                            self._runtime = runtime
                    if cancelled:
                        self._stop_safely(runtime)
                        with self._lock:
                            return self._snapshot
                    runtime.start()
                else:
                    reader = getattr(runtime, "diagnostics", None)
                    diagnostics = reader() if callable(reader) else None
                    failed_worker = getattr(diagnostics, "worker_alive", None) is False
                    failed_input = getattr(diagnostics, "input_alive", None) is False
                    failed_runtime = getattr(diagnostics, "started", None) is False
                    output_faulted = bool(getattr(diagnostics, "output_faulted", False))
                    uncertain_buttons = bool(getattr(diagnostics, "uncertain_button_state", False))
                    if (failed_worker or failed_input or failed_runtime) and not (output_faulted or uncertain_buttons):
                        # A failed thread cannot be re-enabled in place. Release
                        # the old runtime cleanly, then build a fresh instance
                        # only because the user explicitly requested activation.
                        with self._activation_gate:
                            clean = runtime.stop()
                        if clean is False:
                            raise RuntimeError("Failed runtime did not confirm clean shutdown; reinitialization was stopped.")
                        runtime = self._factory()
                        with self._lock:
                            if self._generation != generation or self._snapshot.status != RuntimeStatus.STARTING:
                                cancelled = True
                            else:
                                cancelled = False
                                self._runtime = runtime
                        if cancelled:
                            self._stop_safely(runtime)
                            with self._lock:
                                return self._snapshot
                        runtime.start()
                with self._activation_gate:
                    with self._lock:
                        cancelled = self._generation != generation or self._snapshot.status != RuntimeStatus.STARTING
                    if cancelled:
                        self._stop_safely(runtime)
                        with self._lock:
                            return self._snapshot
                    runtime.enable(acknowledge_output_recovery=acknowledge_output_recovery)
                    if not runtime.enabled:
                        raise RuntimeError("Backend did not confirm that filtering is enabled.")
                    with self._lock:
                        if self._generation == generation and self._snapshot.status == RuntimeStatus.STARTING:
                            self._runtime = runtime
                            self._snapshot = RuntimeSnapshot(
                                RuntimeStatus.ON,
                                "Input runtime active; filtering is enabled. Use Runtime diagnostics to confirm worker and filter health.",
                            )
                            return self._snapshot
                        snapshot = self._snapshot
                    # A bypass requested during enable wins before this action
                    # returns, and the user never observes an ON transition.
                    runtime.emergency_bypass("activation_cancelled")
                    if runtime.enabled:
                        raise RuntimeError("Backend did not confirm cancellation of activation.")
                    self._stop_safely(runtime)
                    with self._lock:
                        self._runtime = None
                        return snapshot
            except Exception as exc:
                diagnostics = None
                if runtime is not None:
                    try:
                        reader = getattr(runtime, "diagnostics", None)
                        diagnostics = reader() if callable(reader) else None
                    except Exception:
                        diagnostics = None
                recovery_required = bool(
                    getattr(diagnostics, "output_faulted", False)
                    or getattr(diagnostics, "uncertain_button_state", False)
                )
                if runtime is not None and not recovery_required:
                    self._stop_safely(runtime)
                with self._lock:
                    if self._generation == generation and self._snapshot.status == RuntimeStatus.STARTING:
                        self._runtime = runtime if recovery_required else None
                        detail = f"{type(exc).__name__}: {exc}"
                        if recovery_required:
                            detail += " Output recovery is latched; confirm a manual retry after checking mouse and button state."
                        self._snapshot = RuntimeSnapshot(RuntimeStatus.ERROR, detail, recovery_required)
                    return self._snapshot
        finally:
            self._operation_lock.release()

    def deactivate(self) -> RuntimeSnapshot:
        with self._lock:
            self._generation += 1
            runtime = self._runtime
            if runtime is None:
                self._snapshot = RuntimeSnapshot(RuntimeStatus.OFF)
                return self._snapshot
            self._snapshot = RuntimeSnapshot(RuntimeStatus.BYPASS, "deactivating")
        return self._stop_runtime(runtime, reason="disabled_by_operator")

    def emergency_bypass(self, reason: str = "emergency_bypass") -> RuntimeSnapshot:
        with self._lock:
            self._generation += 1
            runtime = self._runtime
            if runtime is None:
                self._snapshot = RuntimeSnapshot(RuntimeStatus.BYPASS, reason)
                return self._snapshot
            self._snapshot = RuntimeSnapshot(RuntimeStatus.BYPASS, reason)
        try:
            # Serialize with the short backend enable call. This gate never
            # wraps sample filtering; MouseIoRuntime bypass itself does not
            # wait for that worker.
            with self._activation_gate:
                runtime.emergency_bypass(reason)
                if runtime.enabled:
                    raise RuntimeError("Backend did not confirm bypass.")
        except Exception as exc:
            with self._lock:
                self._snapshot = RuntimeSnapshot(RuntimeStatus.ERROR, f"{type(exc).__name__}: {exc}")
                return self._snapshot
        return self.snapshot

    def close(self) -> RuntimeSnapshot:
        """Explicit application exit: bypass first, then release resources."""
        with self._lock:
            self._generation += 1
            runtime = self._runtime
            if runtime is None:
                self._snapshot = RuntimeSnapshot(RuntimeStatus.OFF)
                return self._snapshot
            self._snapshot = RuntimeSnapshot(RuntimeStatus.BYPASS, "application_exit")
        return self._stop_runtime(runtime, reason="application_exit")

    def _stop_runtime(self, runtime: RuntimeLike, *, reason: str) -> RuntimeSnapshot:
        try:
            with self._activation_gate:
                runtime.emergency_bypass(reason)
                clean = runtime.stop()
            if clean is False:
                raise RuntimeError("Backend worker did not confirm clean shutdown.")
        except Exception as exc:
            self._stop_safely(runtime)
            with self._lock:
                # Retain ownership so an incomplete shutdown can be retried.
                self._runtime = runtime
                self._shutdown_pending = True
                self._snapshot = RuntimeSnapshot(RuntimeStatus.ERROR, f"{type(exc).__name__}: {exc}")
                return self._snapshot
        with self._lock:
            self._runtime = None
            self._shutdown_pending = False
            self._snapshot = RuntimeSnapshot(RuntimeStatus.OFF)
            return self._snapshot

    def _stop_safely(self, runtime: RuntimeLike) -> None:
        try:
            runtime.emergency_bypass("desktop_runtime_error")
        except Exception:
            pass
        try:
            runtime.stop()
        except Exception:
            pass
