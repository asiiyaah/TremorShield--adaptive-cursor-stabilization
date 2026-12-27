"""Portable event simulations and opt-in checks against the authorized forest."""
from collections import Counter
import os
from pathlib import Path
import sys
from threading import Event
from time import perf_counter
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_ml_integration as fixtures
from tremorshield_desktop.services.inference_metrics import InferenceMetrics
from tremorshield_desktop.services.live_features import LiveFeatureBuffer, ViewportFrame
from tremorshield_filter.windows_io.events import MouseIoEvent


def sequence(mode):
    for i in range(33):
        kind = "move"
        if mode == "clicking":
            kind = "left_down" if i in (4, 14, 24) else "left_up" if i in (5, 15, 25) else "move"
        if mode == "dragging":
            kind = "left_down" if i == 3 else "left_up" if i == 29 else "move"
        x = 400 if mode == "idle" else 100 + i * 12
        y = 300 if mode == "idle" else 100 + i * 5
        yield MouseIoEvent(10 + i * .025, x, y, i, kind)


class ReliabilityTests(unittest.TestCase):
    def test_publication_notifies_after_adapter_is_readable(self):
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            service, adapter, _ = fixtures.AsyncInferenceTests().setup_service(directory)
            notified = Event()
            service.on_publish = notified.set
            service.start()
            try:
                self.assertTrue(service.wait_until_ready(2))
                service.submit(fixtures.feature())
                self.assertTrue(notified.wait(2))
                self.assertIsNotNone(adapter.latest(10.1))
            finally:
                self.assertTrue(service.stop())

    def test_latest_pending_request_and_queue_wait_are_counted(self):
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            backend = fixtures.FakeBackend(blocked=True)
            service, _, _ = fixtures.AsyncInferenceTests().setup_service(directory, backend=backend)
            metrics = service.metrics = InferenceMetrics()
            service.start()
            try:
                self.assertTrue(service.wait_until_ready(2))
                service.submit(fixtures.feature(10, 1))
                self.assertTrue(backend.entered_predict.wait(2))
                service.submit(fixtures.feature(10, 2))
                service.submit(fixtures.feature(10, 3))
                self.assertEqual(service._queue.qsize(), 1)
                backend.release_predict.set()
                self.assertTrue(fixtures.wait_for(lambda: len(backend.predicted) == 2))
                self.assertEqual(backend.predicted[-1].values[0], 3)
                counts = metrics.snapshot()["counts"]
                self.assertEqual(counts["pending_requests_replaced"], 1)
                self.assertEqual(counts["inference_queue_peak"], 1)
                self.assertIn("queue_wait", metrics.snapshot()["seconds"])
            finally:
                backend.release_predict.set()
                self.assertTrue(service.stop())

    def test_no_requests_before_ready(self):
        entered, release = Event(), Event()
        class SlowLoad(fixtures.FakeBackend):
            def load(self, bundle):
                entered.set()
                release.wait(5)
                super().load(bundle)
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            service, _, backend = fixtures.AsyncInferenceTests().setup_service(directory, backend=SlowLoad())
            metrics = service.metrics = InferenceMetrics()
            service.start()
            try:
                self.assertTrue(entered.wait(2))
                for _ in range(20):
                    self.assertFalse(service.submit(fixtures.feature()))
                self.assertEqual(service._queue.qsize(), 0)
                release.set()
                self.assertTrue(service.wait_until_ready(2))
                self.assertTrue(service.submit(fixtures.feature()))
                self.assertTrue(fixtures.wait_for(lambda: len(backend.predicted) == 1))
                self.assertEqual(metrics.snapshot()["counts"]["requests_before_ready_discarded"], 20)
            finally:
                release.set()
                self.assertTrue(service.stop())

    def test_window_rejection_and_stationary_semantics(self):
        metrics = InferenceMetrics()
        buffer = LiveFeatureBuffer(ViewportFrame(0, 0, 1000, 800, 1000, 800),
                                   browser_double_click=False, metrics=metrics)
        self.assertFalse(buffer.push(MouseIoEvent(10, 1, 1, 0, "move")))
        self.assertFalse(buffer.push(MouseIoEvent(11, 1, 1, 1, "move")))
        self.assertGreater(buffer.rejection_reasons["insufficient_events"], 0)
        self.assertEqual(buffer.rejected_windows, sum(buffer.rejection_reasons.values()))
        buffer.reset()
        windows = [w for e in sequence("idle") for w in buffer.push(e)]
        self.assertTrue(windows)
        self.assertTrue(all(w.vector.as_mapping()["path_length"] == 0 for w in windows))
        self.assertFalse(buffer.push(MouseIoEvent(9, 1, 1, 100, "move")))
        self.assertEqual(metrics.snapshot()["counts"]["event_discarded_invalid_timing_or_sequence"], 1)

    def test_dragging_preserves_button_history(self):
        buffer = LiveFeatureBuffer(ViewportFrame(0, 0, 1000, 800, 1000, 800),
                                   browser_double_click=False)
        windows = [w for e in sequence("dragging") for w in buffer.push(e)]
        self.assertTrue(any(w.vector.as_mapping()["path_while_held"] > 0 for w in windows))
        self.assertTrue(any(w.vector.as_mapping()["held_at_end"] == 1 for w in windows))


@unittest.skipUnless(os.environ.get("TREMORSHIELD_TEST_LOCAL_RF") == "1", "requires authorized local model")
class ActualEventTests(unittest.TestCase):
    def test_controlled_contexts(self):
        from tremorshield_desktop.services.local_model import LocalRFManager
        from tremorshield_desktop.services.sklearn_backend import SklearnPipelineBackend
        manager = LocalRFManager()
        backend = SklearnPipelineBackend(manager)
        backend.load(manager.bundle_for_verified_load(Event()))
        try:
            for mode in ("navigation", "clicking", "dragging", "idle"):
                buffer = LiveFeatureBuffer(ViewportFrame(0, 0, 1000, 800, 1000, 800),
                                           browser_double_click=False)
                windows = [w for e in sequence(mode) for w in buffer.push(e)]
                self.assertTrue(windows)
                predictions = [backend.predict(w.vector) for w in windows]
                counts = Counter(p.label for p in predictions)
                print(f"controlled {mode}: {dict(counts)}", flush=True)
                for p in predictions:
                    self.assertIn(p.label, ("navigation", "clicking", "dragging", "idle"))
                    self.assertTrue(0 <= p.confidence <= 1)
        finally:
            backend.close()


if __name__ == "__main__":
    unittest.main()
