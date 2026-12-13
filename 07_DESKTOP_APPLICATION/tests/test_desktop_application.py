from __future__ import annotations

import os
from pathlib import Path
import sys
import tempfile
from threading import Event
import time
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

DESKTOP_SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(DESKTOP_SRC))

from PySide6.QtWidgets import QApplication  # noqa: E402
from tremorshield_desktop.application import DesktopApplication, create_application  # noqa: E402
from tremorshield_desktop.runtime_controller import RuntimeStatus  # noqa: E402
from tremorshield_desktop.settings import SettingsStore  # noqa: E402
from tremorshield_desktop.tray import make_status_icon  # noqa: E402


class FakeRuntime:
    def __init__(self, *, fail_enable=False, block_start=False):
        self.fail_enable = fail_enable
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
        self.enabled = False
        return True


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

        def factory():
            self.factory_calls += 1
            return self.runtime

        self.desktop = DesktopApplication(
            self.qt_app,
            runtime_factory=factory,
            settings_store=SettingsStore(Path(self.temp.name) / "settings.json"),
        )
        self.addCleanup(self._dispose_desktop)

    def _dispose_desktop(self):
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

    def test_application_entrypoint_starts_off_without_runtime_creation(self):
        calls = []
        app, desktop = create_application(
            ["tremorshield-test"],
            runtime_factory=lambda: calls.append("constructed"),
            settings_store=SettingsStore(Path(self.temp.name) / "entry-settings.json"),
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
            {"trayActivate", "trayDeactivate", "trayBypass", "trayDashboard", "trayExit"},
        )

    def test_closing_dashboard_hides_window_without_stopping_tray(self):
        self.desktop.open_dashboard()
        self.assertTrue(self.desktop.dashboard.isVisible())
        self.desktop.dashboard.close()
        self.assertFalse(self.desktop.dashboard.isVisible())
        self.assertTrue(self.desktop.tray.tray_icon.isVisible())
        self.assertEqual(self.desktop.runtime_controller.snapshot.status, RuntimeStatus.OFF)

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
