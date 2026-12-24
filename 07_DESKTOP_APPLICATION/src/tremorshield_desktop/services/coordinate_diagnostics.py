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
    """Read monitor geometry on a temporary PMv2 thread context. No output APIs."""
    if os.name != "nt":
        raise OSError("Windows is required for native geometry.")
    from ctypes import wintypes as w
    user = ctypes.WinDLL("user32", use_last_error=True)
    setter = getattr(user, "SetThreadDpiAwarenessContext", None)
    if setter is None:
        raise OSError("Per-monitor-v2 DPI awareness is unavailable.")
    setter.argtypes = [ctypes.c_void_p]
    setter.restype = ctypes.c_void_p
    previous = setter(ctypes.c_void_p(-4))
    if not previous:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        class INFO(ctypes.Structure):
            _fields_ = [("cbSize", w.DWORD), ("rcMonitor", w.RECT),
                        ("rcWork", w.RECT), ("dwFlags", w.DWORD), ("szDevice", w.WCHAR * 32)]
        user.GetMonitorInfoW.argtypes = [w.HANDLE, ctypes.POINTER(INFO)]
        user.GetMonitorInfoW.restype = w.BOOL
        shcore = ctypes.WinDLL("shcore", use_last_error=True)
        # GetDpiForMonitor is not appropriate for a per-monitor-aware thread.
        # Query a temporary invisible window on each monitor instead.
        create = user.CreateWindowExW
        create.argtypes = [w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD, ctypes.c_int,
                           ctypes.c_int, ctypes.c_int, ctypes.c_int, w.HWND,
                           w.HMENU, w.HINSTANCE, w.LPVOID]
        create.restype = w.HWND
        destroy = user.DestroyWindow
        destroy.argtypes, destroy.restype = [w.HWND], w.BOOL
        get_dpi = getattr(user, "GetDpiForWindow", None)
        if get_dpi is None:
            raise OSError("GetDpiForWindow is unavailable.")
        get_dpi.argtypes, get_dpi.restype = [w.HWND], w.UINT
        monitors, errors = [], []
        callback_type = ctypes.WINFUNCTYPE(w.BOOL, w.HANDLE, w.HDC, ctypes.POINTER(w.RECT), w.LPARAM)

        @callback_type
        def collect(handle, dc, rect, data):
            try:
                info = INFO()
                info.cbSize = ctypes.sizeof(info)
                if not user.GetMonitorInfoW(handle, ctypes.byref(info)):
                    raise ctypes.WinError(ctypes.get_last_error())
                r = info.rcMonitor
                window = create(0, "STATIC", "", 0x80000000,
                    (r.left+r.right)//2, (r.top+r.bottom)//2, 1, 1,
                    None, None, None, None)  # WS_POPUP without WS_VISIBLE
                if not window:
                    raise ctypes.WinError(ctypes.get_last_error())
                try:
                    dpi = get_dpi(window)
                    if not dpi:
                        raise OSError("GetDpiForWindow failed.")
                finally:
                    if not destroy(window):
                        raise ctypes.WinError(ctypes.get_last_error())
                monitors.append(Monitor(info.szDevice, Rect(r.left, r.top, r.right-r.left,
                    r.bottom-r.top), dpi, dpi, bool(info.dwFlags & 1)))
                return True
            except Exception as exc:
                errors.append(exc)
                return False

        user.EnumDisplayMonitors.argtypes = [w.HDC, ctypes.POINTER(w.RECT), callback_type, w.LPARAM]
        user.EnumDisplayMonitors.restype = w.BOOL
        ok = user.EnumDisplayMonitors(None, None, collect, 0)
        if errors:
            raise errors[0]
        if not ok or not monitors:
            raise OSError("Monitor enumeration failed.")
        user.GetSystemMetrics.argtypes = [ctypes.c_int]
        user.GetSystemMetrics.restype = ctypes.c_int
        user.GetDoubleClickTime.restype = w.UINT
        metric = user.GetSystemMetrics
        virtual = Rect(metric(76), metric(77), metric(78), metric(79))
        awareness = ctypes.c_int()
        get_awareness = getattr(shcore, "GetProcessDpiAwareness", None)
        process_awareness = None
        if get_awareness is not None:
            get_awareness.argtypes = [w.HANDLE, ctypes.POINTER(ctypes.c_int)]
            get_awareness.restype = ctypes.c_long
            if get_awareness(None, ctypes.byref(awareness)) == 0:
                process_awareness = awareness.value
        return WindowsGeometry(Topology(virtual, tuple(sorted(monitors, key=lambda m: m.name))),
            process_awareness, user.GetDoubleClickTime(), metric(36), metric(37))
    finally:
        setter(previous)
