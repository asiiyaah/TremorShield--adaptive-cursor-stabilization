"""Causal, bounded mouse-motion measurements for replay/filter consumers."""

from __future__ import annotations

from collections import deque
import math
from typing import Deque, Optional

from .types import DiscontinuityReason, MotionMetrics, MouseSample, ValidationError, _finite


class MotionAnalyzer:
    """Calculate point-to-point kinematics and retain bounded sample history.

    Acceleration is the signed finite difference of speed. Tremor energies are
    intentionally left unavailable: the project has not selected a frequency
    band or validated a detrending/regular-sampling method. The retained
    history supports later, offline diagnostics without implying a clinical
    tremor measure.
    """

    def __init__(self, history_size: int = 256) -> None:
        if isinstance(history_size, bool) or not isinstance(history_size, int) or history_size < 2:
            raise ValidationError("history_size must be an integer of at least 2.")
        self._history: Deque[MouseSample] = deque(maxlen=history_size)
        self._previous: Optional[MouseSample] = None
        self._previous_speed = 0.0
        self._pending_reset: Optional[DiscontinuityReason] = None
        self.last_reset_reason: Optional[DiscontinuityReason] = None

    @property
    def history(self) -> tuple[MouseSample, ...]:
        """A snapshot of retained samples in timestamp order."""
        return tuple(self._history)

    def reset(self, reason: DiscontinuityReason = DiscontinuityReason.MANUAL_RESET) -> None:
        if not isinstance(reason, DiscontinuityReason):
            raise ValidationError("reason must be a DiscontinuityReason.")
        self._history.clear()
        self._previous = None
        self._previous_speed = 0.0
        self._pending_reset = reason
        self.last_reset_reason = reason

    def update(
        self,
        sample: MouseSample,
        *,
        min_dt_s: float = 1e-6,
        max_dt_s: Optional[float] = None,
    ) -> MotionMetrics:
        if not isinstance(sample, MouseSample):
            raise ValidationError("sample must be a MouseSample.")
        _finite("min_dt_s", min_dt_s)
        if min_dt_s <= 0:
            raise ValidationError("min_dt_s must be greater than zero.")
        if max_dt_s is not None:
            _finite("max_dt_s", max_dt_s)
            if max_dt_s < min_dt_s:
                raise ValidationError("max_dt_s must be greater than or equal to min_dt_s.")

        reason = self._pending_reset
        dt = 0.0
        dx = dy = speed = acceleration = 0.0
        if self._previous is not None:
            previous = self._previous
            if sample.sequence <= previous.sequence:
                raise ValidationError("sequence must increase strictly.")
            dt = sample.timestamp_s - previous.timestamp_s
            if dt <= 0:
                raise ValidationError("timestamp_s must increase strictly within a segment.")
            if dt < min_dt_s:
                raise ValidationError(f"sample interval {dt:g}s is below min_dt_s={min_dt_s:g}s.")
            if max_dt_s is not None and dt > max_dt_s:
                # Start a clean state at this measurement. Do not estimate a
                # velocity across a gap that exceeds the configured bound.
                self._history.clear()
                self._previous = None
                self._previous_speed = 0.0
                reason = DiscontinuityReason.TIMESTAMP_GAP
                dt = 0.0
            else:
                dx = sample.x_px - previous.x_px
                dy = sample.y_px - previous.y_px
                speed = math.hypot(dx, dy) / dt
                acceleration = (speed - self._previous_speed) / dt

        self._history.append(sample)
        self._previous = sample
        self._previous_speed = speed
        self._pending_reset = None
        self.last_reset_reason = reason
        return MotionMetrics(
            dt_s=dt,
            dx_px=dx,
            dy_px=dy,
            speed_px_s=speed,
            acceleration_px_s2=acceleration,
            tremor_energy=None,
            tremor_band_energy=None,
            sample_count=len(self._history),
        )
