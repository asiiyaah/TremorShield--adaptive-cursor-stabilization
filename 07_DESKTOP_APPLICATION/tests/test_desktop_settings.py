from __future__ import annotations

import os
from pathlib import Path
import sys
import tempfile
import time
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
DESKTOP_SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(DESKTOP_SRC))

from PySide6.QtWidgets import QApplication, QGroupBox, QWidget  # noqa: E402
from tremorshield_desktop.application import DesktopApplication  # noqa: E402
from tremorshield_desktop.runtime_factory import DesktopFilterPipeline, create_default_runtime, parameters_for_settings  # noqa: E402
from tremorshield_desktop.settings import AppSettings, SettingsStore  # noqa: E402
from tremorshield_desktop.settings_widget import SettingsWidget  # noqa: E402
from tremorshield_desktop.startup import RUN_KEY, RUN_VALUE_NAME, is_startup_registered, set_startup_registration, startup_command  # noqa: E402
from tremorshield_desktop.runtime_controller import RuntimeStatus  # noqa: E402
from tremorshield_filter.types import MouseSample  # noqa: E402


class FakeWinreg:
    HKEY_CURRENT_USER = object()
    KEY_SET_VALUE = 2
    KEY_QUERY_VALUE = 1
    REG_SZ = 1

    def __init__(self):
        self.values = {}
        self.calls = []

    def CreateKeyEx(self, hive, key, reserved, access):
        self.calls.append(("open", hive, key, access))
        return "run-key"

    def SetValueEx(self, key, name, reserved, kind, value):
        self.calls.append(("set", key, name, kind, value))
        self.values[name] = value

    def OpenKey(self, hive, key, reserved, access):
        self.calls.append(("query-open", hive, key, access))
        return "run-key"

    def QueryValueEx(self, key, name):
        if name not in self.values:
            raise FileNotFoundError(name)
        return self.values[name], self.REG_SZ

    def DeleteValue(self, key, name):
        self.calls.append(("delete", key, name))
        if name not in self.values:
            raise FileNotFoundError(name)
        del self.values[name]

    def CloseKey(self, key):
        self.calls.append(("close", key))


class DesktopSettingsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt_app = QApplication.instance() or QApplication(["tremorshield-settings-tests"])
        cls.qt_app.setQuitOnLastWindowClosed(False)

    def _wait(self, predicate, timeout=2.0):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            self.qt_app.processEvents()
            if predicate():
                return True
            time.sleep(0.003)
        self.qt_app.processEvents()
        return predicate()

    def _dispose(self, desktop):
        desktop._runtime_health_timer.stop()
        if desktop.onboarding_dialog is not None:
            desktop.onboarding_dialog.hide()
        for worker in tuple(desktop._workers):
            worker.wait(1500)
        for widget in (desktop.calibration_widget, desktop.profiles_widget, desktop.settings_widget):
            worker = getattr(widget, "_worker", None)
            if worker is not None:
                worker.wait(1500)
        if desktop._settings_worker is not None:
            desktop._settings_worker.wait(1500)
        desktop.tray.hide()
        desktop.dashboard.hide()
        desktop.close_logging()
        self.qt_app.processEvents()

    def test_settings_widget_edits_validated_preferences_and_emits_candidate(self):
        widget = SettingsWidget(AppSettings(), windows_startup_available=True)
        self.addCleanup(widget.deleteLater)
        widget.start_with_windows.setChecked(True)
        widget.minimize_to_tray.setChecked(False)
        widget.notifications_enabled.setChecked(False)
        widget.filter_strength.setValue(75)
        widget.profile_directory.setText("C:/User Data/TremorShield Profiles")
        widget.log_level.setCurrentText("DEBUG")
        captured = []
        widget.saveRequested.connect(captured.append)
        widget.save()
        self.assertEqual(len(captured), 1)
        self.assertEqual(captured[0], AppSettings(
            start_with_windows=True,
            minimize_to_tray=False,
            notifications_enabled=False,
            filter_strength=75,
            profile_directory="C:/User Data/TremorShield Profiles",
            log_level="DEBUG",
        ))
        self.assertFalse(hasattr(widget, "filter_mode"))
        self.assertEqual(widget.strength_value.text(), "Smoother")
        self.assertIn("Ctrl + Alt + S", widget.shortcut_info.text())
        self.assertIn("Ctrl + Alt + D", widget.shortcut_info.text())
        self.assertIn("future update", widget.ml_installation.text())
        self.assertFalse(widget.findChild(QWidget, "downloadModel"))

    def test_settings_sections_scroll_without_squeezing_controls_or_hiding_actions(self):
        widget = SettingsWidget(AppSettings(), windows_startup_available=True)
        self.addCleanup(widget.deleteLater)
        widget.resize(856, 514)
        widget.show()
        self.qt_app.processEvents()

        short_viewport_height = widget.scroll_area.viewport().height()
        self.assertTrue(widget.scroll_area.verticalScrollBar().isVisible())
        self.assertTrue(widget.save_button.isVisible())
        self.assertTrue(widget.defaults_button.isVisible())
        self.assertLess(widget.save_button.geometry().bottom(), widget.height())
        self.assertLess(widget.status.geometry().bottom(), widget.height())
        groups = widget.scroll_area.widget().findChildren(QGroupBox)
        groups.sort(key=lambda group: group.mapTo(widget.scroll_area.widget(), group.rect().topLeft()).y())
        self.assertEqual(
            [group.title() for group in groups],
            [
                "Application behavior",
                "Automatic stabilization preferences",
                "Machine learning context setup",
                "Storage and profile location",
                "Diagnostics and logging",
            ],
        )
        previous_bottom = -1
        for group in groups:
            top = group.mapTo(widget.scroll_area.widget(), group.rect().topLeft()).y()
            self.assertGreater(top, previous_bottom)
            self.assertGreaterEqual(group.height(), group.minimumSizeHint().height())
            for child in group.findChildren(QWidget):
                if child.parentWidget() is group:
                    self.assertLessEqual(child.geometry().bottom(), group.height())
            previous_bottom = top + group.height()

        widget.resize(856, 900)
        self.assertTrue(self._wait(lambda: widget.scroll_area.viewport().height() > short_viewport_height))
        self.assertTrue(widget.save_button.isVisible())

    def test_settings_save_atomically_reloads_on_next_application_start(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        path = Path(temp.name) / "settings.json"
        store = SettingsStore(path)
        startup_calls = []
        desktop = DesktopApplication(
            self.qt_app,
            runtime_factory=lambda: None,
            settings_store=store,
            startup_registration=startup_calls.append,
        )
        self.addCleanup(lambda: self._dispose(desktop))
        self.assertEqual(desktop.runtime_controller.snapshot.status, RuntimeStatus.OFF)
        self.assertFalse(path.exists())

        candidate = AppSettings(
            minimize_to_tray=False,
            notifications_enabled=False,
            filter_strength=70,
            profile_directory=str(Path(temp.name) / "custom-profiles"),
            log_level="WARNING",
        )
        desktop.settings_widget.set_settings(candidate)
        desktop.settings_widget.save_button.click()
        self.assertTrue(self._wait(lambda: desktop._settings_worker is None))
        self.assertEqual(store.load(), candidate)
        self.assertEqual(desktop.settings, candidate)
        self.assertEqual(desktop.calibration_profiles.profile_store.directory, Path(candidate.profile_directory))
        self.assertEqual(startup_calls, [])
        self.assertFalse(desktop.dashboard.minimize_to_tray)

        restarted = DesktopApplication(
            self.qt_app,
            runtime_factory=lambda: None,
            settings_store=store,
            startup_registration=startup_calls.append,
        )
        self.addCleanup(lambda: self._dispose(restarted))
        self.assertEqual(restarted.settings, candidate)
        self.assertEqual(restarted.runtime_controller.snapshot.status, RuntimeStatus.OFF)
        self.assertEqual(startup_calls, [])

    def test_startup_registry_registration_and_removal_use_mocked_per_user_key(self):
        winreg = FakeWinreg()
        command = 'powershell.exe -File "C:\\Project Folder\\run_desktop.ps1"'
        set_startup_registration(True, platform_name="win32", winreg_module=winreg, command=command)
        self.assertEqual(winreg.values[RUN_VALUE_NAME], command)
        self.assertTrue(is_startup_registered(platform_name="win32", winreg_module=winreg))
        self.assertEqual(winreg.calls[0][1:3], (winreg.HKEY_CURRENT_USER, RUN_KEY))
        set_startup_registration(False, platform_name="win32", winreg_module=winreg)
        self.assertNotIn(RUN_VALUE_NAME, winreg.values)
        self.assertFalse(is_startup_registered(platform_name="win32", winreg_module=winreg))
        self.assertTrue(any(call[0] == "close" for call in winreg.calls))
        with self.assertRaisesRegex(OSError, "only available on Windows"):
            set_startup_registration(True, platform_name="linux", winreg_module=winreg)
        self.assertFalse(is_startup_registered(platform_name="linux", winreg_module=winreg))

    def test_source_startup_command_uses_hidden_powershell_and_repo_script(self):
        command = startup_command(Path("C:/Project Folder/TremorShield"))
        self.assertIn("powershell.exe", command.lower())
        self.assertIn("-WindowStyle Hidden", command)
        self.assertIn("run_desktop.ps1", command)
        self.assertIn('"C:\\Project Folder\\TremorShield\\scripts\\run_desktop.ps1"', command)

    def test_smoothing_preference_maps_to_bounded_parameters_and_internal_modes_remain_operational(self):
        weak = parameters_for_settings(AppSettings(filter_strength=0))
        neutral = parameters_for_settings(AppSettings(filter_strength=50))
        strong = parameters_for_settings(AppSettings(filter_strength=100))
        self.assertEqual(neutral, __import__(
            "tremorshield_desktop.runtime_factory", fromlist=["DEFAULT_FILTER_PARAMETERS"]
        ).DEFAULT_FILTER_PARAMETERS)
        self.assertGreater(weak.process_noise, neutral.process_noise)
        self.assertLess(weak.measurement_noise_px2, neutral.measurement_noise_px2)
        self.assertLess(strong.process_noise, neutral.process_noise)
        self.assertGreater(strong.measurement_noise_px2, neutral.measurement_noise_px2)
        self.assertEqual(weak.ema_alpha, neutral.ema_alpha)
        self.assertEqual(strong.ema_alpha, neutral.ema_alpha)
        sample = MouseSample(1.0, 12.0, 24.0, 1)
        for mode in ("context_aware", "adaptive_kalman", "kalman", "ema"):
            output = DesktopFilterPipeline(mode).update(sample, neutral)
            self.assertEqual((output.x_px, output.y_px), (12.0, 24.0))

    def test_default_runtime_always_selects_automatic_context_aware_filtering(self):
        from unittest.mock import patch

        with patch(
            "tremorshield_filter.windows_io.win32.create_win32_runtime",
            return_value=object(),
        ) as create_runtime:
            self.assertIs(create_default_runtime(AppSettings(filter_strength=70)), create_runtime.return_value)
        pipeline = create_runtime.call_args.args[0]
        self.assertEqual(pipeline.mode, "context_aware")


if __name__ == "__main__":
    unittest.main()
