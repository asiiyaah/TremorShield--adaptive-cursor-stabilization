import numpy as np
import pandas as pd
import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.injection import (
    _constrain_displacement_to_unit_square,
    _peak_frequency_hz,
    inject_tremor_into_trial,
)


class TremorBoundaryTests(unittest.TestCase):
    def test_common_scale_keeps_points_in_bounds_and_preserves_displacement_direction(self):
        x = np.array([0.99, 0.50, 0.01])
        y = np.array([0.50, 0.50, 0.50])
        dx = np.array([0.02, 0.02, -0.02])
        dy = np.array([0.01, -0.01, 0.01])

        result_x, result_y, scale = _constrain_displacement_to_unit_square(x, y, dx, dy)

        self.assertTrue(np.all((result_x >= 0.0) & (result_x <= 1.0)))
        self.assertTrue(np.all((result_y >= 0.0) & (result_y <= 1.0)))
        self.assertLess(scale[0], 1.0)
        self.assertEqual(scale[1], 1.0)
        self.assertLess(scale[2], 1.0)
        np.testing.assert_allclose((result_x - x) / (result_y - y), dx / dy)

    def test_tremor_injection_bounds_observations_and_preserves_clean_observations(self):
        n = 600
        time = np.arange(n, dtype=float) / 100.0
        frame = pd.DataFrame({
            "elapsed_sec": time,
            "dt": np.full(n, 0.01),
            "x_normalized": np.full(n, 0.9998),
            "y_normalized": 0.5 + 0.004 * np.sin(2.0 * np.pi * 0.5 * time),
            "screen_width": np.full(n, 1920.0),
            "screen_height": np.full(n, 1080.0),
            "event": "move",
        })

        tremor = inject_tremor_into_trial(
            frame.copy(), 6.0, 8.0, 0.25, np.random.default_rng(42), 1,
        )
        self.assertTrue(tremor["observed_x"].between(0.0, 1.0).all())
        self.assertTrue(tremor["observed_y"].between(0.0, 1.0).all())
        self.assertGreater(tremor.attrs["boundary_handling_metrics"]["boundary_adjusted_rows"], 0)
        self.assertLess(tremor.attrs["boundary_handling_metrics"]["rms_amplitude_retention"], 1.0)

        clean = inject_tremor_into_trial(
            frame.copy(), None, None, None, np.random.default_rng(42), 0,
        )
        self.assertTrue(np.array_equal(clean["observed_x"].to_numpy(), clean["ground_truth_x"].to_numpy()))
        self.assertTrue(np.array_equal(clean["observed_y"].to_numpy(), clean["ground_truth_y"].to_numpy()))

    def test_peak_frequency_estimate_tracks_synthetic_sine(self):
        time = np.arange(0.0, 8.0, 0.01)
        signal = np.sin(2.0 * np.pi * 6.0 * time)
        self.assertLessEqual(abs(_peak_frequency_hz(time, signal) - 6.0), 0.2)


if __name__ == "__main__":
    unittest.main()
