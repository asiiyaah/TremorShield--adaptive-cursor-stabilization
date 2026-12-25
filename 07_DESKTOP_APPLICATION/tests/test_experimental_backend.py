from __future__ import annotations

from dataclasses import replace
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "07_DESKTOP_APPLICATION/src"))
sys.path.insert(0, str(ROOT / "06_ADAPTIVE_KALMAN_FILTER/src"))
from tremorshield_desktop.services.ml_contract import (
    FEATURE_COLUMNS_V1, FeatureVector, InferencePrediction, ModelUnavailableError,
)
from tremorshield_desktop.services.sklearn_backend import (
    PipelineContract, SklearnPipelineBackend, canonical_label, check_runtime,
)


class BackendTests(unittest.TestCase):
    def test_named_order_and_numeric_validation(self):
        values = [0.0] * 46
        FeatureVector.from_named("1.0.0", 1, FEATURE_COLUMNS_V1, values)
        for names, vals in [(FEATURE_COLUMNS_V1[::-1], values),
                            (FEATURE_COLUMNS_V1, values[:-1]),
                            (FEATURE_COLUMNS_V1, [float("inf")] + values[1:])]:
            with self.assertRaises(ValueError):
                FeatureVector.from_named("1.0.0", 1, names, vals)
        FeatureVector.from_named("1.0.0", 1, FEATURE_COLUMNS_V1, [float("nan")] + values[1:])
        with self.assertRaises(ValueError):
            InferencePrediction("idle", 1, 1, 2, "v", "1.0.0", confidence=float("nan"))

    def test_dependency_checks_fail_before_loading(self):
        deployment = SimpleNamespace(dependency_versions=(), supported_python="3.12")
        with self.assertRaises(ModelUnavailableError):
            check_runtime(deployment)
        with self.assertRaises(ValueError):
            canonical_label(0)
        self.assertEqual(canonical_label("Navigation"), "navigation")

    def test_verified_pipeline_connection_with_mock_loader(self):
        import numpy as np
        from sklearn.impute import SimpleImputer
        from sklearn.preprocessing import StandardScaler
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import Pipeline

        # Unfitted objects with stubbed prediction methods. No artifact is loaded.
        imputer = SimpleImputer(strategy="median")
        imputer.n_features_in_ = 46
        imputer.feature_names_in_ = np.array(FEATURE_COLUMNS_V1)
        classifier = LogisticRegression()
        classifier.classes_ = np.array(["Clicking", "Dragging", "Idle", "Navigation"])
        pipeline = Pipeline([("imputer", imputer), ("scaler", StandardScaler()),
                             ("classifier", classifier)])
        deployment = SimpleNamespace(model_version="approved-fixture", feature_schema_version="1.0.0",
            supported_labels=("navigation", "clicking", "dragging", "idle"),
            trusted_artifacts=(SimpleNamespace(filename="model_metadata.json"),))
        with tempfile.TemporaryDirectory() as folder:
            metadata = dict(model_version=deployment.model_version, feature_schema_version="1.0.0", label_schema_version="1.0.0",
                feature_order=list(FEATURE_COLUMNS_V1), class_labels=list(deployment.supported_labels),
                estimator="LogisticRegression", pipeline_steps=["SimpleImputer", "StandardScaler",
                "LogisticRegression"], probability=True)
            path = Path(folder) / "model_metadata.json"
            path.write_text(json.dumps(metadata))
            bundle = SimpleNamespace(directory=folder, artifact_path="never-opened.joblib", deployment=deployment)
            manager = mock.Mock()
            backend = SklearnPipelineBackend(manager)
            with mock.patch("tremorshield_desktop.services.sklearn_backend.check_runtime"), \
                 mock.patch("joblib.load", return_value=pipeline) as loader, \
                 mock.patch.object(pipeline, "predict", return_value=["Navigation"]) as predict, \
                 mock.patch.object(pipeline, "predict_proba", return_value=[[.1, .2, .1, .6]]):
                backend.load(bundle)
                manager.verify_bundle.assert_called_once_with(bundle)
                loader.assert_called_once_with("never-opened.joblib")
                result = backend.predict(FeatureVector("1.0.0", 10, (0.0,) * 46))
                self.assertEqual((result.label, result.confidence, result.valid_until_s), ("navigation", .6, 10.5))
                self.assertEqual(tuple(predict.call_args.args[0].columns), FEATURE_COLUMNS_V1)
                with self.assertRaises(ValueError):
                    backend.predict(FeatureVector("1.0.0", 10, (float("nan"),) * 46))
                backend.close()
                with self.assertRaises(ModelUnavailableError.__base__):
                    backend.predict(FeatureVector("1.0.0", 10, (0.0,) * 46))
            metadata["feature_order"].reverse()
            path.write_text(json.dumps(metadata))
            with self.assertRaises(ModelUnavailableError):
                PipelineContract.read(bundle)


if __name__ == "__main__":
    unittest.main()
