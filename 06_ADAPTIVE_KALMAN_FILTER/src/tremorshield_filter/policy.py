"""Bounded, label-aware parameter policy kept separate from filter math."""

from __future__ import annotations

from dataclasses import dataclass
from collections import Counter, deque
import math
from typing import Mapping, Optional
from types import MappingProxyType

from .types import FilterParameters, InteractionContext, InteractionLabel, MotionMetrics, ValidationError, _finite


@dataclass(frozen=True)
class ParameterProfile:
    process_noise_multiplier: float
    measurement_noise_multiplier: float


# Starting hypotheses only. Each remains bounded, with motion speed adjusting
# the target further. These values require tuning on approved recorded paths.
DEFAULT_PROFILES: Mapping[InteractionLabel, ParameterProfile] = MappingProxyType({
    "navigation": ParameterProfile(1.00, 1.00),
    "clicking": ParameterProfile(1.15, 0.90),
    "dragging": ParameterProfile(1.40, 0.75),
    # No stronger idle profile is enabled: Stage 3 replay evidence does not
    # show a consistent benefit from adding context smoothing on top of RSA-KF.
    "idle": ParameterProfile(1.00, 1.00),
})


@dataclass(frozen=True)
class ParameterPolicyConfig:
    min_process_noise: float = 25.0
    max_process_noise: float = 10_000.0
    min_measurement_noise_px2: float = 0.25
    max_measurement_noise_px2: float = 100.0
    max_relative_change_per_update: float = 0.10
    switch_confirmations: int = 3
    speed_reference_px_s: float = 200.0
    speed_gain: float = 0.50

    def __post_init__(self) -> None:
        for name in (
            "min_process_noise", "max_process_noise",
            "min_measurement_noise_px2", "max_measurement_noise_px2",
            "speed_reference_px_s",
        ):
            _finite(name, getattr(self, name))
        _finite("max_relative_change_per_update", self.max_relative_change_per_update)
        _finite("speed_gain", self.speed_gain)
        if self.min_process_noise <= 0 or self.max_process_noise < self.min_process_noise:
            raise ValidationError("Invalid process_noise policy bounds.")
        if self.min_measurement_noise_px2 <= 0 or self.max_measurement_noise_px2 < self.min_measurement_noise_px2:
            raise ValidationError("Invalid measurement_noise policy bounds.")
        if not 0 < self.max_relative_change_per_update <= 1:
            raise ValidationError("max_relative_change_per_update must be in (0, 1].")
        if isinstance(self.switch_confirmations, bool) or not isinstance(self.switch_confirmations, int) or self.switch_confirmations < 1:
            raise ValidationError("switch_confirmations must be a positive integer.")
        if self.speed_reference_px_s <= 0 or self.speed_gain < 0:
            raise ValidationError("Speed reference must be positive and speed gain nonnegative.")


@dataclass(frozen=True)
class ParameterHistoryEntry:
    now_s: Optional[float]
    context_label: Optional[InteractionLabel]
    context_source: str
    context_status: str
    active_label: Optional[InteractionLabel]
    parameters: FilterParameters


