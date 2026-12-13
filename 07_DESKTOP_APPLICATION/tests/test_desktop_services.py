from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock

DESKTOP_SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(DESKTOP_SRC))

from tremorshield_desktop.runtime_controller import RuntimeController, RuntimeStatus  # noqa: E402
from tremorshield_desktop.settings import AppSettings, SettingsStore, default_config_directory  # noqa: E402


class FakeRuntime:
    def __init__(self, *, fail_start=False, fail_enable=False, clean_stop=True):
        self.fail_start = fail_start
        self.fail_enable = fail_enable
        self.clean_stop = clean_stop
        self.started = False
        self.enabled = False
        self.calls = []

    def start(self):
        self.calls.append("start")
        if self.fail_start:
            raise OSError("hook initialization failed")
        self.started = True

    def enable(self, *, acknowledge_output_recovery=False):
        self.calls.append(("enable", acknowledge_output_recovery))
        if self.fail_enable:
            raise RuntimeError("activation rejected")
        self.enabled = True

    def emergency_bypass(self, reason="emergency_bypass"):
        self.calls.append(("bypass", reason))
        self.enabled = False

    def disable(self):
        self.calls.append("disable")
        self.enabled = False

    def stop(self, timeout_s=2.0):
        self.calls.append("stop")
        self.started = False
        self.enabled = False
        return self.clean_stop


class AppSettingsTests(unittest.TestCase):
    def test_runtime_activation_is_never_a_persisted_preference(self):
        settings = AppSettings()
        self.assertFalse(settings.start_with_windows)
        self.assertTrue(settings.minimize_to_tray)
        with tempfile.TemporaryDirectory() as directory:
            store = SettingsStore(Path(directory) / "settings.json")
            store.save(settings)
            stored = json.loads(store.path.read_text(encoding="utf-8"))
            self.assertNotIn("runtime_enabled", stored["settings"])
            self.assertEqual(store.load(), settings)

    def test_settings_validate_bounded_and_enumerated_values(self):
        for invalid in (
            {"filter_strength": -1},
            {"filter_strength": 101},
            {"filter_strength": True},
            {"filter_mode": "unknown"},
            {"start_with_windows": 1},
            {"log_level": "TRACE"},
        ):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                AppSettings(**invalid)

    def test_settings_store_defaults_on_missing_corrupt_or_invalid_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "settings.json"
            store = SettingsStore(path)
            self.assertEqual(store.load(), AppSettings())
            path.write_text("{broken", encoding="utf-8")
            self.assertEqual(store.load(), AppSettings())
            path.write_text(json.dumps({"schema_version": 1, "settings": {"filter_strength": 500}}))
            self.assertEqual(store.load(), AppSettings())

    def test_config_path_uses_windows_per_user_appdata(self):
        self.assertEqual(
            default_config_directory({"APPDATA": r"C:\Users\testuser\AppData\Roaming"}),
            Path(r"C:\Users\testuser\AppData\Roaming") / "TREMORSHIELD",
        )


class RuntimeControllerTests(unittest.TestCase):
    def test_controller_starts_off_without_constructing_runtime(self):
        factory = Mock()
        controller = RuntimeController(factory)
        self.assertEqual(controller.snapshot.status, RuntimeStatus.OFF)
        factory.assert_not_called()

    def test_activation_reports_on_only_after_backend_confirmation(self):
        runtime = FakeRuntime()
        controller = RuntimeController(lambda: runtime)
        self.assertEqual(controller.activate().status, RuntimeStatus.ON)
        self.assertEqual(runtime.calls[:2], ["start", ("enable", False)])

    def test_failed_activation_reports_error_and_cleans_partial_runtime(self):
        runtime = FakeRuntime(fail_enable=True)
        controller = RuntimeController(lambda: runtime)
        result = controller.activate()
        self.assertEqual(result.status, RuntimeStatus.ERROR)
        self.assertIn("activation rejected", result.detail)
        self.assertIn(("bypass", "desktop_runtime_error"), runtime.calls)
        self.assertEqual(runtime.calls[-1], "stop")

    def test_failed_start_does_not_claim_on(self):
        runtime = FakeRuntime(fail_start=True)
        controller = RuntimeController(lambda: runtime)
        self.assertEqual(controller.activate().status, RuntimeStatus.ERROR)
        self.assertNotIn("enable", runtime.calls)
        self.assertEqual(runtime.calls[-1], "stop")

    def test_bypass_is_immediate_and_explicit_activation_can_reenable(self):
        runtime = FakeRuntime()
        controller = RuntimeController(lambda: runtime)
        controller.activate()
        self.assertEqual(controller.emergency_bypass("user").status, RuntimeStatus.BYPASS)
        self.assertFalse(runtime.enabled)
        self.assertEqual(controller.activate().status, RuntimeStatus.ON)
        self.assertEqual(runtime.calls.count("start"), 1)

    def test_deactivate_and_close_stop_backend(self):
        runtime = FakeRuntime()
        controller = RuntimeController(lambda: runtime)
        controller.activate()
        self.assertEqual(controller.deactivate().status, RuntimeStatus.OFF)
        self.assertIsNone(controller.runtime)
        controller.activate()
        self.assertEqual(controller.close().status, RuntimeStatus.OFF)
        self.assertEqual(runtime.calls.count("stop"), 2)

    def test_unclean_shutdown_is_reported_as_error(self):
        runtime = FakeRuntime(clean_stop=False)
        controller = RuntimeController(lambda: runtime)
        controller.activate()
        self.assertEqual(controller.deactivate().status, RuntimeStatus.ERROR)
        self.assertIn("clean shutdown", controller.snapshot.detail)


if __name__ == "__main__":
    unittest.main()
