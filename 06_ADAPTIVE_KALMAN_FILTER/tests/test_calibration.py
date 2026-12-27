"""Calibration, profile lifecycle and personalized integration tests."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
import math
import sys
import tempfile
import unittest

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from tremorshield_filter import (  # noqa: E402
    CalibrationConfig,
    CalibrationIncompleteError,
    CalibrationSession,
    CalibrationState,
    CalibrationTask,
    ContextAwareAdaptiveFilter,
    DatasetProvenance,
    FilterParameters,
    InteractionContext,
    MouseSample,
    ParameterPolicy,
    PersonalizedParameters,
    ProfileStore,
    ProfileLoadResult,
    ScriptedContextProvider,
    UserCalibrationProfile,
    ValidationError,
    RecordedTrajectory,
    compare_recorded_trajectory,
    create_profile,
    estimate_personalized_parameters,
    recalibrate_profile,
)
from tremorshield_filter.calibration import CalibrationResult, calculate_calibration_metrics
from tremorshield_filter.experiments import build_reference_scenarios
from tremorshield_filter.calibration_experiments import build_fine_movement_trajectory
from tremorshield_filter.stage3_comparison import compare_stage3_trajectory


PARAMS = FilterParameters(600.0, 4.0, 0.30, 0.001, 0.20)
START = datetime(2026, 1, 1, tzinfo=timezone.utc)


def make_calibration(*, seed: int = 7, config: CalibrationConfig | None = None) -> CalibrationResult:
    config = config or CalibrationConfig(
        minimum_samples=(8, 8, 8, 32),
        spectral_band_hz=(5.0, 7.0),
        spectral_min_samples=32,
    )
    session = CalibrationSession(config, session_id=f"session-{seed}", now_utc=START)
    session.start()
    seq, timestamp = 0, 0.0
    for task, count in (
        (CalibrationTask.BASELINE, 32),
        (CalibrationTask.PRECISION, 32),
        (CalibrationTask.GENERAL, 32),
        (CalibrationTask.STATIONARY, 128),
    ):
        session.start_task(task)
        interval = 1.0 / (120.0 if task == CalibrationTask.STATIONARY else 60.0)
        for index in range(count):
            timestamp += interval
            if task == CalibrationTask.BASELINE:
                x, y = index * 1.5, math.sin(index / 6.0) * 0.05
            elif task == CalibrationTask.PRECISION:
                x, y = 100.0 + index * 0.15, 100.0 + math.sin(index / 3.0) * 0.03
            elif task == CalibrationTask.GENERAL:
                x = 200.0 + index * (0.5 + 0.03 * index)
                y = 200.0 + math.sin(index / 4.0) * index * 0.05
            else:
                x = 300.0 + 0.7 * math.sin(2.0 * math.pi * 6.0 * index / 120.0)
                y = 300.0 + 0.5 * math.cos(2.0 * math.pi * 6.0 * index / 120.0)
            session.add_sample(MouseSample(timestamp, x, y, seq))
            seq += 1
        session.end_task()
    return session.finalize(now_utc=START + timedelta(minutes=2))


class CalibrationSessionTests(unittest.TestCase):
    def test_complete_workflow_produces_task_metrics_and_clears_raw_samples(self):
        result = make_calibration()
        self.assertEqual(len(result.metrics), 4)
        self.assertTrue(all(metric.reliable for metric in result.metrics))
        self.assertEqual(result.metric_for(CalibrationTask.BASELINE).sample_count, 32)
        self.assertIsNotNone(result.metric_for(CalibrationTask.GENERAL).direction_change_count)
        self.assertEqual(result.metric_for(CalibrationTask.STATIONARY).spectral.available, True)
        self.assertEqual(result.metrics, make_calibration().metrics)

    def test_session_state_transitions_and_missing_tasks(self):
        session = CalibrationSession(CalibrationConfig(minimum_samples=(2, 2, 2, 8)))
        with self.assertRaises(RuntimeError):
            session.start_task(CalibrationTask.BASELINE)
        session.start()
        self.assertFalse(session.validate().ready)
        session.start_task(CalibrationTask.BASELINE)
        with self.assertRaises(CalibrationIncompleteError):
            session.end_task()
        with self.assertRaises(CalibrationIncompleteError):
            session.finalize()
        session.fail("cancelled by user")
        self.assertEqual(session.state, CalibrationState.FAILED)
        self.assertIn("session_failed", session.validate().issues)
        with self.assertRaises(RuntimeError):
            session.start()

    def test_validation_rejects_nonmonotonic_and_injected_samples(self):
        session = CalibrationSession(CalibrationConfig(minimum_samples=(2, 2, 2, 8)))
        session.start()
        session.start_task(CalibrationTask.BASELINE)
        session.add_sample(MouseSample(1.0, 0.0, 0.0, 0))
        with self.assertRaises(ValidationError):
            session.add_sample(MouseSample(1.0, 1.0, 0.0, 1))
        with self.assertRaises(ValidationError):
            session.add_sample(MouseSample(1.1, 1.0, 0.0, 1, injected=True))
        with self.assertRaises(ValidationError):
            session.add_sample(MouseSample(1.1, 1.0, 0.0, 0))

    def test_configurable_duration_and_irregular_sampling_quality(self):
        config = CalibrationConfig(minimum_samples=(3, 3, 3, 3), minimum_duration_s=0.5)
        samples = [MouseSample(t, float(i), 0.0, i) for i, t in enumerate((0.0, 0.01, 0.02))]
        metric = calculate_calibration_metrics(CalibrationTask.BASELINE, samples, config)
        self.assertFalse(metric.reliable)
        self.assertIn("insufficient_duration", metric.quality_reasons)

    def test_task_specific_movement_quality_checks(self):
        config = CalibrationConfig(
            minimum_samples=(3, 3, 3, 3),
            maximum_stationary_mean_speed_px_s=5.0,
        )
        still = [MouseSample(i / 60, 10.0, 10.0, i) for i in range(4)]
        baseline = calculate_calibration_metrics(CalibrationTask.BASELINE, still, config)
        precision = calculate_calibration_metrics(CalibrationTask.PRECISION, still, config)
        self.assertFalse(baseline.reliable)
        self.assertIn("movement_below_task_threshold", baseline.quality_reasons)
        self.assertFalse(precision.reliable)
        self.assertIn("precision_path_too_short", precision.quality_reasons)
        moving = [MouseSample(i / 60, float(i * 10), 0.0, i) for i in range(4)]
        stationary = calculate_calibration_metrics(CalibrationTask.STATIONARY, moving, config)
        self.assertFalse(stationary.reliable)
        self.assertIn("stationary_task_movement_above_threshold", stationary.quality_reasons)

    def test_optional_spectrum_reports_unavailable_when_sample_count_is_low(self):
        config = CalibrationConfig(
            minimum_samples=(2, 2, 2, 8), spectral_band_hz=(5.0, 7.0), spectral_min_samples=64,
        )
        samples = [MouseSample(i / 60, math.sin(i), 0.0, i) for i in range(8)]
        metric = calculate_calibration_metrics(CalibrationTask.STATIONARY, samples, config)
        self.assertIsNotNone(metric.spectral)
        self.assertFalse(metric.spectral.available)
        self.assertEqual(metric.spectral.unavailable_reason, "insufficient_samples")


class PersonalizationAndProfileTests(unittest.TestCase):
    def setUp(self):
        self.calibration = make_calibration()
        self.profile = create_profile(
            self.calibration, PARAMS, profile_id="user-one", created_at_utc=START,
        )

    def test_personalized_parameters_are_bounded_and_explain_sources(self):
        values = self.profile.personalized_parameters
        self.assertGreaterEqual(values.process_noise, 25.0)
        self.assertLessEqual(values.process_noise, 10_000.0)
        self.assertGreaterEqual(values.measurement_noise_px2, 0.25)
        self.assertLessEqual(values.measurement_noise_px2, 100.0)
        self.assertEqual(values.process_noise_source, "reliable_baseline_median_speed")
        self.assertIn("guarded_by_precision", values.measurement_noise_source)

    def test_unreliable_components_fall_back_to_safe_defaults(self):
        unreliable = calculate_calibration_metrics(
            CalibrationTask.BASELINE,
            [MouseSample(0.0, 0.0, 0.0, 0), MouseSample(0.01, 1.0, 0.0, 1)],
            CalibrationConfig(minimum_samples=(8, 8, 8, 8)),
        )
        result = CalibrationResult(
            "fallback-session", START.isoformat(), (START + timedelta(minutes=1)).isoformat(),
            (unreliable,) + self.calibration.metrics[1:],
        )
        personalized = estimate_personalized_parameters(result, PARAMS)
        self.assertEqual(personalized.process_noise, PARAMS.process_noise)
        self.assertTrue(personalized.process_noise_source.startswith("safe_default"))
        self.assertLessEqual(personalized.measurement_noise_px2, 100.0)
        profile = create_profile(result, PARAMS, profile_id="fallback-profile", created_at_utc=START)
        self.assertEqual(profile.status, "ready_with_fallbacks")
        self.assertFalse(profile.recalibration_required)
        with tempfile.TemporaryDirectory() as directory:
            store = ProfileStore(directory)
            store.save(profile)
            self.assertEqual(store.load("fallback-profile").status, "loaded")

    def test_higher_precision_variability_does_not_increase_measurement_noise(self):
        baseline = self.calibration.metric_for(CalibrationTask.PRECISION)
        noisy = type(baseline)(
            **{**baseline.__dict__, "positional_variability_px": 99.0}
        )
        result = CalibrationResult(
            self.calibration.session_id, self.calibration.started_at_utc,
            self.calibration.completed_at_utc,
            tuple(noisy if item.task == CalibrationTask.PRECISION else item for item in self.calibration.metrics),
        )
        personalized = estimate_personalized_parameters(result, PARAMS)
        self.assertEqual(personalized.measurement_noise_px2, PARAMS.measurement_noise_px2)
        self.assertTrue(personalized.measurement_noise_source.startswith("safe_default"))

    def test_high_stationary_variability_never_increases_noise_above_default(self):
        stationary = self.calibration.metric_for(CalibrationTask.STATIONARY)
        noisy = type(stationary)(
            **{
                **stationary.__dict__,
                "stationary_x_variance_px2": 1_000.0,
                "stationary_y_variance_px2": 1_000.0,
            }
        )
        result = CalibrationResult(
            self.calibration.session_id, self.calibration.started_at_utc,
            self.calibration.completed_at_utc,
            tuple(noisy if item.task == CalibrationTask.STATIONARY else item for item in self.calibration.metrics),
        )
        personalized = estimate_personalized_parameters(result, PARAMS)
        self.assertEqual(personalized.measurement_noise_px2, PARAMS.measurement_noise_px2)

    def test_profile_json_round_trip_atomic_store_and_safe_missing(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ProfileStore(directory)
            saved = store.save(self.profile)
            self.assertTrue(saved.exists())
            loaded = store.load("user-one", now_utc=START + timedelta(days=1))
            self.assertEqual(loaded.status, "loaded")
            self.assertEqual(loaded.profile, self.profile)
            missing = store.load("missing")
            self.assertEqual(missing.status, "missing")
            self.assertIsNone(missing.profile)
            self.assertEqual(store.load_or_default("missing").status, "missing")
            raw_json = saved.read_text(encoding="utf-8")
            self.assertNotIn("samples", raw_json)
            self.assertNotIn("x_px", raw_json)

    def test_corrupt_incompatible_expired_and_recalibration_profiles(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ProfileStore(directory)
            path = store.save(self.profile)
            self.assertEqual(store.load("user-one", max_age_days=1, now_utc=START + timedelta(days=3)).status, "expired")
            path.write_text("{no json", encoding="utf-8")
            self.assertEqual(store.load("user-one").status, "corrupt")
            store.save(self.profile)
            data = self.profile.to_dict()
            data["schema_version"] = 999
            path.write_text(__import__("json").dumps(data), encoding="utf-8")
            self.assertEqual(store.load("user-one").status, "corrupt")
            store.save(self.profile)
            data = self.profile.to_dict()
            data["personalized_parameters"]["initial_velocity_variance_px2_s2"] = 1e30
            path.write_text(__import__("json").dumps(data), encoding="utf-8")
            self.assertEqual(store.load("user-one").status, "corrupt")

    def test_recalibration_preserves_profile_identity_and_creation_time(self):
        updated = recalibrate_profile(self.profile, make_calibration(seed=8), PARAMS, created_at_utc=START + timedelta(days=2))
        self.assertEqual(updated.profile_id, self.profile.profile_id)
        self.assertEqual(updated.created_at_utc, self.profile.created_at_utc)
        self.assertNotEqual(updated.calibration_session_id, self.profile.calibration_session_id)

    def test_explicit_pipeline_apply_and_reset_do_not_activate_output(self):
        pipeline = ContextAwareAdaptiveFilter(
            ScriptedContextProvider((InteractionContext("navigation", "simulated", 0.0),)),
            ParameterPolicy(),
        )
        self.assertIsNone(pipeline.personalized_parameters)
        pipeline.apply_profile(ProfileLoadResult(self.profile, "loaded"))
        self.assertEqual(pipeline.personalized_parameters, self.profile.personalized_parameters)
        first = pipeline.update(MouseSample(0.01, 40.0, 60.0, 0), PARAMS)
        self.assertEqual((first.x_px, first.y_px), (40.0, 60.0))
        self.assertEqual(first.parameters.process_noise, self.profile.personalized_parameters.process_noise)
        pipeline.reset_personalization()
        self.assertIsNone(pipeline.personalized_parameters)
        second = pipeline.update(MouseSample(0.02, 40.2, 60.1, 1), PARAMS)
        self.assertEqual(second.parameters.process_noise, PARAMS.process_noise)

    def test_pipeline_rejects_expired_or_unavailable_profile_results(self):
        pipeline = ContextAwareAdaptiveFilter(
            ScriptedContextProvider(()), ParameterPolicy(),
        )
        with self.assertRaises(ValidationError):
            pipeline.apply_profile(ProfileLoadResult(self.profile, "expired"))
        with self.assertRaises(ValidationError):
            pipeline.apply_profile(ProfileLoadResult(None, "missing"))

    def test_recorded_replay_api_accepts_personalization_without_changing_provenance(self):
        with tempfile.TemporaryDirectory() as directory:
            csv_path = Path(directory) / "trace.csv"
            rows = ["timestamp_s,x_px,y_px,sequence,intended_x_px,intended_y_px"]
            for index in range(40):
                t = index / 60.0
                x = 10.0 + index * 0.4 + 0.05 * math.sin(index)
                y = 20.0 + index * 0.2
                rows.append(f"{t},{x},{y},{index},{10.0 + index * 0.4},{20.0 + index * 0.2}")
            csv_path.write_text("\n".join(rows) + "\n", encoding="utf-8")
            provenance = DatasetProvenance(
                dataset_id="synthetic-test-recording",
                source_description="Generated test fixture, not participant data",
                source_reference="unit-test",
                participant_pseudonym="test-person",
                session_pseudonym="test-session",
                consent_confirmed=True,
                permitted_use="software integration test",
                coordinate_space="synthetic pixel coordinate frame",
                timestamp_clock="monotonic seconds generated in test",
            )
            dataset = RecordedTrajectory.from_csv(csv_path, provenance)
            report = compare_recorded_trajectory(
                dataset, personalized_parameters=self.profile.personalized_parameters,
            )
            self.assertEqual(report["dataset"]["provenance"]["dataset_id"], "synthetic-test-recording")
            self.assertIn("personalized_context_aware", report["report"]["methods"])

    def test_stage3_comparison_has_six_consistent_methods_and_stable_parameters(self):
        trajectory = build_reference_scenarios(17)["slow_motion"]
        report = compare_stage3_trajectory(
            trajectory, PARAMS,
            contexts=(InteractionContext("navigation", "simulated", 0.0, 3.0),),
            scenario="slow_motion", trajectory_source="synthetic",
            personalized_parameters=self.profile.personalized_parameters,
        )
        self.assertEqual(set(report.methods), {
            "raw", "ema", "standard_kalman", "rsa_kalman",
            "context_aware_adaptive", "personalized_context_aware",
        })
        self.assertEqual(report.sample_count, len(build_reference_scenarios(17)["slow_motion"]))
        stability = report.parameter_stability["personalized_context_aware"]
        self.assertLessEqual(stability["process_noise"]["maximum_relative_step"], 0.10 + 1e-9)
        self.assertLessEqual(stability["measurement_noise_px2"]["maximum_relative_step"], 0.10 + 1e-9)
        self.assertEqual(report.trajectory_source, "synthetic")
        repeat = compare_stage3_trajectory(
            trajectory, PARAMS,
            contexts=(InteractionContext("navigation", "simulated", 0.0, 3.0),),
            scenario="slow_motion", trajectory_source="synthetic",
            personalized_parameters=self.profile.personalized_parameters,
        )
        for method in report.methods:
            left = report.methods[method].__dict__.copy()
            right = repeat.methods[method].__dict__.copy()
            left.pop("processing_mean_us")
            right.pop("processing_mean_us")
            left.pop("processing_p95_us")
            right.pop("processing_p95_us")
            self.assertEqual(left, right)
        self.assertEqual(report.adaptation_history, repeat.adaptation_history)
        self.assertEqual(report.parameter_stability, repeat.parameter_stability)

        fast = compare_stage3_trajectory(
            build_reference_scenarios(17)["fast_motion"], PARAMS,
            contexts=(InteractionContext("navigation", "simulated", 0.0, 3.0),),
            scenario="fast_motion", trajectory_source="synthetic",
            personalized_parameters=self.profile.personalized_parameters,
        )
        self.assertLess(fast.methods["personalized_context_aware"].tracking_lag_s, 0.5)

        fine = compare_stage3_trajectory(
            build_fine_movement_trajectory(), PARAMS,
            contexts=(InteractionContext("navigation", "simulated", 0.0, 2.0),),
            scenario="fine_movement", trajectory_source="synthetic",
            personalized_parameters=self.profile.personalized_parameters,
        )
        self.assertLess(
            fine.methods["personalized_context_aware"].rms_position_error_px,
            fine.methods["ema"].rms_position_error_px,
        )


if __name__ == "__main__":
    unittest.main()
