"""Stage 2 kinematics, baseline filter and replay-comparison tests."""

from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from tremorshield_filter import (  # noqa: E402
    DiscontinuityReason,
    EmaFilter,
    FilterParameters,
    MotionAnalyzer,
    MouseSample,
    ReplayObservation,
    ReplayTrajectory,
    StandardKalmanFilter,
    ValidationError,
)
from tremorshield_filter.comparison import _tracking_lag, compare_trajectory  # noqa: E402
from tremorshield_filter.experiments import build_reference_scenarios, run_reference_suite  # noqa: E402
from tremorshield_filter.filters.kalman import NumericalStabilityError  # noqa: E402


PARAMS = FilterParameters(600.0, 4.0, 0.30, 0.001, 0.20)


def s(t, x, y, seq, buttons=frozenset()):
    return MouseSample(float(t), float(x), float(y), seq, buttons)


class MotionAnalyzerTests(unittest.TestCase):
    def test_hand_calculated_velocity_and_acceleration(self):
        analyzer = MotionAnalyzer()
        first = analyzer.update(s(1.0, 0.0, 0.0, 0))
        self.assertEqual((first.dt_s, first.dx_px, first.dy_px, first.speed_px_s), (0.0, 0.0, 0.0, 0.0))
        second = analyzer.update(s(1.5, 3.0, 4.0, 1))
        self.assertAlmostEqual(second.dt_s, 0.5)
        self.assertAlmostEqual(second.dx_px, 3.0)
        self.assertAlmostEqual(second.dy_px, 4.0)
        self.assertAlmostEqual(second.speed_px_s, 10.0)
        self.assertAlmostEqual(second.acceleration_px_s2, 20.0)
        third = analyzer.update(s(1.75, 6.0, 8.0, 2))
        self.assertAlmostEqual(third.speed_px_s, 20.0)
        self.assertAlmostEqual(third.acceleration_px_s2, 40.0)
        self.assertIsNone(third.tremor_energy)
        self.assertIsNone(third.tremor_band_energy)

    def test_irregular_dt_and_bounded_history(self):
        analyzer = MotionAnalyzer(history_size=2)
        analyzer.update(s(0.0, 0, 0, 0))
        metric = analyzer.update(s(0.2, 2, 0, 1))
        self.assertAlmostEqual(metric.speed_px_s, 10.0)
        analyzer.update(s(0.25, 3, 0, 2))
        self.assertEqual(len(analyzer.history), 2)
        self.assertEqual([item.sequence for item in analyzer.history], [1, 2])

    def test_invalid_order_is_rejected_without_advancing_state(self):
        analyzer = MotionAnalyzer()
        analyzer.update(s(1, 1, 1, 5))
        with self.assertRaises(ValidationError):
            analyzer.update(s(1.1, 2, 2, 5))
        self.assertEqual(analyzer.history[-1].sequence, 5)
        with self.assertRaises(ValidationError):
            analyzer.update(s(1.0, 2, 2, 6))
        self.assertEqual(analyzer.history[-1].sequence, 5)

    def test_reset_and_gap_start_new_baseline(self):
        analyzer = MotionAnalyzer()
        analyzer.update(s(5.0, 1, 1, 100))
        analyzer.reset(DiscontinuityReason.DEVICE_RESTART)
        reset_metrics = analyzer.update(s(0.0, 8, 9, 0))
        self.assertEqual(reset_metrics.speed_px_s, 0.0)
        self.assertEqual(analyzer.last_reset_reason, DiscontinuityReason.DEVICE_RESTART)
        gap_metrics = analyzer.update(s(1.0, 10, 10, 1), max_dt_s=0.1)
        self.assertEqual(gap_metrics.dt_s, 0.0)
        self.assertEqual(gap_metrics.speed_px_s, 0.0)
        self.assertEqual(analyzer.last_reset_reason, DiscontinuityReason.TIMESTAMP_GAP)


