from __future__ import annotations

from pathlib import Path
import os
import sys
import tempfile
import time
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
DESKTOP_SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(DESKTOP_SRC))

from PySide6.QtWidgets import QApplication  # noqa: E402
from tremorshield_desktop.application import DesktopApplication  # noqa: E402
from tremorshield_desktop.diagnostics_widget import DiagnosticsWidget, collect_diagnostics  # noqa: E402
from tremorshield_desktop.runtime_controller import RuntimeController, RuntimeStatus  # noqa: E402
from tremorshield_desktop.settings import SettingsStore  # noqa: E402


class FakeDiagnosticsRuntime:
    def __init__(self, diagnostic_snapshot=None):
        self.enabled = False
        self.snapshot = diagnostic_snapshot
        self.read_count = 0

    def start(self):
        pass

    def enable(self, *, acknowledge_output_recovery=False):
        self.enabled = True

    def emergency_bypass(self, reason="emergency_bypass"):
        self.enabled = False

    def disable(self):
        self.enabled = False

    def stop(self, timeout_s=2.0):
        self.enabled = False
        return True

    def diagnostics(self):
        self.read_count += 1
        if isinstance(self.snapshot, Exception):
            raise self.snapshot
        return self.snapshot


class DesktopDiagnosticsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt_app = QApplication.instance() or QApplication(["tremorshield-diagnostic-tests"])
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

    def test_uninitialized_runtime_reports_unavailable_without_factory_call(self):
        calls = []
        controller = RuntimeController(lambda: calls.append("create"))
        snapshot = collect_diagnostics(controller)
        self.assertFalse(snapshot.available)
        self.assertEqual(snapshot.runtime_status, "OFF")
        self.assertIn("unavailable", snapshot.message.lower())
        self.assertEqual(calls, [])
        self.assertIsNone(controller.runtime)

    def test_active_runtime_displays_only_actual_diagnostics_values(self):
        from types import SimpleNamespace

        actual = SimpleNamespace(
            started=True,
            input_alive=True,
            enabled=True,
            bypass_reason=None,
            native_event_count=23,
            intercepted_event_count=8,
            injected_event_count=3,
            callback_mean_us=24.125,
            callback_max_us=None,
            queue_wait_mean_ms=0.75,
            processing_mean_ms=1.25,
            input_to_output_mean_ms=4.5,
            input_to_output_max_ms=9.0,
            queue_depth=1,
            queue_max_depth=4,
            queue_capacity=512,
            overflow_count=0,
            coalesced_move_count=2,
            dropped_movement_count=1,
            rejected_transition_count=0,
            cancelled_transition_count=0,
            stale_sample_count=1,
            processing_delay_count=0,
            output_failure_count=0,
            output_faulted=False,
            last_output_error=None,
            raw_restoration_success_count=2,
            raw_restoration_failure_count=0,
            dropped_after_output_fault_count=0,
            uncertain_button_state=False,
            input_order_error_count=0,
            worker_alive=True,
            shutdown_clean=None,
        )
        runtime = FakeDiagnosticsRuntime(actual)
        runtime.pipeline = SimpleNamespace(
            adaptation_snapshot=SimpleNamespace(
                adaptive_factor=1.25,
                innovation_norm_px=2.5,
                measurement_sigma_px=0.75,
                q_scale=1.5,
            )
        )
        controller = RuntimeController(lambda: runtime)
        self.assertEqual(controller.activate().status, RuntimeStatus.ON)
        widget = DiagnosticsWidget(controller)
        self.addCleanup(widget.deleteLater)
        widget.refresh_button.click()
        self.assertTrue(self._wait(lambda: widget._worker is None and widget.rows.rowCount() > 0))
        self.assertEqual(runtime.read_count, 2)  # One health reconciliation and one diagnostics read.
        self.assertIn("23", [widget.rows.itemAt(i, widget.rows.ItemRole.FieldRole).widget().text() for i in range(widget.rows.rowCount())])
        labels = [widget.rows.itemAt(i, widget.rows.ItemRole.LabelRole).widget().text() for i in range(widget.rows.rowCount())]
        self.assertIn("Native events", labels)
        self.assertIn("Input runtime", labels)
        self.assertIn("Filter state", labels)
        self.assertIn("Residual Q scale", labels)
        field_values = [widget.rows.itemAt(i, widget.rows.ItemRole.FieldRole).widget().text() for i in range(widget.rows.rowCount())]
        self.assertIn("Active", field_values)
        self.assertIn("Operating", field_values)
        self.assertIn("1.500", field_values)
        self.assertIn("Unavailable", [widget.rows.itemAt(i, widget.rows.ItemRole.FieldRole).widget().text() for i in range(widget.rows.rowCount())])

    def test_runtime_without_api_and_diagnostics_errors_are_clear(self):
        class NoDiagnostics:
            def start(self): pass
            def enable(self, *, acknowledge_output_recovery=False): self.enabled = True
            def emergency_bypass(self, reason="emergency_bypass"): self.enabled = False
            def stop(self, timeout_s=2.0): return True
            enabled = False

        controller = RuntimeController(NoDiagnostics)
        controller.activate()
        unavailable = collect_diagnostics(controller)
        self.assertFalse(unavailable.available)
        self.assertIn("does not expose", unavailable.message)

        broken = RuntimeController(lambda: FakeDiagnosticsRuntime(OSError("snapshot failed")))
        broken.activate()
        snapshot = collect_diagnostics(broken)
        self.assertFalse(snapshot.available)
        self.assertIn("snapshot failed", snapshot.message)

    def test_application_diagnostics_navigation_uses_worker_and_does_not_create_runtime(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        factories = []
        desktop = DesktopApplication(
            self.qt_app,
            runtime_factory=lambda: factories.append("runtime"),
            developer_mode=True,
            settings_store=SettingsStore(Path(temp.name) / "settings.json"),
        )
        self.addCleanup(lambda: (
            desktop.onboarding_dialog.hide() if desktop.onboarding_dialog is not None else None,
            desktop.tray.hide(),
            desktop.close_logging(),
            self.qt_app.processEvents(),
        ))
        desktop.tray.diagnostics_action.trigger()
        self.assertEqual(desktop.dashboard.tabs.currentWidget(), desktop.diagnostics_widget)
        self.assertTrue(self._wait(lambda: desktop.diagnostics_widget._worker is None))
        self.assertIn("unavailable", desktop.diagnostics_widget.availability.text().lower())
        self.assertEqual(factories, [])
        self.assertIsNone(desktop.runtime_controller.runtime)


if __name__ == "__main__":
    unittest.main()
