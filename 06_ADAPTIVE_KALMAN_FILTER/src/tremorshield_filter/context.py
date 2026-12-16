"""Deterministic scripted interaction contexts for tests and demos only."""

from __future__ import annotations

import math
from typing import Iterable, Optional, Protocol, Tuple

from .types import InteractionContext, ValidationError


class ContextProvider(Protocol):
    def latest(self, now_s: float) -> Optional[InteractionContext]:
        """Return the latest context observed by ``now_s`` if it is still valid."""

    def reset(self) -> None:
        """Reset provider query state for a new replay/session."""


class ScriptedContextProvider:
    """Time-aware source of explicitly simulated or manual labels.

    Transitions are immutable and strictly ordered. Expiry is exclusive:
    context is stale at ``now_s >= valid_until_s``. Labels are never generated
    by inference and this provider does not import the ML package.
    """

    def __init__(self, transitions: Iterable[InteractionContext] = ()) -> None:
        values = tuple(transitions)
        previous_time = None
        for item in values:
            if not isinstance(item, InteractionContext):
                raise ValidationError("Every scripted transition must be InteractionContext.")
            if item.source not in {"simulated", "manual"}:
                raise ValidationError("Scripted contexts must have source='simulated' or 'manual'.")
            if previous_time is not None and item.observed_at_s <= previous_time:
                raise ValidationError("Script transitions must have strictly increasing observation times.")
            previous_time = item.observed_at_s
        self._transitions: Tuple[InteractionContext, ...] = values
        self.reset()

    @property
    def status(self) -> str:
        return self._status

    def latest(self, now_s: float) -> Optional[InteractionContext]:
        if isinstance(now_s, bool) or not isinstance(now_s, (int, float)) or not math.isfinite(now_s) or now_s < 0:
            raise ValidationError("now_s must be finite and nonnegative monotonic seconds.")
        if self._last_now_s is not None and now_s < self._last_now_s:
            raise ValidationError("Context queries must be nondecreasing; reset before replaying earlier time.")
        self._last_now_s = float(now_s)
        while (
            self._next_index < len(self._transitions)
            and self._transitions[self._next_index].observed_at_s <= now_s
        ):
            self._active_index = self._next_index
            self._next_index += 1
        if self._active_index is None:
            self._status = "missing"
            return None
        context = self._transitions[self._active_index]
        if context.valid_until_s is not None and now_s >= context.valid_until_s:
            self._status = "expired"
            return None
        self._status = "valid"
        return context

    def reset(self) -> None:
        self._next_index = 0
        self._active_index = None
        self._last_now_s: Optional[float] = None
        self._status = "missing"
