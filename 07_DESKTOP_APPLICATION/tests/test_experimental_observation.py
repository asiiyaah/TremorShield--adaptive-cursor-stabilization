from dataclasses import replace
from pathlib import Path
import sys
import tempfile
from time import perf_counter
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_ml_integration import make_deployment, FakeDownloader, FakeBackend, feature, wait_for
from tremorshield_desktop.services.experimental_inference import ExperimentalInference
from tremorshield_desktop.services.inference_service import AsyncInferenceService, InferenceState
from tremorshield_desktop.services.live_features import ViewportFrame
from tremorshield_desktop.services.model_manager import ModelManager
from tremorshield_desktop.services.prediction_adapter import PredictionAdapter
from tremorshield_filter.windows_io.events import MouseIoEvent


class ObservationTests(unittest.TestCase):
    def test_expired_future_and_missing_windows_are_never_inferred(self):
        deployment, contents = make_deployment()
        with tempfile.TemporaryDirectory() as directory:
            manager = ModelManager(deployment, model_directory=directory, downloader=FakeDownloader(contents))
            manager.prepare()
            backend = FakeBackend()
            adapter = PredictionAdapter(model_version="test-1", feature_schema_version="schema-test-1")
            service = AsyncInferenceService(manager, lambda: backend, adapter, clock=lambda: 10.1,
                                            max_window_age_s=.5)
            service.start()
            try:
                self.assertTrue(service.wait_until_ready(2))
                service.submit(feature(9))
                self.assertTrue(wait_for(lambda: service.snapshot.expired_windows == 1))
                service.submit(feature(11))
                self.assertTrue(wait_for(lambda: service.snapshot.invalid_windows == 1))
                service.submit(feature(10, float("nan")))
                self.assertTrue(wait_for(lambda: service.snapshot.invalid_windows == 2))
                self.assertEqual(backend.predicted, [])
                service.submit(feature(10))
                self.assertTrue(wait_for(lambda: adapter.latest(10.1) is not None))
                self.assertIsNone(adapter.latest(11))
            finally:
                service.stop()
            self.assertIsNone(adapter.latest(10.1))

    def test_slow_prediction_expires_before_publication(self):
        deployment, contents = make_deployment()
        now = [10.1]
        class SlowBackend(FakeBackend):
            def predict(self, features):
                result = super().predict(features)
                now[0] = 10.6
                return result
        with tempfile.TemporaryDirectory() as directory:
            manager = ModelManager(deployment, model_directory=directory, downloader=FakeDownloader(contents))
            manager.prepare()
            adapter = PredictionAdapter(model_version="test-1", feature_schema_version="schema-test-1")
            service = AsyncInferenceService(manager, SlowBackend, adapter, clock=lambda: now[0],
                                            max_window_age_s=.5)
            service.start()
            try:
                self.assertTrue(service.wait_until_ready(2))
                service.submit(feature(10))
                self.assertTrue(wait_for(lambda: service.snapshot.expired_windows == 1))
                self.assertIsNone(adapter.latest(10.6))
            finally:
                service.stop()

    def test_live_events_reach_observer_without_cursor_output(self):
        deployment, contents = make_deployment()
        deployment = replace(deployment, feature_schema_version="1.0.0")
        class ObservingBackend(FakeBackend):
            def predict(self, features):
                self.predicted.append(features)
                from tremorshield_desktop.services.ml_contract import InferencePrediction
                return InferencePrediction("Navigation", len(self.predicted), features.window_end_s,
                    features.window_end_s + 2, "test-1", "1.0.0", confidence=.75)
        with tempfile.TemporaryDirectory() as directory:
            manager = ModelManager(deployment, model_directory=directory, downloader=FakeDownloader(contents))
            manager.prepare()
            backend = ObservingBackend()
            with mock.patch("tremorshield_desktop.services.experimental_inference.SklearnPipelineBackend",
                            return_value=backend):
                session = ExperimentalInference(manager, ViewportFrame(0, 0, 1000, 800, 1000, 800), ttl_s=2)
                session.start()
                try:
                    self.assertTrue(session.inference.wait_until_ready(2))
                    start = perf_counter() - .7
                    for i in range(25):
                        self.assertFalse(session.offer(MouseIoEvent(start+i*.025, 100+i, 100, i, "move")))
                    self.assertTrue(wait_for(lambda: session.snapshot()[1] is not None, timeout=8))
                    state, prediction, error = session.snapshot()
                    self.assertEqual(prediction.label, "navigation")
                    self.assertEqual(state.last_confidence, .75)
                    self.assertIsNotNone(state.last_latency_s)
                    self.assertIsNone(error)
                finally:
                    self.assertTrue(session.stop())
                self.assertIsNone(session.snapshot()[1])


if __name__ == "__main__":
    unittest.main()
