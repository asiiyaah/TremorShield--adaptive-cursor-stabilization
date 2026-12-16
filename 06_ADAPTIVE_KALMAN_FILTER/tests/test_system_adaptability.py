"""Portable adaptation checks across synthetic event rates and intervals."""

from __future__ import annotations

from pathlib import Path
import sys
import math
import unittest

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from tremorshield_filter import FilterParameters, MouseSample  # noqa: E402
from tremorshield_filter.filters.adaptive_kalman import AdaptiveKalmanFilter  # noqa: E402


PARAMETERS = FilterParameters(600.0, 4.0, 0.3, 0.001, 0.2)


class SamplingAdaptabilityTests(unittest.TestCase):
    def test_adaptive_filter_uses_actual_dt_at_multiple_synthetic_event_rates(self):
        for rate_hz in (60.0, 125.0, 500.0):
            with self.subTest(rate_hz=rate_hz):
                adaptive = AdaptiveKalmanFilter()
                observed_intervals = []
                previous_t = None
                for sequence in range(1, 41):
                    timestamp = sequence / rate_hz
                    sample = MouseSample(
                        timestamp_s=timestamp,
                        x_px=100.0 * timestamp + (0.4 if sequence % 2 else -0.4),
                        y_px=35.0 * timestamp,
                        sequence=sequence,
                    )
                    result = adaptive.update(sample, PARAMETERS)
                    if previous_t is not None:
                        observed_intervals.append(result.metrics.dt_s)
                        self.assertTrue(PARAMETERS.min_dt_s <= result.metrics.dt_s <= PARAMETERS.max_dt_s)
                    previous_t = timestamp
                    snapshot = adaptive.adaptation_snapshot
                    self.assertTrue(math.isfinite(result.x_px) and math.isfinite(result.y_px))
                    self.assertGreaterEqual(snapshot.q_scale, adaptive.config.min_q_scale)
                    self.assertLessEqual(snapshot.q_scale, adaptive.config.max_q_scale)
                self.assertTrue(all(abs(dt - 1.0 / rate_hz) < 1e-9 for dt in observed_intervals))

    def test_irregular_intervals_are_used_without_assuming_a_fixed_device_rate(self):
        adaptive = AdaptiveKalmanFilter()
        intervals = (0.004, 0.011, 0.006, 0.018, 0.003, 0.025, 0.008)
        timestamp = 1.0
        previous_t = None
        measured = []
        for sequence, dt in enumerate(intervals, start=1):
            timestamp += dt
            sample = MouseSample(
                timestamp_s=timestamp,
                x_px=80.0 * timestamp,
                y_px=25.0 * timestamp,
                sequence=sequence,
            )
            result = adaptive.update(sample, PARAMETERS)
            if previous_t is not None:
                measured.append(result.metrics.dt_s)
            previous_t = timestamp
        # First update initializes the filter, so check intervals after it.
        self.assertEqual(len(measured), len(intervals) - 1)
        for actual, expected in zip(measured, intervals[1:]):
            self.assertAlmostEqual(actual, expected, places=9)


if __name__ == "__main__":
    unittest.main()
