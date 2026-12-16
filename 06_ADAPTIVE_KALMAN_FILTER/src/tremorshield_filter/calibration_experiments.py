"""Seeded synthetic calibration and six-method personalization evaluation."""

from __future__ import annotations

from dataclasses import asdict, replace
from datetime import datetime, timezone
import json
import math
import random
from pathlib import Path
from typing import Optional

from .calibration import CalibrationConfig, CalibrationResult, CalibrationSession, CalibrationTask
from .experiments import build_reference_scenarios, default_stage2_parameters
from .personalization import PersonalizedParameters, estimate_personalized_parameters
from .profiles import create_profile
from .replay import ReplayObservation, ReplayTrajectory
from .stage3_comparison import compare_stage3_trajectory
from .stage3_experiments import _aggregate_reports, run_stage3_suite, stage3_results_payload
from .types import InteractionContext, MouseSample


SYNTHETIC_CALIBRATION_START = datetime(2026, 1, 1, tzinfo=timezone.utc)


def build_synthetic_calibration(seed: int = 2027) -> CalibrationResult:
    """Create an explicitly synthetic four-task fixture; not a user record."""
    rng = random.Random(seed)
    config = CalibrationConfig(
        minimum_samples=(20, 20, 20, 64),
        spectral_band_hz=(5.0, 7.0),
        spectral_min_samples=64,
        spectral_regularity_tolerance=0.05,
    )
    session = CalibrationSession(
        config, session_id=f"synthetic-calibration-{seed}", now_utc=SYNTHETIC_CALIBRATION_START,
    )
    session.start()
    sequence = 0
    timestamp = 0.0
    task_counts = (
        (CalibrationTask.BASELINE, 90),
        (CalibrationTask.PRECISION, 90),
        (CalibrationTask.GENERAL, 90),
        (CalibrationTask.STATIONARY, 240),
    )
    for task, count in task_counts:
        session.start_task(task)
        interval = 1.0 / (120.0 if task == CalibrationTask.STATIONARY else 60.0)
        for index in range(count):
            timestamp += interval
            noise_x = rng.gauss(0.0, 0.04 if task == CalibrationTask.PRECISION else 0.08)
            noise_y = rng.gauss(0.0, 0.04 if task == CalibrationTask.PRECISION else 0.08)
            if task == CalibrationTask.BASELINE:
                x = 100.0 + 1.5 * index + noise_x
                y = 100.0 + 0.25 * index + noise_y
            elif task == CalibrationTask.PRECISION:
                x = 350.0 + 0.12 * index + noise_x
                y = 350.0 + 0.04 * index + noise_y
            elif task == CalibrationTask.GENERAL:
                speed = 0.7 + 0.02 * index + 0.4 * (1.0 + math.sin(index / 12.0))
                x = 600.0 + speed * index + noise_x
                y = 200.0 + 0.8 * index + 0.02 * index * math.sin(index / 8.0) + noise_y
            else:
                # Synthetic 6 Hz coordinate oscillation is solely a spectral
                # plumbing fixture, not a clinical tremor example.
                x = 900.0 + 0.5 * math.sin(2.0 * math.pi * 6.0 * index / 120.0) + noise_x
                y = 400.0 + 0.4 * math.cos(2.0 * math.pi * 6.0 * index / 120.0) + noise_y
            session.add_sample(MouseSample(timestamp, x, y, sequence))
            sequence += 1
        session.end_task()
    return session.finalize(now_utc=SYNTHETIC_CALIBRATION_START.replace(year=2026, month=1, day=2))


def build_fine_movement_trajectory() -> ReplayTrajectory:
    """Subpixel intentional path with a fine endpoint adjustment and hold."""
    observations = []
    for index in range(121):
        t = index / 120.0
        intended_x = 50.0 + min(index, 100) * 0.12
        intended_y = 70.0 + (0.08 if index >= 80 else 0.0) + min(index, 100) * 0.03
        observed_x = intended_x + 0.04 * math.sin(index * 0.7)
        observed_y = intended_y + 0.04 * math.cos(index * 0.7)
        sample = MouseSample(t, observed_x, observed_y, index)
        observations.append(ReplayObservation(sample, intended_x, intended_y))
    return ReplayTrajectory(observations, max_gap_s=0.20)


