"""Stage 1 contracts and replay utilities for TremorShield filtering."""

from .analysis import MotionAnalyzer
from .calibration import (
    CalibrationConfig,
    CalibrationIncompleteError,
    CalibrationMetrics,
    CalibrationResult,
    CalibrationSession,
    CalibrationState,
    CalibrationTask,
    CalibrationValidation,
    SamplingQuality,
    calculate_calibration_metrics,
)
from .calibration_experiments import build_synthetic_calibration, run_stage6_validation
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
from .personalization import (
    PersonalizedParameters,
    PersonalizationBounds,
    estimate_personalized_parameters,
)
from .profiles import (
    ProfileError,
    ProfileLoadResult,
    ProfileStore,
    UserCalibrationProfile,
    create_profile,
    recalibrate_profile,
)
from .policy import ParameterHistoryEntry, ParameterPolicy, ParameterPolicyConfig
from .recorded import DatasetProvenance, RecordedTrajectory
from .recorded_experiments import compare_recorded_trajectory, write_recorded_comparison
from .spectral import SamplingDiagnostics, TremorBandDiagnostic, analyze_tremor_band, sampling_diagnostics
from .stage3_comparison import Stage3ComparisonReport, compare_stage3_trajectory
from .stage3_experiments import run_stage3_suite
from .replay import ReplayFrame, ReplayObservation, ReplayTrajectory, SampleSequenceValidator
from .types import (
    CANONICAL_INTERACTION_LABELS,
    DiscontinuityReason,
    FilterParameters,
    FilterResult,
    InteractionContext,
    InteractionLabel,
    MotionMetrics,
    MouseSample,
    ValidationError,
    normalize_interaction_label,
)

__all__ = [
    "CalibrationConfig",
    "CANONICAL_INTERACTION_LABELS",
    "CalibrationIncompleteError",
    "CalibrationMetrics",
    "CalibrationResult",
    "CalibrationSession",
    "CalibrationState",
    "CalibrationTask",
    "CalibrationValidation",
    "SamplingQuality",
    "calculate_calibration_metrics",
    "build_synthetic_calibration",
    "run_stage6_validation",
    "DiscontinuityReason",
    "AdaptiveKalmanFilter",
    "AdaptationSnapshot",
    "ComparisonReport",
    "ContextAwareAdaptiveFilter",
    "PersonalizedParameters",
    "PersonalizationBounds",
    "estimate_personalized_parameters",
    "ProfileError",
    "ProfileLoadResult",
    "ProfileStore",
    "UserCalibrationProfile",
    "create_profile",
    "recalibrate_profile",
    "ContextProvider",
    "DatasetProvenance",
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
    "RecordedTrajectory",
    "SamplingDiagnostics",
    "SampleSequenceValidator",
    "ScriptedContextProvider",
    "StandardKalmanFilter",
    "Stage3ComparisonReport",
    "TremorBandDiagnostic",
    "RSAKFConfig",
    "NumericalStabilityError",
    "ValidationError",
    "normalize_interaction_label",
    "build_reference_scenarios",
    "compare_trajectory",
    "compare_stage3_trajectory",
    "compare_recorded_trajectory",
    "run_reference_suite",
    "run_stage3_suite",
    "analyze_tremor_band",
    "sampling_diagnostics",
    "write_recorded_comparison",
]
