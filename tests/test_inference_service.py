import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import joblib
import pandas as pd
import sklearn
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

REPO_ROOT = Path(__file__).resolve().parents[1]
ML_ROOT = REPO_ROOT / "05_ML_MODELS"
sys.path.insert(0, str(ML_ROOT))
from common import inference
from common.schema import load_ml_schema


class FakeEstimator:
    def __init__(self, probabilities=True):
        schema = load_ml_schema()
        self.feature_names_in_ = np.array(schema.feature_columns, dtype=object)
        self.n_features_in_ = len(schema.feature_columns)
        self.classes_ = np.array(schema.class_labels, dtype=object)
        if not probabilities:
            self.predict_proba = None

    def predict(self, frame):
        return np.array(["Navigation"] * len(frame))

    def predict_proba(self, frame):
        return np.tile([0.7, 0.1, 0.1, 0.1], (len(frame), 1))


class InferenceServiceTests(unittest.TestCase):
    def make_manifest(self, folder, approved=True):
        schema = load_ml_schema()
        model_path = folder / "model.joblib"
        model_path.write_bytes(b"fixture; joblib loader is mocked")
        manifest = {
            "manifest_version": "2.0.0",
            "training_run_id": "fixture-run",
            "dataset_identifier": "fixture-dataset",
            "training_dataset_sha256": "1" * 64,
            "training_sha256": "1" * 64,
            "test_sha256": "2" * 64,
            "training_configuration": {"preprocessing": "median imputation", "fixture": True},
            "evaluation": {"fixture": True},
            "package_versions": {
                "scikit-learn": sklearn.__version__,
                "numpy": np.__version__,
                "joblib": joblib.__version__,
            },
            "created_utc": "2026-12-14T00:00:00+00:00",
            "source_revision": "a" * 40,
            "working_tree_dirty": False,
            "approval_status": "APPROVED" if approved else "UNVERIFIED",
            "provenance_status": "VERIFIED" if approved else "UNVERIFIED",
            "feature_schema_version": schema.feature_schema_version,
            "label_schema_version": schema.label_schema_version,
            "feature_schema_sha256": schema.feature_columns_sha256,
            "feature_order": list(schema.feature_columns),
            "class_labels": list(schema.class_labels),
            "model_name": "fixture",
            "model_version": "test-v1",
            "model_artifacts": {
                model_path.name: {
                    "model_name": "Fixture Classifier",
                    "model_version": "test-v1",
                    "sha256": inference.sha256_file(model_path),
                    "size_bytes": model_path.stat().st_size,
                }
            },
        }
        (folder / "run_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        return model_path, schema

    def test_model_is_not_deserialized_without_explicit_approval(self):
        with tempfile.TemporaryDirectory() as temp:
            model_path, _ = self.make_manifest(Path(temp), approved=False)
            with patch.object(inference.joblib, "load") as load:
                with self.assertRaisesRegex(inference.InferenceContractError, "not APPROVED"):
                    inference.load_approved_model(model_path)
                load.assert_not_called()

    def test_hash_mismatch_is_rejected_before_deserialization(self):
        with tempfile.TemporaryDirectory() as temp:
            model_path, _ = self.make_manifest(Path(temp))
            model_path.write_bytes(b"tampered")
            with patch.object(inference.joblib, "load") as load:
                with self.assertRaisesRegex(inference.InferenceContractError, "SHA-256"):
                    inference.load_approved_model(model_path)
                load.assert_not_called()

    def test_versioned_prediction_and_uncalibrated_probabilities(self):
        with tempfile.TemporaryDirectory() as temp:
            model_path, schema = self.make_manifest(Path(temp))
            with patch.object(inference.joblib, "load", return_value=FakeEstimator()):
                result = inference.predict_record(
                    model_path,
                    {name: 0.0 for name in schema.feature_columns},
                    include_probabilities=True,
                )
            self.assertEqual(result["predicted_class"], "Navigation")
            self.assertEqual(result["schema_version"], "1.0.0")
            self.assertEqual(result["probability_status"], "UNCALIBRATED_ESTIMATOR_OUTPUT")
            self.assertEqual(set(result["class_probabilities"]), set(schema.class_labels))

    def test_bad_features_rejected_and_non_probability_model_is_explicit(self):
        with tempfile.TemporaryDirectory() as temp:
            model_path, schema = self.make_manifest(Path(temp))
            values = {name: 0.0 for name in schema.feature_columns}
            values[schema.feature_columns[0]] = float("inf")
            with patch.object(inference.joblib, "load", return_value=FakeEstimator()):
                with self.assertRaisesRegex(inference.InferenceContractError, "infinite"):
                    inference.predict_record(model_path, values)
                values[schema.feature_columns[0]] = True
                with self.assertRaisesRegex(inference.InferenceContractError, "Boolean"):
                    inference.predict_record(model_path, values)
            with patch.object(inference.joblib, "load", return_value=FakeEstimator(False)):
                result = inference.predict_record(
                    model_path,
                    {name: 0.0 for name in schema.feature_columns},
                    include_probabilities=True,
                )
            self.assertEqual(result["probability_status"], "NOT_AVAILABLE")

    def test_frame_rejects_reordered_features(self):
        with tempfile.TemporaryDirectory() as temp:
            model_path, schema = self.make_manifest(Path(temp))
            features = pd.DataFrame(
                [{name: 0.0 for name in reversed(schema.feature_columns)}],
                columns=list(reversed(schema.feature_columns)),
            )
            with patch.object(inference.joblib, "load", return_value=FakeEstimator()):
                with self.assertRaisesRegex(inference.InferenceContractError, "central schema order"):
                    inference.predict_frame(model_path, features)

    def test_real_fitted_pipeline_round_trip_uses_versioned_service(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            model_path, schema = self.make_manifest(folder)
            values = np.zeros((12, len(schema.feature_columns)), dtype=float)
            values[:, 0] = np.repeat([0.0, 1.0, 2.0, 3.0], 3)
            labels = np.repeat(schema.class_labels, 3)
            train = pd.DataFrame(values, columns=schema.feature_columns)
            fitted = Pipeline([
                ("imputer", SimpleImputer(strategy="median")),
                ("classifier", LogisticRegression(max_iter=1000, random_state=7)),
            ]).fit(train, labels)
            joblib.dump(fitted, model_path)
            manifest_path = folder / "run_manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["model_artifacts"][model_path.name] = {
                "model_name": "Fixture Classifier",
                "model_version": "test-v1",
                "sha256": inference.sha256_file(model_path),
                "size_bytes": model_path.stat().st_size,
            }
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            row = {name: 0.0 for name in schema.feature_columns}
            expected = fitted.predict(pd.DataFrame([row], columns=schema.feature_columns))[0]
            result = inference.predict_record(model_path, row, include_probabilities=True)
            self.assertEqual(result["predicted_class"], expected)
            self.assertIn(result["predicted_class"], schema.class_labels)
            self.assertEqual(set(result["class_probabilities"]), set(schema.class_labels))
            frame_result = inference.predict_frame(
                model_path,
                pd.DataFrame([row], columns=schema.feature_columns),
            )
            self.assertEqual(frame_result[0]["predicted_class"], expected)


if __name__ == "__main__":
    unittest.main()
