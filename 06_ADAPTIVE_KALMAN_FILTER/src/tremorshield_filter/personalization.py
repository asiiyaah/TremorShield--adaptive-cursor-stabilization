"""Bounded calibration-to-filter parameter estimation.

Calibration initialization is deliberately separate from context selection
and RSA-KF residual adaptation. It supplies safe starting values only.
"""

from __future__ import annotations

from dataclasses import dataclass
import math

from .calibration import CalibrationResult, CalibrationTask
from .policy import ParameterPolicyConfig
from .types import FilterParameters, ValidationError, _finite


@dataclass(frozen=True)
class PersonalizationBounds:
    min_process_noise: float = 25.0
    max_process_noise: float = 10_000.0
    min_measurement_noise_px2: float = 0.25
    max_measurement_noise_px2: float = 100.0
    min_initial_position_variance_px2: float = 0.25
    max_initial_position_variance_px2: float = 100.0
    min_initial_velocity_variance_px2_s2: float = 100.0
    max_initial_velocity_variance_px2_s2: float = 40_000.0
    min_speed_reference_px_s: float = 10.0
    max_speed_reference_px_s: float = 2_000.0
    minimum_precision_variability_px: float = 3.0
    minimum_noise_scale: float = 0.5
    maximum_noise_scale: float = 1.0

    def __post_init__(self) -> None:
        for name, value in self.__dict__.items():
            _finite(name, value)
        for low, high, name in (
            (self.min_process_noise, self.max_process_noise, "process noise"),
            (self.min_measurement_noise_px2, self.max_measurement_noise_px2, "measurement noise"),
            (self.min_initial_position_variance_px2, self.max_initial_position_variance_px2, "initial position variance"),
            (self.min_initial_velocity_variance_px2_s2, self.max_initial_velocity_variance_px2_s2, "initial velocity variance"),
            (self.min_speed_reference_px_s, self.max_speed_reference_px_s, "speed reference"),
        ):
            if low <= 0 or high < low:
                raise ValidationError(f"Invalid {name} bounds.")
        if self.minimum_precision_variability_px < 0:
            raise ValidationError("minimum_precision_variability_px must be nonnegative.")
        if self.minimum_noise_scale <= 0 or self.maximum_noise_scale < self.minimum_noise_scale or self.maximum_noise_scale > 1.0:
            raise ValidationError("Noise scale bounds must satisfy 0 < minimum <= maximum <= 1.")
        if (
            self.min_process_noise < 25.0 or self.max_process_noise > 10_000.0
            or self.min_measurement_noise_px2 < 0.25 or self.max_measurement_noise_px2 > 100.0
            or self.min_initial_position_variance_px2 < 0.25 or self.max_initial_position_variance_px2 > 100.0
            or self.min_initial_velocity_variance_px2_s2 < 100.0 or self.max_initial_velocity_variance_px2_s2 > 40_000.0
            or self.min_speed_reference_px_s < 10.0 or self.max_speed_reference_px_s > 2_000.0
        ):
            raise ValidationError("PersonalizationBounds may narrow but cannot exceed supported absolute safety bounds.")


@dataclass(frozen=True)
class PersonalizedParameters:
    process_noise: float
    measurement_noise_px2: float
    initial_position_variance_px2: float
    initial_velocity_variance_px2_s2: float
    policy_speed_reference_px_s: float
    policy_speed_gain: float
    max_relative_change_per_update: float
    process_noise_source: str
    measurement_noise_source: str
    initial_velocity_source: str

    def __post_init__(self) -> None:
        for name in (
            "process_noise", "measurement_noise_px2", "initial_position_variance_px2",
            "initial_velocity_variance_px2_s2", "policy_speed_reference_px_s",
            "policy_speed_gain", "max_relative_change_per_update",
        ):
            _finite(name, getattr(self, name))
        if min(
            self.process_noise, self.measurement_noise_px2,
            self.initial_position_variance_px2, self.initial_velocity_variance_px2_s2,
            self.policy_speed_reference_px_s,
        ) <= 0:
            raise ValidationError("Personalized noise, variance and speed values must be positive.")
        if self.policy_speed_gain < 0 or not 0 < self.max_relative_change_per_update <= 1:
            raise ValidationError("Personalized policy sensitivity/rate limit is invalid.")
        if not 25.0 <= self.process_noise <= 10_000.0:
            raise ValidationError("process_noise is outside the supported personalization safety bounds.")
        if not 0.25 <= self.measurement_noise_px2 <= 100.0:
            raise ValidationError("measurement_noise_px2 is outside the supported personalization safety bounds.")
        if not 0.25 <= self.initial_position_variance_px2 <= 100.0:
            raise ValidationError("initial_position_variance_px2 is outside the supported safety bounds.")
        if not 100.0 <= self.initial_velocity_variance_px2_s2 <= 40_000.0:
            raise ValidationError("initial_velocity_variance_px2_s2 is outside the supported safety bounds.")
        if not 10.0 <= self.policy_speed_reference_px_s <= 2_000.0 or self.policy_speed_gain > 2.0:
            raise ValidationError("Personalized speed policy is outside the supported safety bounds.")
        for source in (self.process_noise_source, self.measurement_noise_source, self.initial_velocity_source):
            if not isinstance(source, str) or not source:
                raise ValidationError("Personalized parameter source labels must be nonempty strings.")

    def filter_parameters(self, template: FilterParameters) -> FilterParameters:
        if not isinstance(template, FilterParameters):
            raise ValidationError("template must be FilterParameters.")
        return FilterParameters(
            self.process_noise, self.measurement_noise_px2, template.ema_alpha,
            template.min_dt_s, template.max_dt_s,
        )


