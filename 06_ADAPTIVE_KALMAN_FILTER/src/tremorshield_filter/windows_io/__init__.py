"""Optional Windows I/O adapters; importing this package is portable."""

from .coordinates import CoordinateOutOfBoundsError, VirtualDesktop, normalize_virtual_coordinate, screen_to_virtual_absolute
from .events import MouseIoEvent
from .queue import BoundedMouseEventQueue, QueueSnapshot
from .runtime import MouseIoDiagnostics, MouseIoRuntime

__all__ = [
    "BoundedMouseEventQueue",
    "MouseIoDiagnostics",
    "MouseIoEvent",
    "MouseIoRuntime",
    "QueueSnapshot",
    "VirtualDesktop",
    "CoordinateOutOfBoundsError",
    "normalize_virtual_coordinate",
    "screen_to_virtual_absolute",
]
