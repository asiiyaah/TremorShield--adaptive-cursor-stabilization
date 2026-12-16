"""Qt worker objects for potentially blocking runtime operations."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from PySide6.QtCore import QThread, Signal

from .runtime_controller import RuntimeController, RuntimeSnapshot, RuntimeStatus


@dataclass(frozen=True)
class RuntimeWorkerResult:
    action: str
    snapshot: RuntimeSnapshot


@dataclass(frozen=True)
class DesktopTaskResult:
    action: str
    value: object = None
    error: str | None = None


class DesktopTaskWorker(QThread):
    """Run calibration and profile operations without blocking Qt's event loop."""

    completed = Signal(object)

    def __init__(self, action: str, operation: Callable[[], object], parent=None):
        super().__init__(parent)
        if not isinstance(action, str) or not action:
            raise ValueError("action must be a nonempty string.")
        if not callable(operation):
            raise TypeError("operation must be callable.")
        self.action = action
        self.operation = operation

    def run(self) -> None:
        try:
            result = DesktopTaskResult(self.action, value=self.operation())
        except Exception as exc:
            result = DesktopTaskResult(self.action, error=f"{type(exc).__name__}: {exc}")
        self.completed.emit(result)


class RuntimeActionWorker(QThread):
    """Run one controller operation away from the GUI event thread."""

    completed = Signal(object)

    def __init__(self, controller: RuntimeController, action: str, parent=None, *, before_close: Callable[[], object] | None = None, acknowledge_output_recovery: bool = False):
        super().__init__(parent)
        if action not in {"activate", "deactivate", "bypass", "close"}:
            raise ValueError(f"Unsupported runtime action: {action!r}.")
        self.controller = controller
        self.action = action
        self.before_close = before_close
        self.acknowledge_output_recovery = acknowledge_output_recovery

    def run(self) -> None:
        try:
            if self.action == "activate":
                snapshot = self.controller.activate(
                    acknowledge_output_recovery=self.acknowledge_output_recovery
                )
            elif self.action == "deactivate":
                snapshot = self.controller.deactivate()
            elif self.action == "bypass":
                snapshot = self.controller.emergency_bypass("emergency_bypass")
            else:
                cleanup_error = None
                if self.before_close is not None:
                    try:
                        self.before_close()
                    except Exception as exc:
                        cleanup_error = exc
                snapshot = self.controller.close()
                if cleanup_error is not None:
                    detail = f"Calibration cleanup failed: {type(cleanup_error).__name__}: {cleanup_error}"
                    if snapshot.detail:
                        detail += f"; runtime close: {snapshot.detail}"
                    snapshot = RuntimeSnapshot(RuntimeStatus.ERROR, detail)
        except Exception as exc:
            snapshot = RuntimeSnapshot(RuntimeStatus.ERROR, f"{type(exc).__name__}: {exc}")
        self.completed.emit(RuntimeWorkerResult(self.action, snapshot))
