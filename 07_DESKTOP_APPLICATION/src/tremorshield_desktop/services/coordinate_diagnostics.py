"""Experimental coordinate comparisons and passive Windows diagnostics.

No mapping in this module is approved for production inference.
"""
from __future__ import annotations

from dataclasses import dataclass
import ctypes
import os


@dataclass(frozen=True)
class Rect:
    left: int
    top: int
    width: int
    height: int

    def __post_init__(self):
        if self.width <= 0 or self.height <= 0:
            raise ValueError("Rectangle dimensions must be positive.")

    def contains(self, x, y):
        return self.left <= x < self.left + self.width and self.top <= y < self.top + self.height

    def fraction(self, x, y):
        if not self.contains(x, y):
            raise ValueError("Point outside rectangle.")
        return (x - self.left) / self.width, (y - self.top) / self.height


@dataclass(frozen=True)
class Monitor:
    name: str
    bounds: Rect
    dpi_x: int
    dpi_y: int
    primary: bool = False

    def __post_init__(self):
        if self.dpi_x <= 0 or self.dpi_y <= 0:
            raise ValueError("DPI must be positive.")


@dataclass(frozen=True)
class Topology:
    virtual: Rect
    monitors: tuple[Monitor, ...]

    def monitor_at(self, x, y):
        matches = [m for m in self.monitors if m.bounds.contains(x, y)]
        if len(matches) != 1:
            raise ValueError("Point lies in a gap or ambiguous monitor overlap.")
        return matches[0]


def experimental_coordinates(policy, topology, x, y, *, client=None):
    """Return coordinates and frame identity for comparison only.

    Physical coordinates remain separate. Logical monitor fractions cancel
    uniform per-axis DPI factors within one monitor.
    """
    monitor = topology.monitor_at(x, y)
    if policy == "physical":
        return (float(x), float(y)), "physical"
    if policy == "virtual":
        return topology.virtual.fraction(x, y), "virtual"
    if policy == "monitor":
        return monitor.bounds.fraction(x, y), monitor.name
    if policy == "logical_monitor":
        r = monitor.bounds
        sx, sy = 96 / monitor.dpi_x, 96 / monitor.dpi_y
        return ((x-r.left)*sx/(r.width*sx), (y-r.top)*sy/(r.height*sy)), monitor.name
    if policy == "primary":
        primary = [m for m in topology.monitors if m.primary]
        if len(primary) != 1:
            raise ValueError("Primary monitor unavailable.")
        return primary[0].bounds.fraction(x, y), primary[0].name
    if policy == "client":
        if client is None:
            raise ValueError("A verified client viewport is required.")
        return client.fraction(x, y), "client"
    raise ValueError("Unknown experimental policy.")


class ClickObserver:
    """Diagnostic candidate using Windows timing/rectangle thresholds.

    Emits a diagnostic classification only. Windows message delivery also
    depends on the target window and its class, which a global hook cannot know.
    """
    def __init__(self, interval_ms, width, height):
        if min(interval_ms, width, height) <= 0:
            raise ValueError("Click thresholds must be positive.")
        self.interval = interval_ms / 1000
        self.width, self.height = width, height
        self.reset()

    def reset(self):
        self.down = None
        self.completed = None

    def observe(self, e):
        if e.injected:
            return False
        if e.kind == "move":
            if self.down and not self._near(e, self.down[1]):
                self.reset()  # A drag interrupts the candidate click.
            return False
        button, transition = e.kind.rsplit("_", 1)
        if transition == "down":
            if self.down is not None:
                self.reset()
            previous = self.completed
            double = bool(previous and previous[0] == button
                          and 0 <= e.timestamp_s-previous[1].timestamp_s <= self.interval
                          and self._near(e, previous[1]))
            self.completed = None
            self.down = None if double else (button, e)
            return double
        if transition == "up":
            if self.down and self.down[0] == button and self._near(e, self.down[1]):
                self.completed = self.down
            else:
                self.completed = None
            self.down = None
        return False

    def _near(self, event, first):
        # Accept the centered rectangle, expressed in physical pixels.
        return (abs(event.x_px-first.x_px) <= self.width / 2
                and abs(event.y_px-first.y_px) <= self.height / 2)


@dataclass(frozen=True)
class WindowsGeometry:
    topology: Topology
    process_awareness: int | None
    double_click_ms: int
    double_click_width: int
    double_click_height: int


def read_windows_geometry():
    """Read the same physical display topology used by cursor protection."""
    if os.name != "nt":
        raise OSError("Windows is required for native geometry.")
    from ..runtime_factory import ensure_phase06_importable
    ensure_phase06_importable()
    from tremorshield_filter.windows_io.display_geometry import read_display_topology
    from ctypes import wintypes as w

    native = read_display_topology(include_dpi=True)
    virtual = native.virtual
    monitors = tuple(Monitor(m.name, Rect(m.bounds.left, m.bounds.top, m.bounds.width,
        m.bounds.height), m.dpi, m.dpi, m.primary) for m in native.monitors)
    user = ctypes.WinDLL("user32", use_last_error=True)
    setter = user.SetThreadDpiAwarenessContext
    setter.argtypes, setter.restype = [ctypes.c_void_p], ctypes.c_void_p
    previous = setter(ctypes.c_void_p(-4))
    if not previous:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        user.GetSystemMetrics.argtypes, user.GetSystemMetrics.restype = [ctypes.c_int], ctypes.c_int
        user.GetDoubleClickTime.restype = w.UINT
        awareness = ctypes.c_int()
        process_awareness = None
        shcore = ctypes.WinDLL("shcore", use_last_error=True)
        get_awareness = getattr(shcore, "GetProcessDpiAwareness", None)
        if get_awareness is not None:
            get_awareness.argtypes = [w.HANDLE, ctypes.POINTER(ctypes.c_int)]
            get_awareness.restype = ctypes.c_long
            if get_awareness(None, ctypes.byref(awareness)) == 0:
                process_awareness = awareness.value
        return WindowsGeometry(Topology(Rect(virtual.left, virtual.top, virtual.width, virtual.height),
            monitors), process_awareness, user.GetDoubleClickTime(), user.GetSystemMetrics(36),
            user.GetSystemMetrics(37))
    finally:
        setter(previous)
