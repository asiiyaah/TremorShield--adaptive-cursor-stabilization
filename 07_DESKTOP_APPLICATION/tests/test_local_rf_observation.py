"""Local model checks. Real model tests require explicit opt in."""
import os
from pathlib import Path
import sys
import tempfile
from time import perf_counter, sleep
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from tremorshield_desktop.services.local_model import LocalRFManager
from tremorshield_desktop.services.ml_contract import FeatureVector, ModelIntegrityError
from tremorshield_desktop.services.experimental_inference import PassiveObservation


class LocalRFTests(unittest.TestCase):
    def test_wrong_file_rejected_before_loading(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "random_forest.joblib"
            path.write_bytes(b"invalid")
            manager = LocalRFManager(path)
            with patch("joblib.load") as load:
                with self.assertRaises(ModelIntegrityError):
                    manager.prepare()
                load.assert_not_called()

    def test_observer_stops_after_geometry_failure(self):
        observer = PassiveObservation(LocalRFManager(), geometry_reader=lambda: (_ for _ in ()).throw(ValueError("geometry")))
        observer.start()
        deadline = perf_counter() + 5
        while observer.active and perf_counter() < deadline:
            sleep(.01)
        self.assertFalse(observer.active)
        self.assertEqual(observer.snapshot()[0], "Failed")
        self.assertIn("geometry", observer.snapshot()[4])

    def test_passive_observer_can_stop_and_restart(self):
        rect = SimpleNamespace(left=0, top=0, width=1920, height=1080)
        geometry = SimpleNamespace(topology=SimpleNamespace(monitors=[1], virtual=rect))
        session = Mock()
        session.snapshot.return_value = (SimpleNamespace(state=SimpleNamespace(value="ready"),
            last_confidence=.9, last_latency_s=.1, error=None), None, None)
        session.stop.return_value = True
        source = Mock()
        source.input_alive = True
        with patch("tremorshield_desktop.services.experimental_inference.ExperimentalInference",
                   return_value=session):
            observer = PassiveObservation(LocalRFManager(), geometry_reader=lambda: geometry,
                                          source_factory=lambda: source)
            for _ in range(2):
                self.assertTrue(observer.start())
                deadline = perf_counter() + 5
                while observer.snapshot()[0] != "ready" and perf_counter() < deadline:
                    sleep(.02)
                self.assertEqual(observer.snapshot()[0], "ready")
                observer.stop()
                while observer.active and perf_counter() < deadline:
                    sleep(.02)
                self.assertFalse(observer.active)
                self.assertEqual(observer.snapshot()[0], "Stopped")
        self.assertEqual(source.start.call_count, 2)
        self.assertEqual(source.stop.call_count, 2)

    @unittest.skipUnless(os.environ.get("TREMORSHIELD_TEST_LOCAL_RF") == "1", "requires authorized local model")
    def test_actual_model_async_prediction_expiry_and_restart(self):
        import pandas as pd
        from tremorshield_desktop.services.ml_contract import FEATURE_COLUMNS_V1
        from tremorshield_desktop.services.inference_service import AsyncInferenceService
        from tremorshield_desktop.services.prediction_adapter import PredictionAdapter
        from tremorshield_desktop.services.sklearn_backend import SklearnPipelineBackend
        manager = LocalRFManager()
        adapter = PredictionAdapter(model_version=manager.deployment.model_version,
                                    feature_schema_version="1.0.0")
        service = AsyncInferenceService(manager, lambda: SklearnPipelineBackend(manager, ttl_s=2),
                                        adapter, max_window_age_s=2)
        path = Path(__file__).resolve().parents[2] / "05_ML_MODELS/data/windows/actual_final_windows/test_ml_features.csv"
        row = pd.read_csv(path, nrows=1).loc[:, list(FEATURE_COLUMNS_V1)].iloc[0]
        values = tuple(float(v) for v in row)
        try:
            for _ in range(2):
                service.start()
                self.assertTrue(service.wait_until_ready(30), service.snapshot.error)
                service.submit(FeatureVector("1.0.0", perf_counter(), values))
                deadline = perf_counter() + 5
                result = None
                while result is None and perf_counter() < deadline:
                    result = adapter.latest(perf_counter())
                    sleep(.02)
                self.assertIsNotNone(result, service.snapshot.error)
                self.assertIn(result.label, ("navigation", "clicking", "dragging", "idle"))
                self.assertTrue(0 <= service.snapshot.last_confidence <= 1)
                self.assertIsNone(adapter.latest(result.valid_until_s))
                service.submit(FeatureVector("1.0.0", perf_counter() - 10, values))
                deadline = perf_counter() + 2
                while not service.snapshot.expired_windows and perf_counter() < deadline:
                    sleep(.02)
                self.assertGreater(service.snapshot.expired_windows, 0)
                self.assertTrue(service.stop(10))
        finally:
            service.stop(10)
