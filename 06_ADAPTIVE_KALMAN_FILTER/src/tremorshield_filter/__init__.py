"""Stage 1 contracts and replay utilities for TremorShield filtering."""

from .analysis import MotionAnalyzer
from .comparison import ComparisonReport, MethodMetrics, compare_trajectory
from .experiments import build_reference_scenarios, run_reference_suite
from .filters import EmaFilter, NumericalStabilityError, StandardKalmanFilter
from .replay import ReplayFrame, ReplayObservation, ReplayTrajectory, SampleSequenceValidator
from .types import (
    DiscontinuityReason,
    FilterParameters,
    FilterResult,
    InteractionContext,
    InteractionLabel,
    MotionMetrics,
    MouseSample,
    ValidationError,
)

__all__ = [
    "DiscontinuityReason",
    "ComparisonReport",
    "FilterParameters",
    "FilterResult",
    "EmaFilter",
    "InteractionContext",
    "InteractionLabel",
    "MotionMetrics",
    "MotionAnalyzer",
    "MethodMetrics",
    "MouseSample",
    "ReplayFrame",
    "ReplayObservation",
    "ReplayTrajectory",
    "SampleSequenceValidator",
    "StandardKalmanFilter",
    "NumericalStabilityError",
    "ValidationError",
    "build_reference_scenarios",
    "compare_trajectory",
    "run_reference_suite",
]
