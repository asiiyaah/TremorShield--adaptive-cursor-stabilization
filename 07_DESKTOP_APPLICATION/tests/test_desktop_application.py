from __future__ import annotations

import os
from pathlib import Path
import sys
import tempfile
from threading import Event
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

DESKTOP_SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(DESKTOP_SRC))

from PySide6.QtWidgets import QApplication  # noqa: E402
from tremorshield_desktop.application import DesktopApplication, create_application  # noqa: E402
from tremorshield_desktop.runtime_controller import RuntimeSnapshot, RuntimeStatus  # noqa: E402
from tremorshield_desktop.settings import SettingsStore  # noqa: E402
from tremorshield_desktop.tray import make_status_icon  # noqa: E402


class FakeRuntime:
    def __init__(self, *, fail_enable=False, fail_stop=False, block_start=False):
        self.fail_enable = fail_enable
        self.fail_stop = fail_stop
        self.block_start = block_start
        self.started = Event()
        self.release = Event()
        self.calls = []
        self.enabled = False

    def start(self):
        self.calls.append("start")
        self.started.set()
        if self.block_start:
            self.release.wait(timeout=3.0)

    def enable(self, *, acknowledge_output_recovery=False):
        self.calls.append("enable")
        if self.fail_enable:
            raise RuntimeError("mock activation failure")
        self.enabled = True

    def emergency_bypass(self, reason="emergency_bypass"):
        self.calls.append(("bypass", reason))
        self.enabled = False

    def disable(self):
        self.calls.append("disable")
        self.enabled = False

    def stop(self, timeout_s=2.0):
        self.calls.append("stop")
        if self.fail_stop:
            raise RuntimeError("mock shutdown failure")
        self.enabled = False
        return True


class FakeGlobalShortcutSource:
    def __init__(self, callback, *, fail_start=False, fail_stop=False):
        self.callback = callback
        self.fail_start = fail_start
        self.fail_stop = fail_stop
        self.started = False
        self.stopped = False
        self.stop_calls = 0

    def start(self):
        if self.fail_start:
            raise OSError("mock global keyboard hook registration failed")
        self.started = True

    def stop(self):
        self.stop_calls += 1
        if self.fail_stop:
            self.fail_stop = False
            raise OSError("mock global keyboard hook cleanup failed")
        self.stopped = True

    def emit(self, action, *, foreground_app="another application"):
        # Low-level keyboard hooks do not scope shortcuts to a foreground app.
        self.last_foreground_app = foreground_app
        self.callback(action)


class DesktopApplicationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt_app = QApplication.instance() or QApplication(["tremorshield-tests"])
        cls.qt_app.setQuitOnLastWindowClosed(False)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.runtime = FakeRuntime()
        self.factory_calls = 0
        self.shortcut_sources = []

        def shortcut_source_factory(callback):
            source = FakeGlobalShortcutSource(callback)
            self.shortcut_sources.append(source)
            return source

        def factory():
            self.factory_calls += 1
            return self.runtime

        self.desktop = DesktopApplication(
            self.qt_app,
            runtime_factory=factory,
            settings_store=SettingsStore(Path(self.temp.name) / "settings.json"),
            shortcut_source_factory=shortcut_source_factory,
        )
        self.addCleanup(self._dispose_desktop)

    def _dispose_desktop(self):
        self.desktop._runtime_health_timer.stop()
        self.desktop._stop_global_shortcuts()
        self.desktop.tray.hide()
        self.desktop.dashboard.hide()
        for worker in tuple(self.desktop._workers):
            worker.wait(1500)
        self.desktop.close_logging()
        self.qt_app.processEvents()

    def _wait_for(self, predicate, timeout=2.5):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            self.qt_app.processEvents()
            if predicate():
                return True
            time.sleep(0.005)
        self.qt_app.processEvents()
        return predicate()

    def test_tray_startup_is_off_and_does_not_construct_runtime(self):
        self.assertEqual(self.desktop.runtime_controller.snapshot.status, RuntimeStatus.OFF)
        self.assertEqual(self.factory_calls, 0)
        self.assertTrue(self.desktop.tray.tray_icon.isVisible())
        self.assertIn("OFF", self.desktop.tray.tray_icon.toolTip())
        self.assertTrue(all(not make_status_icon(state).isNull() for state in RuntimeStatus))
        self.assertTrue(self.shortcut_sources[0].started)

    def test_global_toggle_shortcut_works_with_other_app_focused_and_syncs_state(self):
        source = self.shortcut_sources[0]
        with patch.object(self.desktop.tray.tray_icon, "showMessage") as notify:
            source.emit("toggle", foreground_app="Calculator")
            self.assertTrue(self._wait_for(lambda: self.desktop._snapshot.status == RuntimeStatus.ON))
            self.assertEqual(self.factory_calls, 1)
            self.assertEqual(self.desktop.dashboard.status_value.text(), "ON")
            self.assertIn("ON", self.desktop.tray.tray_icon.toolTip())
            self.assertIn("Stabilization ON", notify.call_args.args[0])

            source.emit("toggle", foreground_app="Microsoft Word")
            self.assertTrue(self._wait_for(lambda: self.desktop._snapshot.status == RuntimeStatus.OFF))
            self.assertEqual(self.desktop.dashboard.status_value.text(), "OFF")
            self.assertIn("OFF", self.desktop.tray.tray_icon.toolTip())
            self.assertIn("Stabilization OFF", notify.call_args.args[0])

    def test_global_emergency_bypass_is_distinct_and_notifies(self):
        source = self.shortcut_sources[0]
        source.emit("toggle")
        self.assertTrue(self._wait_for(lambda: self.desktop._snapshot.status == RuntimeStatus.ON))

        with patch.object(self.desktop.tray.tray_icon, "showMessage") as notify:
            source.emit("bypass", foreground_app="File Explorer")
            self.assertTrue(self._wait_for(lambda: self.desktop._snapshot.status == RuntimeStatus.BYPASS))
            self.assertFalse(self.runtime.enabled)
            self.assertEqual(self.desktop.dashboard.status_value.text(), "BYPASS")
            self.assertIn("BYPASS", self.desktop.tray.tray_icon.toolTip())
            self.assertIn("Emergency bypass active", notify.call_args.args[0])

    def test_repeated_toggle_requests_do_not_create_duplicate_runtimes_and_bypass_wins(self):
        self.runtime.block_start = True
        source = self.shortcut_sources[0]
        source.emit("toggle")
        self.assertTrue(self.runtime.started.wait(0.5))
        source.emit("toggle")  # A second action during STARTING is ignored.
        source.emit("bypass")  # Emergency bypass remains available during startup.
        self.assertTrue(self._wait_for(lambda: any(call == ("bypass", "emergency_bypass") for call in self.runtime.calls)))
        self.assertEqual(self.factory_calls, 1)
        self.runtime.release.set()
        self.assertTrue(self._wait_for(lambda: self.desktop._snapshot.status == RuntimeStatus.BYPASS))

    def test_shortcut_hook_registration_failure_is_reported_without_starting_runtime(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        source = FakeGlobalShortcutSource(lambda _action: None, fail_start=True)
        with patch.object(self.qt_app, "quit"):
            desktop = DesktopApplication(
                self.qt_app,
                runtime_factory=lambda: self.fail("runtime should stay uninitialized"),
                settings_store=SettingsStore(Path(temp.name) / "settings.json"),
                shortcut_source_factory=lambda _callback: source,
            )
        self.addCleanup(lambda: (desktop.tray.hide(), desktop.close_logging()))
        self.assertIsNone(desktop.shortcut_source)
        self.assertIn("hook registration failed", desktop._shortcut_error)
        self.assertEqual(desktop.runtime_controller.snapshot.status, RuntimeStatus.OFF)

    def test_shortcut_registration_and_cleanup_failures_remain_visible_and_retryable(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        source = FakeGlobalShortcutSource(
            lambda _action: None,
            fail_start=True,
            fail_stop=True,
        )
        desktop = DesktopApplication(
            self.qt_app,
            runtime_factory=lambda: self.fail("runtime should stay uninitialized"),
            settings_store=SettingsStore(Path(temp.name) / "settings.json"),
            shortcut_source_factory=lambda _callback: source,
        )
        self.addCleanup(lambda: (desktop.tray.hide(), desktop.close_logging()))

        self.assertIs(desktop.shortcut_source, source)
        self.assertIn("hook cleanup failed", desktop._shortcut_error)
        self.assertEqual(desktop.runtime_controller.snapshot.status, RuntimeStatus.OFF)
        self.assertTrue(desktop._stop_global_shortcuts())
        self.assertIsNone(desktop.shortcut_source)

    def test_shortcut_hook_is_unregistered_before_application_exit(self):
        source = self.shortcut_sources[0]
        self.desktop.request_exit()
        self.assertTrue(source.stopped)
        self.assertIsNone(self.desktop.shortcut_source)

    def test_shortcut_shutdown_failure_reports_error_and_keeps_dashboard_available(self):
        source = self.shortcut_sources[0]
        source.emit("toggle")
        self.assertTrue(self._wait_for(lambda: self.desktop._snapshot.status == RuntimeStatus.ON))
        self.runtime.fail_stop = True

        with patch.object(self.desktop.tray.tray_icon, "showMessage") as notify:
            source.emit("toggle")
            self.assertTrue(self._wait_for(lambda: self.desktop._snapshot.status == RuntimeStatus.ERROR))

        self.assertFalse(self.desktop._exit_requested)
        self.assertEqual(self.desktop.dashboard.status_value.text(), "ERROR")
        self.assertIn("Stabilization error", notify.call_args.args[0])

    def test_failed_shortcut_hook_cleanup_cancels_application_exit(self):
        source = self.shortcut_sources[0]
        source.fail_stop = True

        with patch.object(self.desktop.tray.tray_icon, "showMessage") as notify:
            self.desktop.request_exit()

        self.assertTrue(self.desktop._exit_requested is False)
        self.assertIs(self.desktop.shortcut_source, source)
        self.assertTrue(self.desktop.tray.exit_action.isEnabled())
        self.assertIn("Shortcut hook still active", notify.call_args.args[0])

    def test_overview_shows_compact_actual_health_indicators(self):
        self.runtime.enabled = True
        self.runtime.diagnostics = lambda: SimpleNamespace(
            started=True,
            input_alive=True,
            enabled=self.runtime.enabled,
            worker_alive=True,
            bypass_reason=None,
        )
        self.runtime.pipeline = SimpleNamespace(last_context_status="missing")
        self.desktop.runtime_controller._runtime = self.runtime
        self.desktop.dashboard.set_runtime_snapshot(RuntimeSnapshot(RuntimeStatus.ON))

        self.desktop._refresh_runtime_health()

        self.assertEqual(self.desktop.dashboard.mouse_input_value.text(), "Ready")
        self.assertEqual(self.desktop.dashboard.kalman_value.text(), "Active")
        self.assertEqual(self.desktop.dashboard.context_value.text(), "Fallback")

        self.runtime.enabled = False
        self.desktop._apply_snapshot(RuntimeSnapshot(RuntimeStatus.OFF))
        self.assertEqual(self.desktop.dashboard.kalman_value.text(), "Off")
        self.assertEqual(self.desktop.dashboard.context_value.text(), "Off")

    def test_overview_distinguishes_off_on_error_and_recovery_required(self):
        dashboard = self.desktop.dashboard

        self.assertEqual(dashboard.status_value.text(), "OFF")
        self.assertEqual(dashboard.status_detail.text(), "Cursor input passes through unchanged.")
        self.assertEqual(dashboard.status_card.property("runtimeState"), "off")
        dashboard.set_runtime_diagnostics(None)
        self.assertEqual(dashboard.mouse_input_value.text(), "Off")
        self.assertEqual(dashboard.kalman_value.text(), "Off")

        dashboard.set_runtime_snapshot(RuntimeSnapshot(RuntimeStatus.ON))
        self.assertEqual(dashboard.status_value.text(), "ON")
        self.assertEqual(dashboard.status_card.property("runtimeState"), "on")
        self.assertEqual(dashboard.toggle_button.text(), "Turn stabilization OFF")
        dashboard.set_runtime_diagnostics(None)
        self.assertEqual(dashboard.kalman_value.text(), "Unavailable")

        dashboard.set_runtime_snapshot(RuntimeSnapshot(RuntimeStatus.ERROR, "detailed internal error"))
        self.assertEqual(dashboard.status_value.text(), "ERROR")
        self.assertEqual(dashboard.status_card.property("runtimeState"), "error")
        self.assertIn("See Diagnostics", dashboard.status_detail.text())

        dashboard.set_runtime_snapshot(RuntimeSnapshot(RuntimeStatus.ERROR, "output recovery", True))
        self.assertEqual(dashboard.status_value.text(), "RECOVERY REQUIRED")
        self.assertEqual(dashboard.status_card.property("runtimeState"), "recovery")
        self.assertEqual(dashboard.toggle_button.text(), "Acknowledge recovery & retry")
        dashboard.set_runtime_diagnostics(None)
        self.assertEqual(dashboard.kalman_value.text(), "Paused")
        self.assertEqual(dashboard.mouse_input_value.text(), "Unavailable")

    def test_overview_layout_resizes_without_overlapping_primary_sections(self):
        dashboard = self.desktop.dashboard
        dashboard.show()
        for width, height in ((760, 520), (900, 620), (1200, 800)):
            with self.subTest(size=(width, height)):
                dashboard.resize(width, height)
                self.qt_app.processEvents()
                self.assertGreater(dashboard.overview_scroll.viewport().width(), 0)
                self.assertGreater(dashboard.overview_scroll.viewport().height(), 0)
                self.assertGreater(dashboard.status_card.width(), 0)
                self.assertEqual(dashboard.overview_scroll.horizontalScrollBar().maximum(), 0)
                for first, second in (
                    (dashboard.status_card, dashboard.system_status),
                    (dashboard.system_status, dashboard.profile_section),
                    (dashboard.profile_section, dashboard.bypass_button),
                ):
                    self.assertFalse(first.geometry().intersects(second.geometry()))

    def test_overview_navigation_buttons_open_profiles_and_diagnostics(self):
        self.desktop.dashboard.profiles_button.click()
        self.assertEqual(self.desktop.dashboard.tabs.tabText(self.desktop.dashboard.tabs.currentIndex()), "Profiles")
        self.desktop.dashboard.tabs.setCurrentIndex(0)
        self.desktop.dashboard.diagnostics_button.click()
        self.assertEqual(self.desktop.dashboard.tabs.tabText(self.desktop.dashboard.tabs.currentIndex()), "Diagnostics")

    def test_runtime_log_records_health_without_mouse_coordinates(self):
        self.runtime.diagnostics = lambda: SimpleNamespace(
            started=True,
            input_alive=True,
            enabled=True,
            worker_alive=True,
            bypass_reason=None,
            queue_depth=2,
            queue_capacity=512,
            overflow_count=0,
            dropped_movement_count=0,
            stale_sample_count=0,
            processing_delay_count=0,
            output_failure_count=0,
            output_faulted=False,
            last_output_error=None,
        )
        self.runtime.pipeline = SimpleNamespace(
            adaptation_snapshot=SimpleNamespace(
                adaptive_factor=1.1,
                innovation_norm_px=0.5,
                measurement_sigma_px=1.0,
                q_scale=1.25,
            ),
            last_context_status="missing",
        )
        self.desktop.runtime_controller._runtime = self.runtime

        self.desktop._log_runtime_diagnostics(RuntimeSnapshot(RuntimeStatus.ON), force=True)
        self.desktop._log_handler.flush()
        log_text = (Path(self.temp.name) / "logs" / "tremorshield.log").read_text(encoding="utf-8")

        self.assertIn("worker_alive=True", log_text)
        self.assertIn("queue_depth=2", log_text)
        self.assertIn("q_scale=1.25", log_text)
        self.assertNotIn("x_px", log_text)
        self.assertNotIn("y_px", log_text)

    def test_internal_runtime_bypass_updates_dashboard_and_tray(self):
        self.desktop.activate()
        self.assertTrue(self._wait_for(lambda: self.desktop._snapshot.status == RuntimeStatus.ON))
        self.runtime.diagnostics = lambda: SimpleNamespace(
            bypass_reason="processing_delay_bypass",
            output_faulted=False,
            uncertain_button_state=False,
            last_output_error=None,
        )
        self.runtime.enabled = False

        self.desktop._refresh_runtime_health()

        self.assertEqual(self.desktop._snapshot.status, RuntimeStatus.BYPASS)
        self.assertEqual(self.desktop.dashboard.status_value.text(), "BYPASS")
        self.assertEqual(self.desktop.dashboard.status_detail.text(), "Filtering paused; raw cursor movement continues.")
        self.assertEqual(self.desktop.dashboard.kalman_value.text(), "Paused")
        self.assertIn("BYPASS", self.desktop.tray.tray_icon.toolTip())

    def test_output_recovery_requires_user_confirmation_before_acknowledgement(self):
        from PySide6.QtWidgets import QMessageBox

        self.runtime.output_faulted = False
        self.runtime.uncertain_button_state = False
        self.runtime.diagnostics = lambda: SimpleNamespace(
            output_faulted=self.runtime.output_faulted,
            uncertain_button_state=self.runtime.uncertain_button_state,
            bypass_reason="output_failure" if self.runtime.output_faulted else None,
            last_output_error="mock output failure" if self.runtime.output_faulted else None,
        )

        def enable(*, acknowledge_output_recovery=False):
            self.runtime.calls.append(("enable", acknowledge_output_recovery))
            if self.runtime.output_faulted and not acknowledge_output_recovery:
                raise RuntimeError("output recovery acknowledgement required")
            if self.runtime.uncertain_button_state:
                raise RuntimeError("button state remains uncertain")
            if acknowledge_output_recovery:
                self.runtime.output_faulted = False
            self.runtime.enabled = True

        self.runtime.enable = enable
        self.desktop.activate()
        self.assertTrue(self._wait_for(lambda: self.desktop.dashboard.status_value.text() == "ON"))
        self.runtime.enabled = False
        self.runtime.output_faulted = True
        self.desktop._refresh_runtime_health()
        self.assertEqual(self.desktop._snapshot.status, RuntimeStatus.ERROR)
        self.assertTrue(self.desktop._snapshot.recovery_required)
        self.assertIn("Acknowledge", self.desktop.dashboard.toggle_button.text())

        with patch(
            "tremorshield_desktop.application.QMessageBox.question",
            return_value=QMessageBox.StandardButton.No,
        ):
            self.desktop.activate()
        self.assertEqual(self.runtime.calls.count(("enable", True)), 0)

        with patch(
            "tremorshield_desktop.application.QMessageBox.question",
            return_value=QMessageBox.StandardButton.Yes,
        ):
            self.desktop.activate()
        self.assertTrue(self._wait_for(lambda: self.desktop._snapshot.status == RuntimeStatus.ON))
        self.assertEqual(self.runtime.calls[-1], ("enable", True))

    def test_application_entrypoint_starts_off_without_runtime_creation(self):
        calls = []
        app, desktop = create_application(
            ["tremorshield-test"],
            runtime_factory=lambda: calls.append("constructed"),
            settings_store=SettingsStore(Path(self.temp.name) / "entry-settings.json"),
            shortcut_source_factory=lambda _callback: None,
        )
        try:
            self.assertIs(app, self.qt_app)
            self.assertEqual(calls, [])
            self.assertEqual(desktop._snapshot.status, RuntimeStatus.OFF)
            self.assertFalse(desktop.tray.tray_icon.toolTip().endswith("ON"))
        finally:
            desktop.tray.hide()
            desktop.close_logging()

    def test_tray_actions_synchronize_confirmed_on_and_off(self):
        self.desktop.tray.activate_action.trigger()
        self.assertTrue(self._wait_for(lambda: self.desktop._snapshot.status == RuntimeStatus.ON))
        self.assertTrue(self.runtime.enabled)
        self.assertEqual(self.desktop.tray.panel.status_value.text(), "ON")
        self.assertEqual(self.desktop.dashboard.status_value.text(), "ON")

        self.desktop.tray.deactivate_action.trigger()
        self.assertTrue(self._wait_for(lambda: self.desktop._snapshot.status == RuntimeStatus.OFF))
        self.assertFalse(self.runtime.enabled)
        self.assertEqual(self.desktop.tray.panel.status_value.text(), "OFF")

    def test_activation_failure_never_displays_on(self):
        self.runtime.fail_enable = True
        self.desktop.tray.activate_action.trigger()
        self.assertTrue(self._wait_for(lambda: self.desktop._snapshot.status == RuntimeStatus.ERROR))
        self.assertNotEqual(self.desktop.tray.panel.status_value.text(), "ON")
        self.assertIn("mock activation failure", self.desktop._snapshot.detail)

    def test_emergency_bypass_runs_while_startup_worker_is_blocked(self):
        self.runtime.block_start = True
        self.desktop.activate()
        activation_worker = self.desktop._action_worker
        self.assertTrue(self.runtime.started.wait(timeout=1.0))
        self.desktop.emergency_bypass()
        self.assertTrue(self._wait_for(lambda: self.desktop._snapshot.status == RuntimeStatus.BYPASS))
        self.assertFalse(self.runtime.enabled)
        self.runtime.release.set()
        self.assertTrue(self._wait_for(lambda: not activation_worker.isRunning()))
        self.assertEqual(self.desktop.runtime_controller.snapshot.status, RuntimeStatus.BYPASS)
        self.assertNotIn("enable", self.runtime.calls)

    def test_context_menu_bypass_and_dashboard_actions(self):
        self.desktop.tray.activate_action.trigger()
        self.assertTrue(self._wait_for(lambda: self.desktop._snapshot.status == RuntimeStatus.ON))
        self.desktop.tray.bypass_action.trigger()
        self.assertTrue(self._wait_for(lambda: self.desktop._snapshot.status == RuntimeStatus.BYPASS))
        self.assertFalse(self.runtime.enabled)

        self.desktop.tray.dashboard_action.trigger()
        self.assertTrue(self.desktop.dashboard.isVisible())
        object_names = {
            action.objectName()
            for action in self.desktop.tray.menu.actions()
            if not action.isSeparator()
        }
        self.assertEqual(
            object_names,
            {
                "trayActivate", "trayDeactivate", "trayBypass", "trayDashboard",
                "trayCalibration", "trayProfiles", "traySettings", "trayDiagnostics", "trayAbout", "trayExit",
            },
        )

    def test_closing_dashboard_hides_window_without_stopping_tray(self):
        self.desktop.open_dashboard()
        self.assertTrue(self.desktop.dashboard.isVisible())
        self.desktop.dashboard.close()
        self.assertFalse(self.desktop.dashboard.isVisible())
        self.assertTrue(self.desktop.tray.tray_icon.isVisible())
        self.assertEqual(self.desktop.runtime_controller.snapshot.status, RuntimeStatus.OFF)

    def test_tray_calibration_and_profile_actions_navigate_without_starting_capture(self):
        self.desktop.tray.calibration_action.trigger()
        self.assertTrue(self.desktop.dashboard.isVisible())
        self.assertEqual(self.desktop.dashboard.tabs.currentWidget(), self.desktop.calibration_widget)
        self.assertIsNone(self.desktop.calibration_profiles.capture._source)
        self.assertEqual(self.factory_calls, 0)
        self.desktop.tray.profiles_action.trigger()
        self.assertEqual(self.desktop.dashboard.tabs.currentWidget(), self.desktop.profiles_widget)
        self.assertIsNone(self.desktop.calibration_profiles.capture._source)
        self.assertEqual(self.factory_calls, 0)
        self.desktop.tray.settings_action.trigger()
        self.assertEqual(self.desktop.dashboard.tabs.currentWidget(), self.desktop.settings_widget)
        self.assertIsNone(self.desktop.calibration_profiles.capture._source)
        self.assertEqual(self.factory_calls, 0)
        self.desktop.tray.diagnostics_action.trigger()
        self.assertEqual(self.desktop.dashboard.tabs.currentWidget(), self.desktop.diagnostics_widget)
        self.assertIsNone(self.desktop.calibration_profiles.capture._source)
        self.assertEqual(self.factory_calls, 0)
        self.desktop.tray.about_action.trigger()
        self.assertEqual(self.desktop.dashboard.tabs.currentWidget(), self.desktop.about_widget)
        self.assertIsNone(self.desktop.calibration_profiles.capture._source)
        self.assertEqual(self.factory_calls, 0)

    def test_exit_warns_before_discarding_active_calibration_and_cleans_after_confirmation(self):
        from types import SimpleNamespace
        from tremorshield_filter.calibration import CalibrationState
        from PySide6.QtWidgets import QMessageBox

        class FakeCapture:
            def __init__(self):
                self.cancel_calls = 0

            def progress(self):
                return SimpleNamespace(state=CalibrationState.COLLECTING)

            def cancel(self):
                self.cancel_calls += 1

        capture = FakeCapture()
        self.desktop.calibration_profiles.capture = capture
        with patch(
            "tremorshield_desktop.application.QMessageBox.question",
            return_value=QMessageBox.StandardButton.No,
        ):
            self.desktop.request_exit()
        self.assertFalse(self.desktop._exit_requested)
        self.assertEqual(capture.cancel_calls, 0)
        self.assertEqual(self.factory_calls, 0)

        with patch(
            "tremorshield_desktop.application.QMessageBox.question",
            return_value=QMessageBox.StandardButton.Yes,
        ):
            self.desktop.request_exit()
        self.assertTrue(self._wait_for(lambda: capture.cancel_calls == 1))
        self.assertTrue(self._wait_for(lambda: not self.desktop.tray.tray_icon.isVisible()))
        self.assertEqual(self.factory_calls, 0)

    def test_loaded_profile_is_applied_to_future_runtime_only_after_explicit_activation(self):
        from types import SimpleNamespace
        from tremorshield_filter.profiles import ProfileLoadResult

        class RecordingPipeline:
            def __init__(self):
                self.applied = []

            def apply_profile(self, loaded):
                self.applied.append(loaded)

        class PipelineRuntime(FakeRuntime):
            def __init__(self):
                super().__init__()
                self.pipeline = RecordingPipeline()

        runtime = PipelineRuntime()
        calls = []
        desktop = DesktopApplication(
            self.qt_app,
            runtime_factory=lambda: calls.append("create") or runtime,
            settings_store=SettingsStore(Path(self.temp.name) / "pending-profile-settings.json"),
            shortcut_source_factory=lambda _callback: None,
        )
        self.addCleanup(lambda: (desktop.tray.hide(), desktop.close_logging()))
        loaded = ProfileLoadResult(SimpleNamespace(profile_id="pending"), "loaded")
        desktop.calibration_profiles.apply_loaded_profile(loaded)
        self.assertEqual(calls, [])
        self.assertEqual(desktop.runtime_controller.snapshot.status, RuntimeStatus.OFF)

        desktop.activate()
        self.assertTrue(self._wait_for(lambda: desktop._snapshot.status == RuntimeStatus.ON))
        self.assertEqual(runtime.pipeline.applied, [loaded])
        self.assertEqual(calls, ["create"])

    def test_explicit_exit_disables_and_stops_runtime(self):
        self.desktop.activate()
        self.assertTrue(self._wait_for(lambda: self.desktop._snapshot.status == RuntimeStatus.ON))
        self.desktop.tray.exit_action.trigger()
        self.assertTrue(self._wait_for(lambda: "stop" in self.runtime.calls))
        self.assertTrue(self._wait_for(lambda: self.desktop._snapshot.status == RuntimeStatus.OFF))
        self.assertFalse(self.runtime.enabled)
        self.assertFalse(self.desktop.tray.tray_icon.isVisible())


if __name__ == "__main__":
    unittest.main()
