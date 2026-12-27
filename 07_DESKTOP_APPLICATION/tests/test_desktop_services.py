from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile
from threading import Event, Thread
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

DESKTOP_SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(DESKTOP_SRC))

from tremorshield_desktop.runtime_controller import RuntimeController, RuntimeStatus  # noqa: E402
from tremorshield_desktop.settings import AppSettings, SettingsStore, default_config_directory  # noqa: E402


class FakeRuntime:
    def __init__(self, *, fail_start=False, fail_enable=False, clean_stop=True, block_start=False):
        self.fail_start = fail_start
        self.fail_enable = fail_enable
        self.clean_stop = clean_stop
        self.block_start = block_start
        self.start_entered = Event()
        self.release_start = Event()
        self.started = False
        self.enabled = False
        self.calls = []

    def start(self):
        self.calls.append("start")
        self.start_entered.set()
        if self.block_start:
            self.release_start.wait(timeout=2.0)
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
            path.write_text(json.dumps({
                "schema_version": 1,
                "settings": {
                    "filter_mode": "ema",
                    "filter_strength": 75,
                    "minimize_to_tray": False,
                    "log_level": "DEBUG",
                },
            }))
            migrated = store.load()
            self.assertEqual(migrated, AppSettings(
                filter_strength=75, minimize_to_tray=False, log_level="DEBUG"
            ))
            store.save(migrated)
            self.assertNotIn("filter_mode", json.loads(path.read_text(encoding="utf-8"))["settings"])

    def test_config_path_uses_windows_per_user_appdata(self):
        self.assertEqual(
            default_config_directory({"APPDATA": r"C:\Users\user\AppData\Roaming"}),
            Path(r"C:\Users\user\AppData\Roaming") / "TREMORSHIELD",
        )


