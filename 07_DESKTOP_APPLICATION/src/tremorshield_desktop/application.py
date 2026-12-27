"""Desktop application lifecycle and tray/dashboard coordination."""

from __future__ import annotations

import logging
import os
from dataclasses import replace
from pathlib import Path
import sys
from time import monotonic

from PySide6.QtCore import QObject, Signal, QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMessageBox, QSystemTrayIcon
from PySide6 import QtSvg  # noqa: F401  # Load Qt SVG support for the brand icon.

from . import __version__
from .runtime_controller import RuntimeController, RuntimeSnapshot, RuntimeStatus
from .runtime_factory import create_default_runtime
from .settings import AppSettings, SettingsStore, default_config_directory
from .services.model_config import MODEL_DEPLOYMENT_CONFIG
from .services.model_manager import ModelManager
from .services.local_model import LocalRFManager, local_rf_path
from .onboarding_widget import FirstLaunchDialog
from .theme import apply_application_theme
from .profiles_widget import ProfilesWidget
from .settings_widget import SettingsWidget
from .model_widget import ModelWidget
from .diagnostics_widget import DiagnosticsWidget
from .about_widget import AboutWidget
from .services.profiles import ProfileService, default_profile_store
from .startup import is_startup_registered, set_startup_registration
from .resources import resource_path
from .tray import SystemTrayController
from .widgets import DashboardWindow
from .workers import DesktopTaskResult, DesktopTaskWorker, RuntimeActionWorker, RuntimeWorkerResult


