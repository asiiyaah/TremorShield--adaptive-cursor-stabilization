"""Independent coordinate EMA baseline with time-normalized alpha."""

from __future__ import annotations

import math
from typing import Optional

from ..analysis import MotionAnalyzer
from ..types import DiscontinuityReason, FilterParameters, FilterResult, MouseSample, ValidationError, _finite


class EmaFilter:
    """Exponential coordinate smoother.

    ``parameters.ema_alpha`` is the weight assigned to a new observation at
    ``reference_dt_s``. For an actual interval ``dt``, the equivalent weight is
    ``1 - (1 - alpha) ** (dt / reference_dt_s)``. Thus equal elapsed time has
    comparable smoothing under irregular sampling. Larger alpha is more
    responsive; smaller alpha smooths more strongly. This strategy is
    independent and is not chained after a Kalman filter.
    """

    def __init__(self, *, reference_dt_s: float = 1.0 / 60.0, history_size: int = 256) -> None:
        _finite("reference_dt_s", reference_dt_s)
        if reference_dt_s <= 0:
            raise ValidationError("reference_dt_s must be greater than zero.")
        self.reference_dt_s = float(reference_dt_s)
        self._analyzer = MotionAnalyzer(history_size=history_size)
        self._position: Optional[tuple[float, float]] = None

    @property
    def position(self) -> Optional[tuple[float, float]]:
        return self._position

    def reset(self, reason: DiscontinuityReason = DiscontinuityReason.MANUAL_RESET) -> None:
        if not isinstance(reason, DiscontinuityReason):
            raise ValidationError("reason must be a DiscontinuityReason.")
        self._position = None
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
        if self._position is None or reset_reason == DiscontinuityReason.TIMESTAMP_GAP:
            position = (sample.x_px, sample.y_px)
        else:
            dt = metrics.dt_s
            if dt < parameters.min_dt_s:
                raise ValidationError(f"sample interval {dt:g}s is below min_dt_s={parameters.min_dt_s:g}s.")
            alpha = parameters.ema_alpha
            effective_alpha = 1.0 if alpha == 1.0 else 1.0 - math.pow(
                1.0 - alpha, dt / self.reference_dt_s
            )
            position = (
                effective_alpha * sample.x_px + (1.0 - effective_alpha) * self._position[0],
                effective_alpha * sample.y_px + (1.0 - effective_alpha) * self._position[1],
            )
        if not all(math.isfinite(value) for value in position):
            self.reset(DiscontinuityReason.NUMERICAL_FAILURE)
            raise ArithmeticError("EMA produced a nonfinite coordinate.")
        self._position = position
        return FilterResult(
            timestamp_s=sample.timestamp_s,
            x_px=position[0],
            y_px=position[1],
            interaction_label=None,
            interaction_source="fallback",
            confidence_score=None,
            metrics=metrics,
            parameters=parameters,
            reset_reason=reset_reason,
        )
