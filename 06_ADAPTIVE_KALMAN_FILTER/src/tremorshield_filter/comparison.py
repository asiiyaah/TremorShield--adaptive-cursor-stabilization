"""Offline, quantitative replay comparison for raw, EMA and Kalman paths."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import json
import math
from pathlib import Path
from time import perf_counter_ns
from typing import Dict, Optional

from .filters import EmaFilter, StandardKalmanFilter
from .replay import ReplayFrame, ReplayTrajectory
from .types import FilterParameters, ValidationError


@dataclass(frozen=True)
class MethodMetrics:
    rms_position_error_px: Optional[float]
    high_frequency_residual_energy_px2: Optional[float]
    tracking_lag_s: Optional[float]
    overshoot_px: Optional[float]
    settling_time_s: Optional[float]
    maximum_position_deviation_px: Optional[float]
    processing_mean_us: Optional[float]
    processing_p95_us: Optional[float]


@dataclass(frozen=True)
class ComparisonReport:
    scenario: str
    sample_count: int
    max_lag_s: float
    settling_tolerance_px: float
    methods: Dict[str, MethodMetrics]

    def to_dict(self) -> dict:
        return {
            "scenario": self.scenario,
            "sample_count": self.sample_count,
            "max_lag_s": self.max_lag_s,
            "settling_tolerance_px": self.settling_tolerance_px,
            "metric_definitions": {
                "rms_position_error_px": "root mean squared Euclidean output-to-intended error over samples with supplied intended positions",
                "high_frequency_residual_energy_px2": "sample-domain second-difference energy of output-minus-intended residual; not a spectral/frequency-band estimate",
                "tracking_lag_s": "nonnegative time shift of intended path that minimizes output position MSE, searched up to configured max_lag_s",
                "overshoot_px": "maximum output projection beyond a final held target along the approach direction; null without a final hold",
                "settling_time_s": "time from final hold start until all remaining outputs stay within configured tolerance; null without hold or if not settled",
                "maximum_position_deviation_px": "maximum Euclidean output-to-intended distance",
                "processing_mean_us": "mean measured filter update duration; machine/runtime dependent",
                "processing_p95_us": "nearest-rank 95th percentile measured filter update duration; machine/runtime dependent",
            },
            "methods": {name: asdict(metrics) for name, metrics in self.methods.items()},
        }

    def write_json(self, path: str | Path) -> None:
        destination = Path(path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(json.dumps(self.to_dict(), indent=2, sort_keys=True) + "\n", encoding="utf-8")


def compare_trajectory(
    trajectory: ReplayTrajectory,
    parameters: FilterParameters,
    *,
    scenario: str = "unnamed",
    max_lag_s: float = 0.5,
    settling_tolerance_px: float = 2.0,
) -> ComparisonReport:
    """Run all methods against one identical replay, preserving event/time order."""
    if not isinstance(trajectory, ReplayTrajectory):
        raise ValidationError("trajectory must be a ReplayTrajectory.")
    if not isinstance(parameters, FilterParameters):
        raise ValidationError("parameters must be FilterParameters.")
    if not math.isfinite(max_lag_s) or max_lag_s < 0:
        raise ValidationError("max_lag_s must be finite and nonnegative.")
    if not math.isfinite(settling_tolerance_px) or settling_tolerance_px <= 0:
        raise ValidationError("settling_tolerance_px must be finite and greater than zero.")

    frames = tuple(trajectory.replay())
    outputs: Dict[str, list[tuple[ReplayFrame, float, float]]] = {
        "raw": [(frame, frame.sample.x_px, frame.sample.y_px) for frame in frames],
    }
    durations: Dict[str, list[int]] = {"ema": [], "standard_kalman": []}
    for name, filter_instance in (
        ("ema", EmaFilter()),
        ("standard_kalman", StandardKalmanFilter()),
    ):
        method_output = []
        for frame in frames:
            if frame.reset_reason is not None:
                filter_instance.reset(frame.reset_reason)
            started = perf_counter_ns()
            result = filter_instance.update(frame.sample, parameters)
            durations[name].append(perf_counter_ns() - started)
            method_output.append((frame, result.x_px, result.y_px))
        outputs[name] = method_output

    metrics = {
        name: _measure(values, durations.get(name), max_lag_s, settling_tolerance_px)
        for name, values in outputs.items()
    }
    return ComparisonReport(
        scenario=scenario,
        sample_count=len(frames),
        max_lag_s=max_lag_s,
        settling_tolerance_px=settling_tolerance_px,
        methods=metrics,
    )


def _measure(values, durations_ns, max_lag_s, settling_tolerance_px) -> MethodMetrics:
    known = [
        (frame, x, y)
        for frame, x, y in values
        if frame.intended_x_px is not None and frame.intended_y_px is not None
    ]
    if not known:
        return MethodMetrics(None, None, None, None, None, None, *_timings(durations_ns))

    errors = [
        (x - frame.intended_x_px, y - frame.intended_y_px)
        for frame, x, y in known
    ]
    distances = [math.hypot(dx, dy) for dx, dy in errors]
    rms = math.sqrt(sum(d * d for d in distances) / len(distances))
    max_deviation = max(distances)

    curvature_energy = []
    for left in range(1, len(known) - 1):
        # Do not calculate across an explicitly marked segment reset.
        if known[left][0].reset_reason is not None or known[left + 1][0].reset_reason is not None:
            continue
        ex0, ey0 = errors[left - 1]
        ex1, ey1 = errors[left]
        ex2, ey2 = errors[left + 1]
        curvature_energy.append(((ex2 - 2.0 * ex1 + ex0) ** 2 + (ey2 - 2.0 * ey1 + ey0) ** 2) / 2.0)
    high_frequency = sum(curvature_energy) / len(curvature_energy) if curvature_energy else None

    lag = _tracking_lag(known, max_lag_s)
    overshoot, settling = _endpoint_metrics(known, settling_tolerance_px)
    return MethodMetrics(rms, high_frequency, lag, overshoot, settling, max_deviation, *_timings(durations_ns))


def _timings(durations_ns):
    if not durations_ns:
        return None, None
    ordered = sorted(durations_ns)
    p95_index = max(0, math.ceil(0.95 * len(ordered)) - 1)
    return sum(ordered) / len(ordered) / 1000.0, ordered[p95_index] / 1000.0


def _tracking_lag(known, max_lag_s):
    if len(known) < 2:
        return None
    by_segment: dict[int, list[tuple[float, float, float, float, float]]] = {}
    segment = 0
    for frame, out_x, out_y in known:
        if frame.reset_reason is not None and by_segment:
            segment += 1
        by_segment.setdefault(segment, []).append((
            frame.sample.timestamp_s, out_x, out_y, frame.intended_x_px, frame.intended_y_px
        ))
    effective_lag = min(max_lag_s, min(values[-1][0] - values[0][0] for values in by_segment.values()))
    candidates = {0.0}
    for segment_values in by_segment.values():
        start = segment_values[0][0]
        for item in segment_values:
            lag = item[0] - start
            if 0.0 < lag <= effective_lag:
                candidates.add(lag)
    best_lag, best_mse = None, float("inf")
    for lag in sorted(candidates):
        sq_errors = []
        for segment_values in by_segment.values():
            times = [row[0] for row in segment_values]
            for timestamp, out_x, out_y, _, _ in segment_values:
                # Compare the same post-warmup output times for each candidate
                # lag, avoiding a lower MSE merely because a lag drops more
                # leading samples from its score.
                if timestamp < times[0] + effective_lag:
                    continue
                target_t = timestamp - lag
                if target_t < times[0] or target_t > times[-1]:
                    continue
                target_x, target_y = _interpolate(segment_values, target_t)
                sq_errors.append((out_x - target_x) ** 2 + (out_y - target_y) ** 2)
        if sq_errors:
            mse = sum(sq_errors) / len(sq_errors)
            if mse < best_mse:
                best_lag, best_mse = lag, mse
    return best_lag


def _interpolate(segment_values, timestamp):
    if timestamp <= segment_values[0][0]:
        return segment_values[0][3], segment_values[0][4]
    for left, right in zip(segment_values, segment_values[1:]):
        if left[0] <= timestamp <= right[0]:
            span = right[0] - left[0]
            ratio = 0.0 if span == 0 else (timestamp - left[0]) / span
            return (
                left[3] + ratio * (right[3] - left[3]),
                left[4] + ratio * (right[4] - left[4]),
            )
    return segment_values[-1][3], segment_values[-1][4]


def _endpoint_metrics(known, tolerance):
    if len(known) < 2:
        return None, None
    segments = []
    current_segment = []
    for item in known:
        if item[0].reset_reason is not None and current_segment:
            segments.append(current_segment)
            current_segment = []
        current_segment.append(item)
    if current_segment:
        segments.append(current_segment)
    known = segments[-1]
    hold_index = None
    for index in range(len(known) - 1):
        current, next_item = known[index], known[index + 1]
        endpoint_x, endpoint_y = next_item[0].intended_x_px, next_item[0].intended_y_px
        if (
            math.isclose(current[0].intended_x_px, endpoint_x, abs_tol=1e-9)
            and math.isclose(current[0].intended_y_px, endpoint_y, abs_tol=1e-9)
            and all(
                math.isclose(item[0].intended_x_px, endpoint_x, abs_tol=1e-9)
                and math.isclose(item[0].intended_y_px, endpoint_y, abs_tol=1e-9)
                for item in known[index + 1:]
            )
        ):
            hold_index = index
            break
    if hold_index is None:
        return None, None
    endpoint = (known[hold_index][0].intended_x_px, known[hold_index][0].intended_y_px)
    approach = None
    for index in range(hold_index - 1, -1, -1):
        prev_frame = known[index][0]
        if prev_frame.reset_reason is not None:
            break
        dx = endpoint[0] - prev_frame.intended_x_px
        dy = endpoint[1] - prev_frame.intended_y_px
        norm = math.hypot(dx, dy)
        if norm > 0:
            approach = (dx / norm, dy / norm)
            break
    endpoint_outputs = known[hold_index:]
    overshoot = None
    if approach is not None and endpoint_outputs:
        overshoot = max(0.0, max(
            (out_x - endpoint[0]) * approach[0] + (out_y - endpoint[1]) * approach[1]
            for _, out_x, out_y in endpoint_outputs
        ))
    target_distances = [math.hypot(out_x - endpoint[0], out_y - endpoint[1]) for _, out_x, out_y in endpoint_outputs]
    settling = None
    for local_index, distance in enumerate(target_distances):
        if distance <= tolerance and all(later <= tolerance for later in target_distances[local_index:]):
            settling = endpoint_outputs[local_index][0].sample.timestamp_s - endpoint_outputs[0][0].sample.timestamp_s
            break
    return overshoot, settling