def run_stage6_validation(seed: int = 2027) -> dict:
    """Compare the six requested methods on identical seeded synthetic paths."""
    defaults = default_stage2_parameters()
    calibration = build_synthetic_calibration(seed)
    repeat = build_synthetic_calibration(seed)
    profile = create_profile(
        calibration, defaults,
        profile_id=f"synthetic-profile-{seed}",
        created_at_utc=SYNTHETIC_CALIBRATION_START,
    )
    params = profile.personalized_parameters
    reports = run_stage3_suite(seed, personalized_parameters=params)
    fine_report = compare_stage3_trajectory(
        build_fine_movement_trajectory(), defaults,
        contexts=(InteractionContext("navigation", "simulated", 0.0, 2.0),),
        scenario="fine_movement_preservation",
        trajectory_source="synthetic",
        personalized_parameters=params,
    )
    reports["fine_movement_preservation"] = fine_report

    insufficient_baseline = replace(
        calibration.metric_for(CalibrationTask.BASELINE),
        reliable=False,
        quality_reasons=("insufficient_samples",),
    )
    insufficient_result = CalibrationResult(
        f"synthetic-insufficient-{seed}", calibration.started_at_utc,
        calibration.completed_at_utc,
        tuple(
            insufficient_baseline if metric.task == CalibrationTask.BASELINE else metric
            for metric in calibration.metrics
        ),
    )
    insufficient_parameters = estimate_personalized_parameters(insufficient_result, defaults)

    payload = stage3_results_payload(reports, seed=seed)
    payload["stage6_personalization"] = {
        "evidence_type": "seeded_synthetic_only",
        "seed": seed,
        "real_user_validation": "not performed",
        "calibration_fixture": {
            "session_id": calibration.session_id,
            "sample_counts": {metric.task.value: metric.sample_count for metric in calibration.metrics},
            "quality": {metric.task.value: {"reliable": metric.reliable, "reasons": metric.quality_reasons} for metric in calibration.metrics},
            "metrics": [metric.to_dict() for metric in calibration.metrics],
            "profile_status": profile.status,
            "personalized_parameters": asdict(params),
        },
        "computational_repeatability": {
            "same_seed_metrics_equal": calibration.metrics == repeat.metrics,
            "same_seed_personalized_parameters_equal": params == create_profile(
                repeat, defaults, profile_id=f"synthetic-repeat-{seed}",
                created_at_utc=SYNTHETIC_CALIBRATION_START,
            ).personalized_parameters,
            "interpretation": "deterministic fixture repeatability only; not participant-to-participant or day-to-day stability",
        },
        "insufficient_calibration_fallback": {
            "baseline_reliable": insufficient_baseline.reliable,
            "process_noise": insufficient_parameters.process_noise,
            "default_process_noise": defaults.process_noise,
            "process_noise_source": insufficient_parameters.process_noise_source,
        },
        "methodology": {
            "methods": [
                "raw", "ema", "standard_kalman", "rsa_kalman",
                "context_aware_adaptive", "personalized_context_aware",
            ],
            "replay_contract": "each method receives the same immutable observations, timestamps, reset markers and context script within a scenario",
            "metrics": "existing Stage 4 position error, residual energy, lag, overshoot/settling and timing; parameter_stability adds bounded per-update Q/R steps",
            "fine_movement_scenario": "separate synthetic subpixel intentional path; no user measurements",
            "fast_movement_scenario": "existing seeded synthetic fast_motion fixture",
            "limitations": "synthetic trajectory results do not establish real-user efficacy or clinical validity",
        },
        "aggregate": _aggregate_reports(reports),
        "scenarios": {name: report.to_dict() for name, report in reports.items()},
    }
    return payload


def write_stage6_validation(payload: dict, path: str | Path) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, allow_nan=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
