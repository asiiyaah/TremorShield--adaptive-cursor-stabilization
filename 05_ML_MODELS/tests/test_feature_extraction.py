from __future__ import annotations

from dataclasses import replace
import importlib.util
import json
import math
from pathlib import Path
import sys
import unittest

import numpy as np
import pandas as pd


REPO_ROOT = Path(__file__).resolve().parents[2]
COMMON = REPO_ROOT / "05_ML_MODELS" / "common"
FIXTURE = Path(__file__).resolve().parent / "fixtures" / "feature_extraction" / "offline_golden.json"
sys.path.insert(0, str(COMMON))

from feature_extraction import (  # noqa: E402
    FEATURE_EXTRACTION_API_VERSION,
    FeatureWindow,
    FeatureInputError,
    extract_prepared_feature_window,
    extract_trial_feature_windows,
)
from schema import load_ml_schema  # noqa: E402

spec = importlib.util.spec_from_file_location("reference_windowing", COMMON / "windowing.py")
reference_windowing = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(reference_windowing)


class CanonicalFeatureExtractionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixtures = json.loads(FIXTURE.read_text(encoding="utf-8"))
        cls.schema = load_ml_schema()

    @staticmethod
    def decode_expected(mapping):
        return {key: (np.nan if value is None else value) for key, value in mapping.items()}

    def test_fixture_outputs_match_legacy_dataframe_extractor(self):
        for fixture in self.fixtures["cases"]:
            with self.subTest(case=fixture["name"]):
                self.assertTrue(fixture["scenario"])
                frame = pd.DataFrame(fixture["input_rows"])
                legacy_windows, legacy_meta = reference_windowing.create_trial_windows(
                    frame, timestamp_unit="seconds"
                )
                expected = fixture["expected"]
                self.assertEqual(len(legacy_windows), len(expected["windows"]))
                for old_window, old_meta, expected_window in zip(
                    legacy_windows, legacy_meta, expected["windows"]
                ):
                    self.assertEqual(old_meta, expected_window["metadata"])
                    old_features = reference_windowing.extract_window_features(old_window)
                    decoded = self.decode_expected(expected_window["features"])
                    self.assertEqual(tuple(old_features), self.schema.feature_columns)
                    np.testing.assert_allclose(
                        [old_features[name] for name in self.schema.feature_columns],
                        [decoded[name] for name in self.schema.feature_columns],
                        rtol=0,
                        atol=0,
                        equal_nan=True,
                    )

    def test_public_api_matches_legacy_values_order_nan_and_window_acceptance(self):
        for fixture in self.fixtures["cases"]:
            with self.subTest(case=fixture["name"]):
                result = extract_trial_feature_windows(
                    pd.DataFrame(fixture["input_rows"]),
                    timestamp_unit="seconds",
                    coordinate_unit=fixture["coordinate_unit"],
                )
                self.assertEqual(
                    self.schema.task_mapping[fixture["input_rows"][0]["task"]],
                    fixture["approved_interaction_class"],
                )
                expected = fixture["expected"]
                self.assertEqual(result.status, expected["status"])
                self.assertEqual(len(result.windows), len(expected["windows"]))
                for actual, expected_window in zip(result.windows, expected["windows"]):
                    self.assertEqual(actual.api_version, FEATURE_EXTRACTION_API_VERSION)
                    self.assertEqual(actual.feature_schema_version, self.schema.feature_schema_version)
                    self.assertEqual(actual.feature_names, tuple(fixture["feature_order"]))
                    self.assertEqual(actual.coordinate_unit, fixture["coordinate_unit"])
                    self.assertEqual(actual.event_count, expected_window["metadata"]["n_events"])
                    actual_map = actual.as_mapping()
                    expected_map = self.decode_expected(expected_window["features"])
                    self.assertEqual(tuple(actual_map), self.schema.feature_columns)
                    for name in self.schema.feature_columns:
                        left, right = actual_map[name], expected_map[name]
                        if name in {
                            "n_events", "n_move_events", "n_press_events", "n_release_events",
                            "n_double_click_events", "n_button_changes",
                        }:
                            self.assertEqual(left, right)
                        elif math.isnan(float(right)):
                            self.assertTrue(math.isnan(float(left)), name)
                        else:
                            self.assertAlmostEqual(float(left), float(right), places=12, msg=name)
                if fixture["name"] == "zero_path_idle":
                    self.assertTrue(math.isnan(result.windows[0].as_mapping()["path_straightness"]))
                    self.assertEqual(result.windows[0].as_mapping()["held_move_ratio"], 0.0)
                if fixture["name"] == "press_crosses_window_start":
                    self.assertGreater(len(result.windows), 1)
                    self.assertEqual(result.windows[0].as_mapping()["held_at_end"], 1.0)

    def test_schema_and_training_columns_are_one_exact_order(self):
        feature_columns = json.loads(
            (REPO_ROOT / "05_ML_MODELS" / "models" / "feature_columns.json").read_text(encoding="utf-8")
        )
        metadata = json.loads(
            (REPO_ROOT / "05_ML_MODELS" / "models" / "training_metadata.json").read_text(encoding="utf-8")
        )
        self.assertEqual(tuple(feature_columns), self.schema.feature_columns)
        self.assertEqual(tuple(metadata["feature_columns"]), self.schema.feature_columns)
        self.assertEqual(len(self.schema.feature_columns), 46)
        self.assertEqual(
            self.schema.class_labels,
            ("Navigation", "Clicking", "Dragging", "Idle"),
        )
        self.assertNotIn("tremor_status", self.schema.feature_columns)
        self.assertNotIn("label", self.schema.feature_columns)

    def test_invalid_missing_or_mixed_trial_input_is_not_filled_with_zeros(self):
        rows = self.fixtures["cases"][0]["input_rows"]
        missing = pd.DataFrame(rows).drop(columns=["velocity_observed"])
        with self.assertRaisesRegex(FeatureInputError, "velocity_observed"):
            extract_trial_feature_windows(missing, timestamp_unit="seconds")

        mixed = pd.DataFrame(rows)
        mixed["tremor_status"] = [0, 0, 0, 1, 1]
        with self.assertRaisesRegex(FeatureInputError, "tremor_status"):
            extract_trial_feature_windows(mixed, timestamp_unit="seconds")

    def test_duplicate_timestamps_are_stably_preserved_and_bad_times_rejected(self):
        fixture = next(case for case in self.fixtures["cases"] if case["name"] == "duplicate_timestamp")
        result = extract_trial_feature_windows(
            pd.DataFrame(fixture["input_rows"]), timestamp_unit="seconds"
        )
        self.assertEqual(result.status, "complete")
        self.assertEqual(result.windows[0].event_count, 5)

        invalid_rows = [dict(row) for row in fixture["input_rows"]]
        invalid_rows[2]["timestamp"] = float("inf")
        with self.assertRaisesRegex(ValueError, "finite numeric values"):
            extract_trial_feature_windows(pd.DataFrame(invalid_rows), timestamp_unit="seconds")

    def test_nonmonotonic_batch_timestamps_sort_to_the_legacy_result(self):
        fixture = next(case for case in self.fixtures["cases"] if case["name"] == "irregular_negative")
        frame = pd.DataFrame(fixture["input_rows"])
        expected = extract_trial_feature_windows(frame, timestamp_unit="seconds")
        shuffled = frame.iloc[[3, 0, 4, 2, 1]].reset_index(drop=True)
        actual = extract_trial_feature_windows(shuffled, timestamp_unit="seconds")
        self.assertEqual(actual.status, "complete")
        self.assertEqual(len(actual.windows), len(expected.windows))
        for left, right in zip(expected.windows, actual.windows):
            np.testing.assert_allclose(left.values, right.values, rtol=0, atol=0, equal_nan=True)

    def test_millisecond_input_preserves_offline_seconds_features(self):
        fixture = next(case for case in self.fixtures["cases"] if case["name"] == "irregular_negative")
        seconds_frame = pd.DataFrame(fixture["input_rows"])
        milliseconds_frame = seconds_frame.copy(deep=True)
        milliseconds_frame["timestamp"] *= 1000.0
        seconds = extract_trial_feature_windows(seconds_frame, timestamp_unit="seconds")
        milliseconds = extract_trial_feature_windows(milliseconds_frame, timestamp_unit="milliseconds")
        self.assertEqual(len(seconds.windows), len(milliseconds.windows))
        for left, right in zip(seconds.windows, milliseconds.windows):
            self.assertEqual(left.window_start_sec, right.window_start_sec)
            self.assertEqual(left.window_end_sec, right.window_end_sec)
            np.testing.assert_allclose(
                left.values, right.values, rtol=1e-12, atol=1e-12, equal_nan=True
            )

    def test_timestamp_unit_contract_and_equivalent_elapsed_seconds(self):
        fixture = next(case for case in self.fixtures["cases"] if case["name"] == "irregular_negative")
        timestamp_frame = pd.DataFrame(fixture["input_rows"])
        from_timestamp = extract_trial_feature_windows(
            timestamp_frame, timestamp_unit="seconds", time_column="timestamp"
        )
        prepared = reference_windowing._prepare_trial_for_windowing(
            timestamp_frame, "seconds", "timestamp"
        )
        elapsed_frame = prepared.drop(columns=["timestamp"]).copy()
        from_elapsed = extract_trial_feature_windows(
            elapsed_frame, timestamp_unit="seconds", time_column="elapsed_sec"
        )
        self.assertEqual(len(from_timestamp.windows), len(from_elapsed.windows))
        for left, right in zip(from_timestamp.windows, from_elapsed.windows):
            self.assertEqual(
                (left.window_start_sec, left.window_end_sec),
                (right.window_start_sec, right.window_end_sec),
            )
            np.testing.assert_allclose(left.values, right.values, rtol=0, atol=0, equal_nan=True)
        with self.assertRaisesRegex(FeatureInputError, "elapsed_sec is already expressed in seconds"):
            extract_trial_feature_windows(
                elapsed_frame, timestamp_unit="milliseconds", time_column="elapsed_sec"
            )

    def _prepared_arrays(self, fixture_name="navigation"):
        fixture = next(case for case in self.fixtures["cases"] if case["name"] == fixture_name)
        prepared = reference_windowing._prepare_trial_for_windowing(
            pd.DataFrame(fixture["input_rows"]), "seconds", "timestamp"
        )
        return reference_windowing._prepare_feature_arrays(prepared)

    def _extract_prepared(self, arrays, start=0, stop=5):
        return extract_prepared_feature_window(
            arrays, start, stop, window_start_sec=0.0, window_end_sec=0.5,
            coordinate_unit="normalized viewport fraction",
        )

    def test_prepared_array_bounds_and_slice_validation(self):
        arrays = self._prepared_arrays()
        for start, stop, message in (
            (-1, 2, r"nonempty \[start, stop\)"),
            (3, 3, r"nonempty \[start, stop\)"),
            (4, 2, r"nonempty \[start, stop\)"),
        ):
            with self.subTest(start=start, stop=stop):
                with self.assertRaisesRegex(FeatureInputError, message):
                    self._extract_prepared(arrays, start, stop)
        with self.assertRaisesRegex(FeatureInputError, "exceeds prepared array length"):
            self._extract_prepared(arrays, 0, 6)

    def test_prepared_array_presence_lengths_and_elapsed_validation(self):
        arrays = self._prepared_arrays()
        missing = dict(arrays)
        del missing["elapsed_sec"]
        with self.assertRaisesRegex(FeatureInputError, "elapsed_sec"):
            self._extract_prepared(missing)

        mismatched = dict(arrays)
        mismatched["observed_x"] = mismatched["observed_x"][:-1]
        with self.assertRaisesRegex(FeatureInputError, "consistent lengths"):
            self._extract_prepared(mismatched)

        nonfinite = dict(arrays)
        nonfinite["elapsed_sec"] = nonfinite["elapsed_sec"].copy()
        nonfinite["elapsed_sec"][2] = np.inf
        with self.assertRaisesRegex(FeatureInputError, "elapsed_sec must be finite"):
            self._extract_prepared(nonfinite, 0, 5)

        malformed = dict(arrays)
        malformed["velocity_observed"] = np.ones((5, 1))
        with self.assertRaisesRegex(FeatureInputError, "one-dimensional"):
            self._extract_prepared(malformed)

    def test_prepared_array_nan_feature_semantics_remain_valid(self):
        arrays = self._prepared_arrays("zero_path_idle")
        result = self._extract_prepared(arrays, 0, len(arrays["elapsed_sec"]))
        self.assertTrue(math.isnan(result.as_mapping()["path_straightness"]))

    def test_feature_window_metadata_validation(self):
        valid = extract_trial_feature_windows(
            pd.DataFrame(self.fixtures["cases"][0]["input_rows"]),
            timestamp_unit="seconds",
        ).windows[0]
        for field, value, message in (
            ("window_start_sec", np.inf, "finite seconds"),
            ("window_end_sec", np.nan, "finite seconds"),
            ("observed_duration_sec", np.inf, "finite and nonnegative"),
            ("observed_duration_sec", -0.1, "finite and nonnegative"),
            ("event_count", True, "nonnegative integer"),
            ("event_count", 1.5, "nonnegative integer"),
            ("event_count", -1, "nonnegative integer"),
            ("coordinate_unit", "  ", "coordinate_unit must be explicit"),
            ("values", tuple(np.inf if i == 0 else v for i, v in enumerate(valid.values)),
             "never infinite"),
            ("window_end_sec", valid.window_start_sec - 1, "precedes its start"),
        ):
            with self.subTest(field=field, value=value):
                with self.assertRaisesRegex(FeatureInputError, message):
                    replace(valid, **{field: value})
        nan_values = tuple(np.nan if i == 0 else v for i, v in enumerate(valid.values))
        self.assertTrue(math.isnan(replace(valid, values=nan_values).values[0]))

    def test_empty_one_event_and_coalesced_incomplete_inputs_are_explicit(self):
        case = next(item for item in self.fixtures["cases"] if item["name"] == "navigation")
        frame = pd.DataFrame(case["input_rows"])
        columns = list(frame.columns)
        empty = extract_trial_feature_windows(pd.DataFrame(columns=columns), timestamp_unit="seconds")
        empty_without_columns = extract_trial_feature_windows(pd.DataFrame(), timestamp_unit="seconds")
        one = extract_trial_feature_windows(frame.iloc[:1], timestamp_unit="seconds")
        after_coalescing = extract_trial_feature_windows(frame.iloc[[0, 2, 3, 4]], timestamp_unit="seconds")
        self.assertEqual(empty.status, "incomplete")
        self.assertEqual(empty_without_columns.status, "incomplete")
        self.assertEqual(one.status, "incomplete")
        self.assertEqual(after_coalescing.status, "incomplete")
        self.assertEqual(empty.windows, ())
        self.assertEqual(one.windows, ())

    def test_window_end_is_exclusive_and_windows_overlap_at_stride(self):
        case = next(item for item in self.fixtures["cases"] if item["name"] == "navigation")
        rows = [dict(row) for row in case["input_rows"]]
        last = dict(rows[-1])
        last["timestamp"] = 0.5
        last["observed_x"] = 100.0
        rows.append(last)
        result = extract_trial_feature_windows(pd.DataFrame(rows), timestamp_unit="seconds")
        self.assertEqual(result.status, "complete")
        self.assertEqual(result.windows[0].window_start_sec, 0.0)
        self.assertEqual(result.windows[0].window_end_sec, 0.5)
        self.assertEqual(result.windows[0].event_count, 5)
        self.assertEqual(result.windows[0].as_mapping()["x_range"], 4.0)
        self.assertAlmostEqual(result.windows[1].window_start_sec, 0.1)
        self.assertEqual(result.windows[1].event_count, 5)

    def test_button_state_is_rebuilt_with_legacy_single_bit_semantics(self):
        case = next(item for item in self.fixtures["cases"] if item["name"] == "navigation")
        frame = pd.DataFrame(case["input_rows"]).drop(
            columns=["tremor_status", "participant_id", "session_id", "trial_id", "task"]
        )
        frame["event"] = ["move", "press", "press", "release", "move"]
        # The public input does not need precomputed button-state columns.
        result = extract_trial_feature_windows(frame, timestamp_unit="seconds")
        self.assertEqual(result.status, "complete")
        features = result.windows[0].as_mapping()
        self.assertEqual(features["n_press_events"], 2)
        self.assertEqual(features["n_release_events"], 1)
        self.assertEqual(features["n_button_changes"], 2)
        self.assertEqual(features["held_at_start"], 0.0)
        self.assertEqual(features["held_at_end"], 0.0)

        missing_release = frame.copy(deep=True)
        missing_release["event"] = ["move", "press", "move", "move", "move"]
        held = extract_trial_feature_windows(missing_release, timestamp_unit="seconds")
        self.assertEqual(held.windows[0].as_mapping()["held_at_end"], 1.0)

    def test_nan_and_infinite_numeric_features_follow_legacy_finite_filter(self):
        case = next(item for item in self.fixtures["cases"] if item["name"] == "navigation")
        frame = pd.DataFrame(case["input_rows"])
        frame.loc[1, "velocity_observed"] = np.nan
        frame.loc[2, "velocity_observed"] = np.inf
        result = extract_trial_feature_windows(frame, timestamp_unit="seconds")
        self.assertEqual(result.status, "complete")
        mapping = result.windows[0].as_mapping()
        self.assertTrue(math.isfinite(mapping["velocity_mean"]))
        self.assertAlmostEqual(mapping["velocity_mean"], 20.0 / 3.0, places=12)
        self.assertTrue(all(not math.isinf(float(value)) for value in result.windows[0].values))

    def test_uniform_coordinate_scale_changes_scale_sensitive_features(self):
        case = next(item for item in self.fixtures["cases"] if item["name"] == "navigation")
        original = pd.DataFrame(case["input_rows"])
        scaled = original.copy(deep=True)
        for column in (
            "observed_x", "observed_y", "dx_observed", "dy_observed",
            "vx_observed", "vy_observed", "velocity_observed", "acceleration_observed",
        ):
            scaled[column] = scaled[column] * 2
        left = extract_trial_feature_windows(original, timestamp_unit="seconds").windows[0].as_mapping()
        right = extract_trial_feature_windows(scaled, timestamp_unit="seconds").windows[0].as_mapping()
        self.assertAlmostEqual(right["path_length"], 2 * left["path_length"])
        self.assertAlmostEqual(right["velocity_mean"], 2 * left["velocity_mean"])
        self.assertAlmostEqual(right["path_straightness"], left["path_straightness"])


if __name__ == "__main__":
    unittest.main()
