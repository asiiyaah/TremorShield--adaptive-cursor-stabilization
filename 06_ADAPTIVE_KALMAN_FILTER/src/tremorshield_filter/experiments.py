"""Seeded reference trajectories and reproducible baseline comparison suite."""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Dict, Optional, Sequence, Tuple

from .comparison import ComparisonReport, compare_trajectory
from .replay import ReplayObservation, ReplayTrajectory
from .synthetic import add_synthetic_tremor
from .types import DiscontinuityReason, FilterParameters, MouseSample


def _make_trajectory(
    intended: Sequence[Tuple[float, float]],
    times: Sequence[float],
    *,
    observed_offsets: Optional[Sequence[Tuple[float, float]]] = None,
    buttons: Optional[Sequence[frozenset[str]]] = None,
    max_gap_s: Optional[float] = None,
    resets: Optional[dict[int, DiscontinuityReason]] = None,
) -> ReplayTrajectory:
    offsets = observed_offsets or [(0.0, 0.0)] * len(intended)
    button_rows = buttons or [frozenset()] * len(intended)
    reset_rows = resets or {}
    observations = []
    for index, ((ix, iy), timestamp) in enumerate(zip(intended, times)):
        ox, oy = offsets[index]
        sample = MouseSample(timestamp, ix + ox, iy + oy, index, button_rows[index])
        observations.append(ReplayObservation(
            sample, ix, iy, reset_rows.get(index)
        ))
    return ReplayTrajectory(observations, max_gap_s=max_gap_s)


def build_reference_scenarios(seed: int = 2027) -> Dict[str, ReplayTrajectory]:
    """Create deterministic scenarios covering the Stage 2 replay checklist."""
    rng = random.Random(seed)
    dt = 1.0 / 60.0
    regular = [index * dt for index in range(61)]
    stationary = [(100.0, 100.0)] * len(regular)
    stationary_noise = [(rng.gauss(0.0, 1.0), rng.gauss(0.0, 1.0)) for _ in regular]
    straight = [(30.0 + 120.0 * t, 40.0) for t in regular]
    diagonal = [(30.0 + 80.0 * t, 50.0 + 60.0 * t) for t in regular]
    slow = [(10.0 + 15.0 * t, 80.0) for t in regular]
    fast = [(10.0 + 500.0 * t, 80.0) for t in regular]
    direction_changes = [
        (20.0 + (100.0 * t if t <= 0.5 else 100.0 - 120.0 * (t - 0.5)), 20.0)
        for t in regular
    ]
    # A known endpoint and hold make overshoot/settling metrics meaningful.
    sudden = [(0.0, 0.0) if t < 0.2 else (100.0, 0.0) for t in regular]
    irregular_times = [0.0]
    intervals = (0.009, 0.024, 0.013, 0.018, 0.011)
    for index in range(1, 61):
        irregular_times.append(irregular_times[-1] + intervals[(index - 1) % len(intervals)])
    irregular = [(20.0 + 30.0 * t, 40.0 + 10.0 * t) for t in irregular_times]

    click_buttons = [frozenset()] * len(regular)
    for index in range(20, 23):
        click_buttons[index] = frozenset({"left"})
    click_pause_path = [(10.0 + min(t, 0.25) * 160.0, 60.0) for t in regular]
    drag_buttons = [frozenset({"left"}) if t >= 0.15 else frozenset() for t in regular]
    drag_path = [(20.0 + max(0.0, t - 0.15) * 180.0, 100.0) for t in regular]

    tremor_base = tuple(MouseSample(t, x, y, i) for i, (t, (x, y)) in enumerate(zip(regular, straight)))
    tremor = add_synthetic_tremor(
        tremor_base, frequency_hz=6.0, amplitude_px=2.0, phase_rad=0.3, seed=seed
    )

    gap_times = [i * dt for i in range(20)] + [2.0 + i * dt for i in range(20)]
    gap_path = [(10.0 + 20.0 * t, 10.0) for t in gap_times]
    jump_path = [
        (10.0 + 20.0 * t + (250.0 if index >= 30 else 0.0),
         10.0 + (-180.0 if index >= 30 else 0.0))
        for index, t in enumerate(regular)
    ]

    return {
        "stationary_cursor_noise": _make_trajectory(stationary, regular, observed_offsets=stationary_noise),
        "straight_line": _make_trajectory(straight, regular),
        "diagonal_motion": _make_trajectory(diagonal, regular),
        "slow_motion": _make_trajectory(slow, regular),
        "fast_motion": _make_trajectory(fast, regular),
        "direction_changes": _make_trajectory(direction_changes, regular),
        "synthetic_tremor": tremor,
        "sudden_movement_and_hold": _make_trajectory(sudden, regular),
        "irregular_sampling": _make_trajectory(irregular, irregular_times),
        "long_timestamp_gap": _make_trajectory(gap_path, gap_times, max_gap_s=0.2),
        "coordinate_discontinuity_reset": _make_trajectory(
            jump_path, regular, resets={30: DiscontinuityReason.COORDINATE_RESET},
        ),
        "click_pause": _make_trajectory(click_pause_path, regular, buttons=click_buttons),
        "drag_like_movement": _make_trajectory(drag_path, regular, buttons=drag_buttons),
    }


def run_reference_suite(
    parameters: Optional[FilterParameters] = None,
    *,
    seed: int = 2027,
    max_lag_s: float = 0.5,
    settling_tolerance_px: float = 2.0,
) -> Dict[str, ComparisonReport]:
    """Compare raw, EMA and Kalman baselines on the same seeded scenarios."""
    if parameters is None:
        parameters = default_stage2_parameters()
    return {
        name: compare_trajectory(
            trajectory,
            parameters,
            scenario=name,
            max_lag_s=max_lag_s,
            settling_tolerance_px=settling_tolerance_px,
        )
        for name, trajectory in build_reference_scenarios(seed).items()
    }


def default_stage2_parameters() -> FilterParameters:
    """Reproducible comparison defaults; provisional, not user-tuned values."""
    return FilterParameters(
        process_noise=600.0,
        measurement_noise_px2=4.0,
        ema_alpha=0.30,
        min_dt_s=1.0 / 1000.0,
        max_dt_s=0.20,
    )


def write_reference_results(
    path: str | Path,
    reports: Dict[str, ComparisonReport],
    parameters: FilterParameters,
    *,
    seed: int,
) -> None:
    """Write a reproducible JSON bundle with config and metric definitions."""
    payload = {
        "schema_version": 1,
        "seed": seed,
        "filter_parameters": {
            "process_noise_px2_per_s3": parameters.process_noise,
            "measurement_noise_px2": parameters.measurement_noise_px2,
            "ema_alpha_at_reference_interval": parameters.ema_alpha,
            "min_dt_s": parameters.min_dt_s,
            "max_dt_s": parameters.max_dt_s,
            "ema_reference_dt_s": 1.0 / 60.0,
        },
        "scenario_parameters": {
            "sample_rate_hz_regular_scenarios": 60.0,
            "synthetic_tremor_frequency_hz": 6.0,
            "synthetic_tremor_amplitude_px": 2.0,
            "synthetic_tremor_phase_rad": 0.3,
            "tracking_lag_search_max_s": 0.5,
            "endpoint_settling_tolerance_px": 2.0,
            "stationary_noise_seed": seed,
            "synthetic_generator_seed": seed,
        },
        "scenarios": {name: report.to_dict() for name, report in reports.items()},
    }
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
