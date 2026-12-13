"""Qt worker objects for potentially blocking runtime operations."""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import QThread, Signal

from .runtime_controller import RuntimeController, RuntimeSnapshot, RuntimeStatus


@dataclass(frozen=True)
class RuntimeWorkerResult:
    action: str
    snapshot: RuntimeSnapshot


class RuntimeActionWorker(QThread):
    """Run one controller operation away from the GUI event thread."""

    completed = Signal(object)

    def __init__(self, controller: RuntimeController, action: str, parent=None):
        super().__init__(parent)
        if action not in {"activate", "deactivate", "bypass", "close"}:
            raise ValueError(f"Unsupported runtime action: {action!r}.")
        self.controller = controller
        self.action = action

    def run(self) -> None:
        try:
            if self.action == "activate":
                snapshot = self.controller.activate()
            elif self.action == "deactivate":
                snapshot = self.controller.deactivate()
            elif self.action == "bypass":
                snapshot = self.controller.emergency_bypass("emergency_bypass")
            else:
                snapshot = self.controller.close()
        except Exception as exc:
            snapshot = RuntimeSnapshot(RuntimeStatus.ERROR, f"{type(exc).__name__}: {exc}")
        self.completed.emit(RuntimeWorkerResult(self.action, snapshot))
