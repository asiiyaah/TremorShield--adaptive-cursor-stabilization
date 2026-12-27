"""Validated, immutable data contracts for the filtering pipeline."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import math
from typing import Literal, Optional, Tuple, cast


InteractionLabel = Literal["navigation", "clicking", "dragging", "idle"]
CANONICAL_INTERACTION_LABELS: Tuple[InteractionLabel, ...] = (
    "navigation", "clicking", "dragging", "idle",
)
VALID_INTERACTION_LABELS = frozenset(CANONICAL_INTERACTION_LABELS)
InteractionSource = Literal["simulated", "manual", "ml", "inactivity", "fallback"]
VALID_INTERACTION_SOURCES = frozenset({"simulated", "manual", "ml", "inactivity", "fallback"})
ButtonName = Literal["left", "right", "middle"]
VALID_BUTTONS = frozenset({"left", "right", "middle"})
NoiseMatrix = Tuple[Tuple[float, ...], ...]


class ValidationError(ValueError):
    """A value violates a public filtering-core data contract."""


def normalize_interaction_label(value: object) -> InteractionLabel:
    """Normalize a recognized external class label to the internal lowercase form.

    Call at an integration boundary. Core records stay strict and accept only
    canonical lowercase labels; unknown classes are rejected, never remapped.
    """
    if not isinstance(value, str):
        raise ValidationError("Interaction label must be a string.")
    normalized = value.strip().casefold()
    if normalized not in VALID_INTERACTION_LABELS:
        raise ValidationError(f"Unknown interaction label: {value!r}.")
    return cast(InteractionLabel, normalized)


class DiscontinuityReason(str, Enum):
    """Reasons a replay/consumer must start a new state segment."""

    TIMESTAMP_GAP = "timestamp_gap"
    MANUAL_RESET = "manual_reset"
    COORDINATE_RESET = "coordinate_reset"
    DEVICE_RESTART = "device_restart"
    NUMERICAL_FAILURE = "numerical_failure"


def _finite(name: str, value: float) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValidationError(f"{name} must be a finite number.")


def _nonnegative(name: str, value: float) -> None:
    _finite(name, value)
    if value < 0:
        raise ValidationError(f"{name} must be nonnegative.")


def _optional_nonnegative(name: str, value: Optional[float]) -> None:
    if value is not None:
        _nonnegative(name, value)


@dataclass(frozen=True)
class MouseSample:
    """One observed mouse position; coordinates are in caller-defined pixels."""

    timestamp_s: float
    x_px: float
    y_px: float
    sequence: int
    buttons: frozenset[ButtonName] = frozenset()
    injected: bool = False

    def __post_init__(self) -> None:
        _nonnegative("timestamp_s", self.timestamp_s)
        _finite("x_px", self.x_px)
        _finite("y_px", self.y_px)
        if isinstance(self.sequence, bool) or not isinstance(self.sequence, int) or self.sequence < 0:
            raise ValidationError("sequence must be a nonnegative integer.")
        if not isinstance(self.buttons, frozenset):
            raise ValidationError("buttons must be a frozenset.")
        invalid = self.buttons - VALID_BUTTONS
        if invalid:
            raise ValidationError(f"Unknown button name(s): {sorted(map(str, invalid))!r}.")
        if not isinstance(self.injected, bool):
            raise ValidationError("injected must be a bool.")


@dataclass(frozen=True)
class InteractionContext:
    """An explicitly sourced interaction label with monotonic freshness times."""

    label: Optional[InteractionLabel]
    source: InteractionSource
    observed_at_s: float
    valid_until_s: Optional[float] = None
    prediction_sequence: Optional[int] = None
    confidence_score: Optional[float] = None

    def __post_init__(self) -> None:
        if self.label is not None and (
            not isinstance(self.label, str) or self.label not in VALID_INTERACTION_LABELS
        ):
            raise ValidationError(f"Invalid interaction label: {self.label!r}.")
        if not isinstance(self.source, str) or self.source not in VALID_INTERACTION_SOURCES:
            raise ValidationError(f"Invalid interaction source: {self.source!r}.")
        _nonnegative("observed_at_s", self.observed_at_s)
        if self.valid_until_s is not None:
            _nonnegative("valid_until_s", self.valid_until_s)
            if self.valid_until_s < self.observed_at_s:
                raise ValidationError("valid_until_s cannot precede observed_at_s.")
        if self.label is None and self.source != "fallback":
            raise ValidationError("A missing label must use source='fallback'.")
        if self.source == "ml":
            if isinstance(self.prediction_sequence, bool) or not isinstance(self.prediction_sequence, int) or self.prediction_sequence < 0:
                raise ValidationError("ML contexts require a nonnegative prediction_sequence.")
            if self.valid_until_s is None or self.valid_until_s <= self.observed_at_s:
                raise ValidationError("ML contexts require an explicit expiry after observed_at_s.")
        elif self.prediction_sequence is not None:
            raise ValidationError("prediction_sequence is reserved for ML-sourced contexts.")
        if self.confidence_score is not None:
            _finite("confidence_score", self.confidence_score)
            if self.source != "ml" or not 0 <= self.confidence_score <= 1:
                raise ValidationError("Only ML contexts may carry a probability in [0, 1].")
        if self.source == "inactivity" and (self.label != "idle" or self.valid_until_s is None):
            raise ValidationError("Inactivity contexts require an expiring idle label.")


@dataclass(frozen=True)
class MotionMetrics:
    """Causal motion measurements; tremor fields are optional diagnostics."""

    dt_s: float
    dx_px: float
    dy_px: float
    speed_px_s: float
    acceleration_px_s2: float
    tremor_energy: Optional[float] = None
    tremor_band_energy: Optional[float] = None
    sample_count: int = 0

    def __post_init__(self) -> None:
        _nonnegative("dt_s", self.dt_s)
        _finite("dx_px", self.dx_px)
        _finite("dy_px", self.dy_px)
        _nonnegative("speed_px_s", self.speed_px_s)
        _finite("acceleration_px_s2", self.acceleration_px_s2)
        _optional_nonnegative("tremor_energy", self.tremor_energy)
        _optional_nonnegative("tremor_band_energy", self.tremor_band_energy)
        if isinstance(self.sample_count, bool) or not isinstance(self.sample_count, int) or self.sample_count < 0:
            raise ValidationError("sample_count must be a nonnegative integer.")


@dataclass(frozen=True)
class FilterParameters:
    """Validated scalar noise intensities and timing bounds for later filters."""

    process_noise: float
    measurement_noise_px2: float
    ema_alpha: float
    min_dt_s: float
    max_dt_s: float

    def __post_init__(self) -> None:
        _finite("process_noise", self.process_noise)
        _finite("measurement_noise_px2", self.measurement_noise_px2)
        if self.process_noise <= 0:
            raise ValidationError("process_noise must be greater than zero.")
        if self.measurement_noise_px2 <= 0:
            raise ValidationError("measurement_noise_px2 must be greater than zero.")
        _finite("ema_alpha", self.ema_alpha)
        if not 0.0 < self.ema_alpha <= 1.0:
            raise ValidationError("ema_alpha must be in (0, 1].")
        _finite("min_dt_s", self.min_dt_s)
        _finite("max_dt_s", self.max_dt_s)
        if self.min_dt_s <= 0:
            raise ValidationError("min_dt_s must be greater than zero.")
        if self.max_dt_s < self.min_dt_s:
            raise ValidationError("max_dt_s must be greater than or equal to min_dt_s.")


@dataclass(frozen=True)
class FilterResult:
    """One output/diagnostic record; no filtering algorithm is implied."""

    timestamp_s: float
    x_px: float
    y_px: float
    interaction_label: Optional[InteractionLabel]
    interaction_source: InteractionSource
    confidence_score: Optional[float]
    metrics: MotionMetrics
    parameters: FilterParameters
    reset_reason: Optional[DiscontinuityReason] = None

    def __post_init__(self) -> None:
        _nonnegative("timestamp_s", self.timestamp_s)
        _finite("x_px", self.x_px)
        _finite("y_px", self.y_px)
        if self.interaction_label is not None and (
            not isinstance(self.interaction_label, str)
            or self.interaction_label not in VALID_INTERACTION_LABELS
        ):
            raise ValidationError(f"Invalid interaction label: {self.interaction_label!r}.")
        if not isinstance(self.interaction_source, str) or self.interaction_source not in VALID_INTERACTION_SOURCES:
            raise ValidationError(f"Invalid interaction source: {self.interaction_source!r}.")
        if self.interaction_label is None and self.interaction_source != "fallback":
            raise ValidationError("A missing label must use source='fallback'.")
        if self.confidence_score is not None:
            _finite("confidence_score", self.confidence_score)
            if not 0.0 <= self.confidence_score <= 1.0:
                raise ValidationError("confidence_score must be in [0, 1].")
        if not isinstance(self.metrics, MotionMetrics):
            raise ValidationError("metrics must be MotionMetrics.")
        if not isinstance(self.parameters, FilterParameters):
            raise ValidationError("parameters must be FilterParameters.")
        if self.reset_reason is not None and not isinstance(self.reset_reason, DiscontinuityReason):
            raise ValidationError("reset_reason must be a DiscontinuityReason or None.")
