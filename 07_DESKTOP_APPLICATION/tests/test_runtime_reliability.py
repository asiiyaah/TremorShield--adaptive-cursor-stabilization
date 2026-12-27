"""Runtime reliability tests using simulated input and workers."""
import os
from pathlib import Path
import sys
import tempfile
from threading import Event
import unittest
import warnings
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_ml_integration as fixtures
from tremorshield_filter.windows_io.events import MouseIoEvent
from tremorshield_desktop.services.inactivity import InactivityMonitor
from tremorshield_desktop.services.experimental_inference import ExperimentalInference
from tremorshield_desktop.services.live_features import ViewportFrame
from tremorshield_desktop.services.inference_metrics import InferenceMetrics


class RuntimeReliabilityTests(unittest.TestCase):
    def test_probe_overlapping_motion_keeps_health_without_confirming_idle(self):
        monitor = InactivityMonitor()
        monitor.activity(MouseIoEvent(10.1, 5, 6, 1, "move"))
        monitor.check(healthy=True, buttons_down=False, position=(5, 6), checked_at=10)
        self.assertTrue(monitor.capture_available(10.2))
        self.assertIsNone(monitor.current(11.2))
        self.assertEqual(monitor.diagnostic_health()["probes_overlapping_input"], 1)
        monitor.check(healthy=False, buttons_down=None, position=None, checked_at=11.2)
        self.assertFalse(monitor.capture_available(11.3))
        self.assertEqual(monitor.health_reason(11.3), "native_probe_failed")

    def test_activity_windows_and_outside_frame_counts(self):
        metrics = InferenceMetrics()
        metrics.set_activity(10, 40)
        self.assertEqual([metrics.activity_at(t) for t in (11, 21, 31, 41, 50)],
                         ["navigation", "clicking", "dragging", "idle", "unguided"])
        from tremorshield_desktop.services.live_features import LiveFeatureBuffer
        buffer = LiveFeatureBuffer(ViewportFrame(0, 0, 100, 100, 100, 100),
                                   browser_double_click=False, metrics=metrics)
        buffer.push(MouseIoEvent(10, 100, 20, 0, "move"))
        counts = metrics.snapshot()["counts"]
        self.assertEqual(counts["outside_edge_right"], 1)
        self.assertEqual(metrics.snapshot()["pixels"]["outside_distance_px"]["max"], 1)

    def test_diagnostic_failure_returns_clean_json(self):
        import contextlib
        import importlib.util
        import io
        import json
        path = Path(__file__).resolve().parents[2] / "scripts/experimental_inference.py"
        spec = importlib.util.spec_from_file_location("diagnostic_test", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        output = io.StringIO()
        with patch.object(module, "read_windows_geometry", side_effect=OSError("unavailable")), \
             patch.object(sys, "argv", [str(path)]), contextlib.redirect_stdout(output):
            self.assertEqual(module.main(), 1)
        result = json.loads(output.getvalue())
        self.assertIn("unavailable", result["errors"][0])
        self.assertEqual(result["shutdown"], {})

    def test_inactivity_requires_healthy_capture_and_released_buttons(self):
        monitor = InactivityMonitor()
        monitor.activity(MouseIoEvent(10, 5, 6, 1, "move"))
        def check(t, healthy=True, buttons=False, position=(5, 6)):
            monitor.check(healthy=healthy, buttons_down=buttons, position=position, checked_at=t)
        check(11, buttons=None)
        self.assertIsNone(monitor.current(11))
        check(11.1, buttons=True)
        self.assertIsNone(monitor.current(11.1))
        check(11.2, healthy=False)
        self.assertIsNone(monitor.current(11.2))
        check(11.3, position=(9, 6))
        self.assertIsNone(monitor.current(11.3))
        check(11.4)
        idle = monitor.current(11.4)
        self.assertEqual((idle.label, idle.source, idle.confidence), ("idle", "inactivity", None))
        self.assertIsNone(monitor.current(12))
        check(12)
        self.assertIsNotNone(monitor.current(12))
        monitor.activity(MouseIoEvent(12.1, 7, 6, 2, "left_down", frozenset({"left"})))
        self.assertIsNone(monitor.current(12.1))
        self.assertFalse(monitor.accepts(11.9))
        check(13.2, buttons=True, position=(7, 6))
        self.assertIsNone(monitor.current(13.2))

    def test_shutdown_cancels_pending_and_waits_for_inflight(self):
        with tempfile.TemporaryDirectory() as directory:
            backend = fixtures.FakeBackend(blocked=True)
            service, adapter, _ = fixtures.AsyncInferenceTests().setup_service(directory, backend=backend)
            session = ExperimentalInference(service.model_manager, ViewportFrame(0, 0, 100, 100, 100, 100))
            session.inference = service
            session.start()
            try:
                self.assertTrue(service.wait_until_ready(2))
                service.submit(fixtures.feature())
                self.assertTrue(backend.entered_predict.wait(2))
                service.submit(fixtures.feature())
                self.assertFalse(session.stop(.01))
                backend.release_predict.set()
                self.assertTrue(session.stop(2))
                self.assertTrue(all(session.shutdown_status().values()))
                self.assertIsNone(adapter.latest(10.1))
                service.start()
                self.assertTrue(service.wait_until_ready(2))
            finally:
                backend.release_predict.set()
                session.stop(2)

    @unittest.skipUnless(os.environ.get("TREMORSHIELD_TEST_LOCAL_RF") == "1", "requires authorized local model")
    def test_empty_warning_filters_do_not_trigger_sklearn_wrapper_warning(self):
        from tremorshield_desktop.services.local_model import LocalRFManager
        from tremorshield_desktop.services.sklearn_backend import SklearnPipelineBackend
        from tremorshield_desktop.services.ml_contract import FeatureVector
        manager = LocalRFManager()
        backend = SklearnPipelineBackend(manager)
        backend.load(manager.bundle_for_verified_load(Event()))
        try:
            with warnings.catch_warnings(record=True) as caught:
                warnings.resetwarnings()
                result = backend.predict(FeatureVector("1.0.0", 10, (0.0,) * 46))
            self.assertIsNotNone(result)
            self.assertFalse(any("sklearn.utils.parallel.delayed" in str(w.message) for w in caught))
            self.assertEqual(backend._pipeline.steps[-1][1].n_jobs, 1)
        finally:
            backend.close()
