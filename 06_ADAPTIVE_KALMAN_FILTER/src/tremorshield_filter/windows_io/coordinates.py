"""Windows virtual-desktop physical-pixel to SendInput absolute conversion."""

from __future__ import annotations

from dataclasses import dataclass
import math

from ..types import ValidationError


class CoordinateOutOfBoundsError(ValidationError):
    """A screen coordinate is outside the current virtual desktop bounds."""


@dataclass(frozen=True)
class VirtualDesktop:
    """Signed origin and dimensions of the complete Windows virtual desktop."""

    left: int
    top: int
    width: int
    height: int

    def __post_init__(self) -> None:
        for name in ("left", "top", "width", "height"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValidationError(f"{name} must be an integer.")
        if self.width < 2 or self.height < 2:
            raise ValidationError("Virtual desktop dimensions must both be at least 2 pixels.")

    @property
    def right(self) -> int:
        return self.left + self.width - 1

    @property
    def bottom(self) -> int:
        return self.top + self.height - 1


def normalize_virtual_coordinate(value: int, origin: int, extent: int) -> int:
    """Map one signed screen coordinate to SendInput's inclusive 0..65535."""
    if any(isinstance(item, bool) or not isinstance(item, int) for item in (value, origin, extent)):
        raise ValidationError("Coordinate, origin and extent must be integers.")
    if extent < 2:
        raise ValidationError("extent must be at least 2 pixels.")
    offset = value - origin
    if offset < 0 or offset >= extent:
        raise CoordinateOutOfBoundsError(
            f"Coordinate is outside the virtual desktop; it is not clamped. "
            f"value={value}, origin={origin}, extent={extent}."
        )
    # Round half up, avoiding Python's ties-to-even rounding behavior.
    return int(math.floor(offset * 65535.0 / (extent - 1) + 0.5))


def screen_to_virtual_absolute(x_px: int, y_px: int, desktop: VirtualDesktop) -> tuple[int, int]:
    if not isinstance(desktop, VirtualDesktop):
        raise ValidationError("desktop must be VirtualDesktop.")
    try:
        return (
            normalize_virtual_coordinate(x_px, desktop.left, desktop.width),
            normalize_virtual_coordinate(y_px, desktop.top, desktop.height),
        )
    except CoordinateOutOfBoundsError as exc:
        raise CoordinateOutOfBoundsError(
            f"{exc} position=({x_px}, {y_px}), "
            f"desktop=({desktop.left}, {desktop.top}, {desktop.width}, {desktop.height})."
        ) from exc