class KalmanTests(unittest.TestCase):
    def test_initialization_prediction_correction_and_covariance(self):
        filt = StandardKalmanFilter()
        first = filt.update(s(0.0, 0.0, 0.0, 0), PARAMS)
        np.testing.assert_allclose(filt.state, [0, 0, 0, 0])
        np.testing.assert_allclose(first.x_px, 0.0)
        second = filt.update(s(0.1, 10.0, 5.0, 1), PARAMS)
        self.assertGreater(second.x_px, 9.0)
        self.assertLess(second.x_px, 10.0)
        self.assertEqual(filt.state.shape, (4,))
        self.assertEqual(filt.covariance.shape, (4, 4))
        np.testing.assert_allclose(filt.covariance, filt.covariance.T, atol=1e-10)
        self.assertGreaterEqual(float(np.linalg.eigvalsh(filt.covariance).min()), -1e-8)

    def test_constant_motion_is_deterministic_and_finite(self):
        samples = [s(i / 60, 2 * i, -i, i) for i in range(100)]
        a, b = StandardKalmanFilter(), StandardKalmanFilter()
        outputs_a = [a.update(item, PARAMS) for item in samples]
        outputs_b = [b.update(item, PARAMS) for item in samples]
        self.assertEqual(outputs_a, outputs_b)
        self.assertTrue(np.isfinite([result.x_px for result in outputs_a]).all())
        self.assertTrue(np.isfinite([result.y_px for result in outputs_a]).all())

    def test_gap_resets_velocity_and_explicit_reset_reinitializes(self):
        filt = StandardKalmanFilter()
        filt.update(s(0.0, 0, 0, 0), PARAMS)
        filt.update(s(0.05, 5, 0, 1), PARAMS)
        result = filt.update(s(1.0, 100, 20, 2), PARAMS)
        self.assertEqual(result.reset_reason, DiscontinuityReason.TIMESTAMP_GAP)
        np.testing.assert_allclose(filt.state, [100, 20, 0, 0])
        filt.reset()
        reset_result = filt.update(s(0.0, 7, 8, 0), PARAMS)
        self.assertEqual(reset_result.reset_reason, DiscontinuityReason.MANUAL_RESET)
        np.testing.assert_allclose(filt.state, [7, 8, 0, 0])

    def test_invalid_sample_does_not_advance_filter(self):
        filt = StandardKalmanFilter()
        filt.update(s(1.0, 1, 1, 0), PARAMS)
        before_state = filt.state
        with self.assertRaises(ValidationError):
            filt.update(s(1.0, 2, 2, 1), PARAMS)
        np.testing.assert_array_equal(filt.state, before_state)

    def test_solver_failure_is_reported(self):
        filt = StandardKalmanFilter()
        filt.update(s(0.0, 0, 0, 0), PARAMS)
        with mock.patch("numpy.linalg.solve", side_effect=np.linalg.LinAlgError("singular")):
            with self.assertRaises(NumericalStabilityError):
                filt.update(s(0.05, 1, 1, 1), PARAMS)
        self.assertIsNone(filt.state)
        restarted = filt.update(s(0.1, 2, 2, 2), PARAMS)
        self.assertEqual(restarted.reset_reason, DiscontinuityReason.NUMERICAL_FAILURE)

    def test_invalid_covariance_is_rejected_and_filter_resets(self):
        filt = StandardKalmanFilter()
        filt.update(s(0.0, 0, 0, 0), PARAMS)
        with mock.patch("numpy.linalg.eigvalsh", return_value=np.array([-1.0, 1.0, 1.0, 1.0])):
            with self.assertRaisesRegex(NumericalStabilityError, "positive semidefinite"):
                filt.update(s(0.05, 1, 1, 1), PARAMS)
        self.assertIsNone(filt.state)


class EmaTests(unittest.TestCase):
    def test_initialization_and_reference_interval_alpha(self):
        filt = EmaFilter(reference_dt_s=0.1)
        first = filt.update(s(0, 0, 0, 0), PARAMS)
        self.assertEqual((first.x_px, first.y_px), (0.0, 0.0))
        second = filt.update(s(0.1, 100, 40, 1), PARAMS)
        self.assertAlmostEqual(second.x_px, 30.0)
        self.assertAlmostEqual(second.y_px, 12.0)

    def test_time_normalized_alpha_across_irregular_interval(self):
        filt = EmaFilter(reference_dt_s=0.1)
        filt.update(s(0, 0, 0, 0), PARAMS)
        # Two reference intervals: effective alpha = 1 - (1 - .3)^2 = .51.
        result = filt.update(s(0.2, 100, 0, 1), PARAMS)
        self.assertAlmostEqual(result.x_px, 51.0)

    def test_reset_gap_invalid_order_and_interface(self):
        for filt in (EmaFilter(), StandardKalmanFilter()):
            first = filt.update(s(0, 0, 0, 0), PARAMS)
            self.assertEqual(first.interaction_source, "fallback")
            with self.assertRaises(ValidationError):
                filt.update(s(0, 1, 1, 1), PARAMS)  # below min_dt
            reset = filt.update(s(0.05, 10, 0, 1), PARAMS)
            gap = filt.update(s(1.0, 20, 0, 2), PARAMS)
            self.assertEqual(gap.reset_reason, DiscontinuityReason.TIMESTAMP_GAP)
            filt.reset()
            self.assertEqual(filt.update(s(0, 5, 5, 0), PARAMS).reset_reason, DiscontinuityReason.MANUAL_RESET)


