import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "07_DESKTOP_APPLICATION/src"))
from PySide6.QtWidgets import QApplication
from tremorshield_desktop.application import DesktopApplication
from tremorshield_desktop.settings import SettingsStore


class CleanupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt = QApplication.instance() or QApplication(["cleanup-tests"])
        cls.qt.setQuitOnLastWindowClosed(False)

    def test_normal_navigation_legacy_settings_and_developer_opt_in(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "settings.json"
            path.write_text(json.dumps({"schema_version": 1, "settings": {
                "onboarding_completed": True, "filter_strength": 72,
                "profile_directory": folder, "calibration_completed": True,
            }}), encoding="utf-8")
            for dev in (False, True):
                desktop = DesktopApplication(self.qt, settings_store=SettingsStore(path),
                    developer_mode=dev, shortcut_source_factory=lambda _: None,
                    runtime_factory=lambda: self.fail("Runtime must remain unstarted"))
                try:
                    tabs = [desktop.dashboard.tabs.tabText(i) for i in range(desktop.dashboard.tabs.count())]
                    self.assertEqual(tabs, ["Overview", "Settings", "ML Assistance"] +
                                     (["Diagnostics"] if dev else []) + ["Help / About"])
                    self.assertEqual(desktop.tray.diagnostics_action.isVisible(), dev)
                    self.assertFalse(hasattr(desktop.tray, "calibration_action"))
                    self.assertEqual(desktop.settings.filter_strength, 72)
                    self.assertIsNone(desktop.runtime_controller.runtime)
                    desktop.open_profiles()
                    self.assertEqual(desktop.dashboard.tabs.currentWidget(), desktop.settings_widget)
                    desktop.tray.settings_action.trigger()
                    self.assertEqual(desktop.dashboard.tabs.currentWidget(), desktop.settings_widget)
                    desktop.settings_store.save(desktop.settings)
                    self.assertEqual(desktop.settings_store.load().filter_strength, 72)
                finally:
                    desktop._runtime_health_timer.stop()
                    desktop.tray.hide()
                    desktop.dashboard.hide()
                    desktop.close_logging()
                    self.qt.processEvents()

    def test_optional_setup_and_overview_strength_persistence(self):
        from time import monotonic, sleep
        with tempfile.TemporaryDirectory() as folder:
            store = SettingsStore(Path(folder) / "settings.json")
            desktop = DesktopApplication(self.qt, settings_store=store, developer_mode=False,
                shortcut_source_factory=lambda _: None,
                runtime_factory=lambda: self.fail("Runtime must remain unstarted"))
            try:
                self.assertTrue(desktop.dashboard.isVisible())
                desktop.onboarding_dialog.model_button.click()
                self.assertIsNone(desktop.onboarding_dialog)
                self.assertTrue(store.load().onboarding_completed)
                self.assertEqual(desktop.dashboard.tabs.currentWidget(), desktop.model_widget)
                self.assertFalse(desktop.model_widget.install.isEnabled())
                desktop.settings_widget.filter_strength.setValue(73)
                desktop.save_strength(73)
                deadline = monotonic() + 3
                while desktop._settings_worker is not None and monotonic() < deadline:
                    self.qt.processEvents()
                    sleep(.005)
                self.assertEqual(store.load().filter_strength, 73)
                self.assertIn("saved", desktop.dashboard.strength_feedback.text())
                self.assertIsNone(desktop.runtime_controller.runtime)
            finally:
                desktop._runtime_health_timer.stop()
                desktop.tray.hide()
                desktop.dashboard.hide()
                desktop.close_logging()
                self.qt.processEvents()

    def test_saved_profile_controls_remain_available(self):
        from time import monotonic, sleep
        from test_profiles import make_calibration_result
        from tremorshield_desktop.runtime_factory import DEFAULT_FILTER_PARAMETERS
        from tremorshield_filter.profiles import create_profile

        def wait_for(predicate):
            deadline = monotonic() + 3
            while monotonic() < deadline:
                self.qt.processEvents()
                if predicate():
                    return True
                sleep(.005)
            return False

        with tempfile.TemporaryDirectory() as folder:
            desktop = DesktopApplication(self.qt, settings_store=SettingsStore(Path(folder) / "settings.json"),
                developer_mode=False, shortcut_source_factory=lambda _: None,
                runtime_factory=lambda: self.fail("Runtime must remain unstarted"))
            try:
                store = desktop.profile_service.profile_store
                store.save(create_profile(make_calibration_result(), DEFAULT_FILTER_PARAMETERS, profile_id="saved"))
                widget = desktop.profiles_widget
                self.assertFalse(hasattr(widget, "recalibrate_button"))
                widget.refresh()
                self.assertTrue(wait_for(lambda: widget._worker is None and widget.profile_list.count() == 1))
                widget.load_selected()
                self.assertTrue(wait_for(lambda: widget._worker is None and widget.apply_button.isEnabled()))
                widget.apply_loaded()
                self.assertTrue(wait_for(lambda: widget._worker is None and desktop.profile_service.pending_profile is not None))
                widget.confirm_reset = lambda _: True
                widget.reset_personalization()
                self.assertTrue(wait_for(lambda: widget._worker is None and desktop.profile_service.pending_profile is None))
                self.assertIsNone(desktop.runtime_controller.runtime)
            finally:
                desktop._runtime_health_timer.stop()
                desktop.tray.hide()
                desktop.dashboard.hide()
                desktop.close_logging()
                self.qt.processEvents()


if __name__ == "__main__":
    unittest.main()
