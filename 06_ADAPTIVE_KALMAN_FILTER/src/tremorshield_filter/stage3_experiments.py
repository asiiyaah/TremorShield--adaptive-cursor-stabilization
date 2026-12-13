"""Seeded five-variant scenarios for Stage 3 context/RSA-KF evaluation."""

from __future__ import annotations

import json
import statistics
from pathlib import Path
from typing import Dict

from .experiments import build_reference_scenarios, default_stage2_parameters
from .policy import DEFAULT_PROFILES, ParameterPolicyConfig
from .personalization import PersonalizedParameters
from .stage3_comparison import Stage3ComparisonReport, compare_stage3_trajectory
from .types import InteractionContext


def _context(label, observed_at=0.0, valid_until=None, source="simulated"):
    return InteractionContext(label, source, observed_at, valid_until)


def run_stage3_suite(
    seed: int = 2027,
    *,
    personalized_parameters: PersonalizedParameters | None = None,
) -> Dict[str, Stage3ComparisonReport]:
    trajectories = build_reference_scenarios(seed)
    scripts = {
        "stationary_cursor_noise": (_context("idle", 0.0, 2.0),),
        "straight_line": (_context("navigation", 0.0, 2.0),),
        "diagonal_motion": (_context("navigation", 0.0, 2.0),),
        "slow_motion": (_context("navigation", 0.0, 2.0),),
        "fast_motion": (_context("navigation", 0.0, 2.0),),
        "direction_changes": (_context("navigation", 0.0, 2.0),),
        "synthetic_tremor": (_context("navigation", 0.0, 2.0),),
        "sudden_movement_and_hold": (
            _context("navigation", 0.0, 0.25),
            _context("dragging", 0.25, 2.0),
        ),
        "irregular_sampling": (_context("navigation", 0.0, 2.0),),
        "long_timestamp_gap": (
            _context("navigation", 0.0, 0.5),
            _context("idle", 1.9, 3.0),
        ),
        "coordinate_discontinuity_reset": (_context("navigation", 0.0, 2.0),),
        "click_pause": (_context("clicking", 0.0, 2.0),),
        "drag_like_movement": (_context("dragging", 0.0, 2.0),),
    }
    # Explicit failure/fallback and hysteresis cases. Labels are test inputs,
    # never model outputs or predictions.
    trajectories["missing_context"] = trajectories["straight_line"]
    scripts["missing_context"] = ()
    trajectories["expired_context"] = trajectories["straight_line"]
    scripts["expired_context"] = (_context("navigation", 0.0, 0.15),)
    trajectories["incorrect_simulated_context"] = trajectories["fast_motion"]
    scripts["incorrect_simulated_context"] = (_context("idle", 0.0, 2.0),)
    trajectories["rapid_context_changes"] = trajectories["direction_changes"]
    scripts["rapid_context_changes"] = (
        _context("navigation", 0.0, 2.0),
        _context("dragging", 0.05, 2.0),
        _context("clicking", 0.10, 2.0),
        _context("idle", 0.15, 2.0),
        _context("navigation", 0.20, 2.0),
        _context("dragging", 0.25, 2.0),
    )
    trajectories["context_transitions"] = trajectories["direction_changes"]
    scripts["context_transitions"] = (
        _context("navigation", 0.0, 2.0),
        _context("clicking", 0.30, 2.0),
        _context("dragging", 0.60, 2.0),
        _context("idle", 0.90, 2.0),
    )

    params = default_stage2_parameters()
    return {
        name: compare_stage3_trajectory(
            trajectory,
            params,
            contexts=scripts[name],
            scenario=name,
            trajectory_source="synthetic",
            personalized_parameters=personalized_parameters,
        )
        for name, trajectory in trajectories.items()
    }


