"""Small platform-neutral event records for the optional Windows bridge."""

from __future__ import annotations

from dataclasses import dataclass
from typing import FrozenSet, Literal

from ..types import ButtonName, ValidationError, _finite


MouseEventKind = Literal[
    "move", "left_down", "left_up", "right_down", "right_up",
    "middle_down", "middle_up", "x1_down", "x1_up", "x2_down", "x2_up",
]
VALID_EVENT_KINDS = frozenset({
    "move", "left_down", "left_up", "right_down", "right_up",
    "middle_down", "middle_up", "x1_down", "x1_up", "x2_down", "x2_up",
})


@dataclass(frozen=True)
class MouseIoEvent:
    timestamp_s: float
    x_px: int
    y_px: int
    sequence: int
    kind: MouseEventKind
    buttons: FrozenSet[ButtonName] = frozenset()
    injected: bool = False
    extra_info: int = 0

    def __post_init__(self) -> None:
        _finite("timestamp_s", self.timestamp_s)
        if self.timestamp_s < 0:
            raise ValidationError("timestamp_s must be nonnegative.")
        for name in ("x_px", "y_px"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValidationError(f"{name} must be an integer Windows screen coordinate.")
        if isinstance(self.sequence, bool) or not isinstance(self.sequence, int) or self.sequence < 0:
            raise ValidationError("sequence must be a nonnegative integer.")
        if self.kind not in VALID_EVENT_KINDS:
            raise ValidationError(f"Unsupported mouse event kind: {self.kind!r}.")
        if not isinstance(self.buttons, frozenset) or not self.buttons.issubset({"left", "right", "middle"}):
            raise ValidationError("buttons must be a frozenset of supported mouse buttons.")
        if not isinstance(self.injected, bool):
            raise ValidationError("injected must be bool.")
        if isinstance(self.extra_info, bool) or not isinstance(self.extra_info, int) or self.extra_info < 0:
            raise ValidationError("extra_info must be a nonnegative integer.")

    @property
    def is_transition(self) -> bool:
        return self.kind != "move"

    def as_sample(self):
        from ..types import MouseSample

        return MouseSample(
            timestamp_s=self.timestamp_s,
            x_px=float(self.x_px),
            y_px=float(self.y_px),
            sequence=self.sequence,
            buttons=self.buttons,
            injected=self.injected,
        )
