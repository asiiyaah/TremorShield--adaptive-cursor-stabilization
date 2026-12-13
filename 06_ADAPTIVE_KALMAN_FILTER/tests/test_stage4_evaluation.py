"""Stage 4 provenance, offline spectral, aggregate and replay evaluation tests."""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from tremorshield_filter import (  # noqa: E402
    FilterParameters,
    InteractionContext,
    MouseSample,
    ReplayObservation,
    ReplayTrajectory,
    ValidationError,
)
from tremorshield_filter.experiments import build_reference_scenarios  # noqa: E402
from tremorshield_filter.recorded import DatasetProvenance, RecordedTrajectory  # noqa: E402
from tremorshield_filter.recorded_experiments import compare_recorded_trajectory  # noqa: E402
from tremorshield_filter.spectral import analyze_tremor_band, sampling_diagnostics  # noqa: E402
from tremorshield_filter.stage3_comparison import compare_stage3_trajectory  # noqa: E402
from tremorshield_filter.stage3_experiments import _aggregate_reports  # noqa: E402


PARAMS = FilterParameters(600.0, 4.0, 0.30, 0.001, 0.20)


def _sample(index: int, timestamp: float, x: float, y: float = 0.0) -> MouseSample:
    return MouseSample(timestamp, x, y, index)


def _provenance(**changes) -> DatasetProvenance:
    values = {
        "dataset_id": "contract-test-fixture",
        "source_description": "ephemeral generated CSV used only to test the loader contract",
        "source_reference": "unit-test fixture; no human data",
        "participant_pseudonym": "test-participant-01",
        "session_pseudonym": "test-session-01",
        "consent_confirmed": True,
        "permitted_use": "unit-test-only synthetic fixture",
        "coordinate_space": "fixture-local pixel frame; not desktop coordinates",
        "timestamp_clock": "fixture monotonic seconds",
    }
    values.update(changes)
    return DatasetProvenance(**values)


