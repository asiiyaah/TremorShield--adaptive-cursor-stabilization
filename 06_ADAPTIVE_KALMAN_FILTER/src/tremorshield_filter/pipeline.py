"""Composition of context policy and residual RSA-KF adaptation."""

from __future__ import annotations

from dataclasses import replace
from typing import Optional

from .analysis import MotionAnalyzer
from .context import ContextProvider
from .filters.adaptive_kalman import AdaptiveKalmanFilter
from .policy import ParameterPolicy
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

    def update(self, sample: MouseSample, parameters: FilterParameters) -> FilterResult:
        if not isinstance(sample, MouseSample):
            raise ValidationError("sample must be a MouseSample.")
        if not isinstance(parameters, FilterParameters):
            raise ValidationError("parameters must be FilterParameters.")

        metrics = self._analyzer.update(
            sample, min_dt_s=parameters.min_dt_s, max_dt_s=parameters.max_dt_s
        )
        reset_reason = self._analyzer.last_reset_reason
        if reset_reason == DiscontinuityReason.TIMESTAMP_GAP:
            self.policy.reset()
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

        selected = self.policy.choose(metrics, context, parameters, now_s=sample.timestamp_s)
        result = self.filter.update(sample, selected)
        return replace(
            result,
            interaction_label=None if context is None else context.label,
            interaction_source="fallback" if context is None else context.source,
        )
