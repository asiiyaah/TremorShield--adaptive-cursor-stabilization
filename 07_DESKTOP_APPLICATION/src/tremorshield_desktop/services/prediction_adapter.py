from __future__ import annotations

import math
from threading import Lock
from typing import Optional

from ..runtime_factory import ensure_phase06_importable
from .ml_contract import InferencePrediction

ensure_phase06_importable()
from tremorshield_filter.types import (  # noqa: E402
    InteractionContext,
    normalize_interaction_label,
)


class PredictionAdapter:
    """Thread-safe, model-version-gated ContextProvider for inference results."""

    def __init__(self, *, model_version: str, feature_schema_version: str) -> None:
        if not model_version or not feature_schema_version:
            raise ValueError("Expected model and feature schema versions are required.")
        self.model_version = model_version
        self.feature_schema_version = feature_schema_version
        self._lock = Lock()
        self._latest: Optional[InteractionContext] = None
        self._last_sequence: Optional[int] = None
        self._last_observed_at_s: Optional[float] = None
        self._status = "missing"
        self._last_error: Optional[str] = None
        self._published_at_s = None

    @property
    def status(self) -> str:
        with self._lock:
            return self._status

    @property
    def last_error(self) -> Optional[str]:
        with self._lock:
            return self._last_error

    def diagnostic_published_at(self):
        """Background diagnostics only, including the last expired publication."""
        with self._lock:
            return self._published_at_s

    def publish(self, prediction: InferencePrediction, *, now_s: float) -> bool:
        """Validate and publish one result; false means rejected or duplicate."""
        if not isinstance(prediction, InferencePrediction):
            return self._reject("invalid", "prediction must be InferencePrediction.")
        if isinstance(now_s, bool) or not isinstance(now_s, (int, float)) or not math.isfinite(now_s) or now_s < 0:
            return self._reject("invalid", "now_s must be finite monotonic seconds.")
        if prediction.model_version != self.model_version:
            return self._reject("wrong_model", "Prediction model_version does not match the loaded deployment.")
        if prediction.feature_schema_version != self.feature_schema_version:
            return self._reject("wrong_schema", "Prediction feature schema does not match the loaded deployment.")
        try:
            label = normalize_interaction_label(prediction.label)
        except ValueError as exc:
            return self._reject("invalid_label", str(exc))

        with self._lock:
            if self._last_sequence is not None:
                if prediction.prediction_sequence < self._last_sequence:
                    self._status = "out_of_order"
                    self._last_error = "Prediction sequence moved backwards."
                    return False
                if prediction.prediction_sequence == self._last_sequence:
                    identical = (
                        self._latest is not None
                        and self._latest.label == label
                        and self._latest.observed_at_s == prediction.observed_at_s
                        and self._latest.valid_until_s == prediction.valid_until_s
                    )
                    self._status = "duplicate" if identical else "conflict"
                    self._last_error = None if identical else "A prediction sequence was reused with different content."
                    return False
                if self._last_observed_at_s is not None and prediction.observed_at_s < self._last_observed_at_s:
                    self._status = "out_of_order"
                    self._last_error = "Prediction observation time moved backwards."
                    return False
            context = InteractionContext(
                label=label,
                source="ml",
                observed_at_s=prediction.observed_at_s,
                valid_until_s=prediction.valid_until_s,
                prediction_sequence=prediction.prediction_sequence,
                confidence_score=prediction.confidence,
            )
            # Advance the sequence watermark even for stale results. A delayed
            # older result must not displace this newer inference window.
            self._last_sequence = prediction.prediction_sequence
            self._last_observed_at_s = prediction.observed_at_s
            self._latest = context
            self._published_at_s = now_s
            self._last_error = None
            if now_s >= prediction.valid_until_s:
                self._status = "stale"
                return False
            self._status = "future" if now_s < prediction.observed_at_s else "ready"
            return self._status == "ready"

    def latest(self, now_s: float) -> Optional[InteractionContext]:
        if isinstance(now_s, bool) or not isinstance(now_s, (int, float)) or not math.isfinite(now_s) or now_s < 0:
            self._reject("invalid", "now_s must be finite monotonic seconds.")
            return None
        with self._lock:
            context = self._latest
            if context is None:
                if self._status not in {"invalid", "invalid_label", "wrong_model", "wrong_schema", "out_of_order", "conflict"}:
                    self._status = "missing"
                return None
            if now_s < context.observed_at_s:
                self._status = "future"
                return None
            if context.valid_until_s is not None and now_s >= context.valid_until_s:
                self._status = "stale"
                return None
            if self._status not in {"out_of_order", "conflict", "invalid", "invalid_label", "wrong_model", "wrong_schema"}:
                self._status = "ready"
            return context

    def reset(self) -> None:
        with self._lock:
            self._published_at_s = None
            self._latest = None
            self._last_sequence = None
            self._last_observed_at_s = None
            self._status = "missing"
            self._last_error = None

    def _reject(self, status: str, message: str) -> bool:
        with self._lock:
            self._status = status
            self._last_error = message
        return False
