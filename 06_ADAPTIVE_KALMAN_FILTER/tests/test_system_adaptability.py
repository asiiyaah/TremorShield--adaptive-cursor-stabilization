"""Portable adaptation checks across synthetic event rates and intervals."""

from __future__ import annotations

from pathlib import Path
import sys
import math
import unittest

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from tremorshield_filter import FilterParameters, MouseSample  # noqa: E402
from tremorshield_filter.context import ScriptedContextProvider  # noqa: E402
from tremorshield_filter.filters.adaptive_kalman import AdaptiveKalmanFilter  # noqa: E402
from tremorshield_filter.pipeline import ContextAwareAdaptiveFilter  # noqa: E402
from tremorshield_filter.policy import ParameterPolicy  # noqa: E402


PARAMETERS = FilterParameters(600.0, 4.0, 0.3, 0.001, 0.2)


class SamplingAdaptabilityTests(unittest.TestCase):
    @staticmethod
    def _context_aware_filter():
        return ContextAwareAdaptiveFilter(ScriptedContextProvider(()), ParameterPolicy())

    @staticmethod
    def _sinusoid_amplitude(values, timestamps, frequency_hz):
        start = len(values) // 4
        values = values[start:]
        timestamps = timestamps[start:]
        mean = sum(values) / len(values)
        sine = sum(
            (value - mean) * math.sin(2.0 * math.pi * frequency_hz * time_s)
            for value, time_s in zip(values, timestamps)
        )
        cosine = sum(
            (value - mean) * math.cos(2.0 * math.pi * frequency_hz * time_s)
            for value, time_s in zip(values, timestamps)
        )
        return 2.0 * math.hypot(sine, cosine) / len(values)

    def test_ordinary_moderate_strong_and_high_frequency_tremor_keep_q_bounded(self):
        scenarios = (
            (6.0, 2.0),
            (6.0, 12.0),
            (6.0, 30.0),
            (18.0, 30.0),
            (6.0, 60.0),
        )
        for frequency_hz, input_amplitude in scenarios:
            with self.subTest(frequency_hz=frequency_hz, input_amplitude=input_amplitude):
                adaptive = self._context_aware_filter()
                timestamps = []
                observed = []
                output = []
                maximum_q_scale = 0.0
                for sequence in range(720):
                    timestamp = sequence / 120.0
                    x_px = 1000.0 + input_amplitude * math.sin(
                        2.0 * math.pi * frequency_hz * timestamp
                    )
                    result = adaptive.update(
                        MouseSample(timestamp, x_px, 1000.0, sequence), PARAMETERS
                    )
                    timestamps.append(timestamp)
                    observed.append(x_px)
                    output.append(result.x_px)
                    maximum_q_scale = max(
                        maximum_q_scale, adaptive.adaptation_snapshot.q_scale
                    )
                    self.assertTrue(math.isfinite(result.x_px) and math.isfinite(result.y_px))

                input_band = self._sinusoid_amplitude(observed, timestamps, frequency_hz)
                output_band = self._sinusoid_amplitude(output, timestamps, frequency_hz)
                self.assertLessEqual(maximum_q_scale, 4.0)
                self.assertLess(output_band / input_band, 0.30)

    def test_adaptive_q_bound_keeps_large_intentional_step_responsive(self):
        adaptive = self._context_aware_filter()
        results = []
        for sequence in range(180):
            timestamp = sequence / 120.0
            x_px = 1000.0 if sequence < 60 else 1200.0
            results.append(
                adaptive.update(MouseSample(timestamp, x_px, 1000.0, sequence), PARAMETERS)
            )
        step_outputs = results[60:]
        settling_index = next(
            index for index, result in enumerate(step_outputs) if result.x_px >= 1180.0
        )
        self.assertLessEqual(settling_index / 120.0, 0.15)

        straight = self._context_aware_filter()
        lags = []
        for sequence in range(600):
            timestamp = sequence / 120.0
            intended = 200.0 * timestamp
            result = straight.update(
                MouseSample(timestamp, intended, 0.0, sequence), PARAMETERS
            )
            if sequence >= 120:
                lags.append(abs(intended - result.x_px))
        self.assertLess(max(lags), 1.0)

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