def write_stage3_results(path: str | Path, reports: Dict[str, Stage3ComparisonReport], seed: int = 2027) -> None:
    payload = stage3_results_payload(reports, seed=seed)
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def stage3_results_payload(reports: Dict[str, Stage3ComparisonReport], seed: int = 2027) -> dict:
    params = default_stage2_parameters()
    policy = ParameterPolicyConfig()
    payload = {
        "schema_version": 1,
        "seed": seed,
        "research_basis": {
            "title": "Robust self-adaptive Kalman filter with application in target tracking",
            "authors": "Yi-Wei Chen and Ken-Ming Tu",
            "year": 2022,
            "doi": "10.1177/00202940221083548",
            "note": "Target-tracking simulations in the paper do not validate cursor tremor reduction.",
        },
        "filter_parameters": {
            "process_noise_px2_per_s3": params.process_noise,
            "measurement_noise_px2": params.measurement_noise_px2,
            "min_dt_s": params.min_dt_s,
            "max_dt_s": params.max_dt_s,
        },
        "rsa_kf_bounds": {
            "q_scale": [0.05, 20.0],
            "r_scale": [0.25, 25.0],
        },
        "context_policy": {
            "process_noise_bounds_px2_per_s3": [policy.min_process_noise, policy.max_process_noise],
            "measurement_noise_bounds_px2": [policy.min_measurement_noise_px2, policy.max_measurement_noise_px2],
            "max_relative_change_per_sample": policy.max_relative_change_per_update,
            "switch_confirmations": policy.switch_confirmations,
            "speed_reference_px_s": policy.speed_reference_px_s,
            "speed_gain": policy.speed_gain,
            "profiles": {
                label: {
                    "process_noise_multiplier": profile.process_noise_multiplier,
                    "measurement_noise_multiplier": profile.measurement_noise_multiplier,
                }
                for label, profile in DEFAULT_PROFILES.items()
            },
        },
        "aggregate": _aggregate_reports(reports),
        "scenarios": {name: report.to_dict() for name, report in reports.items()},
    }
    return payload


def _aggregate_reports(reports):
    """Summarize scenario-level outcomes with equal weight per scenario."""
    method_names = sorted({method for report in reports.values() for method in report.methods})
    metric_names = tuple(report_metric_names(reports))
    metrics = {}
    for method in method_names:
        metrics[method] = {}
        for metric_name in metric_names:
            values = [
                getattr(report.methods[method], metric_name)
                for report in reports.values()
                if method in report.methods and getattr(report.methods[method], metric_name) is not None
            ]
            metrics[method][metric_name] = {
                "scenario_count": len(values),
                "mean": statistics.fmean(values) if values else None,
                "median": statistics.median(values) if values else None,
            }

    adaptations = {}
    for method in ("rsa_kalman", "context_aware_adaptive", "personalized_context_aware"):
        entries = [entry for report in reports.values() for entry in report.adaptation_history.get(method, [])]
        q_values = [item["q_scale"] for item in entries]
        omega_values = [item["adaptive_factor"] for item in entries]
        covariance_flags = [item["covariance_valid"] for item in entries]
        adaptations[method] = {
            "sample_count": len(entries),
            "q_scale_min": min(q_values) if q_values else None,
            "q_scale_max": max(q_values) if q_values else None,
            "adaptive_factor_mean": statistics.fmean(omega_values) if omega_values else None,
            "covariance_valid_count": sum(covariance_flags),
            "covariance_invalid_count": len(covariance_flags) - sum(covariance_flags),
            "minimum_state_covariance_eigenvalue": min(
                (item["state_covariance_min_eigenvalue"] for item in entries), default=None
            ),
            "minimum_process_covariance_eigenvalue": min(
                (item["process_covariance_min_eigenvalue"] for item in entries), default=None
            ),
            "minimum_measurement_covariance_eigenvalue": min(
                (item["measurement_covariance_min_eigenvalue"] for item in entries), default=None
            ),
        }
    return {
        "method": "equal-weight scenario aggregation; null metric values are omitted",
        "metrics": metrics,
        "adaptation_and_covariance": adaptations,
    }


def report_metric_names(reports):
    for report in reports.values():
        if report.methods:
            return next(iter(report.methods.values())).__dataclass_fields__.keys()
    return ()
