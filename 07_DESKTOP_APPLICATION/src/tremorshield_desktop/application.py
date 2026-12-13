"""Desktop application lifecycle and tray/dashboard coordination."""

from __future__ import annotations

import logging
from pathlib import Path
import sys

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from . import __version__
from .runtime_controller import RuntimeController, RuntimeSnapshot, RuntimeStatus
from .runtime_factory import create_default_runtime
from .settings import AppSettings, SettingsStore, default_config_directory
from .tray import SystemTrayController
from .widgets import DashboardWindow
from .workers import RuntimeActionWorker, RuntimeWorkerResult


class DesktopApplication(QObject):
    """Own the Qt tray, dashboard and background runtime workers."""

    snapshotChanged = Signal(object)

    def __init__(
        self,
        application: QApplication,
        *,
        runtime_factory=create_default_runtime,
        settings_store: SettingsStore | None = None,
    ):
        super().__init__(application)
        self.application = application
        self.application.setApplicationName("TREMORSHIELD")
        self.application.setApplicationVersion(__version__)
        self.application.setQuitOnLastWindowClosed(False)

        config_dir = settings_store.path.parent if settings_store is not None else default_config_directory()
        self.settings_store = settings_store or SettingsStore(config_dir / "settings.json")
        self.settings: AppSettings = self.settings_store.load()
        self.logger = logging.getLogger("tremorshield.desktop")
        self.logger.setLevel(logging.INFO)
        self.logger.propagate = False
        self._log_handler = self._configure_logging(config_dir)
        self.logger.addHandler(self._log_handler)

        self.runtime_controller = RuntimeController(runtime_factory)
        self._snapshot = self.runtime_controller.snapshot
        self._workers: set[RuntimeActionWorker] = set()
        self._action_worker: RuntimeActionWorker | None = None
        self._exit_requested = False

        self.dashboard = DashboardWindow()
        self.dashboard.minimize_to_tray = self.settings.minimize_to_tray
        self.dashboard.activateRequested.connect(self.activate)
        self.dashboard.deactivateRequested.connect(self.deactivate)
        self.dashboard.bypassRequested.connect(self.emergency_bypass)

        self.tray = SystemTrayController(self)
        self.tray.activateRequested.connect(self.activate)
        self.tray.deactivateRequested.connect(self.deactivate)
        self.tray.bypassRequested.connect(self.emergency_bypass)
        self.tray.dashboardRequested.connect(self.open_dashboard)
        self.tray.exitRequested.connect(self.request_exit)
        self.snapshotChanged.connect(self._apply_snapshot)
        self._apply_snapshot(self._snapshot)
        self.tray.show()

    @staticmethod
    def _configure_logging(config_dir: Path):
        log_dir = config_dir / "logs"
        try:
            log_dir.mkdir(parents=True, exist_ok=True)
            handler = logging.FileHandler(log_dir / "tremorshield.log", encoding="utf-8")
            handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
            return handler
        except OSError:
            return logging.NullHandler()

    def close_logging(self) -> None:
        if self._log_handler is None:
            return
        self.logger.removeHandler(self._log_handler)
        self._log_handler.flush()
        self._log_handler.close()
        self._log_handler = None

    def activate(self) -> None:
        self._start_worker("activate")

    def deactivate(self) -> None:
        self._start_worker("deactivate")

    def emergency_bypass(self) -> None:
        # Run bypass independently of an activation worker. Its controller path
        # never waits for filter computation; the GUI thread remains free.
        self._set_snapshot(RuntimeSnapshot(RuntimeStatus.STARTING, "Emergency bypass requested…"))
        self._start_worker("bypass", independent=True)

    def open_dashboard(self) -> None:
        self.dashboard.showNormal()
        self.dashboard.raise_()
        self.dashboard.activateWindow()

    def open_compact_panel(self) -> None:
        self.tray.open_panel()

    def request_exit(self) -> None:
        if self._exit_requested:
            return
        self._exit_requested = True
        self.tray.exit_action.setEnabled(False)
        self._set_snapshot(RuntimeSnapshot(RuntimeStatus.STARTING, "Shutting down and releasing mouse hooks…"))
        self._start_worker("close", independent=True)

    def _start_worker(self, action: str, *, independent: bool = False) -> None:
        if not independent and self._action_worker is not None and self._action_worker.isRunning():
            return
        worker = RuntimeActionWorker(self.runtime_controller, action, self)
        worker.completed.connect(self._on_worker_completed)
        worker.finished.connect(lambda worker=worker: self._release_worker(worker))
        self._workers.add(worker)
        if not independent:
            self._action_worker = worker
        if action == "activate":
            self._set_snapshot(RuntimeSnapshot(RuntimeStatus.STARTING))
        elif action == "deactivate":
            self._set_snapshot(RuntimeSnapshot(RuntimeStatus.STARTING, "Turning stabilization off…"))
        worker.start()

    def _on_worker_completed(self, result: RuntimeWorkerResult) -> None:
        self._set_snapshot(result.snapshot)
        self.logger.info(
            "Runtime action %s completed with status %s",
            result.action,
            result.snapshot.status.value,
        )
        if result.snapshot.detail:
            self.logger.warning("Runtime detail: %s", result.snapshot.detail)
        if result.action == "close":
            if result.snapshot.status == RuntimeStatus.OFF:
                self.tray.hide()
                self.close_logging()
                self.application.quit()
            else:
                # Stay available to the user if shutdown could not be confirmed.
                self._exit_requested = False
                self.tray.exit_action.setEnabled(True)

    def _release_worker(self, worker: RuntimeActionWorker) -> None:
        self._workers.discard(worker)
        if self._action_worker is worker:
            self._action_worker = None
        worker.deleteLater()

    def _set_snapshot(self, snapshot: RuntimeSnapshot) -> None:
        self.snapshotChanged.emit(snapshot)

    def _apply_snapshot(self, snapshot: RuntimeSnapshot) -> None:
        self._snapshot = snapshot
        self.tray.set_runtime_snapshot(snapshot)
        self.dashboard.set_runtime_snapshot(snapshot)


def create_application(
    argv: list[str] | None = None,
    *,
    runtime_factory=create_default_runtime,
    settings_store: SettingsStore | None = None,
) -> tuple[QApplication, DesktopApplication]:
    application = QApplication.instance() or QApplication(argv if argv is not None else sys.argv)
    application.setWindowIcon(QIcon(str(Path(__file__).resolve().parents[2] / "assets" / "tremorshield.svg")))
    desktop = DesktopApplication(
        application,
        runtime_factory=runtime_factory,
        settings_store=settings_store,
    )
    return application, desktop


def main(argv: list[str] | None = None) -> int:
    application, _desktop = create_application(argv)
    return application.exec()
