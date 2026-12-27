"""Residual-adaptive Kalman filter based on Chen & Tu's RSA-KF method."""

from __future__ import annotations

from dataclasses import dataclass, replace
from time import perf_counter_ns
from typing import Optional, Tuple

import numpy as np

from ..analysis import MotionAnalyzer
from ..types import (
    DiscontinuityReason,
    FilterParameters,
    FilterResult,
    MouseSample,
    ValidationError,
    _finite,
)
from .kalman import NumericalStabilityError, StandardKalmanFilter


@dataclass(frozen=True)
class RSAKFConfig:
    """Numerical bounds for the paper's residual-driven covariance adaptation."""

    initial_velocity_variance_px2_s2: float = 10_000.0
    initial_position_variance_px2: Optional[float] = None
    min_q_scale: float = 0.05
    # Keep residual mismatch from making the cursor filter follow sustained
    # high-frequency motion too closely. Intentional displacement responsiveness
    # is checked against deterministic step and straight-line replays.
    max_q_scale: float = 4.0
    min_r_scale: float = 0.25
    max_r_scale: float = 25.0
    covariance_tolerance: float = 1e-9

    def __post_init__(self) -> None:
        for name in (
            "initial_velocity_variance_px2_s2", "min_q_scale", "max_q_scale",
            "min_r_scale", "max_r_scale", "covariance_tolerance",
        ):
            _finite(name, getattr(self, name))
        if self.initial_velocity_variance_px2_s2 <= 0:
            raise ValidationError("initial_velocity_variance_px2_s2 must be positive.")
        if self.initial_position_variance_px2 is not None:
            _finite("initial_position_variance_px2", self.initial_position_variance_px2)
            if self.initial_position_variance_px2 <= 0:
                raise ValidationError("initial_position_variance_px2 must be positive when supplied.")
        if self.min_q_scale <= 0 or self.max_q_scale < self.min_q_scale:
            raise ValidationError("Invalid Q adaptation scale bounds.")
        if self.min_r_scale <= 0 or self.max_r_scale < self.min_r_scale:
            raise ValidationError("Invalid R adaptation scale bounds.")
        if self.covariance_tolerance <= 0:
            raise ValidationError("covariance_tolerance must be positive.")


@dataclass(frozen=True)
class AdaptationSnapshot:
    adaptive_factor: float
    innovation_norm_px: float
    measurement_sigma_px: float
    q_scale: float
    process_covariance: Tuple[Tuple[float, ...], ...]
    measurement_covariance: Tuple[Tuple[float, ...], ...]
    state_covariance_min_eigenvalue: float
    process_covariance_min_eigenvalue: float
    measurement_covariance_min_eigenvalue: float


