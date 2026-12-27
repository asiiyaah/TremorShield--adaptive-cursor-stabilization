"""Discrete two-dimensional constant-velocity Kalman baseline."""

from __future__ import annotations

from typing import Optional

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


class NumericalStabilityError(RuntimeError):
    """The Kalman state/covariance became invalid; caller must handle failure."""


class StandardKalmanFilter:
    """Constant-velocity filter with state order ``[x, y, vx, vy]``.

    The observation matrix selects position only. ``process_noise`` is a
    continuous white-acceleration spectral density in px²/s³; ``Q`` is
    discretized for the actual elapsed time. ``measurement_noise_px2`` is
    isotropic position measurement variance. State covariance uses the
    corresponding mixed position/velocity units.
    """

    H = np.array([[1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0]], dtype=float)
    I = np.eye(4, dtype=float)

    def __init__(
        self,
        *,
        history_size: int = 256,
        initial_position_variance_px2: float = 25.0,
        initial_velocity_variance_px2_s2: float = 10_000.0,
        covariance_tolerance: float = 1e-9,
    ) -> None:
        _finite("initial_position_variance_px2", initial_position_variance_px2)
        _finite("initial_velocity_variance_px2_s2", initial_velocity_variance_px2_s2)
        _finite("covariance_tolerance", covariance_tolerance)
        if initial_position_variance_px2 <= 0 or initial_velocity_variance_px2_s2 <= 0:
            raise ValidationError("Initial position and velocity variances must be positive.")
        if covariance_tolerance <= 0:
            raise ValidationError("covariance_tolerance must be positive.")
        self._initial_p_variance = float(initial_position_variance_px2)
        self._initial_v_variance = float(initial_velocity_variance_px2_s2)
        self._covariance_tolerance = float(covariance_tolerance)
        self._analyzer = MotionAnalyzer(history_size=history_size)
        self._state: Optional[np.ndarray] = None
        self._covariance: Optional[np.ndarray] = None

    @property
    def state(self) -> Optional[np.ndarray]:
        return None if self._state is None else self._state.copy()

    @property
    def covariance(self) -> Optional[np.ndarray]:
        return None if self._covariance is None else self._covariance.copy()

    def reset(self, reason: DiscontinuityReason = DiscontinuityReason.MANUAL_RESET) -> None:
        if not isinstance(reason, DiscontinuityReason):
            raise ValidationError("reason must be a DiscontinuityReason.")
        self._state = None
        self._covariance = None
        self._analyzer.reset(reason)

    def update(self, sample: MouseSample, parameters: FilterParameters) -> FilterResult:
        if not isinstance(sample, MouseSample):
            raise ValidationError("sample must be a MouseSample.")
        if not isinstance(parameters, FilterParameters):
            raise ValidationError("parameters must be FilterParameters.")

        metrics = self._analyzer.update(
            sample, min_dt_s=parameters.min_dt_s, max_dt_s=parameters.max_dt_s
        )
        reset_reason = self._analyzer.last_reset_reason
        measurement = np.array([sample.x_px, sample.y_px], dtype=float)

        if self._state is None or reset_reason == DiscontinuityReason.TIMESTAMP_GAP:
            state = np.array([sample.x_px, sample.y_px, 0.0, 0.0], dtype=float)
            covariance = np.diag([
                self._initial_p_variance,
                self._initial_p_variance,
                self._initial_v_variance,
                self._initial_v_variance,
            ])
            self._check_state_covariance(state, covariance)
            self._state, self._covariance = state, covariance
            return self._result(sample.timestamp_s, state, metrics, parameters, reset_reason)

        dt = metrics.dt_s
        if dt < parameters.min_dt_s:
            # MotionAnalyzer validates this before mutating its last sample.
            raise ValidationError(f"sample interval {dt:g}s is below min_dt_s={parameters.min_dt_s:g}s.")
        transition = np.array(
            [[1.0, 0.0, dt, 0.0],
             [0.0, 1.0, 0.0, dt],
             [0.0, 0.0, 1.0, 0.0],
             [0.0, 0.0, 0.0, 1.0]],
            dtype=float,
        )
        q = parameters.process_noise
        dt2, dt3 = dt * dt, dt * dt * dt
        process = np.zeros((4, 4), dtype=float)
        for position, velocity in ((0, 2), (1, 3)):
            process[position, position] = q * dt3 / 3.0
            process[position, velocity] = q * dt2 / 2.0
            process[velocity, position] = q * dt2 / 2.0
            process[velocity, velocity] = q * dt

        prior_state = transition @ self._state
        prior_covariance = transition @ self._covariance @ transition.T + process
        measurement_covariance = np.eye(2, dtype=float) * parameters.measurement_noise_px2
        innovation = measurement - self.H @ prior_state
        innovation_covariance = self.H @ prior_covariance @ self.H.T + measurement_covariance
        try:
            # K = P H' S^-1, computed without explicitly forming S^-1.
            gain = np.linalg.solve(innovation_covariance, self.H @ prior_covariance).T
        except np.linalg.LinAlgError as exc:
            self.reset(DiscontinuityReason.NUMERICAL_FAILURE)
            raise NumericalStabilityError("Innovation covariance could not be solved.") from exc

        corrected_state = prior_state + gain @ innovation
        residual_map = self.I - gain @ self.H
        corrected_covariance = (
            residual_map @ prior_covariance @ residual_map.T
            + gain @ measurement_covariance @ gain.T
        )
        self._check_state_covariance(corrected_state, corrected_covariance)
        if not np.isfinite(innovation_covariance).all() or not np.isfinite(gain).all():
            self.reset(DiscontinuityReason.NUMERICAL_FAILURE)
            raise NumericalStabilityError("Kalman innovation or gain contains nonfinite values.")
        # Remove only floating-point asymmetry after first validating it against
        # tolerance; this is not a repair for a materially invalid covariance.
        corrected_covariance = (corrected_covariance + corrected_covariance.T) * 0.5

        self._state, self._covariance = corrected_state, corrected_covariance
        return self._result(sample.timestamp_s, corrected_state, metrics, parameters, reset_reason)

    def _check_state_covariance(self, state: np.ndarray, covariance: np.ndarray) -> None:
        if state.shape != (4,) or covariance.shape != (4, 4):
            self.reset(DiscontinuityReason.NUMERICAL_FAILURE)
            raise NumericalStabilityError("State/covariance dimensions are invalid.")
        if not np.isfinite(state).all() or not np.isfinite(covariance).all():
            self.reset(DiscontinuityReason.NUMERICAL_FAILURE)
            raise NumericalStabilityError("State or covariance contains nonfinite values.")
        scale = max(1.0, float(np.max(np.abs(covariance))))
        tol = self._covariance_tolerance * scale
        if not np.allclose(covariance, covariance.T, atol=tol, rtol=0.0):
            self.reset(DiscontinuityReason.NUMERICAL_FAILURE)
            raise NumericalStabilityError("Covariance lost symmetry.")
        try:
            minimum_eigenvalue = float(np.linalg.eigvalsh(covariance).min())
        except np.linalg.LinAlgError as exc:
            self.reset(DiscontinuityReason.NUMERICAL_FAILURE)
            raise NumericalStabilityError("Covariance PSD check did not converge.") from exc
        if minimum_eigenvalue < -tol:
            self.reset(DiscontinuityReason.NUMERICAL_FAILURE)
            raise NumericalStabilityError(
                f"Covariance is not positive semidefinite (minimum eigenvalue {minimum_eigenvalue:g})."
            )

    @staticmethod
    def _result(timestamp_s, state, metrics, parameters, reset_reason) -> FilterResult:
        return FilterResult(
            timestamp_s=timestamp_s,
            x_px=float(state[0]),
            y_px=float(state[1]),
            interaction_label=None,
            interaction_source="fallback",
            confidence_score=None,
            metrics=metrics,
            parameters=parameters,
            reset_reason=reset_reason,
        )
