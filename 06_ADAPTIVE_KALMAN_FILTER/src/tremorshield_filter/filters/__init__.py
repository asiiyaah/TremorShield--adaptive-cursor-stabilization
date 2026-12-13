"""Independent, selectable coordinate-filter baselines."""

from .ema import EmaFilter
from .kalman import NumericalStabilityError, StandardKalmanFilter

__all__ = ["EmaFilter", "NumericalStabilityError", "StandardKalmanFilter"]