class AdaptiveKalmanFilter:
    """RSA-KF residual adaptation over the Phase 06 constant-velocity model.

    The paper uses fixed-step 3D target-tracking equations. This implementation
    retains the repository's 2D ``[x,y,vx,vy]``/position-observation model and
    uses actual ``dt``. Its matrix Q adaptation is projected onto the existing
    continuous-white-acceleration CV covariance template so variable intervals
    preserve the Stage 2 Q units and state structure. The scalar projection is
    a documented cursor/variable-dt translation, not an equation in the paper.
    """

    H = StandardKalmanFilter.H
    I = np.eye(4, dtype=float)

    def __init__(self, *, config: RSAKFConfig = RSAKFConfig(), history_size: int = 256) -> None:
        if not isinstance(config, RSAKFConfig):
            raise ValidationError("config must be RSAKFConfig.")
        self.config = config
        self._analyzer = MotionAnalyzer(history_size=history_size)
        self._state: Optional[np.ndarray] = None
        self._covariance: Optional[np.ndarray] = None
        self._r_covariance: Optional[np.ndarray] = None
        self._previous_residual: Optional[np.ndarray] = None
        self._previous_corrected_covariance: Optional[np.ndarray] = None
        self._previous_base_r: Optional[float] = None
        self._q_scale = 1.0
        self._last_snapshot: Optional[AdaptationSnapshot] = None

    @property
    def state(self) -> Optional[np.ndarray]:
        return None if self._state is None else self._state.copy()

    @property
    def covariance(self) -> Optional[np.ndarray]:
        return None if self._covariance is None else self._covariance.copy()

    @property
    def process_covariance(self) -> Optional[np.ndarray]:
        return None if self._last_snapshot is None else np.asarray(self._last_snapshot.process_covariance).copy()

    @property
    def measurement_covariance(self) -> Optional[np.ndarray]:
        return None if self._r_covariance is None else self._r_covariance.copy()

    @property
    def adaptation_snapshot(self) -> Optional[AdaptationSnapshot]:
        return self._last_snapshot

    def reset(self, reason: DiscontinuityReason = DiscontinuityReason.MANUAL_RESET) -> None:
        if not isinstance(reason, DiscontinuityReason):
            raise ValidationError("reason must be a DiscontinuityReason.")
        self._clear_filter_state()
        self._analyzer.reset(reason)

    def configure_initial_uncertainty(
        self,
        *,
        position_variance_px2: Optional[float],
        velocity_variance_px2_s2: float,
    ) -> None:
        """Set bounded initialization uncertainty and reset filter state.

        This changes only the starting covariance; the RSA-KF update equations
        and residual adaptation remain unchanged.
        """
        _finite("velocity_variance_px2_s2", velocity_variance_px2_s2)
        if velocity_variance_px2_s2 <= 0:
            raise ValidationError("velocity_variance_px2_s2 must be positive.")
        if position_variance_px2 is not None:
            _finite("position_variance_px2", position_variance_px2)
            if position_variance_px2 <= 0:
                raise ValidationError("position_variance_px2 must be positive when supplied.")
        self.config = replace(
            self.config,
            initial_position_variance_px2=position_variance_px2,
            initial_velocity_variance_px2_s2=velocity_variance_px2_s2,
        )
        self._clear_filter_state()
        self._analyzer.reset()

    def _clear_filter_state(self) -> None:
        self._state = None
        self._covariance = None
        self._r_covariance = None
        self._previous_residual = None
        self._previous_corrected_covariance = None
        self._previous_base_r = None
        self._q_scale = 1.0
        self._last_snapshot = None

    def update(self, sample: MouseSample, parameters: FilterParameters, *, timing_details=None) -> FilterResult:
        if not isinstance(sample, MouseSample):
            raise ValidationError("sample must be a MouseSample.")
        if not isinstance(parameters, FilterParameters):
            raise ValidationError("parameters must be FilterParameters.")
        metrics = self._analyzer.update(
            sample, min_dt_s=parameters.min_dt_s, max_dt_s=parameters.max_dt_s
        )
        reset_reason = self._analyzer.last_reset_reason
        if reset_reason == DiscontinuityReason.TIMESTAMP_GAP:
            self._clear_filter_state()
        if self._state is None:
            try:
                return self._initialize(sample, metrics, parameters, reset_reason)
            except (NumericalStabilityError, np.linalg.LinAlgError, FloatingPointError) as exc:
                self.reset(DiscontinuityReason.NUMERICAL_FAILURE)
                if isinstance(exc, NumericalStabilityError):
                    raise
                raise NumericalStabilityError("RSA-KF initialization failed; filter state reset.") from exc

        dt = metrics.dt_s
        if dt < parameters.min_dt_s:
            raise ValidationError(f"sample interval {dt:g}s is below min_dt_s={parameters.min_dt_s:g}s.")

        try:
            if timing_details is None:
                step = self._step(sample, parameters, dt)
            else:
                step = self._step(sample, parameters, dt, timing_details)
            result_state, result_covariance, residual, gain, q_base = step
            adaptation_start = perf_counter_ns() if timing_details is not None else None
            q_candidate = self._q_scale * q_base
            # Eq. (32): Q_k = Omega Q_{k-1} + (1-Omega) K_k mu_k mu_k' K_k'.
            # The candidate is projected to a scalar scale of the CV Q(dt)
            # template to retain a physically consistent variable-dt model.
            if gain is not None and residual is not None:
                omega = self._last_snapshot.adaptive_factor
                adaptive_component = gain @ np.outer(residual, residual) @ gain.T
                candidate = omega * q_candidate + (1.0 - omega) * adaptive_component
                self._validate_covariance(candidate, (4, 4), "adapted process covariance")
                base_trace = float(np.trace(q_base))
                if base_trace <= 0 or not np.isfinite(base_trace):
                    raise NumericalStabilityError("Base process covariance trace is invalid.")
                proposed_scale = float(np.trace(candidate)) / base_trace
                self._q_scale = _clamp(proposed_scale, self.config.min_q_scale, self.config.max_q_scale)
            else:
                self._q_scale = 1.0

            self._state, self._covariance = result_state, result_covariance
            self._previous_residual = residual
            self._previous_corrected_covariance = result_covariance.copy()
            process_covariance = self._q_scale * q_base
            self._validate_covariance(process_covariance, (4, 4), "process covariance")
            self._last_snapshot = AdaptationSnapshot(
                adaptive_factor=self._last_snapshot.adaptive_factor,
                innovation_norm_px=self._last_snapshot.innovation_norm_px,
                measurement_sigma_px=self._last_snapshot.measurement_sigma_px,
                q_scale=self._q_scale,
                process_covariance=_as_tuple(process_covariance),
                measurement_covariance=_as_tuple(self._r_covariance),
                state_covariance_min_eigenvalue=float(np.linalg.eigvalsh(result_covariance).min()),
                process_covariance_min_eigenvalue=float(np.linalg.eigvalsh(process_covariance).min()),
                measurement_covariance_min_eigenvalue=float(np.linalg.eigvalsh(self._r_covariance).min()),
            )
            if timing_details is not None:
                timing_details['process_adaptation_and_snapshot_ms'] = (perf_counter_ns() - adaptation_start) / 1e6
        except (NumericalStabilityError, np.linalg.LinAlgError, FloatingPointError) as exc:
            self.reset(DiscontinuityReason.NUMERICAL_FAILURE)
            if isinstance(exc, NumericalStabilityError):
                raise
            raise NumericalStabilityError("RSA-KF numerical update failed; filter state reset.") from exc

        return FilterResult(
            timestamp_s=sample.timestamp_s,
            x_px=float(self._state[0]),
            y_px=float(self._state[1]),
            interaction_label=None,
            interaction_source="fallback",
            confidence_score=None,
            metrics=metrics,
            parameters=parameters,
            reset_reason=reset_reason,
        )

    def _initialize(self, sample, metrics, parameters, reset_reason):
        self._state = np.array([sample.x_px, sample.y_px, 0.0, 0.0], dtype=float)
        self._covariance = np.diag([
            self.config.initial_position_variance_px2 or parameters.measurement_noise_px2,
            self.config.initial_position_variance_px2 or parameters.measurement_noise_px2,
            self.config.initial_velocity_variance_px2_s2,
            self.config.initial_velocity_variance_px2_s2,
        ])
        self._r_covariance = np.eye(2, dtype=float) * parameters.measurement_noise_px2
        self._previous_residual = np.zeros(2, dtype=float)
        self._previous_corrected_covariance = self._covariance.copy()
        self._previous_base_r = parameters.measurement_noise_px2
        self._q_scale = 1.0
        q_base = _process_covariance(parameters.process_noise, 1.0 / 60.0)
        self._validate_covariance(self._covariance, (4, 4), "initial state covariance")
        self._validate_covariance(self._r_covariance, (2, 2), "initial measurement covariance")
        self._validate_covariance(q_base, (4, 4), "initial process covariance")
        self._last_snapshot = AdaptationSnapshot(
            adaptive_factor=1.0,
            innovation_norm_px=0.0,
            measurement_sigma_px=parameters.measurement_noise_px2 ** 0.5,
            q_scale=1.0,
            process_covariance=_as_tuple(q_base),
            measurement_covariance=_as_tuple(self._r_covariance),
            state_covariance_min_eigenvalue=float(np.linalg.eigvalsh(self._covariance).min()),
            process_covariance_min_eigenvalue=float(np.linalg.eigvalsh(q_base).min()),
            measurement_covariance_min_eigenvalue=float(np.linalg.eigvalsh(self._r_covariance).min()),
        )
        return FilterResult(
            timestamp_s=sample.timestamp_s,
            x_px=sample.x_px,
            y_px=sample.y_px,
            interaction_label=None,
            interaction_source="fallback",
            confidence_score=None,
            metrics=metrics,
            parameters=parameters,
            reset_reason=reset_reason,
        )

    def _step(self, sample, parameters, dt, timing_details=None):
        stage_start = perf_counter_ns() if timing_details is not None else None
        assert self._state is not None and self._covariance is not None
        assert self._r_covariance is not None
        assert self._previous_base_r is not None
        assert self._previous_residual is not None
        assert self._previous_corrected_covariance is not None

        r_ratio = parameters.measurement_noise_px2 / self._previous_base_r
        r_prior = self._r_covariance * r_ratio
        self._validate_covariance(r_prior, (2, 2), "rebased measurement covariance")
        transition = np.array(
            [[1.0, 0.0, dt, 0.0],
             [0.0, 1.0, 0.0, dt],
             [0.0, 0.0, 1.0, 0.0],
             [0.0, 0.0, 0.0, 1.0]], dtype=float,
        )
        q_base = _process_covariance(parameters.process_noise, dt)
        q_used = self._q_scale * q_base
        predicted_state = transition @ self._state
        predicted_covariance = transition @ self._covariance @ transition.T + q_used
        if timing_details is not None:
            stage_start = _timing_mark(timing_details, 'prediction_and_covariance_ms', stage_start)
        measurement = np.array([sample.x_px, sample.y_px], dtype=float)
        innovation = measurement - StandardKalmanFilter.H @ predicted_state
        innovation_norm = float(np.linalg.norm(innovation))
        measurement_sigma = float(np.sqrt(np.trace(r_prior) / 2.0))
        if not np.isfinite(innovation_norm) or not np.isfinite(measurement_sigma) or measurement_sigma <= 0:
            raise NumericalStabilityError("RSA-KF innovation or measurement scale is invalid.")
        # Paper Eq. (21), vectorized with Euclidean innovation magnitude and
        # RMS per-axis measurement sigma: Omega=1 if eps<=sigma, else sigma/eps.
        omega = 1.0 if innovation_norm <= measurement_sigma else measurement_sigma / innovation_norm
        if timing_details is not None:
            stage_start = _timing_mark(timing_details, 'innovation_ms', stage_start)

        previous_observation_covariance = (
            StandardKalmanFilter.H
            @ self._previous_corrected_covariance
            @ StandardKalmanFilter.H.T
        )
        r_target = np.outer(self._previous_residual, self._previous_residual) + previous_observation_covariance
        r_candidate = omega * r_prior + (1.0 - omega) * r_target
        r_new = _bounded_spd(
            r_candidate,
            parameters.measurement_noise_px2 * self.config.min_r_scale,
            parameters.measurement_noise_px2 * self.config.max_r_scale,
            self.config.covariance_tolerance,
            "adapted measurement covariance",
        )
        if timing_details is not None:
            stage_start = _timing_mark(timing_details, 'measurement_covariance_ms', stage_start)
        innovation_covariance = StandardKalmanFilter.H @ predicted_covariance @ StandardKalmanFilter.H.T + r_new
        gain = np.linalg.solve(innovation_covariance, StandardKalmanFilter.H @ predicted_covariance).T
        if timing_details is not None:
            stage_start = _timing_mark(timing_details, 'gain_solve_ms', stage_start)
        corrected_state = predicted_state + gain @ innovation
        residual_map = self.I - gain @ StandardKalmanFilter.H
        corrected_covariance = (
            residual_map @ predicted_covariance @ residual_map.T + gain @ r_new @ gain.T
        )
        self._validate_covariance(corrected_covariance, (4, 4), "corrected state covariance")
        if not np.isfinite(corrected_state).all() or not np.isfinite(gain).all():
            raise NumericalStabilityError("RSA-KF corrected state or gain is nonfinite.")
        corrected_covariance = (corrected_covariance + corrected_covariance.T) * 0.5
        posterior_residual = measurement - StandardKalmanFilter.H @ corrected_state
        if timing_details is not None:
            stage_start = _timing_mark(timing_details, 'state_correction_and_validation_ms', stage_start)
        self._r_covariance = r_new
        self._previous_base_r = parameters.measurement_noise_px2
        self._last_snapshot = AdaptationSnapshot(
            adaptive_factor=omega,
            innovation_norm_px=innovation_norm,
            measurement_sigma_px=measurement_sigma,
            q_scale=self._q_scale,
            process_covariance=_as_tuple(q_used),
            measurement_covariance=_as_tuple(r_new),
            state_covariance_min_eigenvalue=float(np.linalg.eigvalsh(corrected_covariance).min()),
            process_covariance_min_eigenvalue=float(np.linalg.eigvalsh(q_used).min()),
            measurement_covariance_min_eigenvalue=float(np.linalg.eigvalsh(r_new).min()),
        )
        if timing_details is not None:
            _timing_mark(timing_details, 'measurement_snapshot_ms', stage_start)
        return corrected_state, corrected_covariance, posterior_residual, gain, q_base

    def _validate_covariance(self, matrix, shape, name):
        if matrix.shape != shape or not np.isfinite(matrix).all():
            raise NumericalStabilityError(f"{name} has invalid dimensions or nonfinite entries.")
        scale = max(1.0, float(np.max(np.abs(matrix))))
        tolerance = self.config.covariance_tolerance * scale
        if not np.allclose(matrix, matrix.T, atol=tolerance, rtol=0.0):
            raise NumericalStabilityError(f"{name} lost symmetry.")
        minimum = float(np.linalg.eigvalsh(matrix).min())
        if minimum < -tolerance:
            raise NumericalStabilityError(f"{name} is not positive semidefinite (min eigenvalue {minimum:g}).")


