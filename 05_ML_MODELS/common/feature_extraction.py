"""Versioned ML feature API backed by the existing offline windowing code.

This module deliberately does not implement a second set of feature formulas.
Its public input is one offline-compatible, already kinematically enriched
trial. Desktop raw-event adaptation is a separate, not-yet-implemented layer.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import math
from numbers import Integral
from typing import Literal

import numpy as np
import pandas as pd

try:
    from .schema import load_ml_schema
except ImportError:  # import when common/ is placed directly on sys.path
    from schema import load_ml_schema


FEATURE_EXTRACTION_API_VERSION = "1.0.0"
CoordinateUnit = str
COUNT_FEATURES = frozenset({
    "n_events", "n_move_events", "n_press_events", "n_release_events",
    "n_double_click_events", "n_button_changes",
})
REQUIRED_EVENT_COLUMNS = (
    "event", "observed_x", "observed_y", "dx_observed", "dy_observed",
    "vx_observed", "vy_observed", "velocity_observed",
    "acceleration_observed", "direction_change_observed",
)
TRIAL_BOUNDARY_COLUMNS = (
    "participant_id", "session_id", "trial_id", "task",
    "tremor_status", "tremor_applied",
)


class FeatureInputError(ValueError):
    """The input does not satisfy the offline feature extraction contract."""


@lru_cache(maxsize=1)
def _canonical_schema():
    return load_ml_schema()


@dataclass(frozen=True)
class FeatureWindow:
    """One ordered feature vector and its window provenance (never its label)."""

    api_version: str
    feature_schema_version: str
    feature_names: tuple[str, ...]
    values: tuple[int | float, ...]
    coordinate_unit: CoordinateUnit
    window_start_sec: float
    window_end_sec: float
    observed_duration_sec: float
    event_count: int

    def __post_init__(self) -> None:
        if self.api_version != FEATURE_EXTRACTION_API_VERSION:
            raise FeatureInputError("Unsupported feature extraction API version.")
        schema = _canonical_schema()
        if self.feature_schema_version != schema.feature_schema_version:
            raise FeatureInputError("Feature schema version does not match the ML schema.")
        if self.feature_names != schema.feature_columns:
            raise FeatureInputError("Feature names/order do not match the canonical schema.")
        if len(self.values) != len(self.feature_names):
            raise FeatureInputError("Feature vector length does not match its feature names.")
        if not self.coordinate_unit or not isinstance(self.coordinate_unit, str):
            raise FeatureInputError("coordinate_unit must be explicit; use 'unresolved' if unknown.")
        if not all(math.isfinite(float(v)) or math.isnan(float(v)) for v in self.values):
            raise FeatureInputError("Feature values may be finite or NaN, never infinite.")
        if self.window_end_sec < self.window_start_sec:
            raise FeatureInputError("Window end precedes its start.")
        if self.event_count < 0:
            raise FeatureInputError("event_count cannot be negative.")

    def as_mapping(self) -> dict[str, int | float]:
        """Return features in canonical insertion order, without metadata."""
        return dict(zip(self.feature_names, self.values))


@dataclass(frozen=True)
class FeatureExtractionResult:
    """Accepted windows, or an explicit incomplete result when none qualify."""

    status: Literal["complete", "incomplete"]
    windows: tuple[FeatureWindow, ...]
    reason: str | None = None


def extract_prepared_feature_window(
    arrays: dict[str, np.ndarray],
    start: int,
    stop: int,
    *,
    window_start_sec: float,
    window_end_sec: float,
    coordinate_unit: CoordinateUnit = "unresolved",
) -> FeatureWindow:
    """Extract from an accepted [start, stop) slice of prepared trial arrays.

    This is the canonical row-level bridge used by the offline generator. The
    calculations remain in ``windowing._extract_window_features_from_arrays``
    so the API and generator cannot silently drift into separate formulas.
    """
    if isinstance(start, bool) or not isinstance(start, Integral):
        raise FeatureInputError("start must be an integer position.")
    if isinstance(stop, bool) or not isinstance(stop, Integral):
        raise FeatureInputError("stop must be an integer position.")
    start, stop = int(start), int(stop)
    if start < 0 or stop <= start:
        raise FeatureInputError("An accepted feature window must have a nonempty [start, stop) slice.")
    if not math.isfinite(float(window_start_sec)) or not math.isfinite(float(window_end_sec)):
        raise FeatureInputError("Window boundaries must be finite seconds.")
    if not isinstance(coordinate_unit, str) or not coordinate_unit.strip():
        raise FeatureInputError("coordinate_unit must be explicit; use 'unresolved' if unknown.")

    try:
        from . import windowing as offline_windowing
    except ImportError:  # script/module loaded with common/ directly on sys.path
        import windowing as offline_windowing

    schema = _canonical_schema()
    raw = offline_windowing._extract_window_features_from_arrays(arrays, start, stop)
    if tuple(raw) != schema.feature_columns:
        raise FeatureInputError(
            "Offline extractor output does not match the canonical feature order; "
            "required derived columns may be missing."
        )
    values: list[int | float] = []
    for name in schema.feature_columns:
        value = raw[name]
        number = float(value)
        if math.isinf(number):
            raise FeatureInputError(f"Feature {name!r} evaluated to infinity.")
        values.append(int(value) if name in COUNT_FEATURES else number)

    elapsed = arrays.get("elapsed_sec")
    if elapsed is None or stop > len(elapsed):
        raise FeatureInputError("Prepared elapsed_sec values do not cover the requested slice.")
    selected_times = np.asarray(elapsed[start:stop], dtype=float)
    finite_times = selected_times[np.isfinite(selected_times)]
    if len(finite_times) != stop - start:
        raise FeatureInputError("Prepared elapsed_sec values must be finite for every window event.")
    return FeatureWindow(
        api_version=FEATURE_EXTRACTION_API_VERSION,
        feature_schema_version=schema.feature_schema_version,
        feature_names=schema.feature_columns,
        values=tuple(values),
        coordinate_unit=coordinate_unit.strip(),
        window_start_sec=float(window_start_sec),
        window_end_sec=float(window_end_sec),
        observed_duration_sec=float(raw["window_duration_sec"]),
        event_count=stop - start,
    )


def extract_trial_feature_windows(
    trial_events: pd.DataFrame,
    *,
    timestamp_unit: Literal["seconds", "milliseconds"],
    time_column: Literal["timestamp", "elapsed_sec"] = "timestamp",
    coordinate_unit: CoordinateUnit = "unresolved",
) -> FeatureExtractionResult:
    """Apply canonical offline boundaries and features to one enriched trial.

    ``trial_events`` must contain offline-derived observed kinematics and
    observed coordinates. Button history is reconstructed exactly as in the
    current offline path. This function does not infer a class or tremor state.
    """
    if not isinstance(trial_events, pd.DataFrame):
        raise FeatureInputError("trial_events must be a pandas DataFrame.")
    if time_column not in {"timestamp", "elapsed_sec"}:
        raise FeatureInputError("time_column must be 'timestamp' or 'elapsed_sec'.")
    if timestamp_unit not in {"seconds", "milliseconds"}:
        raise FeatureInputError("timestamp_unit must be 'seconds' or 'milliseconds'.")
    if not isinstance(coordinate_unit, str) or not coordinate_unit.strip():
        raise FeatureInputError("coordinate_unit must be explicit; use 'unresolved' if unknown.")
    required = {time_column, *REQUIRED_EVENT_COLUMNS}
    missing = sorted(required - set(trial_events.columns))
    if missing:
        raise FeatureInputError(f"Missing offline-compatible event columns: {missing}")
    if trial_events.empty:
        return FeatureExtractionResult("incomplete", (), "empty input trial")

    for column in TRIAL_BOUNDARY_COLUMNS:
        if column in trial_events.columns and trial_events[column].nunique(dropna=False) != 1:
            raise FeatureInputError(f"Input contains multiple values for trial boundary {column!r}.")

    try:
        from . import windowing as offline_windowing
    except ImportError:
        import windowing as offline_windowing

    prepared = offline_windowing._prepare_trial_for_windowing(
        trial_events.copy(deep=True), timestamp_unit, time_column
    )
    bounds = list(offline_windowing._iter_trial_window_bounds(prepared))
    if not bounds:
        return FeatureExtractionResult(
            "incomplete", (),
            "trial has no window satisfying minimum event count and observed duration",
        )
    arrays = offline_windowing._prepare_feature_arrays(prepared)
    windows = tuple(
        extract_prepared_feature_window(
            arrays, start, stop,
            window_start_sec=meta["window_start_sec"],
            window_end_sec=meta["window_end_sec"],
            coordinate_unit=coordinate_unit,
        )
        for start, stop, meta in bounds
    )
    return FeatureExtractionResult("complete", windows)