class RecordedTrajectoryTests(unittest.TestCase):
    def test_requires_explicit_consent_and_safe_distinct_pseudonyms(self):
        with self.assertRaises(ValidationError):
            _provenance(consent_confirmed=False)
        with self.assertRaises(ValidationError):
            _provenance(participant_pseudonym="Person Name")
        with self.assertRaises(ValidationError):
            _provenance(session_pseudonym="test-participant-01")

    def test_loads_timestamped_csv_with_provenance_hash_and_only_supplied_intent(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "trajectory.csv"
            content = (
                "timestamp_s,x_px,y_px,sequence,intended_x_px,intended_y_px\n"
                "1.0,12,13,4,10,10\n"
                "1.02,14,15,5,,\n"
            )
            path.write_text(content, encoding="utf-8")
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            metadata = _provenance(expected_sha256=digest)
            provenance_path = Path(folder) / "provenance.json"
            provenance_path.write_text(json.dumps(metadata.to_dict()), encoding="utf-8")
            dataset = RecordedTrajectory.from_csv(path, provenance_path)
            frames = tuple(dataset.trajectory.replay())
            self.assertEqual((frames[0].sample.timestamp_s, frames[1].sample.timestamp_s), (1.0, 1.02))
            self.assertEqual(dataset.sha256, digest)
            self.assertEqual(dataset.sample_count, 2)
            self.assertEqual(dataset.intended_sample_count, 1)
            self.assertIsNone(frames[1].intended_x_px)
            self.assertEqual(dataset.to_dict()["trajectory_source"], "recorded")

    def test_rejects_hash_mismatch_invalid_coordinates_order_and_reset_markers(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "trajectory.csv"
            path.write_text("timestamp_s,x_px,y_px,sequence\n0,0,0,0\n", encoding="utf-8")
            with self.assertRaisesRegex(ValidationError, "SHA-256"):
                RecordedTrajectory.from_csv(path, _provenance(expected_sha256="0" * 64))
            path.write_text(
                "timestamp_s,x_px,y_px,sequence\n0,0,0,0\nNaN,1,1,1\n", encoding="utf-8"
            )
            with self.assertRaises(ValidationError):
                RecordedTrajectory.from_csv(path, _provenance())
            path.write_text(
                "timestamp_s,x_px,y_px,sequence,reset_reason\n"
                "10,0,0,10,\n0,50,50,0,coordinate_reset\n", encoding="utf-8"
            )
            loaded = RecordedTrajectory.from_csv(path, _provenance())
            frames = tuple(loaded.trajectory.replay())
            self.assertEqual(frames[1].reset_reason.value, "coordinate_reset")
            self.assertEqual(frames[1].sample.timestamp_s, 0.0)

    def test_rejects_invalid_csv_order_and_incomplete_intended_pair(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "trajectory.csv"
            path.write_text(
                "timestamp_s,x_px,y_px,sequence,intended_x_px,intended_y_px\n"
                "0,0,0,0,1,\n", encoding="utf-8"
            )
            with self.assertRaises(ValidationError):
                RecordedTrajectory.from_csv(path, _provenance())


class SpectralDiagnosticTests(unittest.TestCase):
    def test_known_sinusoid_reports_configured_band_energy_after_detrending(self):
        rate = 120.0
        samples = tuple(
            _sample(i, i / rate, 3.0 + 2.0 * np.sin(2.0 * np.pi * 6.0 * i / rate), 4.0)
            for i in range(360)
        )
        result = analyze_tremor_band(samples, band_hz=(5.0, 7.0), min_samples=128)
        self.assertTrue(result.available, result.unavailable_reason)
        self.assertGreater(result.x_band_energy_px2, 1.5)
        self.assertLess(result.x_band_energy_px2, 2.5)
        self.assertLess(result.y_band_energy_px2, 1e-5)
        self.assertAlmostEqual(result.sampling.nyquist_hz, 60.0, places=5)
        self.assertAlmostEqual(result.sampling.frequency_resolution_hz, 120.0 / len(samples), places=6)

    def test_insufficient_irregular_nyquist_and_resolution_cases_are_unavailable(self):
        too_short = tuple(_sample(i, i / 60, float(i)) for i in range(12))
        self.assertEqual(analyze_tremor_band(too_short, band_hz=(3.0, 8.0)).unavailable_reason,
                         "insufficient_samples")
        irregular_times = [0.0]
        for index in range(1, 100):
            irregular_times.append(irregular_times[-1] + (0.01 if index % 2 else 0.02))
        irregular = tuple(_sample(i, t, float(i % 4)) for i, t in enumerate(irregular_times))
        self.assertFalse(sampling_diagnostics(irregular).sufficiently_regular)
        self.assertEqual(analyze_tremor_band(irregular, band_hz=(3.0, 8.0)).unavailable_reason,
                         "irregular_sampling")
        regular = tuple(_sample(i, i / 60, float(i % 3)) for i in range(120))
        self.assertEqual(analyze_tremor_band(regular, band_hz=(20.0, 40.0)).unavailable_reason,
                         "band_exceeds_nyquist")
        self.assertEqual(analyze_tremor_band(regular, band_hz=(10.0, 10.1)).unavailable_reason,
                         "band_narrower_than_frequency_resolution")

    def test_rejects_duplicate_or_backward_timestamps_and_bad_band(self):
        bad = (_sample(0, 0.0, 0), _sample(1, 0.0, 1))
        with self.assertRaises(ValidationError):
            analyze_tremor_band(bad, band_hz=(3.0, 8.0))
        good = tuple(_sample(i, i / 60, float(i)) for i in range(80))
        with self.assertRaises(ValidationError):
            analyze_tremor_band(good, band_hz=(0.0, 8.0))


class Stage4EvaluationTests(unittest.TestCase):
    def test_identical_replay_methods_report_all_metrics_and_defer_ics(self):
        trajectory = build_reference_scenarios(seed=29)["synthetic_tremor"]
        contexts = (InteractionContext("navigation", "simulated", 0.0, 5.0),)
        report = compare_stage3_trajectory(
            trajectory, PARAMS, contexts=contexts, scenario="same-input", trajectory_source="synthetic"
        )
        self.assertEqual(report.sample_count, len(trajectory))
        self.assertEqual(report.trajectory_source, "synthetic")
        self.assertEqual(set(report.methods), {
            "raw", "ema", "standard_kalman", "rsa_kalman", "context_aware_adaptive"
        })
        for values in report.methods.values():
            self.assertIsNotNone(values.rms_position_error_px)
            self.assertIsNotNone(values.high_frequency_residual_energy_px2)
            self.assertIsNotNone(values.tracking_lag_s)
            self.assertIsNotNone(values.maximum_position_deviation_px)
        self.assertTrue(all(row["covariance_valid"] for row in report.adaptation_history["rsa_kalman"]))
        # The adaptive filter result does not manufacture a confidence score.
        from tremorshield_filter import AdaptiveKalmanFilter
        filt = AdaptiveKalmanFilter()
        first = next(trajectory.replay()).sample
        self.assertIsNone(filt.update(first, PARAMS).confidence_score)

    def test_synthetic_suite_spectral_band_is_available_for_all_methods(self):
        trajectory = build_reference_scenarios(seed=31)["synthetic_tremor"]
        report = compare_stage3_trajectory(
            trajectory,
            PARAMS,
            scenario="spectral-fixture",
            trajectory_source="synthetic",
            spectral_band_hz=(5.0, 7.0),
            spectral_min_samples=60,
        )
        self.assertEqual(set(report.spectral_residual_diagnostics), set(report.methods))
        self.assertTrue(all(
            record["available"]
            for record in report.spectral_residual_diagnostics.values()
        ))

    def test_replay_metrics_and_adaptation_are_reproducible_except_timing(self):
        trajectory = build_reference_scenarios(seed=47)["synthetic_tremor"]
        contexts = (InteractionContext("navigation", "simulated", 0.0, 5.0),)
        first = compare_stage3_trajectory(trajectory, PARAMS, contexts=contexts, scenario="repeat")
        second = compare_stage3_trajectory(trajectory, PARAMS, contexts=contexts, scenario="repeat")
        for method in first.methods:
            left, right = first.methods[method], second.methods[method]
            for field in (
                "rms_position_error_px", "high_frequency_residual_energy_px2", "tracking_lag_s",
                "overshoot_px", "settling_time_s", "maximum_position_deviation_px",
            ):
                self.assertEqual(getattr(left, field), getattr(right, field), (method, field))
        self.assertEqual(first.adaptation_history, second.adaptation_history)
        self.assertEqual(first.spectral_residual_diagnostics, second.spectral_residual_diagnostics)

    def test_recorded_comparison_preserves_provenance_and_missing_ground_truth(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "recorded.csv"
            path.write_text(
                "timestamp_s,x_px,y_px,sequence\n0,5,6,0\n0.02,6,6,1\n0.04,7,6,2\n",
                encoding="utf-8",
            )
            dataset = RecordedTrajectory.from_csv(path, _provenance())
            result = compare_recorded_trajectory(dataset)
            self.assertEqual(result["report"]["trajectory_source"], "recorded")
            self.assertEqual(result["dataset"]["intended_sample_count"], 0)
            for metrics in result["report"]["methods"].values():
                self.assertIsNone(metrics["rms_position_error_px"])
                self.assertIsNone(metrics["tracking_lag_s"])

    def test_aggregate_metrics_and_transition_policy_have_bounds(self):
        scenarios = build_reference_scenarios(seed=5)
        transitions = (
            InteractionContext("navigation", "simulated", 0.0, 5.0),
            InteractionContext("idle", "simulated", 0.2, 5.0),
            InteractionContext("dragging", "simulated", 0.4, 5.0),
        )
        report = compare_stage3_trajectory(
            scenarios["fast_motion"], PARAMS, contexts=transitions, scenario="transition"
        )
        aggregate = _aggregate_reports({"transition": report})
        self.assertEqual(aggregate["metrics"]["rsa_kalman"]["rms_position_error_px"]["scenario_count"], 1)
        self.assertEqual(aggregate["adaptation_and_covariance"]["context_aware_adaptive"]["covariance_invalid_count"], 0)
        history = report.adaptation_history["context_aware_adaptive"]
        self.assertTrue(all(row["covariance_valid"] for row in history))
        self.assertGreater(history[-1]["q_scale"], 0.0)
        self.assertLessEqual(max(row["base_process_noise"] for row in history), 10000.0)
        outputs = report.methods["context_aware_adaptive"]
        self.assertIsNotNone(outputs.rms_position_error_px)

    def test_curved_intended_path_is_compared_on_all_methods(self):
        observations = []
        for index in range(121):
            angle = index * math.pi / 120.0
            x = 100.0 + 80.0 * math.cos(angle)
            y = 100.0 + 80.0 * math.sin(angle)
            observations.append(ReplayObservation(_sample(index, index / 60.0, x, y), x, y))
        trajectory = ReplayTrajectory(observations, max_gap_s=0.20)
        report = compare_stage3_trajectory(
            trajectory, PARAMS, scenario="curved_motion", trajectory_source="synthetic"
        )
        self.assertEqual(report.sample_count, 121)
        self.assertEqual(len(report.methods), 5)
        self.assertTrue(all(m.rms_position_error_px is not None for m in report.methods.values()))


if __name__ == "__main__":
    unittest.main()
