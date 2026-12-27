"""Unit tests for stage 1 contracts and deterministic replay."""

from __future__ import annotations

import csv
from pathlib import Path
import sys
import tempfile
import unittest


SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from tremorshield_filter import (  # noqa: E402
    DiscontinuityReason,
    FilterParameters,
    FilterResult,
    InteractionContext,
    MotionMetrics,
    MouseSample,
    ReplayTrajectory,
    SampleSequenceValidator,
    ValidationError,
)
from tremorshield_filter.synthetic import add_synthetic_tremor  # noqa: E402


def sample(t: float, x: float, y: float, sequence: int, buttons=frozenset()):
    return MouseSample(t, x, y, sequence, buttons)


class DataContractTests(unittest.TestCase):
    def test_mouse_sample_and_buttons(self):
        value = sample(1.0, -20.5, 48.0, 0, frozenset({"left"}))
        self.assertEqual(value.buttons, frozenset({"left"}))
        self.assertFalse(value.injected)

    def test_context_accepts_only_supported_labels_and_sources(self):
        labels = ("navigation", "clicking", "dragging", "idle")
        for label in labels:
            with self.subTest(label=label):
                self.assertEqual(InteractionContext(label, "simulated", 1.0).label, label)
        fallback = InteractionContext(None, "fallback", 1.0, 2.0)
        self.assertIsNone(fallback.label)

    def test_motion_metrics_and_parameters(self):
        metrics = MotionMetrics(0.01, -1.0, 2.0, 223.6, -0.5, 0.1, 0.05, 3)
        params = FilterParameters(1.0, 2.0, 0.25, 0.001, 0.2)
        self.assertEqual(metrics.sample_count, 3)
        result = FilterResult(1.0, 10.0, 20.0, "navigation", "manual", None, metrics, params)
        self.assertEqual(result.interaction_label, "navigation")
        self.assertIsNone(result.confidence_score)

    def test_nonfinite_sample_values_are_rejected(self):
        for kwargs in (
            {"timestamp_s": float("nan"), "x_px": 1.0, "y_px": 1.0},
            {"timestamp_s": 1.0, "x_px": float("inf"), "y_px": 1.0},
            {"timestamp_s": 1.0, "x_px": 1.0, "y_px": float("-inf")},
        ):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValidationError):
                MouseSample(**kwargs, sequence=0)

    def test_invalid_label_source_buttons_and_sequence_are_rejected(self):
        with self.assertRaises(ValidationError):
            InteractionContext("target_selection", "simulated", 0.0)
        with self.assertRaises(ValidationError):
            InteractionContext("idle", "invented", 0.0)
        with self.assertRaises(ValidationError):
            InteractionContext("idle", "simulated", 2.0, 1.0)
        with self.assertRaises(ValidationError):
            MouseSample(0.0, 0.0, 0.0, -1)
        with self.assertRaises(ValidationError):
            MouseSample(0.0, 0.0, 0.0, 0, frozenset({"xbutton"}))

    def test_invalid_parameter_ranges_are_rejected(self):
        cases = (
            (0.0, 1.0, 0.5, 0.01, 0.1),
            (1.0, float("nan"), 0.5, 0.01, 0.1),
            (1.0, 1.0, 0.0, 0.01, 0.1),
            (1.0, 1.0, 1.1, 0.01, 0.1),
            (1.0, 1.0, 0.5, 0.0, 0.1),
            (1.0, 1.0, 0.5, 0.2, 0.1),
        )
        for args in cases:
            with self.subTest(args=args), self.assertRaises(ValidationError):
                FilterParameters(*args)

    def test_motion_and_result_values_are_checked(self):
        with self.assertRaises(ValidationError):
            MotionMetrics(0.0, 0.0, 0.0, -1.0, 0.0)
        with self.assertRaises(ValidationError):
            MotionMetrics(0.0, 0.0, 0.0, 0.0, 0.0, tremor_energy=-0.1)
        with self.assertRaises(ValidationError):
            MotionMetrics(0.0, 0.0, 0.0, 0.0, 0.0, sample_count=-1)
        metrics = MotionMetrics(0.0, 0.0, 0.0, 0.0, 0.0)
        params = FilterParameters(1.0, 1.0, 0.5, 0.001, 0.1)
        with self.assertRaises(ValidationError):
            FilterResult(0.0, 0.0, 0.0, "idle", "simulated", 1.1, metrics, params)


