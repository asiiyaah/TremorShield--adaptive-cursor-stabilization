"""Seeded five-variant scenarios for Stage 3 context/RSA-KF evaluation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict

from .experiments import build_reference_scenarios, default_stage2_parameters
from .policy import DEFAULT_PROFILES, ParameterPolicyConfig
from .stage3_comparison import Stage3ComparisonReport, compare_stage3_trajectory
from .types import InteractionContext


def _context(label, observed_at=0.0, valid_until=None, source="simulated"):
    return InteractionContext(label, source, observed_at, valid_until)


def run_stage3_suite(seed: int = 2027) -> Dict[str, Stage3ComparisonReport]:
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
        )
        for name, trajectory in trajectories.items()
    }


def write_stage3_results(path: str | Path, reports: Dict[str, Stage3ComparisonReport], seed: int = 2027) -> None:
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
        "scenarios": {name: report.to_dict() for name, report in reports.items()},
    }
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
