"""Composition of context policy and residual RSA-KF adaptation."""

from __future__ import annotations

from dataclasses import replace
from time import perf_counter_ns
from typing import Optional

from .analysis import MotionAnalyzer
from .context import ContextProvider
from .filters.adaptive_kalman import AdaptiveKalmanFilter
from .policy import ParameterPolicy
from .personalization import PersonalizedParameters
from .profiles import ProfileLoadResult
from .types import DiscontinuityReason, FilterParameters, FilterResult, InteractionContext, MouseSample, ValidationError


class ContextAwareAdaptiveFilter:
    """Apply bounded context-selected base Q/R, then independent RSA-KF updates.

    Context policy changes only the base scalar Q/R settings passed to RSA-KF.
    The RSA-KF's residual adaptation then operates on its own covariance state.
    The two steps are observable separately in ``policy.history`` and
    ``filter.adaptation_snapshot``; policy never writes Kalman covariance.
    """

    def __init__(
        self,
        context_provider: ContextProvider,
        policy: ParameterPolicy,
        adaptive_filter: Optional[AdaptiveKalmanFilter] = None,
        *,
        history_size: int = 256,
    ) -> None:
        if not hasattr(context_provider, "latest") or not hasattr(context_provider, "reset"):
            raise ValidationError("context_provider must implement latest() and reset().")
        if not isinstance(policy, ParameterPolicy):
            raise ValidationError("policy must be ParameterPolicy.")
        if adaptive_filter is not None and not isinstance(adaptive_filter, AdaptiveKalmanFilter):
            raise ValidationError("adaptive_filter must be AdaptiveKalmanFilter or None.")
        self.context_provider = context_provider
        self.policy = policy
        self.filter = adaptive_filter or AdaptiveKalmanFilter(history_size=history_size)
        self._default_filter_config = self.filter.config
        self._personalized_parameters: Optional[PersonalizedParameters] = None
        self._analyzer = MotionAnalyzer(history_size=history_size)
        self.last_context_status = "missing"

    @property
    def adaptation_snapshot(self):
        return self.filter.adaptation_snapshot

    def reset(self, reason: DiscontinuityReason = DiscontinuityReason.MANUAL_RESET) -> None:
        if not isinstance(reason, DiscontinuityReason):
            raise ValidationError("reason must be a DiscontinuityReason.")
        self._analyzer.reset(reason)
        self.policy.reset()
        self.filter.reset(reason)
        self.context_provider.reset()
        self.last_context_status = "reset"

    def resynchronize_motion(self, reason: DiscontinuityReason = DiscontinuityReason.MANUAL_RESET) -> None:
        """Restart motion state after an output discontinuity without clearing ML context."""
        self._analyzer.reset(reason)
        self.filter.reset(reason)

    @property
    def personalized_parameters(self) -> Optional[PersonalizedParameters]:
        return self._personalized_parameters

    def apply_personalized_parameters(self, parameters: PersonalizedParameters) -> None:
        """Explicitly apply calibrated initialization; this never enables I/O."""
        if not isinstance(parameters, PersonalizedParameters):
            raise ValidationError("parameters must be PersonalizedParameters.")
        self._personalized_parameters = parameters
        self.policy.configure_personalization(
            speed_reference_px_s=parameters.policy_speed_reference_px_s,
            speed_gain=parameters.policy_speed_gain,
            max_relative_change_per_update=parameters.max_relative_change_per_update,
        )
        self.filter.configure_initial_uncertainty(
            position_variance_px2=parameters.initial_position_variance_px2,
            velocity_variance_px2_s2=parameters.initial_velocity_variance_px2_s2,
        )
        self.reset()

    def apply_profile(self, loaded: ProfileLoadResult) -> None:
        """Apply a successful, current store result; never starts native I/O."""
        if not isinstance(loaded, ProfileLoadResult):
            raise ValidationError("loaded must be ProfileLoadResult from ProfileStore.load().")
        if loaded.status != "loaded" or loaded.profile is None:
            raise ValidationError(f"Profile is not eligible for application (status={loaded.status!r}).")
        self.apply_personalized_parameters(loaded.profile.personalized_parameters)

    def reset_personalization(self) -> None:
        """Restore constructor defaults and reset stateful filter components."""
        self._personalized_parameters = None
        self.policy.restore_default_configuration()
        self.filter.configure_initial_uncertainty(
            position_variance_px2=self._default_filter_config.initial_position_variance_px2,
            velocity_variance_px2_s2=self._default_filter_config.initial_velocity_variance_px2_s2,
        )
        self.reset()

    def update_timed(self, sample, parameters, timings):
        """Record stage wall times for runtime diagnostics without changing filter state."""
        return self.update(sample, parameters, timings=timings)

    def update_detailed(self, sample, parameters, timings, kalman_details):
        return self.update(sample, parameters, timings=timings, kalman_details=kalman_details)

    def update(self, sample: MouseSample, parameters: FilterParameters, *, timings=None, kalman_details=None) -> FilterResult:
        stage_start = perf_counter_ns() if timings is not None else None

        def mark(name):
            nonlocal stage_start
            if timings is not None:
                now = perf_counter_ns()
                timings[name] = (now - stage_start) / 1e6
                stage_start = now

        if not isinstance(sample, MouseSample):
            raise ValidationError("sample must be a MouseSample.")
        if not isinstance(parameters, FilterParameters):
            raise ValidationError("parameters must be FilterParameters.")

        metrics = self._analyzer.update(
            sample, min_dt_s=parameters.min_dt_s, max_dt_s=parameters.max_dt_s
        )
        mark("motion_analysis_ms")
        reset_reason = self._analyzer.last_reset_reason
        if reset_reason == DiscontinuityReason.TIMESTAMP_GAP:
            # Motion state restarts, but a context prediction already consumed
            # before the gap must not earn another confirmation afterward.
            self.policy.reset(clear_prediction_history=False)
            self.filter.reset(DiscontinuityReason.TIMESTAMP_GAP)

        context: Optional[InteractionContext]
        try:
            context = self.context_provider.latest(sample.timestamp_s)
            if context is not None and not isinstance(context, InteractionContext):
                context = None
                self.last_context_status = "invalid"
            else:
                self.last_context_status = getattr(self.context_provider, "status", "valid" if context else "missing")
        except ValidationError:
            context = None
            self.last_context_status = "invalid"
        mark("context_and_reset_ms")

        policy_base = parameters
        if self._personalized_parameters is not None:
            policy_base = replace(
                parameters,
                process_noise=self._personalized_parameters.process_noise,
                measurement_noise_px2=self._personalized_parameters.measurement_noise_px2,
            )
        selected = self.policy.choose(metrics, context, policy_base, now_s=sample.timestamp_s)
        context_decision = self.policy.last_decision
        self.last_context_status = (
            self.last_context_status
            if context is None and self.last_context_status in {"invalid", "expired", "missing"}
            else context_decision.context_status
        )
        mark("parameter_policy_ms")
        if kalman_details is None:
            result = self.filter.update(sample, selected)
        else:
            result = self.filter.update(sample, selected, timing_details=kalman_details)
        mark("kalman_update_ms")
        return replace(
            result,
            interaction_label=context_decision.context_label,
            interaction_source=context_decision.context_source,
            confidence_score=None if context is None else context.confidence_score,
        )
