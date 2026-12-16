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

    @property
    def snapshot(self) -> RuntimeSnapshot:
        with self._lock:
            return self._snapshot

    def refresh_health(self) -> RuntimeSnapshot:
        """Reconcile an ON snapshot with the runtime's actual enabled state."""
        with self._lock:
            runtime = self._runtime
            snapshot = self._snapshot
        if snapshot.status != RuntimeStatus.ON or runtime is None:
            return snapshot
        try:
            if runtime.enabled:
                return snapshot
            reader = getattr(runtime, "diagnostics", None)
            diagnostics = reader() if callable(reader) else None
            output_faulted = bool(getattr(diagnostics, "output_faulted", False))
            uncertain_buttons = bool(getattr(diagnostics, "uncertain_button_state", False))
            reason = getattr(diagnostics, "bypass_reason", None)
            output_error = getattr(diagnostics, "last_output_error", None)
            if output_faulted or uncertain_buttons:
                status = RuntimeStatus.ERROR
                detail = output_error or reason or "Output state is uncertain. Explicit recovery is required."
            else:
                status = RuntimeStatus.BYPASS
                detail = (
                    f"Filtering stopped safely ({reason}); raw cursor input is passing through."
                    if reason else "Filtering stopped safely; raw cursor input is passing through."
                )
        except Exception as exc:
            status = RuntimeStatus.ERROR
            detail = f"Filtering stopped, but runtime health could not be read: {type(exc).__name__}: {exc}"

        with self._lock:
            if self._runtime is runtime and self._snapshot.status == RuntimeStatus.ON:
                try:
                    still_disabled = not runtime.enabled
                except Exception:
                    still_disabled = True
                if still_disabled:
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
                            self._snapshot = RuntimeSnapshot(RuntimeStatus.ON)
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
                self._runtime = None
                self._snapshot = RuntimeSnapshot(RuntimeStatus.ERROR, f"{type(exc).__name__}: {exc}")
                return self._snapshot
        with self._lock:
            self._runtime = None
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
