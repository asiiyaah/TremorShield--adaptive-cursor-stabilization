"""Stage 1 contracts and replay utilities for TremorShield filtering."""

from .analysis import MotionAnalyzer
from .comparison import ComparisonReport, MethodMetrics, compare_trajectory
from .experiments import build_reference_scenarios, run_reference_suite
from .filters import (
    AdaptiveKalmanFilter,
    AdaptationSnapshot,
    EmaFilter,
    NumericalStabilityError,
    RSAKFConfig,
    StandardKalmanFilter,
)
from .context import ContextProvider, ScriptedContextProvider
from .pipeline import ContextAwareAdaptiveFilter
from .policy import ParameterHistoryEntry, ParameterPolicy, ParameterPolicyConfig
from .stage3_comparison import Stage3ComparisonReport, compare_stage3_trajectory
from .stage3_experiments import run_stage3_suite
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
    "AdaptiveKalmanFilter",
    "AdaptationSnapshot",
    "ComparisonReport",
    "ContextAwareAdaptiveFilter",
    "ContextProvider",
    "FilterParameters",
    "FilterResult",
    "EmaFilter",
    "InteractionContext",
    "InteractionLabel",
    "MotionMetrics",
    "MotionAnalyzer",
    "MethodMetrics",
    "ParameterHistoryEntry",
    "ParameterPolicy",
    "ParameterPolicyConfig",
    "MouseSample",
    "ReplayFrame",
    "ReplayObservation",
    "ReplayTrajectory",
    "SampleSequenceValidator",
    "ScriptedContextProvider",
    "StandardKalmanFilter",
    "Stage3ComparisonReport",
    "RSAKFConfig",
    "NumericalStabilityError",
    "ValidationError",
    "build_reference_scenarios",
    "compare_trajectory",
    "compare_stage3_trajectory",
    "run_reference_suite",
    "run_stage3_suite",
]