class ParameterPolicy:
    """Map fresh context and causal speed to bounded, rate-limited parameters."""

    def __init__(
        self,
        config: ParameterPolicyConfig = ParameterPolicyConfig(),
        profiles: Mapping[InteractionLabel, ParameterProfile] = DEFAULT_PROFILES,
    ) -> None:
        if not isinstance(config, ParameterPolicyConfig):
            raise ValidationError("config must be ParameterPolicyConfig.")
        if set(profiles) != set(DEFAULT_PROFILES):
            raise ValidationError("Profiles must define exactly navigation, clicking, dragging, and idle.")
        for label, profile in profiles.items():
            if not isinstance(profile, ParameterProfile):
                raise ValidationError(f"Profile {label!r} must be ParameterProfile.")
            _finite(f"{label}.process_noise_multiplier", profile.process_noise_multiplier)
            _finite(f"{label}.measurement_noise_multiplier", profile.measurement_noise_multiplier)
            if profile.process_noise_multiplier <= 0 or profile.measurement_noise_multiplier <= 0:
                raise ValidationError("Profile multipliers must be positive.")
        self.config = config
        self._default_config = config
        self.profiles = MappingProxyType(dict(profiles))
        self.confirmation_resets = 0
        self.confirmation_reset_reasons = Counter()
        self.reset()

    @property
    def history(self) -> tuple[ParameterHistoryEntry, ...]:
        return tuple(self._history)

    @property
    def last_decision(self) -> Optional[ParameterHistoryEntry]:
        return self._history[-1] if self._history else None

    @property
    def active_label(self) -> Optional[InteractionLabel]:
        return self._active_label

    def reset(self, *, clear_prediction_history: bool = True) -> None:
        if not isinstance(clear_prediction_history, bool):
            raise ValidationError("clear_prediction_history must be bool.")
        if getattr(self, "_candidate_label", None) is not None:
            self.confirmation_resets += 1
            self.confirmation_reset_reasons["policy_reset"] += 1
        self._active_label: Optional[InteractionLabel] = None
        self._candidate_label: Optional[InteractionLabel] = None
        self._candidate_count = 0
        self._current_q: Optional[float] = None
        self._current_r: Optional[float] = None
        if clear_prediction_history:
            self._last_ml_context: Optional[InteractionContext] = None
            self._last_ml_counted_sequence: Optional[int] = None
        self._history = deque(maxlen=4096)

    def configure_personalization(
        self,
        *,
        speed_reference_px_s: float,
        speed_gain: float,
        max_relative_change_per_update: float,
    ) -> None:
        """Apply calibrated speed-policy settings without changing Q/R bounds."""
        for name, value in (
            ("speed_reference_px_s", speed_reference_px_s),
            ("speed_gain", speed_gain),
            ("max_relative_change_per_update", max_relative_change_per_update),
        ):
            _finite(name, value)
        self.config = ParameterPolicyConfig(
            **{
                **self._default_config.__dict__,
                "speed_reference_px_s": speed_reference_px_s,
                "speed_gain": speed_gain,
                "max_relative_change_per_update": max_relative_change_per_update,
            }
        )
        self.reset()

    def restore_default_configuration(self) -> None:
        self.config = self._default_config
        self.reset()

    def choose(
        self,
        metrics: MotionMetrics,
        context: Optional[InteractionContext],
        base: FilterParameters,
        *,
        now_s: Optional[float] = None,
    ) -> FilterParameters:
        if not isinstance(metrics, MotionMetrics):
            raise ValidationError("metrics must be MotionMetrics.")
        if not isinstance(base, FilterParameters):
            raise ValidationError("base must be FilterParameters.")
        if context is not None and not isinstance(context, InteractionContext):
            raise ValidationError("context must be InteractionContext or None.")
        if now_s is not None:
            _finite("now_s", now_s)
            if now_s < 0:
                raise ValidationError("now_s must be nonnegative.")

        status = "valid" if context is not None else "missing"
        count_confirmation = True
        if context is not None and context.source == "ml":
            if now_s is None:
                context, status = None, "clock_unavailable"
                count_confirmation = False
        if context is not None and context.source == "ml":
            previous = self._last_ml_context
            if previous is not None and context.prediction_sequence <= previous.prediction_sequence:
                if context.prediction_sequence == previous.prediction_sequence and context == previous:
                    # A worker may expose the latest prediction to many mouse
                    # events. It remains usable until expiry, but is counted once.
                    status = "duplicate_prediction"
                    count_confirmation = context.prediction_sequence != self._last_ml_counted_sequence
                elif context.prediction_sequence == previous.prediction_sequence:
                    context, status = None, "conflicting_prediction"
                    count_confirmation = False
                else:
                    context, status = None, "out_of_order_prediction"
                    count_confirmation = False
            elif previous is not None and context.observed_at_s < previous.observed_at_s:
                context, status = None, "out_of_order_prediction"
                count_confirmation = False
            else:
                # Advance the sequence watermark even if this record is
                # expired/future at consumption time, so an older result that
                # arrives later can never roll context backwards.
                self._last_ml_context = context
        if context is not None and now_s is not None:
            if now_s < context.observed_at_s:
                context, status = None, "not_yet_observed"
                count_confirmation = False
            elif context.valid_until_s is not None and now_s >= context.valid_until_s:
                context, status = None, "expired"
                count_confirmation = False
            elif context.source == "ml" and count_confirmation:
                self._last_ml_counted_sequence = context.prediction_sequence
        context_label = None if context is None else context.label
        context_source = "fallback" if context is None else context.source
        self._advance_hysteresis(context_label, count_confirmation=count_confirmation, reset_reason=status)

        speed_ratio = min(metrics.speed_px_s / self.config.speed_reference_px_s, 2.0)
        q_base = _bounded(base.process_noise, self.config.min_process_noise, self.config.max_process_noise)
        r_base = _bounded(base.measurement_noise_px2, self.config.min_measurement_noise_px2, self.config.max_measurement_noise_px2)
        if self._active_label is None or self._active_label == "idle":
            q_target, r_target = q_base, r_base
        else:
            speed_factor = 1.0 + self.config.speed_gain * speed_ratio
            profile = self.profiles[self._active_label]
            q_target = _bounded(
                q_base * profile.process_noise_multiplier * speed_factor,
                self.config.min_process_noise, self.config.max_process_noise,
            )
            r_target = _bounded(
                r_base * profile.measurement_noise_multiplier / speed_factor,
                self.config.min_measurement_noise_px2, self.config.max_measurement_noise_px2,
            )

        if self._current_q is None or self._current_r is None:
            q_effective, r_effective = q_target, r_target
        else:
            q_effective = _rate_limit(self._current_q, q_target, self.config.max_relative_change_per_update)
            r_effective = _rate_limit(self._current_r, r_target, self.config.max_relative_change_per_update)
        self._current_q = _bounded(q_effective, self.config.min_process_noise, self.config.max_process_noise)
        self._current_r = _bounded(r_effective, self.config.min_measurement_noise_px2, self.config.max_measurement_noise_px2)
        selected = FilterParameters(
            process_noise=self._current_q,
            measurement_noise_px2=self._current_r,
            ema_alpha=base.ema_alpha,
            min_dt_s=base.min_dt_s,
            max_dt_s=base.max_dt_s,
        )
        self._history.append(ParameterHistoryEntry(
            now_s=now_s,
            context_label=context_label,
            context_source=context_source,
            context_status=status,
            active_label=self._active_label,
            parameters=selected,
        ))
        return selected

    def _advance_hysteresis(
        self, label: Optional[InteractionLabel], *, count_confirmation: bool = True, reset_reason="missing"
    ) -> None:
        if label is None:
            # Missing/stale context immediately selects the base profile target;
            # the numeric rate limiter still prevents an abrupt parameter jump.
            if self._candidate_label is not None:
                self.confirmation_resets += 1
                self.confirmation_reset_reasons[reset_reason] += 1
            self._active_label = None
            self._candidate_label = None
            self._candidate_count = 0
            return
        if label == self._active_label:
            if self._candidate_label is not None:
                self.confirmation_resets += 1
                self.confirmation_reset_reasons["returned_to_active"] += 1
            self._candidate_label = None
            self._candidate_count = 0
            return
        if label == self._candidate_label:
            if count_confirmation:
                self._candidate_count += 1
        else:
            if not count_confirmation:
                return
            if self._candidate_label is not None:
                self.confirmation_resets += 1
                self.confirmation_reset_reasons["label_changed"] += 1
            self._candidate_label = label
            self._candidate_count = 1
        if self._candidate_count >= self.config.switch_confirmations:
            self._active_label = label
            self._candidate_label = None
            self._candidate_count = 0


def _bounded(value: float, low: float, high: float) -> float:
    return min(high, max(low, value))


def _rate_limit(current: float, target: float, fraction: float) -> float:
    max_step = max(abs(current) * fraction, 1e-12)
    delta = min(max(target - current, -max_step), max_step)
    return current + delta
