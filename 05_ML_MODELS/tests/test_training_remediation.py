from pathlib import Path
import sys
import tempfile
import unittest

import pandas as pd

ML_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ML_ROOT))

from common.training import (  # noqa: E402
    METADATA_COLUMNS,
    _load_source_window_groups,
    _validate_window_index,
    model_factories,
)


class TrainingRemediationTests(unittest.TestCase):
    def test_distance_and_linear_models_scale_only_inside_the_pipeline(self):
        factories = model_factories()
        knn = factories["KNN"]()
        logistic = factories["Logistic Regression"]()
        self.assertIn("scaler", knn.named_steps)
        self.assertIn("scaler", logistic.named_steps)
        self.assertNotIn("scaler", factories["Random Forest"]().named_steps)
        self.assertIn("scaler", factories["SVM"]().named_steps)
        classifier = logistic.named_steps["classifier"]
        self.assertEqual(classifier.solver, "lbfgs")
        self.assertEqual(classifier.max_iter, 5000)

    def test_window_index_is_reconciled_to_source_trial_and_condition(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source_path = root / "source.csv"
            index_path = root / "window_index.csv"
            source = pd.DataFrame({
                "participant_id": ["P1"] * 6,
                "session_id": [1] * 6,
                "trial_id": [2] * 6,
                "tremor_status": [0] * 6,
                "task": ["normal"] * 6,
                "elapsed_sec": [0.0, 0.05, 0.10, 0.15, 0.20, 0.25],
            })
            source.to_csv(source_path, index=False)
            groups = _load_source_window_groups(source_path, "tremor_status")
            _, _, bounds = groups[("P1", "1", "2", 0)]
            start, end, details = bounds[0]
            index = pd.DataFrame([{
                "window_id": "train_P1_1_2_TS0_W0000", "split": "train",
                "participant_id": "P1", "session_id": 1, "trial_id": 2,
                "original_task": "normal", "label": "Navigation", "tremor_status": 0,
                "window_start_sec": details["window_start_sec"],
                "window_end_sec": details["window_end_sec"],
                "window_duration_sec": details["window_duration_sec"],
                "n_events": details["n_events"],
            }])
            index.to_csv(index_path, index=False)
            feature_frame = index.loc[:, list(METADATA_COLUMNS)].copy()
            feature_frame["window_duration_sec"] = index["window_duration_sec"]
            feature_frame["n_events"] = index["n_events"]
            result = _validate_window_index(
                index_path=index_path, feature_frame=feature_frame,
                feature_name="train_ml_features.csv", source_groups=groups,
            )
            self.assertEqual(result["result"], "PASSED")
            self.assertEqual(result["window_count"], 1)

            index.loc[0, "n_events"] = 4
            index.to_csv(index_path, index=False)
            with self.assertRaises(ValueError):
                _validate_window_index(
                    index_path=index_path, feature_frame=feature_frame,
                    feature_name="train_ml_features.csv", source_groups=groups,
                )


if __name__ == "__main__":
    unittest.main()