class SequenceAndReplayTests(unittest.TestCase):
    def setUp(self):
        self.samples = (
            sample(0.0, 0.0, 0.0, 0),
            sample(0.01, 1.0, 0.5, 1),
            sample(0.02, 2.0, 1.0, 2, frozenset({"left"})),
        )

    def test_sequence_must_increase_strictly(self):
        validator = SampleSequenceValidator()
        validator.validate(self.samples[0])
        with self.assertRaisesRegex(ValidationError, "sequence must increase"):
            validator.validate(sample(0.01, 1.0, 1.0, 0))

    def test_timestamps_must_increase_strictly(self):
        validator = SampleSequenceValidator()
        validator.validate(self.samples[0])
        for timestamp in (0.0, -0.01):
            with self.subTest(timestamp=timestamp), self.assertRaisesRegex(ValidationError, "timestamp_s"):
                validator.validate(sample(timestamp, 1.0, 1.0, 1))

    def test_gap_is_explicit_and_next_sample_starts_new_segment(self):
        trajectory = ReplayTrajectory(
            (sample(1.0, 0.0, 0.0, 0), sample(1.01, 1.0, 0.0, 1), sample(2.0, 2.0, 0.0, 2)),
            max_gap_s=0.1,
        )
        frames = tuple(trajectory.replay())
        self.assertIsNone(frames[0].reset_reason)
        self.assertIsNone(frames[1].reset_reason)
        self.assertEqual(frames[2].reset_reason, DiscontinuityReason.TIMESTAMP_GAP)
        self.assertEqual(frames[2].sample.sequence, 2)

    def test_explicit_reset_allows_new_session_and_marks_boundary(self):
        validator = SampleSequenceValidator()
        validator.validate(sample(10.0, 0.0, 0.0, 8))
        validator.reset(DiscontinuityReason.DEVICE_RESTART)
        reason = validator.validate(sample(0.0, 4.0, 5.0, 0))
        self.assertEqual(reason, DiscontinuityReason.DEVICE_RESTART)

    def test_identical_trajectory_replays_identically(self):
        trajectory = ReplayTrajectory(self.samples)
        first = tuple(trajectory.replay())
        second = tuple(trajectory.replay())
        self.assertEqual(first, second)
        self.assertEqual(tuple(frame.sample for frame in first), self.samples)

    def test_empty_or_invalid_trajectory_is_rejected(self):
        with self.assertRaises(ValidationError):
            ReplayTrajectory(())
        with self.assertRaises(ValidationError):
            ReplayTrajectory((sample(0.0, 0.0, 0.0, 0), sample(0.0, 1.0, 0.0, 1)))

    def test_csv_recorded_trajectory_round_trip(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "recording.csv"
            with path.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.writer(handle)
                writer.writerow(("timestamp_s", "x_px", "y_px", "sequence", "buttons", "injected"))
                writer.writerow((0.0, 2.5, 3.5, 0, "", "false"))
                writer.writerow((0.01, 3.5, 3.5, 1, "left", "1"))
            replay = ReplayTrajectory.from_csv(path)
            frames = tuple(replay.replay())
            self.assertEqual(frames[1].sample.buttons, frozenset({"left"}))
            self.assertTrue(frames[1].sample.injected)

    def test_existing_synthetic_generator_adapter_is_seed_deterministic(self):
        trajectory = tuple(sample(index * 0.01, index * 2.0, 5.0, index) for index in range(20))
        kwargs = dict(frequency_hz=5.0, amplitude_px=2.0, phase_rad=0.2, seed=17)
        first = tuple(add_synthetic_tremor(trajectory, **kwargs).replay())
        second = tuple(add_synthetic_tremor(trajectory, **kwargs).replay())
        self.assertEqual(first, second)
        self.assertNotEqual(
            tuple(frame.sample for frame in first),
            trajectory,
            "the synthetic fixture should perturb at least one observation",
        )


if __name__ == "__main__":
    unittest.main()