def estimate_personalized_parameters(
    result: CalibrationResult,
    defaults: FilterParameters,
    *,
    policy_defaults: ParameterPolicyConfig = ParameterPolicyConfig(),
    bounds: PersonalizationBounds = PersonalizationBounds(),
) -> PersonalizedParameters:
    """Estimate bounded initial values; unreliable components keep defaults.

    Q uses baseline median speed (a responsiveness indicator), not measured
    variability. R may use stationary within-task variance only when both
    stationary and precision data are reliable and precision variability is
    below the configured guard. This prevents high fine-movement variability
    from automatically being translated into stronger smoothing.
    """
    if not isinstance(result, CalibrationResult):
        raise ValidationError("result must be CalibrationResult.")
    if not isinstance(defaults, FilterParameters):
        raise ValidationError("defaults must be FilterParameters.")
    if not isinstance(policy_defaults, ParameterPolicyConfig):
        raise ValidationError("policy_defaults must be ParameterPolicyConfig.")
    if not isinstance(bounds, PersonalizationBounds):
        raise ValidationError("bounds must be PersonalizationBounds.")
    q_low = max(bounds.min_process_noise, policy_defaults.min_process_noise)
    q_high = min(bounds.max_process_noise, policy_defaults.max_process_noise)
    r_low = max(bounds.min_measurement_noise_px2, policy_defaults.min_measurement_noise_px2)
    r_high = min(bounds.max_measurement_noise_px2, policy_defaults.max_measurement_noise_px2)
    if q_high < q_low or r_high < r_low:
        raise ValidationError("Personalization and context-policy parameter bounds do not overlap.")

    baseline = result.metric_for(CalibrationTask.BASELINE)
    precision = result.metric_for(CalibrationTask.PRECISION)
    stationary = result.metric_for(CalibrationTask.STATIONARY)
    general = result.metric_for(CalibrationTask.GENERAL)

    q = defaults.process_noise
    q_source = "safe_default_unreliable_baseline"
    speed_reference = policy_defaults.speed_reference_px_s
    velocity_variance = 10_000.0
    velocity_source = "safe_default_unreliable_general"
    if baseline is not None and baseline.reliable and baseline.median_speed_px_s is not None:
        speed = _clip(baseline.median_speed_px_s, bounds.min_speed_reference_px_s, bounds.max_speed_reference_px_s)
        speed_ratio = max(speed / policy_defaults.speed_reference_px_s, 1e-6)
        q = defaults.process_noise * _clip(math.sqrt(speed_ratio), 0.75, 1.25)
        speed_reference = speed
        q_source = "reliable_baseline_median_speed"
    if general is not None and general.reliable and general.p90_speed_px_s is not None:
        velocity_variance = _clip(
            general.p90_speed_px_s ** 2,
            bounds.min_initial_velocity_variance_px2_s2,
            bounds.max_initial_velocity_variance_px2_s2,
        )
        velocity_source = "reliable_general_p90_speed_squared"

    r = defaults.measurement_noise_px2
    position_variance = defaults.measurement_noise_px2
    r_source = "safe_default_unreliable_stationary_or_precision"
    if (
        stationary is not None and stationary.reliable
        and precision is not None and precision.reliable
        and precision.positional_variability_px is not None
        and precision.positional_variability_px <= bounds.minimum_precision_variability_px
        and stationary.stationary_x_variance_px2 is not None
        and stationary.stationary_y_variance_px2 is not None
    ):
        observed_variance = (stationary.stationary_x_variance_px2 + stationary.stationary_y_variance_px2) / 2.0
        scale = _clip(observed_variance / defaults.measurement_noise_px2, bounds.minimum_noise_scale, bounds.maximum_noise_scale)
        r = defaults.measurement_noise_px2 * scale
        position_variance = observed_variance
        r_source = "reliable_stationary_variance_guarded_by_precision_task"

    return PersonalizedParameters(
        process_noise=_clip(q, q_low, q_high),
        measurement_noise_px2=_clip(r, r_low, r_high),
        initial_position_variance_px2=_clip(
            position_variance, bounds.min_initial_position_variance_px2, bounds.max_initial_position_variance_px2,
        ),
        initial_velocity_variance_px2_s2=_clip(
            velocity_variance,
            bounds.min_initial_velocity_variance_px2_s2,
            bounds.max_initial_velocity_variance_px2_s2,
        ),
        policy_speed_reference_px_s=_clip(
            speed_reference, bounds.min_speed_reference_px_s, bounds.max_speed_reference_px_s,
        ),
        policy_speed_gain=min(policy_defaults.speed_gain, 2.0),
        max_relative_change_per_update=policy_defaults.max_relative_change_per_update,
        process_noise_source=q_source,
        measurement_noise_source=r_source,
        initial_velocity_source=velocity_source,
    )


def _clip(value: float, low: float, high: float) -> float:
    return min(high, max(low, value))
