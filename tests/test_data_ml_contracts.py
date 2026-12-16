import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
import warnings

import numpy as np
import pandas as pd


REPO_ROOT = Path(__file__).resolve().parents[1]
IDLE_SCRIPT_DIR = REPO_ROOT / "03_SYNTHETIC_TREMOR_GENERATION" / "scripts"
GENERATION_ROOT = REPO_ROOT / "03_SYNTHETIC_TREMOR_GENERATION"
WINDOWING_FILE = REPO_ROOT / "05_ML_MODELS" / "common" / "windowing.py"
sys.path.insert(0, str(IDLE_SCRIPT_DIR))
sys.path.insert(0, str(GENERATION_ROOT))

import add_idle_rows
from src.config import REQUIRED_COLUMNS
from src.data_loader import load_data
from src.tremor_model import _unit_normals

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
                unit = "seconds" if scale == 1.0 else "milliseconds"
                source = self.make_idle_trial(scale)
                before = source.copy(deep=True)
                generated = add_idle_rows.generate_idle_rows(source, timestamp_unit=unit)
                self.assertGreaterEqual(len(generated), 2998)
                self.assertLessEqual(len(generated), 2999)
                self.assertEqual(add_idle_rows.get_timestamp_scale(source, unit), scale)
                self.assertTrue(source.equals(before))
                self.assertAlmostEqual(
                    (generated.iloc[1]["timestamp"] - generated.iloc[0]["timestamp"])
                    / scale,
                    0.01,
                    places=8,
                )
                self.assertAlmostEqual(float(generated["elapsed_sec"].max()), 29.99, places=2)

    def test_idle_reconstruction_rejects_unit_that_conflicts_with_schema_values(self):
        source = self.make_idle_trial(1000.0)
        with self.assertRaisesRegex(ValueError, "conflicts"):
            add_idle_rows.generate_idle_rows(source, timestamp_unit="seconds")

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
        windows, metadata = windowing.create_trial_windows(
            pd.DataFrame(rows), timestamp_unit="seconds"
        )
        self.assertGreater(len(windows), 1)
        self.assertEqual(len(windows), len(metadata))
        self.assertTrue(all(item["n_events"] >= windowing.MIN_EVENTS for item in metadata))
        features = windowing.extract_window_features(windows[0])
        self.assertIn("velocity_mean", features)
        self.assertIn("held_fraction", features)
        expected_order = json.loads(
            (REPO_ROOT / "05_ML_MODELS" / "models" / "feature_columns.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(list(features), expected_order)
        self.assertNotIn("drag", expected_order)
        self.assertFalse(
            set(expected_order)
            & {"label", "task", "original_task", "tremor_status", "participant_id", "session_id", "trial_id"}
        )

        prepared = windowing._prepare_trial_for_windowing(
            pd.DataFrame(rows), timestamp_unit="seconds"
        )
        arrays = windowing._prepare_feature_arrays(prepared)
        for window, meta in zip(windows, metadata):
            start_pos = int(window.index[0])
            stop_pos = int(window.index[-1]) + 1
            fast_features = windowing._extract_window_features_from_arrays(
                arrays, start_pos, stop_pos
            )
            reference_features = windowing.extract_window_features(window)
            self.assertEqual(list(fast_features), expected_order)
            self.assertEqual(list(reference_features), expected_order)
            np.testing.assert_allclose(
                list(fast_features.values()),
                list(reference_features.values()),
                rtol=1e-12,
                atol=1e-12,
                equal_nan=True,
            )
            bounds = list(windowing._iter_trial_window_bounds(prepared))
            matching = next(
                item for item in bounds if item[0] == start_pos and item[1] == stop_pos
            )
            self.assertEqual(matching[2], meta)
            pd.testing.assert_frame_equal(
                window,
                prepared.iloc[start_pos:stop_pos].copy(),
            )

    def test_window_timestamp_units_are_explicit(self):
        frame = pd.DataFrame({"timestamp": [1000.0, 1100.0, 1200.0]})
        seconds = windowing.add_elapsed_seconds(frame, "seconds")
        milliseconds = windowing.add_elapsed_seconds(frame, "milliseconds")
        self.assertEqual(seconds["elapsed_sec"].tolist(), [0.0, 100.0, 200.0])
        self.assertEqual(milliseconds["elapsed_sec"].tolist(), [0.0, 0.1, 0.2])
        with self.assertRaises(ValueError):
            windowing.add_elapsed_seconds(frame, "guess")

    def test_window_timestamp_values_must_be_finite(self):
        frame = pd.DataFrame({"timestamp": [0.0, float("nan")]})
        with self.assertRaisesRegex(ValueError, "finite numeric values"):
            windowing.add_elapsed_seconds(frame, "seconds")

    def test_process_dataset_can_skip_expanded_events_without_changing_ml_schema(self):
        rows = pd.DataFrame(
            {
                "participant_id": ["P1"] * 24,
                "session_id": [1] * 24,
                "trial_id": [7] * 24,
                "task": ["normal"] * 24,
                "timestamp": [index * 0.1 for index in range(12)] * 2,
                "event": ["move"] * 24,
                "drag": pd.array([True, False, pd.NA] * 8, dtype="boolean"),
                "tremor_status": [0] * 12 + [1] * 12,
            }
        )
        with tempfile.TemporaryDirectory() as temp_dir:
            input_path = Path(temp_dir) / "events.csv"
            output_path = Path(temp_dir) / "window_run"
            rows.to_csv(input_path, index=False)
            windowing.process_dataset(
                str(input_path),
                str(output_path),
                "test",
                timestamp_unit="seconds",
                write_event_windows=False,
            )
            features = pd.read_csv(output_path / "test_ml_features.csv")
            index = pd.read_csv(output_path / "test_window_index.csv")
            clean = pd.read_csv(output_path / "test_clean_ml_features.csv")
            tremor = pd.read_csv(output_path / "test_tremor_ml_features.csv")
            expected_order = json.loads(
                (REPO_ROOT / "05_ML_MODELS" / "models" / "feature_columns.json").read_text(
                    encoding="utf-8"
                )
            )
            self.assertEqual(list(c for c in features if c in expected_order), expected_order)
            self.assertEqual(set(features.label), {"Navigation"})
            self.assertEqual(set(features.original_task), {"normal"})
            self.assertEqual(len(features), len(index))
            self.assertEqual(set(index.tremor_status), {0, 1})
            self.assertGreater(len(clean), 0)
            self.assertGreater(len(tremor), 0)
            self.assertEqual(len(features), len(clean) + len(tremor))
            self.assertTrue(index.window_id.str.contains("TS0_").any())
            self.assertTrue(index.window_id.str.contains("TS1_").any())
            self.assertFalse((output_path / "test_windowed_events.csv").exists())

    def test_condition_aware_windows_never_cross_condition_or_trial_keys(self):
        rows = []
        groups = [
            ("P1", "S1", "T1", 0),
            ("P1", "S1", "T1", 1),
            ("P2", "S1", "T1", 0),
            ("P1", "S2", "T1", 0),
            ("P1", "S1", "T2", 0),
        ]
        for participant, session, trial, condition in groups:
            for index in range(10):
                rows.append({
                    "participant_id": participant,
                    "session_id": session,
                    "trial_id": trial,
                    "task": "normal",
                    "timestamp": index * 0.1,
                    "event": "move",
                    "tremor_status": condition,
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

        with tempfile.TemporaryDirectory() as temp_dir:
            input_path = Path(temp_dir) / "condition_events.csv"
            output_path = Path(temp_dir) / "condition_run"
            pd.DataFrame(rows).to_csv(input_path, index=False)
            windowing.process_dataset(
                str(input_path), str(output_path), "test",
                timestamp_unit="seconds", write_event_windows=True,
            )

            index = pd.read_csv(output_path / "test_window_index.csv")
            events = pd.read_csv(output_path / "test_windowed_events.csv")
            clean_features = pd.read_csv(output_path / "test_clean_ml_features.csv")
            tremor_features = pd.read_csv(output_path / "test_tremor_ml_features.csv")
            clean_index = pd.read_csv(output_path / "test_clean_window_index.csv")
            tremor_index = pd.read_csv(output_path / "test_tremor_window_index.csv")

            self.assertTrue(index.window_id.is_unique)
            self.assertTrue(clean_index.window_id.is_unique)
            self.assertTrue(tremor_index.window_id.is_unique)
            self.assertFalse(set(clean_index.window_id) & set(tremor_index.window_id))
            self.assertEqual(set(clean_features.tremor_status), {0})
            self.assertEqual(set(tremor_features.tremor_status), {1})
            self.assertEqual(set(clean_index.window_id), set(clean_features.window_id))
            self.assertEqual(set(tremor_index.window_id), set(tremor_features.window_id))
            self.assertEqual(set(index.label), {"Navigation"})
            self.assertEqual(set(index.original_task), {"normal"})

            per_window = events.groupby("window_id", dropna=False)
            for _, window_events in per_window:
                for key in ("participant_id", "session_id", "trial_id", "task", "tremor_status"):
                    self.assertEqual(window_events[key].nunique(dropna=False), 1)
                self.assertEqual(
                    int(window_events["window_tremor_status"].iloc[0]),
                    int(window_events["tremor_status"].iloc[0]),
                )

            feature_order = json.loads(
                (REPO_ROOT / "05_ML_MODELS" / "models" / "feature_columns.json").read_text(
                    encoding="utf-8"
                )
            )
            self.assertEqual(len(feature_order), 46)
            self.assertNotIn("tremor_status", feature_order)
            self.assertEqual(
                [column for column in pd.read_csv(output_path / "test_ml_features.csv", nrows=0).columns if column in feature_order],
                feature_order,
            )

    def test_condition_aware_windowing_rejects_missing_or_unknown_status(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            for invalid_value in (2, None):
                with self.subTest(invalid_value=invalid_value):
                    rows = pd.DataFrame({
                        "participant_id": ["P1"] * 10,
                        "session_id": ["S1"] * 10,
                        "trial_id": ["T1"] * 10,
                        "task": ["normal"] * 10,
                        "timestamp": [index * 0.1 for index in range(10)],
                        "event": ["move"] * 10,
                        "tremor_status": [0] * 9 + [invalid_value],
                    })
                    input_path = Path(temp_dir) / f"bad_condition_{invalid_value}.csv"
                    rows.to_csv(input_path, index=False)
                    with self.assertRaisesRegex(ValueError, "0/1 condition values"):
                        windowing.process_dataset(
                            str(input_path), str(Path(temp_dir) / f"out_{invalid_value}"), "test",
                            timestamp_unit="seconds", write_event_windows=False,
                        )

    def test_elapsed_seconds_time_axis_handles_inconsistent_timestamp_field(self):
        frame = pd.DataFrame({
            "participant_id": ["P1"] * 10,
            "session_id": ["S1"] * 10,
            "trial_id": ["T1"] * 10,
            "task": ["normal"] * 10,
            "timestamp": [index * 0.1 if index < 5 else 500.0 + index * 10 for index in range(10)],
            "elapsed_sec": [index * 0.1 for index in range(10)],
            "event": ["move"] * 10,
            "tremor_status": [0] * 10,
        })
        with tempfile.TemporaryDirectory() as temp_dir:
            input_path = Path(temp_dir) / "inconsistent_clock.csv"
            output_path = Path(temp_dir) / "elapsed_axis_run"
            frame.to_csv(input_path, index=False)
            summary = windowing.process_dataset(
                str(input_path), str(output_path), "test",
                timestamp_unit="seconds", write_event_windows=False,
                time_column="elapsed_sec",
            )
            index = pd.read_csv(output_path / "test_window_index.csv")
        self.assertEqual(summary["time_column"], "elapsed_sec")
        self.assertEqual(summary["time_column_unit"], "seconds")
        self.assertEqual(float(index.window_start_sec.max()), 0.5)
        self.assertTrue((index.window_end_sec - index.window_start_sec <= 0.5 + 1e-12).all())

    def test_approved_task_mapping_uses_exact_four_display_names(self):
        self.assertEqual(
            windowing.TASK_TO_FINAL_LABEL,
            {
                "fast": "Navigation",
                "normal": "Navigation",
                "slow": "Navigation",
                "click": "Clicking",
                "double_click": "Clicking",
                "precision": "Clicking",
                "target_selection": "Clicking",
                "drag": "Dragging",
                "idle": "Idle",
            },
        )
        self.assertEqual(windowing.FINAL_LABELS, ["Navigation", "Clicking", "Dragging", "Idle"])

    def test_nullable_drag_write_read_preserves_values_missingness_and_rows(self):
        frame = pd.DataFrame({column: [0, 0, 0] for column in REQUIRED_COLUMNS})
        frame["participant_id"] = ["P1", "P1", "P1"]
        frame["session_id"] = [1, 1, 1]
        frame["trial_id"] = [1, 1, 1]
        frame["task"] = ["idle", "idle", "idle"]
        frame["event"] = ["move", "move", "move"]
        frame["drag"] = pd.array([True, False, pd.NA], dtype="boolean")
        before_rows = len(frame)
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "nullable_drag.csv"
            frame.to_csv(path, index=False)
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                loaded = load_data(path)
        self.assertEqual(len(loaded), before_rows)
        self.assertEqual(str(loaded["drag"].dtype), "boolean")
        self.assertEqual(loaded["drag"].iloc[0], True)
        self.assertEqual(loaded["drag"].iloc[1], False)
        self.assertTrue(pd.isna(loaded["drag"].iloc[2]))
        self.assertEqual(len(caught), 0)

    def test_idle_reconstruction_keeps_missing_drag_nullable(self):
        source = self.make_idle_trial(1.0)
        source["drag"] = pd.array([True, pd.NA], dtype="boolean")
        before = source.copy(deep=True)
        generated = add_idle_rows.generate_idle_rows(source, timestamp_unit="seconds")
        self.assertTrue(source.equals(before))
        self.assertEqual(str(generated["drag"].dtype), "boolean")
        self.assertTrue(generated["drag"].isna().all())

    def test_synthetic_tremor_direction_does_not_backfill_from_future(self):
        nx, ny = _unit_normals(
            x=np.array([0.0, 0.0, 0.0]),
            y=np.array([0.0, 1.0, 2.0]),
            dt=np.array([0.0, 1.0, 1.0]),
        )
        self.assertEqual((nx[0], ny[0]), (0.0, 1.0))
        self.assertAlmostEqual(nx[1], -1.0)
        self.assertAlmostEqual(ny[1], 0.0)


if __name__ == "__main__":
    unittest.main()