def _timing_mark(timings, name, started):
    now = perf_counter_ns()
    timings[name] = (now - started) / 1e6
    return now


def _process_covariance(process_noise: float, dt: float) -> np.ndarray:
    dt2, dt3 = dt * dt, dt * dt * dt
    q = np.zeros((4, 4), dtype=float)
    for position, velocity in ((0, 2), (1, 3)):
        q[position, position] = process_noise * dt3 / 3.0
        q[position, velocity] = process_noise * dt2 / 2.0
        q[velocity, position] = process_noise * dt2 / 2.0
        q[velocity, velocity] = process_noise * dt
    return q


def _bounded_spd(matrix, lower_eigenvalue, upper_eigenvalue, tolerance, name):
    if not np.isfinite(matrix).all() or matrix.shape[0] != matrix.shape[1]:
        raise NumericalStabilityError(f"{name} is nonfinite or nonsquare.")
    scale = max(1.0, float(np.max(np.abs(matrix))))
    if not np.allclose(matrix, matrix.T, atol=tolerance * scale, rtol=0.0):
        raise NumericalStabilityError(f"{name} lost symmetry.")
    symmetric = (matrix + matrix.T) * 0.5
    eigenvalues, eigenvectors = np.linalg.eigh(symmetric)
    if float(eigenvalues.min()) < -tolerance * scale:
        raise NumericalStabilityError(f"{name} is materially non-PSD.")
    # This is an explicit configured adaptation bound, not recovery from an
    # invalid covariance. The input covariance was first checked for PSD.
    bounded_values = np.clip(eigenvalues, lower_eigenvalue, upper_eigenvalue)
    bounded = eigenvectors @ np.diag(bounded_values) @ eigenvectors.T
    return (bounded + bounded.T) * 0.5


def _clamp(value, low, high):
    if not np.isfinite(value):
        raise NumericalStabilityError("Adaptive Q scale is nonfinite.")
    return float(min(high, max(low, value)))


def _as_tuple(matrix):
    return tuple(tuple(float(value) for value in row) for row in matrix)
