import importlib.util
import sys
import unittest
from pathlib import Path

import pandas as pd


REPO_ROOT = Path(__file__).resolve().parents[1]
IDLE_SCRIPT_DIR = REPO_ROOT / "03_SYNTHETIC_TREMOR_GENERATION" / "scripts"
WINDOWING_FILE = REPO_ROOT / "05_ML_MODELS" / "common" / "windowing.py"
sys.path.insert(0, str(IDLE_SCRIPT_DIR))

import add_idle_rows

spec = importlib.util.spec_from_file_location("tremorshield_windowing", WINDOWING_FILE)
windowing = importlib.util.module_from_spec(spec)
spec.loader.exec_module(windowing)


class TimestampAndWindowContractTests(unittest.TestCase):
    def make_idle_trial(self, scale):
        rows = []
        for index in range(2):
            row = {column: None for column in add_idle_rows.EXPECTED_COLUMNS}
            row.update({
                "participant_id": "P1",
                "session_id": 1,
                "trial_id": 1,
                "task": "idle",
                "timestamp": index * 0.5 * scale + 10 * scale,
                "elapsed_sec": index * 0.5,
                "dt": 0.5,
                "x": 100.0,
                "y": 100.0,
                "screen_width": 800,
                "screen_height": 600,
                "x_normalized": 0.125,
                "y_normalized": 1 / 6,
                "dx": 0.0,
                "dy": 0.0,
                "velocity": 0.0,
                "acceleration": 0.0,
                "direction_change": 0.0,
            })
            rows.append(row)
        return pd.DataFrame(rows, columns=add_idle_rows.EXPECTED_COLUMNS)

    def test_idle_reconstruction_supports_seconds_and_milliseconds(self):
        for scale in (1.0, 1000.0):
            with self.subTest(timestamp_scale=scale):
                source = self.make_idle_trial(scale)
                before = source.copy(deep=True)
                generated = add_idle_rows.generate_idle_rows(source)
                self.assertGreaterEqual(len(generated), 2998)
                self.assertLessEqual(len(generated), 2999)
                self.assertEqual(add_idle_rows.get_timestamp_scale(source), scale)
                self.assertTrue(source.equals(before))
                self.assertAlmostEqual(
                    (generated.iloc[1]["timestamp"] - generated.iloc[0]["timestamp"])
                    / scale,
                    0.01,
                    places=8,
                )
                self.assertAlmostEqual(float(generated["elapsed_sec"].max()), 29.99, places=2)

    def test_windowing_produces_overlapping_windows_and_features(self):
        rows = []
        for index in range(12):
            rows.append({
                "participant_id": "P1",
                "session_id": 1,
                "trial_id": 1,
                "task": "normal",
                "timestamp": index * 0.1,
                "event": "press" if index == 2 else ("release" if index == 3 else "move"),
                "observed_x": float(index),
                "observed_y": float(index * 2),
                "dx_observed": 1.0,
                "dy_observed": 2.0,
                "vx_observed": 10.0,
                "vy_observed": 20.0,
                "velocity_observed": 22.36,
                "acceleration_observed": 0.5,
                "direction_change_observed": 0.1,
            })
        windows, metadata = windowing.create_trial_windows(pd.DataFrame(rows))
        self.assertGreater(len(windows), 1)
        self.assertEqual(len(windows), len(metadata))
        self.assertTrue(all(item["n_events"] >= windowing.MIN_EVENTS for item in metadata))
        features = windowing.extract_window_features(windows[0])
        self.assertIn("velocity_mean", features)
        self.assertIn("held_fraction", features)

    def test_current_task_mapping_is_four_class_and_provisional(self):
        self.assertEqual(
            set(windowing.TASK_TO_FINAL_LABEL.values()),
            {"navigation", "clicking", "dragging", "idle"},
        )
        self.assertEqual(windowing.TASK_TO_FINAL_LABEL["target_selection"], "clicking")


if __name__ == "__main__":
    unittest.main()
