"""Fair five-variant replay comparison with adaptation diagnostics."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from pathlib import Path
from time import perf_counter_ns
from typing import Dict, Iterable

import numpy as np

from .comparison import MethodMetrics, _measure
from .context import ScriptedContextProvider
from .filters import AdaptiveKalmanFilter, EmaFilter, StandardKalmanFilter
from .pipeline import ContextAwareAdaptiveFilter
from .personalization import PersonalizedParameters
from .policy import ParameterPolicy, ParameterPolicyConfig
from .replay import ReplayTrajectory
from .spectral import analyze_tremor_band
from .types import FilterParameters, InteractionContext, MouseSample, ValidationError


@dataclass(frozen=True)
class Stage3ComparisonReport:
    scenario: str
    trajectory_source: str
    sample_count: int
    max_lag_s: float
    settling_tolerance_px: float
    context_script: list[dict]
    methods: Dict[str, MethodMetrics]
    adaptation_history: Dict[str, list[dict]]
    spectral_residual_diagnostics: Dict[str, dict]
    parameter_stability: Dict[str, dict]

    def to_dict(self) -> dict:
        return {
            "scenario": self.scenario,
            "trajectory_source": self.trajectory_source,
            "sample_count": self.sample_count,
            "max_lag_s": self.max_lag_s,
            "settling_tolerance_px": self.settling_tolerance_px,
            "context_script": self.context_script,
            "metric_definitions": {
                "rms_position_error_px": "output-to-intended root mean squared Euclidean error",
                "high_frequency_residual_energy_px2": "sample-domain second-difference energy of output-minus-intended; not spectral tremor energy",
                "tracking_lag_s": "best nonnegative intended-path shift under report max_lag_s",
                "overshoot_px": "maximum endpoint overshoot along approach direction when an intended final hold exists",
                "settling_time_s": "time to remain within endpoint tolerance when an intended final hold exists",
                "maximum_position_deviation_px": "maximum Euclidean output-to-intended distance",
                "processing_mean_us": "mean filter update time; local runtime measurement only",
                "processing_p95_us": "nearest-rank p95 filter update time; local runtime measurement only",
            },
            "methods": {name: asdict(metrics) for name, metrics in self.methods.items()},
            "adaptation_history": self.adaptation_history,
            "spectral_residual_diagnostics": self.spectral_residual_diagnostics,
            "parameter_stability": self.parameter_stability,
        }

    def write_json(self, path: str | Path) -> None:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(self.to_dict(), indent=2, sort_keys=True) + "\n", encoding="utf-8")


def compare_stage3_trajectory(
    trajectory: ReplayTrajectory,
    parameters: FilterParameters,
    *,
    contexts: Iterable[InteractionContext] = (),
    policy_config: ParameterPolicyConfig = ParameterPolicyConfig(),
    scenario: str = "unnamed",
    trajectory_source: str = "manual",
    max_lag_s: float = 0.5,
    settling_tolerance_px: float = 2.0,
    spectral_band_hz: tuple[float, float] | None = None,
    spectral_min_samples: int = 64,
    personalized_parameters: PersonalizedParameters | None = None,
) -> Stage3ComparisonReport:
    if not isinstance(trajectory, ReplayTrajectory):
        raise ValidationError("trajectory must be ReplayTrajectory.")
    if not isinstance(parameters, FilterParameters):
        raise ValidationError("parameters must be FilterParameters.")
    if personalized_parameters is not None and not isinstance(personalized_parameters, PersonalizedParameters):
        raise ValidationError("personalized_parameters must be PersonalizedParameters or None.")
    if trajectory_source not in {"synthetic", "manual", "recorded"}:
        raise ValidationError("trajectory_source must be synthetic, manual or recorded.")
    frames = tuple(trajectory.replay())
    context_values = tuple(contexts)
    provider = ScriptedContextProvider(context_values)
    filters = {
        "ema": EmaFilter(),
        "standard_kalman": StandardKalmanFilter(),
        "rsa_kalman": AdaptiveKalmanFilter(),
    }
    combined = ContextAwareAdaptiveFilter(provider, ParameterPolicy(policy_config))
    personalized_pipeline = None
    if personalized_parameters is not None:
        personalized_pipeline = ContextAwareAdaptiveFilter(
            ScriptedContextProvider(context_values), ParameterPolicy(policy_config),
        )
        personalized_pipeline.apply_personalized_parameters(personalized_parameters)
    outputs = {"raw": [(frame, frame.sample.x_px, frame.sample.y_px) for frame in frames]}
    durations = {"ema": [], "standard_kalman": [], "rsa_kalman": [], "context_aware_adaptive": []}
    histories = {"rsa_kalman": [], "context_aware_adaptive": []}
    if personalized_pipeline is not None:
        durations["personalized_context_aware"] = []
        histories["personalized_context_aware"] = []

    for name, filter_instance in filters.items():
        method_output = []
        for frame in frames:
            if frame.reset_reason is not None:
                filter_instance.reset(frame.reset_reason)
            start = perf_counter_ns()
            result = filter_instance.update(frame.sample, parameters)
            durations[name].append(perf_counter_ns() - start)
            method_output.append((frame, result.x_px, result.y_px))
            if name == "rsa_kalman":
                snapshot = filter_instance.adaptation_snapshot
                histories[name].append(_snapshot_record(snapshot, frame.sample.timestamp_s))
        outputs[name] = method_output

    method_output = []
    for frame in frames:
        if frame.reset_reason is not None:
            combined.reset(frame.reset_reason)
        start = perf_counter_ns()
        result = combined.update(frame.sample, parameters)
        durations["context_aware_adaptive"].append(perf_counter_ns() - start)
        method_output.append((frame, result.x_px, result.y_px))
        snapshot = combined.adaptation_snapshot
        policy_entry = combined.policy.history[-1]
        histories["context_aware_adaptive"].append({
            **_snapshot_record(snapshot, frame.sample.timestamp_s),
            "context_status": combined.last_context_status,
            "context_label": policy_entry.context_label,
            "context_source": policy_entry.context_source,
            "active_policy_label": policy_entry.active_label,
            "base_process_noise": policy_entry.parameters.process_noise,
            "base_measurement_noise_px2": policy_entry.parameters.measurement_noise_px2,
        })
    outputs["context_aware_adaptive"] = method_output

    if personalized_pipeline is not None:
        method_output = []
        for frame in frames:
            if frame.reset_reason is not None:
                personalized_pipeline.reset(frame.reset_reason)
            start = perf_counter_ns()
            result = personalized_pipeline.update(frame.sample, parameters)
            durations["personalized_context_aware"].append(perf_counter_ns() - start)
            method_output.append((frame, result.x_px, result.y_px))
            snapshot = personalized_pipeline.adaptation_snapshot
            policy_entry = personalized_pipeline.policy.history[-1]
            histories["personalized_context_aware"].append({
                **_snapshot_record(snapshot, frame.sample.timestamp_s),
                "context_status": personalized_pipeline.last_context_status,
                "context_label": policy_entry.context_label,
                "context_source": policy_entry.context_source,
                "active_policy_label": policy_entry.active_label,
                "base_process_noise": policy_entry.parameters.process_noise,
                "base_measurement_noise_px2": policy_entry.parameters.measurement_noise_px2,
            })
        outputs["personalized_context_aware"] = method_output

    metrics = {
        name: _measure(values, durations.get(name), max_lag_s, settling_tolerance_px)
        for name, values in outputs.items()
    }
    spectral = {}
    if spectral_band_hz is not None:
        has_complete_intent = all(
            frame.intended_x_px is not None and frame.intended_y_px is not None
            for frame in frames
        )
        has_resets = any(frame.reset_reason is not None for frame in frames[1:])
        for method, values in outputs.items():
            if not has_complete_intent:
                spectral[method] = {"available": False, "unavailable_reason": "intended_coordinates_unavailable"}
                continue
            if has_resets:
                spectral[method] = {"available": False, "unavailable_reason": "multiple_segments_not_combined"}
                continue
            residuals = tuple(
                MouseSample(
                    frame.sample.timestamp_s,
                    x - frame.intended_x_px,
                    y - frame.intended_y_px,
                    frame.sample.sequence,
                )
                for frame, x, y in values
            )
            diagnostic = analyze_tremor_band(
                residuals, band_hz=spectral_band_hz, min_samples=spectral_min_samples
            )
            spectral[method] = asdict(diagnostic)
    parameter_stability = {
        method: _parameter_stability(histories[method])
        for method in ("context_aware_adaptive", "personalized_context_aware")
        if method in histories
    }
    context_script = [
        {
            "label": item.label,
            "source": item.source,
            "observed_at_s": item.observed_at_s,
            "valid_until_s": item.valid_until_s,
        }
        for item in context_values
    ]
    return Stage3ComparisonReport(
        scenario, trajectory_source, len(frames), max_lag_s, settling_tolerance_px,
        context_script, metrics, histories, spectral, parameter_stability,
    )


def _parameter_stability(entries: list[dict]) -> dict:
    output = {}
    for name, key in (("process_noise", "base_process_noise"), ("measurement_noise_px2", "base_measurement_noise_px2")):
        values = [float(item[key]) for item in entries if key in item]
        changes = [abs(b - a) / max(abs(a), 1e-12) for a, b in zip(values, values[1:])]
        output[name] = {
            "minimum": min(values) if values else None,
            "maximum": max(values) if values else None,
            "maximum_relative_step": max(changes) if changes else 0.0,
        }
    return output


def _snapshot_record(snapshot, timestamp_s):
    q = np.asarray(snapshot.process_covariance)
    r = np.asarray(snapshot.measurement_covariance)
    p_min = snapshot.state_covariance_min_eigenvalue
    q_min = snapshot.process_covariance_min_eigenvalue
    r_min = snapshot.measurement_covariance_min_eigenvalue
    return {
        "timestamp_s": timestamp_s,
        "adaptive_factor": snapshot.adaptive_factor,
        "innovation_norm_px": snapshot.innovation_norm_px,
        "measurement_sigma_px": snapshot.measurement_sigma_px,
        "q_scale": snapshot.q_scale,
        "q_trace": float(np.trace(q)),
        "r_trace_px2": float(np.trace(r)),
        "state_covariance_min_eigenvalue": p_min,
        "process_covariance_min_eigenvalue": q_min,
        "measurement_covariance_min_eigenvalue": r_min,
        "covariance_valid": min(p_min, q_min, r_min) >= -1e-7,
    }
