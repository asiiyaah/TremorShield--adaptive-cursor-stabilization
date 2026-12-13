"""Thread-safe lifecycle adapter over the existing mouse I/O runtime.

This module does not construct native adapters. Callers inject a factory, which
allows the desktop UI and tests to control when native I/O is initialized.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from threading import RLock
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


class RuntimeController:
    """Explicit runtime lifecycle; OFF is the initial and failure-safe state."""

    def __init__(self, runtime_factory: Callable[[], RuntimeLike]):
        if not callable(runtime_factory):
            raise TypeError("runtime_factory must be callable.")
        self._factory = runtime_factory
        self._runtime: RuntimeLike | None = None
        self._snapshot = RuntimeSnapshot(RuntimeStatus.OFF)
        self._lock = RLock()

    @property
    def snapshot(self) -> RuntimeSnapshot:
        with self._lock:
            return self._snapshot

    @property
    def runtime(self) -> RuntimeLike | None:
        """Expose the runtime for diagnostics and controlled integration tests."""
        with self._lock:
            return self._runtime

    def activate(self) -> RuntimeSnapshot:
        with self._lock:
            if self._snapshot.status == RuntimeStatus.ON:
                return self._snapshot
            if self._snapshot.status == RuntimeStatus.STARTING:
                raise RuntimeError(f"Cannot activate while runtime status is {self._snapshot.status.value}.")
            self._snapshot = RuntimeSnapshot(RuntimeStatus.STARTING)
            runtime: RuntimeLike | None = None
            try:
                runtime = self._runtime
                if runtime is None:
                    runtime = self._factory()
                    self._runtime = runtime
                    runtime.start()
                runtime.enable()
                if not runtime.enabled:
                    raise RuntimeError("Backend did not confirm that filtering is enabled.")
            except Exception as exc:
                if runtime is not None:
                    self._stop_safely(runtime)
                self._runtime = None
                self._snapshot = RuntimeSnapshot(RuntimeStatus.ERROR, f"{type(exc).__name__}: {exc}")
                return self._snapshot
            self._runtime = runtime
            self._snapshot = RuntimeSnapshot(RuntimeStatus.ON)
            return self._snapshot

    def deactivate(self) -> RuntimeSnapshot:
        with self._lock:
            runtime = self._runtime
            if runtime is None:
                self._snapshot = RuntimeSnapshot(RuntimeStatus.OFF)
                return self._snapshot
            try:
                runtime.disable()
                clean = runtime.stop()
                if clean is False:
                    raise RuntimeError("Backend worker did not confirm clean shutdown.")
            except Exception as exc:
                self._stop_safely(runtime)
                self._runtime = None
                self._snapshot = RuntimeSnapshot(RuntimeStatus.ERROR, f"{type(exc).__name__}: {exc}")
                return self._snapshot
            self._runtime = None
            self._snapshot = RuntimeSnapshot(RuntimeStatus.OFF)
            return self._snapshot

    def emergency_bypass(self, reason: str = "emergency_bypass") -> RuntimeSnapshot:
        with self._lock:
            runtime = self._runtime
            if runtime is None:
                self._snapshot = RuntimeSnapshot(RuntimeStatus.BYPASS, reason)
                return self._snapshot
            try:
                runtime.emergency_bypass(reason)
                if runtime.enabled:
                    raise RuntimeError("Backend did not confirm bypass.")
            except Exception as exc:
                self._snapshot = RuntimeSnapshot(RuntimeStatus.ERROR, f"{type(exc).__name__}: {exc}")
                return self._snapshot
            self._snapshot = RuntimeSnapshot(RuntimeStatus.BYPASS, reason)
            return self._snapshot

    def close(self) -> RuntimeSnapshot:
        """Explicit application exit: bypass first, then release resources."""
        with self._lock:
            runtime = self._runtime
            if runtime is None:
                self._snapshot = RuntimeSnapshot(RuntimeStatus.OFF)
                return self._snapshot
            try:
                runtime.emergency_bypass("application_exit")
                clean = runtime.stop()
                if clean is False:
                    raise RuntimeError("Backend worker did not confirm clean shutdown.")
            except Exception as exc:
                self._stop_safely(runtime)
                self._runtime = None
                self._snapshot = RuntimeSnapshot(RuntimeStatus.ERROR, f"{type(exc).__name__}: {exc}")
                return self._snapshot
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