class RuntimeControllerTests(unittest.TestCase):
    def test_output_fault_latch_is_retained_until_explicit_recovery_acknowledgement(self):
        runtime = FakeRuntime()
        runtime.output_faulted = False
        runtime.uncertain_button_state = False

        def diagnostics():
            return SimpleNamespace(
                output_faulted=runtime.output_faulted,
                uncertain_button_state=runtime.uncertain_button_state,
                bypass_reason="output_failure" if runtime.output_faulted else None,
                last_output_error="mock output failure" if runtime.output_faulted else None,
            )

        def enable(*, acknowledge_output_recovery=False):
            runtime.calls.append(("enable", acknowledge_output_recovery))
            if runtime.output_faulted and not acknowledge_output_recovery:
                raise RuntimeError("output recovery acknowledgement required")
            if runtime.uncertain_button_state:
                raise RuntimeError("button state remains uncertain")
            if acknowledge_output_recovery:
                runtime.output_faulted = False
            runtime.enabled = True

        runtime.enable = enable
        runtime.diagnostics = diagnostics
        controller = RuntimeController(lambda: runtime)
        self.assertEqual(controller.activate().status, RuntimeStatus.ON)

        runtime.enabled = False
        runtime.output_faulted = True
        snapshot = controller.refresh_health()
        self.assertEqual(snapshot.status, RuntimeStatus.ERROR)
        self.assertTrue(snapshot.recovery_required)

        failed_retry = controller.activate()
        self.assertEqual(failed_retry.status, RuntimeStatus.ERROR)
        self.assertTrue(failed_retry.recovery_required)
        self.assertIs(controller.runtime, runtime)
        self.assertNotIn("stop", runtime.calls)

        recovered = controller.activate(acknowledge_output_recovery=True)
        self.assertEqual(recovered.status, RuntimeStatus.ON)
        self.assertFalse(recovered.recovery_required)
        self.assertEqual(runtime.calls[-1], ("enable", True))

    def test_uncertain_button_state_blocks_explicit_recovery_and_keeps_fault_latched(self):
        runtime = FakeRuntime()
        runtime.output_faulted = True
        runtime.uncertain_button_state = True
        runtime.diagnostics = lambda: SimpleNamespace(
            output_faulted=runtime.output_faulted,
            uncertain_button_state=runtime.uncertain_button_state,
            bypass_reason="output_failure",
            last_output_error="mock output failure",
        )

        def enable(*, acknowledge_output_recovery=False):
            runtime.calls.append(("enable", acknowledge_output_recovery))
            raise RuntimeError("button state remains uncertain")

        runtime.enable = enable
        controller = RuntimeController(lambda: runtime)
        snapshot = controller.activate(acknowledge_output_recovery=True)
        self.assertEqual(snapshot.status, RuntimeStatus.ERROR)
        self.assertTrue(snapshot.recovery_required)
        self.assertIs(controller.runtime, runtime)
        self.assertNotIn("stop", runtime.calls)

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

    def test_internal_runtime_bypass_replaces_stale_on_snapshot(self):
        runtime = FakeRuntime()
        runtime.diagnostics = lambda: SimpleNamespace(
            bypass_reason="processing_delay_bypass",
            output_faulted=False,
            uncertain_button_state=False,
            last_output_error=None,
        )
        controller = RuntimeController(lambda: runtime)
        controller.activate()

        runtime.enabled = False
        snapshot = controller.refresh_health()

        self.assertEqual(snapshot.status, RuntimeStatus.BYPASS)
        self.assertIn("processing_delay_bypass", snapshot.detail)
        self.assertIn("passing through", snapshot.detail)

    def test_output_fault_is_not_reported_as_active(self):
        runtime = FakeRuntime()
        runtime.diagnostics = lambda: SimpleNamespace(
            bypass_reason="output_failure",
            output_faulted=True,
            uncertain_button_state=False,
            last_output_error="mock output failure",
        )
        controller = RuntimeController(lambda: runtime)
        controller.activate()

        runtime.enabled = False
        snapshot = controller.refresh_health()

        self.assertEqual(snapshot.status, RuntimeStatus.ERROR)
        self.assertIn("mock output failure", snapshot.detail)
        self.assertIn("raw cursor input is passing through", snapshot.detail)

    def test_dead_worker_is_reported_as_safety_bypass_even_if_enabled_flag_is_stale(self):
        runtime = FakeRuntime()
        runtime.diagnostics = lambda: SimpleNamespace(
            started=True,
            enabled=True,
            worker_alive=False,
            bypass_reason="worker_stopped",
            output_faulted=False,
            uncertain_button_state=False,
            last_output_error=None,
        )
        controller = RuntimeController(lambda: runtime)
        controller.activate()

        snapshot = controller.refresh_health()

        self.assertEqual(snapshot.status, RuntimeStatus.BYPASS)
        self.assertIn("worker is no longer running", snapshot.detail)
        self.assertIn("raw cursor input is passing through", snapshot.detail)

    def test_dead_input_hook_is_reported_as_safety_bypass(self):
        runtime = FakeRuntime()
        runtime.diagnostics = lambda: SimpleNamespace(
            started=True,
            input_alive=False,
            enabled=True,
            worker_alive=True,
            bypass_reason=None,
            output_faulted=False,
            uncertain_button_state=False,
            last_output_error=None,
        )
        controller = RuntimeController(lambda: runtime)
        controller.activate()

        snapshot = controller.refresh_health()

        self.assertEqual(snapshot.status, RuntimeStatus.BYPASS)
        self.assertIn("native input hook is no longer running", snapshot.detail)

    def test_health_read_failure_does_not_leave_runtime_marked_on(self):
        runtime = FakeRuntime()
        def fail_read():
            raise OSError("diagnostics unavailable")

        runtime.diagnostics = fail_read
        controller = RuntimeController(lambda: runtime)
        controller.activate()

        snapshot = controller.refresh_health()

        self.assertEqual(snapshot.status, RuntimeStatus.ERROR)
        self.assertIn("health could not be read", snapshot.detail)

    def test_explicit_activation_reinitializes_a_dead_worker_after_clean_release(self):
        failed_runtime = FakeRuntime()
        failed_runtime.diagnostics = lambda: SimpleNamespace(
            started=True,
            input_alive=True,
            enabled=True,
            worker_alive=False,
            output_faulted=False,
            uncertain_button_state=False,
        )
        replacement = FakeRuntime()
        created = []

        def factory():
            runtime = failed_runtime if not created else replacement
            created.append(runtime)
            return runtime

        controller = RuntimeController(factory)
        self.assertEqual(controller.activate().status, RuntimeStatus.ON)
        self.assertEqual(controller.refresh_health().status, RuntimeStatus.BYPASS)

        snapshot = controller.activate()

        self.assertEqual(snapshot.status, RuntimeStatus.ON)
        self.assertIs(controller.runtime, replacement)
        self.assertEqual(len(created), 2)
        self.assertIn("stop", failed_runtime.calls)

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

    def test_bypass_during_initialization_cancels_activation(self):
        runtime = FakeRuntime(block_start=True)
        controller = RuntimeController(lambda: runtime)
        activation_result = []
        worker = Thread(target=lambda: activation_result.append(controller.activate()))
        worker.start()
        self.assertTrue(runtime.start_entered.wait(timeout=1.0))

        bypass_result = controller.emergency_bypass("during_startup")
        self.assertEqual(bypass_result.status, RuntimeStatus.BYPASS)
        runtime.release_start.set()
        worker.join(timeout=1.0)

        self.assertFalse(worker.is_alive())
        self.assertEqual(activation_result[0].status, RuntimeStatus.BYPASS)
        self.assertNotIn(("enable", False), runtime.calls)
        self.assertEqual(controller.snapshot.status, RuntimeStatus.BYPASS)
        self.assertFalse(runtime.enabled)

    def test_exit_during_initialization_stops_partial_runtime(self):
        runtime = FakeRuntime(block_start=True)
        controller = RuntimeController(lambda: runtime)
        activation_result = []
        worker = Thread(target=lambda: activation_result.append(controller.activate()))
        worker.start()
        self.assertTrue(runtime.start_entered.wait(timeout=1.0))

        exit_result = controller.close()
        self.assertEqual(exit_result.status, RuntimeStatus.OFF)
        runtime.release_start.set()
        worker.join(timeout=1.0)

        self.assertFalse(worker.is_alive())
        self.assertNotIn(("enable", False), runtime.calls)
        self.assertGreaterEqual(runtime.calls.count("stop"), 1)
        self.assertEqual(controller.snapshot.status, RuntimeStatus.OFF)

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