class DesktopApplication(QObject):
    """Own the Qt tray, dashboard and background runtime workers."""

    snapshotChanged = Signal(object)
    globalShortcutRequested = Signal(str)

    def __init__(
        self,
        application: QApplication,
        *,
        runtime_factory=None,
        settings_store: SettingsStore | None = None,
        startup_registration=set_startup_registration,
        shortcut_source_factory=None,
        developer_mode: bool | None = None,
    ):
        super().__init__(application)
        self.application = application
        self.developer_mode = (os.environ.get("TREMORSHIELD_DEV_DIAGNOSTICS") == "1"
                               if developer_mode is None else developer_mode)
        apply_application_theme(application)
        self.application.setApplicationName("TREMORSHIELD")
        self.application.setApplicationVersion(__version__)
        self.application.setQuitOnLastWindowClosed(False)

        config_dir = settings_store.path.parent if settings_store is not None else default_config_directory()
        self.settings_store = settings_store or SettingsStore(config_dir / "settings.json")
        self.settings: AppSettings = self.settings_store.load()
        self._is_first_launch = not self.settings.onboarding_completed
        if sys.platform == "win32" and getattr(sys, "frozen", False):
            try:
                self.settings = replace(self.settings, start_with_windows=is_startup_registered())
            except OSError:
                # Keep the last persisted preference visible if the registry is unavailable.
                pass
        self.startup_registration = startup_registration
        self.experimental_ml_enabled = False
        self._last_ml_context_status = None
        if runtime_factory is None:
            runtime_factory = lambda: create_default_runtime(self.settings,
                ml_manager=self.model_manager if self.experimental_ml_enabled else None)
        self.logger = logging.getLogger("tremorshield.desktop")
        self.logger.setLevel(logging.INFO)
        self.logger.propagate = False
        self._log_handler = self._configure_logging(config_dir)
        self.logger.addHandler(self._log_handler)

        self.profile_service: ProfileService | None = None

        def create_runtime_with_profile():
            runtime = runtime_factory()
            service = self.profile_service
            pending = None if service is None else service.pending_profile
            if pending is not None:
                pipeline = getattr(runtime, "pipeline", None)
                if pipeline is None:
                    raise RuntimeError("Runtime does not expose a pipeline for the pending calibration profile.")
                pipeline.apply_profile(pending)
            return runtime

        self.runtime_controller = RuntimeController(create_runtime_with_profile)
        # The unconfigured manager reads status only; construction creates no
        # directory, starts no worker, and never requests a model download.
        self.model_manager = (LocalRFManager() if MODEL_DEPLOYMENT_CONFIG is None and local_rf_path().is_file()
                              else ModelManager(MODEL_DEPLOYMENT_CONFIG))
        self._snapshot = self.runtime_controller.snapshot
        self._workers: set[RuntimeActionWorker] = set()
        self._action_worker: RuntimeActionWorker | None = None
        self._settings_worker: DesktopTaskWorker | None = None
        self._strength_save_pending = False
        self._exit_requested = False
        self.shortcut_source = None
        self._shortcut_error: str | None = None
        self._shortcut_target: bool | None = None
        self._shortcut_operation_active = False
        self._exit_after_install = False
        self.onboarding_dialog: FirstLaunchDialog | None = None
        self._last_runtime_diagnostic_at = 0.0
        self._last_runtime_diagnostic_signature = None
        self._runtime_health_timer = QTimer(self)
        self._runtime_health_timer.setInterval(200)
        self._runtime_health_timer.timeout.connect(self._refresh_runtime_health)

        self.dashboard = DashboardWindow()
        self.dashboard.minimize_to_tray = self.settings.minimize_to_tray
        self.dashboard.activateRequested.connect(self.activate)
        self.dashboard.deactivateRequested.connect(self.deactivate)
        self.dashboard.bypassRequested.connect(self.emergency_bypass)

        self.profile_service = ProfileService(
            default_profile_store(self.settings.profile_directory or config_dir / "profiles"),
            self.runtime_controller,
        )
        self.profiles_widget = ProfilesWidget(self.profile_service)
        self.settings_widget = SettingsWidget(self.settings, developer_mode=self.developer_mode)
        self.diagnostics_widget = DiagnosticsWidget(self.runtime_controller, self.model_manager)
        self.about_widget = AboutWidget()
        self.settings_widget.set_profiles_widget(self.profiles_widget)
        self.dashboard.set_strength_controls(self.settings_widget)
        self.dashboard.strengthSaveRequested.connect(self.save_strength)
        self.model_widget = ModelWidget(self.model_manager)
        self.model_widget.drivenRequested.connect(self.set_experimental_ml)
        self.model_widget.statusChanged.connect(lambda status: self.dashboard.set_ml_status(status))
        self.model_widget.idle.connect(self._finish_exit_after_install)
        self.model_widget.idle.connect(self._update_overview_diagnostics)
        self.dashboard.set_settings_widget(self.settings_widget)
        self.dashboard.set_model_widget(self.model_widget)
        self.dashboard.set_developer_mode(self.developer_mode)
        if self.developer_mode:
            self.dashboard.set_diagnostics_widget(self.diagnostics_widget)
        self.dashboard.set_about_widget(self.about_widget)
        self._update_model_status()
        self.dashboard.diagnosticsRequested.connect(self.open_diagnostics)
        self.settings_widget.saveRequested.connect(self.save_settings)

        self.tray = SystemTrayController(self)
        self.tray.diagnostics_action.setVisible(self.developer_mode)
        self.tray.activateRequested.connect(self.activate)
        self.tray.deactivateRequested.connect(self.deactivate)
        self.tray.bypassRequested.connect(self.emergency_bypass)
        self.tray.dashboardRequested.connect(self.open_dashboard)
        self.tray.settingsRequested.connect(self.open_settings)
        self.tray.diagnosticsRequested.connect(self.open_diagnostics)
        self.tray.aboutRequested.connect(self.open_about)
        self.tray.exitRequested.connect(self.request_exit)
        self.snapshotChanged.connect(self._apply_snapshot)
        self.globalShortcutRequested.connect(self._on_global_shortcut)
        self.application.aboutToQuit.connect(self._stop_global_shortcuts_after_quit)
        self._apply_snapshot(self._snapshot)
        self.tray.show()
        if shortcut_source_factory is not None:
            self._start_global_shortcuts(shortcut_source_factory)
        self.open_dashboard()
        if self._is_first_launch:
            self.onboarding_dialog = FirstLaunchDialog()
            onboarding_status = self.model_manager.snapshot.status.value
            if isinstance(self.model_manager, LocalRFManager) and self.model_manager.path.is_file():
                onboarding_status = "local_available"
            self.onboarding_dialog.set_model_status(
                onboarding_status,
                "Model setup is optional and available from the dashboard.",
            )
            self.onboarding_dialog.continueRequested.connect(self._complete_onboarding)
            self.onboarding_dialog.modelSetupRequested.connect(self._onboarding_model_setup)
            self.onboarding_dialog.show()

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

    def activate(self, *, from_shortcut: bool = False) -> bool:
        if self.experimental_ml_enabled and self.model_widget.observation_active:
            self.model_widget.stop_observation()
            self.model_widget.set_driven_status("Stopping observation. Start stabilization after it stops.")
            return False
        acknowledge_output_recovery = False
        if self.runtime_controller.snapshot.recovery_required:
            answer = QMessageBox.question(
                self.dashboard,
                "Acknowledge mouse output recovery?",
                "TREMORSHIELD stopped filtering after an output fault. Check that the mouse responds normally and no button is stuck, then explicitly acknowledge and retry. The runtime will refuse if button state is still uncertain.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                if from_shortcut:
                    self.tray.tray_icon.showMessage(
                        "Recovery still required",
                        "Stabilization remains off until recovery is acknowledged.",
                    )
                return False
            acknowledge_output_recovery = True
        return self._start_worker(
            "activate",
            acknowledge_output_recovery=acknowledge_output_recovery,
            shortcut_notification=from_shortcut,
            shortcut_target=True if from_shortcut else None,
        )

    def set_experimental_ml(self, enabled):
        self.experimental_ml_enabled = bool(enabled)
        runtime = self.runtime_controller.runtime
        if not enabled:
            disable = getattr(runtime, "disable_ml_context", None)
            if callable(disable):
                disable()
        elif self.model_widget.observation_active:
            self.model_widget.stop_observation()
        self._update_overview_diagnostics()

    def deactivate(self, *, from_shortcut: bool = False) -> bool:
        if from_shortcut:
            self._set_snapshot(RuntimeSnapshot(RuntimeStatus.STARTING, "Turning stabilization off…"))
        return self._start_worker(
            "deactivate",
            independent=from_shortcut,
            shortcut_notification=from_shortcut,
            shortcut_target=False if from_shortcut else None,
        )

    def emergency_bypass(self) -> None:
        # Run bypass independently of an activation worker. Its controller path
        # never waits for filter computation; the GUI thread remains free.
        self._set_snapshot(RuntimeSnapshot(RuntimeStatus.STARTING, "Emergency bypass requested…"))
        self._start_worker("bypass", independent=True)

    def open_dashboard(self) -> None:
        self.dashboard.showNormal()
        self.dashboard.raise_()
        self.dashboard.activateWindow()

    def _complete_onboarding(self) -> None:
        if self.onboarding_dialog is None:
            return
        completed = replace(self.settings, onboarding_completed=True)
        try:
            self.settings_store.save(completed)
        except Exception as exc:
            self.onboarding_dialog.set_save_error(f"Setup could not be saved: {type(exc).__name__}: {exc}")
            return
        self.settings = completed
        self.settings_widget.set_settings(completed)
        dialog = self.onboarding_dialog
        self.onboarding_dialog = None
        dialog.accept()
        dialog.deleteLater()
        self.open_dashboard()

    def _update_model_status(self) -> None:
        snapshot = self.model_manager.snapshot
        status = snapshot.status.value
        if status == "not_configured":
            message = "ML context detection is not active. Motion-feature context fallback remains in use."
        elif status == "not_available":
            message = "No verified model is installed. The current motion-feature fallback remains available."
        elif snapshot.error:
            message = snapshot.error
        else:
            message = "ML model lifecycle status is reported by the model manager."
        self.dashboard.set_ml_status("local_available" if isinstance(self.model_manager, LocalRFManager)
                                     and status == "not_available" and self.model_manager.path.is_file() else status)
        if self.onboarding_dialog is not None:
            self.onboarding_dialog.set_model_status(
                status,
                "Model setup is optional and available from the dashboard."
                if status == "not_configured"
                else message,
            )

    def open_compact_panel(self) -> None:
        self.tray.open_panel()


    def _onboarding_model_setup(self):
        self._complete_onboarding()
        if self.onboarding_dialog is None:
            self.open_model()

    def open_model(self):
        self.open_dashboard()
        self.dashboard.open_model()

    def open_profiles(self):
        self.open_settings()
        self.settings_widget.show_profiles(self.profiles_widget)

    def open_settings(self) -> None:
        self.open_dashboard()
        self.dashboard.open_settings()

    def open_diagnostics(self) -> None:
        if not self.developer_mode:
            return
        self.open_dashboard()
        self.dashboard.open_diagnostics()
        self.diagnostics_widget.refresh()

    def open_about(self) -> None:
        self.open_dashboard()
        self.dashboard.open_about()

    def save_strength(self, value: int) -> None:
        if self._settings_worker is not None and self._settings_worker.isRunning():
            self.dashboard.strength_feedback.setText("Settings are being saved. Try again shortly.")
            return
        self._strength_save_pending = True
        self.save_settings(replace(self.settings, filter_strength=value))

    def save_settings(self, settings: AppSettings) -> None:
        if self._settings_worker is not None and self._settings_worker.isRunning():
            return
        worker = DesktopTaskWorker("save_settings", lambda: self._persist_settings(settings), self)
        self._settings_worker = worker
        worker.completed.connect(self._on_settings_saved)
        worker.finished.connect(lambda worker=worker: self._release_settings_worker(worker))
        worker.start()

    def _persist_settings(self, settings: AppSettings) -> AppSettings:
        previous = self.settings
        startup_changed = settings.start_with_windows != previous.start_with_windows
        if startup_changed:
            self.startup_registration(settings.start_with_windows)
        try:
            self.settings_store.save(settings)
        except Exception as save_error:
            if startup_changed:
                try:
                    self.startup_registration(previous.start_with_windows)
                except Exception as rollback_error:
                    raise RuntimeError(
                        f"Settings write failed ({save_error}); Windows startup rollback failed ({rollback_error})."
                    ) from save_error
            raise
        return settings

    def _on_settings_saved(self, result: DesktopTaskResult) -> None:
        if result.error:
            if self._strength_save_pending:
                self._strength_save_pending = False
                self.dashboard.strength_feedback.setText("Smoothing was not saved: " + result.error)
                self.dashboard.strength_feedback.show()
            else:
                self.settings_widget.save_completed(self.settings, result.error)
            self.logger.error("Settings save failed: %s", result.error)
            return
        self.settings = result.value
        if self._strength_save_pending:
            self._strength_save_pending = False
            self.settings_widget._settings = self.settings
            self.dashboard._update_strength_pending()
            self.dashboard.strength_feedback.setText("Smoothing saved for the next stabilization session.")
            self.dashboard.strength_feedback.show()
        else:
            self.settings_widget.save_completed(self.settings)
            self.dashboard._update_strength_pending()
        self.dashboard.minimize_to_tray = self.settings.minimize_to_tray
        self.logger.setLevel(getattr(logging, self.settings.log_level))
        config_directory = self.settings_store.path.parent
        profile_directory = self.settings.profile_directory or str(config_directory / "profiles")
        self.profile_service.profile_store.directory = Path(profile_directory)
        self.profiles_widget.refresh()

    def _release_settings_worker(self, worker: DesktopTaskWorker) -> None:
        if self._settings_worker is worker:
            self._settings_worker = None
        worker.deleteLater()
        self._finish_shutdown_if_idle()

    def _finish_exit_after_install(self):
        if self._exit_after_install:
            self._exit_after_install = False
            self.request_exit()

    def request_exit(self) -> None:
        if self._exit_requested:
            return
        if self.model_widget.observation_active:
            self._exit_after_install = True
            self.model_widget.stop_observation()
            return
        if self.model_widget.worker is not None:
            self._exit_after_install = True
            self.model_widget.cancel_install()
            return
        self._exit_requested = True
        if not self._stop_global_shortcuts():
            self._exit_requested = False
            return
        self.tray.exit_action.setEnabled(False)
        self._set_snapshot(RuntimeSnapshot(RuntimeStatus.STARTING, "Shutting down and releasing mouse hooks…"))
        self._start_worker("close", independent=True)

    def _start_worker(
        self,
        action: str,
        *,
        independent: bool = False,
        acknowledge_output_recovery: bool = False,
        shortcut_notification: bool = False,
        shortcut_target: bool | None = None,
    ) -> bool:
        if not independent and self._action_worker is not None and self._action_worker.isRunning():
            return False
        worker = RuntimeActionWorker(
            self.runtime_controller,
            action,
            self,
            acknowledge_output_recovery=acknowledge_output_recovery,
        )
        worker.completed.connect(
            lambda result, notify=shortcut_notification: self._on_worker_completed(
                result,
                notify_shortcut=notify,
                shortcut_target=shortcut_target,
            )
        )
        worker.finished.connect(lambda worker=worker: self._release_worker(worker))
        self._workers.add(worker)
        if not independent:
            self._action_worker = worker
        if action == "activate":
            self._set_snapshot(RuntimeSnapshot(RuntimeStatus.STARTING))
        elif action == "deactivate":
            self._set_snapshot(RuntimeSnapshot(RuntimeStatus.STARTING, "Turning stabilization off…"))
        worker.start()
        return True

    def _on_worker_completed(
        self,
        result: RuntimeWorkerResult,
        *,
        notify_shortcut: bool = False,
        shortcut_target: bool | None = None,
    ) -> None:
        self._set_snapshot(result.snapshot)
        self.logger.info(
            "Runtime action %s completed with status %s",
            result.action,
            result.snapshot.status.value,
        )
        if result.snapshot.detail:
            self.logger.warning("Runtime detail: %s", result.snapshot.detail)
        if notify_shortcut:
            self._finish_shortcut_action(result.snapshot, shortcut_target)
        elif self._shortcut_target is not None:
            self._process_shortcut_target()
        if result.action == "close":
            if result.snapshot.status == RuntimeStatus.OFF:
                self.tray.hide()
            else:
                # Stay available to the user if shutdown could not be confirmed.
                self._exit_requested = False
                self.tray.exit_action.setEnabled(True)

    def _start_global_shortcuts(self, factory) -> None:
        try:
            source = factory(self.globalShortcutRequested.emit)
            if source is None:
                return
            self.shortcut_source = source
            source.start()
        except Exception as exc:
            self._shortcut_error = f"{type(exc).__name__}: {exc}"
            cleanup_error = None
            if self.shortcut_source is not None:
                try:
                    self.shortcut_source.stop()
                except Exception as error:
                    cleanup_error = error
                else:
                    self.shortcut_source = None
            if cleanup_error is not None:
                self._shortcut_error += f"; hook cleanup failed: {type(cleanup_error).__name__}: {cleanup_error}"
            self.logger.error("Global keyboard shortcuts unavailable: %s", self._shortcut_error)
            self.tray.tray_icon.showMessage(
                "Global shortcuts unavailable",
                (
                    "Ctrl+Alt+S and Ctrl+Alt+D could not be registered. Hook cleanup also failed; "
                    "see the application log."
                    if cleanup_error is not None
                    else "Ctrl+Alt+S and Ctrl+Alt+D could not be registered. See the application log."
                ),
                QSystemTrayIcon.MessageIcon.Warning,
                5000,
            )

    def _stop_global_shortcuts(self) -> bool:
        source = self.shortcut_source
        if source is None:
            return True
        try:
            source.stop()
        except Exception as exc:
            self._shortcut_error = f"{type(exc).__name__}: {exc}"
            self.logger.error("Global keyboard shortcut hook could not be removed: %s", self._shortcut_error)
            self.tray.tray_icon.showMessage(
                "Shortcut hook still active",
                "TREMORSHIELD could not confirm shortcut hook removal. Application exit was canceled.",
                QSystemTrayIcon.MessageIcon.Critical,
                5000,
            )
            return False
        self.shortcut_source = None
        return True

    def _stop_global_shortcuts_after_quit(self) -> None:
        self.logger.info("QApplication aboutToQuit reached")
        self._stop_global_shortcuts()
        self.close_logging()

    def _on_global_shortcut(self, action: str) -> None:
        if self._exit_requested:
            return
        if action not in {"activate", "deactivate"}:
            self.logger.warning("Ignoring unknown global keyboard action: %s", action)
            return
        self._shortcut_target = action == "activate"
        self._process_shortcut_target()

    def _process_shortcut_target(self) -> None:
        target = self._shortcut_target
        if target is None or self._shortcut_operation_active or self._exit_requested:
            return
        status = self._snapshot.status
        if any(worker.isRunning() for worker in self._workers):
            # Keep the latest requested state; completion will drain it.
            return
        if (target and status == RuntimeStatus.ON) or (not target and status == RuntimeStatus.OFF):
            self._shortcut_target = None
            self._notify_shortcut_result(self._snapshot, already=True)
            return

        self._shortcut_operation_active = True
        started = (
            self.activate(from_shortcut=True)
            if target
            else self.deactivate(from_shortcut=True)
        )
        if not started:
            self._shortcut_operation_active = False
            if target == self._shortcut_target:
                self._shortcut_target = None
            else:
                self._process_shortcut_target()

    def _finish_shortcut_action(self, snapshot: RuntimeSnapshot, target: bool | None) -> None:
        self._shortcut_operation_active = False
        if target is not None and target == self._shortcut_target:
            self._shortcut_target = None
        self._notify_shortcut_result(snapshot)
        self._process_shortcut_target()

    def _notify_shortcut_result(self, snapshot: RuntimeSnapshot, *, already: bool = False) -> None:
        if snapshot.recovery_required:
            title = "Recovery required"
            message = "Check mouse and button state before acknowledging and retrying."
        elif snapshot.status == RuntimeStatus.ON:
            title = "Stabilization already ON" if already else "Stabilization ON"
            message = "Context-aware cursor stabilization is active."
        elif snapshot.status == RuntimeStatus.OFF:
            title = "Stabilization already OFF" if already else "Stabilization OFF"
            message = "Raw cursor input is passing through."
        elif snapshot.status == RuntimeStatus.BYPASS:
            title, message = "Filtering bypassed", "Raw cursor input is passing through."
        else:
            title = "Stabilization error"
            message = snapshot.detail or "The runtime could not confirm the requested state."
        self.tray.tray_icon.showMessage(
            title,
            message,
            QSystemTrayIcon.MessageIcon.Information,
            3000,
        )

    def _release_worker(self, worker: RuntimeActionWorker) -> None:
        self._workers.discard(worker)
        if self._action_worker is worker:
            self._action_worker = None
        worker.deleteLater()
        self.logger.info(
            "Runtime worker finished: action=%s, remaining=%d",
            worker.action,
            len(self._workers),
        )
        if self._shortcut_target is not None:
            self._process_shortcut_target()
        self._finish_shutdown_if_idle()

    def _finish_shutdown_if_idle(self) -> None:
        """Exit only after confirmed runtime shutdown and every Qt worker finishes."""
        settings_worker_running = (
            self._settings_worker is not None and self._settings_worker.isRunning()
        )
        if (
            self._exit_requested
            and self._snapshot.status == RuntimeStatus.OFF
            and not self._workers
            and not settings_worker_running
        ):
            self.logger.info("All application workers finished; exiting Qt event loop")
            self.tray.hide()
            self.dashboard.hide()
            if self.onboarding_dialog is not None:
                self.onboarding_dialog.hide()
            # Top-level windows intentionally ignore close events to minimize
            # to tray or keep onboarding explicit. Exit only after cleanup is
            # confirmed, and don't ask those windows to close again.
            self.application.exit(0)

    def _set_snapshot(self, snapshot: RuntimeSnapshot) -> None:
        self.snapshotChanged.emit(snapshot)

    def _refresh_runtime_health(self) -> None:
        snapshot = self.runtime_controller.refresh_health()
        self._update_overview_diagnostics()
        if snapshot != self._snapshot:
            self._set_snapshot(snapshot)
        self._log_runtime_diagnostics(snapshot)

    def _update_overview_diagnostics(self) -> None:
        runtime = self.runtime_controller.runtime
        diagnostics = None
        pipeline = None
        if runtime is not None:
            reader = getattr(runtime, "diagnostics", None)
            try:
                diagnostics = reader() if callable(reader) else None
                pipeline = getattr(runtime, "pipeline", None)
                self.dashboard.set_runtime_pipeline(pipeline)
            except Exception:
                diagnostics = None
        self.dashboard.set_runtime_diagnostics(diagnostics)
        source = getattr(pipeline, "last_context_source", "fallback")
        context_source = "motion-feature fallback" if source == "fallback" else source
        model_status = self.model_manager.snapshot.status.value
        if isinstance(self.model_manager, LocalRFManager) and model_status == "not_available" and self.model_manager.path.is_file():
            model_status = "local_available"
        self.dashboard.set_ml_status(model_status, context_source)
        bridge = getattr(runtime, "bridge", None) if runtime is not None else None
        if not self.experimental_ml_enabled:
            detail = "ML assistance disabled. Fallback stabilization is available."
        elif bridge is None:
            detail = ("Experimental ML selected. Start stabilization to apply." if runtime is None
                      else "Experimental ML selected. Restart stabilization to apply.")
        else:
            status = bridge.status
            decision = getattr(pipeline, "last_context_decision", None)
            active = decision[3] if decision else None
            if status.state == "disabled":
                detail = "Experimental ML selected. Restart stabilization to apply."
            elif status.state == "failed":
                detail = f"ML runtime failed. Fallback active. {status.error}"
            elif status.source == "inactivity":
                detail = "Inactivity Idle available. No model confidence."
            elif status.source == "ml":
                score = f"{status.confidence:.1%}" if status.confidence is not None else "unavailable"
                detail = (f"Experimental ML {'active' if active else 'awaiting confirmation'}"
                          f" · {active or 'fallback'} · Confidence {score}")
            else:
                detail = f"ML {status.state}. Fallback stabilization active."
        self.model_widget.set_driven_status(detail)
        decision = getattr(pipeline, "last_context_decision", None)
        signature = (self.experimental_ml_enabled, getattr(bridge.status, "state", None) if bridge else None,
                     decision[:2] + (decision[3],) if decision else None)
        if signature != self._last_ml_context_status:
            self._last_ml_context_status = signature
            self.logger.info("ML context enabled=%s state=%s policy=%s",
                self.experimental_ml_enabled, getattr(bridge.status, "state", None) if bridge else "disabled",
                decision)

    def _log_runtime_diagnostics(self, snapshot: RuntimeSnapshot, *, force: bool = False) -> None:
        """Log coarse runtime health without recording mouse coordinates/events."""
        runtime = self.runtime_controller.runtime
        if runtime is None:
            return
        reader = getattr(runtime, "diagnostics", None)
        if not callable(reader):
            return
        try:
            diagnostics = reader()
        except Exception as exc:
            signature = (snapshot.status.value, "diagnostics_error", type(exc).__name__)
            if force or signature != self._last_runtime_diagnostic_signature:
                self.logger.error("Runtime diagnostics read failed (%s).", type(exc).__name__)
                self._last_runtime_diagnostic_signature = signature
            return

        pipeline = getattr(runtime, "pipeline", None)
        adaptation = None
        context_status = None
        try:
            adaptation = getattr(pipeline, "adaptation_snapshot", None)
            if callable(adaptation):
                adaptation = adaptation()
            context_status = getattr(pipeline, "last_context_status", None)
        except Exception as exc:
            self.logger.warning("Filter diagnostics unavailable (%s).", type(exc).__name__)

        signature = (
            snapshot.status.value,
            getattr(diagnostics, "bypass_reason", None),
            getattr(diagnostics, "output_failure_count", 0),
            getattr(diagnostics, "worker_alive", None),
            getattr(diagnostics, "input_alive", None),
            getattr(diagnostics, "enabled", None),
        )
        now = monotonic()
        changed = signature != self._last_runtime_diagnostic_signature
        periodic = snapshot.status == RuntimeStatus.ON and now - self._last_runtime_diagnostic_at >= 5.0
        if not (force or changed or periodic):
            return

        values = {
            "status": snapshot.status.value.upper(),
            "started": getattr(diagnostics, "started", None),
            "enabled": getattr(diagnostics, "enabled", None),
            "worker_alive": getattr(diagnostics, "worker_alive", None),
            "input_alive": getattr(diagnostics, "input_alive", None),
            "bypass_reason": getattr(diagnostics, "bypass_reason", None),
            "queue_depth": getattr(diagnostics, "queue_depth", None),
            "queue_capacity": getattr(diagnostics, "queue_capacity", None),
            "overflows": getattr(diagnostics, "overflow_count", None),
            "dropped_moves": getattr(diagnostics, "dropped_movement_count", None),
            "stale_samples": getattr(diagnostics, "stale_sample_count", None),
            "processing_delays": getattr(diagnostics, "processing_delay_count", None),
            "output_failures": getattr(diagnostics, "output_failure_count", None),
            "coordinate_fallbacks": getattr(diagnostics, "coordinate_fallback_count", None),
            "direction_guards": getattr(diagnostics, "direction_guard_count", None),
            "invalid_raw_positions": getattr(diagnostics, "invalid_raw_count", None),
            "output_faulted": getattr(diagnostics, "output_faulted", None),
            "last_output_error": getattr(diagnostics, "last_output_error", None),
            "context_status": context_status,
            "adaptive_factor": getattr(adaptation, "adaptive_factor", None),
            "innovation_norm_px": getattr(adaptation, "innovation_norm_px", None),
            "measurement_sigma_px": getattr(adaptation, "measurement_sigma_px", None),
            "q_scale": getattr(adaptation, "q_scale", None),
        }
        message = "Runtime health: %s" % " ".join(f"{key}={value}" for key, value in values.items())
        if getattr(diagnostics, "output_faulted", False):
            self.logger.error("%s", message)
        elif snapshot.status in (RuntimeStatus.BYPASS, RuntimeStatus.ERROR):
            self.logger.warning("%s detail=%s", message, snapshot.detail or "unavailable")
        elif changed:
            self.logger.info("Runtime health transition: %s", message)
        else:
            self.logger.info("%s", message)
        self._last_runtime_diagnostic_at = now
        self._last_runtime_diagnostic_signature = signature

    def _apply_snapshot(self, snapshot: RuntimeSnapshot) -> None:
        previous = self._snapshot
        self._snapshot = snapshot
        if snapshot.status == RuntimeStatus.ON:
            self._runtime_health_timer.start()
        else:
            self._runtime_health_timer.stop()
        self.tray.set_runtime_snapshot(snapshot)
        self.dashboard.set_runtime_snapshot(snapshot)
        self._update_overview_diagnostics()
        if snapshot != previous:
            self._log_runtime_diagnostics(snapshot, force=True)
        if (
            snapshot.status == RuntimeStatus.ERROR
            and previous.status != RuntimeStatus.ERROR
            and self.settings.notifications_enabled
        ):
            self.tray.tray_icon.showMessage(
                "TREMORSHIELD runtime error",
                snapshot.detail or "The runtime reported an error.",
            )


def create_application(
    argv: list[str] | None = None,
    *,
    runtime_factory=None,
    settings_store: SettingsStore | None = None,
    shortcut_source_factory=None,
) -> tuple[QApplication, DesktopApplication]:
    application = QApplication.instance() or QApplication(argv if argv is not None else sys.argv)
    application.setWindowIcon(QIcon(str(resource_path("assets/tremorshield.svg"))))
    if shortcut_source_factory is None and sys.platform == "win32":
        def shortcut_source_factory(callback):
            from tremorshield_filter.windows_io.win32 import Win32GlobalKeyboardShortcutSource

            return Win32GlobalKeyboardShortcutSource(callback)

    desktop = DesktopApplication(
        application,
        runtime_factory=runtime_factory,
        settings_store=settings_store,
        shortcut_source_factory=shortcut_source_factory,
    )
    return application, desktop


def main(argv: list[str] | None = None) -> int:
    application_argv = sys.argv if argv is None else argv
    smoke_test = len(application_argv) > 1 and application_argv[1] == "--packaging-smoke-test"
    if smoke_test:
        application_argv = [application_argv[0]]
    application, desktop = create_application(
        application_argv,
        shortcut_source_factory=(lambda _callback: None) if smoke_test else None,
    )
    if smoke_test:
        def verify_packaged_startup() -> None:
            safe_start = (
                desktop.runtime_controller.snapshot.status == RuntimeStatus.OFF
                and desktop.runtime_controller.runtime is None
            )
            if safe_start:
                desktop.request_exit()
            else:
                desktop.tray.hide()
                desktop.close_logging()
                application.exit(11)

        # Run the smoke check after QApplication.exec() starts dispatching events.
        QTimer.singleShot(100, verify_packaged_startup)
    return application.exec()