class ReplayComparisonTests(unittest.TestCase):
    def test_ground_truth_is_preserved_separately_from_observed_csv(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "trajectory.csv"
            path.write_text(
                "timestamp_s,x_px,y_px,sequence,intended_x_px,intended_y_px\n0,1,2,0,0,0\n",
                encoding="utf-8",
            )
            frame = next(ReplayTrajectory.from_csv(path).replay())
            self.assertEqual((frame.sample.x_px, frame.sample.y_px), (1.0, 2.0))
            self.assertEqual((frame.intended_x_px, frame.intended_y_px), (0.0, 0.0))

    def test_reference_scenarios_cover_requested_conditions(self):
        scenarios = build_reference_scenarios()
        required = {
            "stationary_cursor_noise", "straight_line", "diagonal_motion", "slow_motion",
            "fast_motion", "direction_changes", "synthetic_tremor", "sudden_movement_and_hold",
            "irregular_sampling", "long_timestamp_gap", "coordinate_discontinuity_reset",
            "click_pause", "drag_like_movement",
        }
        self.assertEqual(set(scenarios), required)
        self.assertTrue(any(frame.reset_reason == DiscontinuityReason.TIMESTAMP_GAP
                            for frame in scenarios["long_timestamp_gap"].replay()))
        self.assertTrue(any(frame.reset_reason == DiscontinuityReason.COORDINATE_RESET
                            for frame in scenarios["coordinate_discontinuity_reset"].replay()))

    def test_comparison_reports_metrics_and_machine_readable_json(self):
        trajectory = build_reference_scenarios()["sudden_movement_and_hold"]
        report = compare_trajectory(trajectory, PARAMS, scenario="step")
        self.assertEqual(set(report.methods), {"raw", "ema", "standard_kalman"})
        for metrics in report.methods.values():
            self.assertIsNotNone(metrics.rms_position_error_px)
            self.assertIsNotNone(metrics.high_frequency_residual_energy_px2)
            self.assertIsNotNone(metrics.tracking_lag_s)
            self.assertIsNotNone(metrics.overshoot_px)
            self.assertIsNotNone(metrics.settling_time_s)
            self.assertIsNotNone(metrics.maximum_position_deviation_px)
        with tempfile.TemporaryDirectory() as temp_dir:
            target = Path(temp_dir) / "report.json"
            report.write_json(target)
            parsed = json.loads(target.read_text(encoding="utf-8"))
            self.assertEqual(parsed["scenario"], "step")
            self.assertEqual(set(parsed["methods"]), {"raw", "ema", "standard_kalman"})

    def test_tracking_lag_recovers_known_time_shift(self):
        frames = []
        for index in range(21):
            timestamp = index * 0.05
            intended_x = timestamp
            output_x = max(0.0, timestamp - 0.10)
            frame = ReplayTrajectory((ReplayObservation(
                s(timestamp, intended_x, 0.0, index), intended_x, 0.0
            ),)).replay()
            frames.append((next(frame), output_x, 0.0))
        self.assertAlmostEqual(_tracking_lag(frames, 0.2), 0.1)

    def test_suite_is_deterministic_except_runtime_timings(self):
        one = run_reference_suite(seed=4)
        two = run_reference_suite(seed=4)
        self.assertEqual(one.keys(), two.keys())
        for name in one:
            for method in one[name].methods:
                a = one[name].methods[method]
                b = two[name].methods[method]
                self.assertEqual(
                    (a.rms_position_error_px, a.high_frequency_residual_energy_px2,
                     a.tracking_lag_s, a.overshoot_px, a.settling_time_s,
                     a.maximum_position_deviation_px),
                    (b.rms_position_error_px, b.high_frequency_residual_energy_px2,
                     b.tracking_lag_s, b.overshoot_px, b.settling_time_s,
                     b.maximum_position_deviation_px),
                    name,
                )


if __name__ == "__main__":
    unittest.main()
