"""Physical-pixel display topology and cached Windows discovery."""
from __future__ import annotations

import ctypes
from dataclasses import dataclass
import logging
import os
from threading import Event, Lock, Thread

from .coordinates import CoordinateOutOfBoundsError, VirtualDesktop

_LOG = logging.getLogger("tremorshield.desktop")


class DisplayGeometryUnavailable(RuntimeError):
    """The current display mapping cannot safely be used for output."""


@dataclass(frozen=True)
class DisplayMonitor:
    name: str
    bounds: VirtualDesktop
    dpi: int | None = None
    primary: bool = False


@dataclass(frozen=True)
class DisplayTopology:
    virtual: VirtualDesktop
    monitors: tuple[DisplayMonitor, ...]
    dpi_awareness: str = "per_monitor_v2"

    def __post_init__(self):
        if not self.monitors:
            raise DisplayGeometryUnavailable("No active monitors were enumerated.")
        v = self.virtual
        for monitor in self.monitors:
            r = monitor.bounds
            if not (v.left <= r.left <= r.right <= v.right and
                    v.top <= r.top <= r.bottom <= v.bottom):
                raise DisplayGeometryUnavailable("Monitor bounds disagree with virtual desktop.")

    def contains(self, x: int, y: int) -> bool:
        return any(m.bounds.left <= x <= m.bounds.right and
                   m.bounds.top <= y <= m.bounds.bottom for m in self.monitors)

    def require_point(self, x: int, y: int) -> None:
        if not self.contains(x, y):
            raise CoordinateOutOfBoundsError(
                f"Position ({x}, {y}) is outside active monitor bounds; "
                f"virtual={self.virtual}, monitors={self.monitors}."
            )


def read_display_topology(*, include_dpi: bool = True) -> DisplayTopology:
    """Enumerate in PMv2 physical pixels. DPI is metadata, never a pixel multiplier."""
    if os.name != "nt":
        raise OSError("Windows is required for display discovery.")
    from ctypes import wintypes as w

    user = ctypes.WinDLL("user32", use_last_error=True)
    setter = getattr(user, "SetThreadDpiAwarenessContext", None)
    if setter is None:
        raise DisplayGeometryUnavailable("Per-monitor-v2 DPI awareness is unavailable.")
    setter.argtypes, setter.restype = [ctypes.c_void_p], ctypes.c_void_p
    previous = setter(ctypes.c_void_p(-4))
    if not previous:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        class Info(ctypes.Structure):
            _fields_ = [("cbSize", w.DWORD), ("rcMonitor", w.RECT),
                        ("rcWork", w.RECT), ("dwFlags", w.DWORD), ("szDevice", w.WCHAR * 32)]

        user.GetMonitorInfoW.argtypes = [w.HANDLE, ctypes.POINTER(Info)]
        user.GetMonitorInfoW.restype = w.BOOL
        user.GetSystemMetrics.argtypes, user.GetSystemMetrics.restype = [ctypes.c_int], ctypes.c_int
        if include_dpi:
            create = user.CreateWindowExW
            create.argtypes = [w.DWORD, w.LPCWSTR, w.LPCWSTR, w.DWORD, ctypes.c_int,
                               ctypes.c_int, ctypes.c_int, ctypes.c_int, w.HWND,
                               w.HMENU, w.HINSTANCE, w.LPVOID]
            create.restype = w.HWND
            destroy = user.DestroyWindow
            destroy.argtypes, destroy.restype = [w.HWND], w.BOOL
            get_dpi = getattr(user, "GetDpiForWindow", None)
            if get_dpi is None:
                raise DisplayGeometryUnavailable("GetDpiForWindow is unavailable.")
            get_dpi.argtypes, get_dpi.restype = [w.HWND], w.UINT

        monitors, errors = [], []
        callback_type = ctypes.WINFUNCTYPE(w.BOOL, w.HANDLE, w.HDC, ctypes.POINTER(w.RECT), w.LPARAM)

        @callback_type
        def collect(handle, dc, rect, data):
            try:
                info = Info()
                info.cbSize = ctypes.sizeof(info)
                if not user.GetMonitorInfoW(handle, ctypes.byref(info)):
                    raise ctypes.WinError(ctypes.get_last_error())
                r = info.rcMonitor
                bounds = VirtualDesktop(r.left, r.top, r.right-r.left, r.bottom-r.top)
                dpi = None
                if include_dpi:
                    # A hidden PMv2 window gives the effective DPI for this monitor.
                    window = create(0, "STATIC", "", 0x80000000, (r.left+r.right)//2,
                                    (r.top+r.bottom)//2, 1, 1, None, None, None, None)
                    if not window:
                        raise ctypes.WinError(ctypes.get_last_error())
                    try:
                        dpi = get_dpi(window)
                        if not dpi:
                            raise DisplayGeometryUnavailable("GetDpiForWindow failed.")
                    finally:
                        if not destroy(window):
                            raise ctypes.WinError(ctypes.get_last_error())
                monitors.append(DisplayMonitor(info.szDevice, bounds, dpi, bool(info.dwFlags & 1)))
                return True
            except Exception as exc:
                errors.append(exc)
                return False

        user.EnumDisplayMonitors.argtypes = [w.HDC, ctypes.POINTER(w.RECT), callback_type, w.LPARAM]
        user.EnumDisplayMonitors.restype = w.BOOL
        ok = user.EnumDisplayMonitors(None, None, collect, 0)
        if errors:
            raise errors[0]
        if not ok:
            raise DisplayGeometryUnavailable("Monitor enumeration failed.")
        metric = user.GetSystemMetrics
        virtual = VirtualDesktop(metric(76), metric(77), metric(78), metric(79))
        return DisplayTopology(virtual, tuple(sorted(monitors, key=lambda m: m.name)))
    finally:
        setter(previous)


class DisplayTopologyCache:
    """Refresh off the hook thread. Fail closed while geometry is unavailable."""
    def __init__(self, reader=read_display_topology, *, refresh_s=2.0, dpi_refresh_s=15.0):
        if refresh_s <= 0 or dpi_refresh_s < refresh_s:
            raise ValueError("Invalid display refresh intervals.")
        self._reader = reader
        self._refresh_s, self._dpi_refresh_s = refresh_s, dpi_refresh_s
        self._lock = Lock()
        self._wake, self._stop = Event(), Event()
        self._need_dpi = Event()
        self._snapshot = None
        self._thread = None
        self.last_error = None

    @property
    def snapshot(self):
        with self._lock:
            return self._snapshot

    def invalidate(self):
        with self._lock:
            self._snapshot = None
        self._need_dpi.set()
        self._wake.set()

    def start(self):
        if self._thread is not None:
            raise RuntimeError("Display cache already started.")
        snapshot = self._reader(include_dpi=True)
        with self._lock:
            self._snapshot = snapshot
            self.last_error = None
        self._stop.clear()
        self._wake.clear()
        self._need_dpi.clear()
        self._thread = Thread(target=self._run, name="TremorShieldDisplayGeometry", daemon=True)
        self._thread.start()

    def _run(self):
        from dataclasses import replace
        from time import monotonic
        next_dpi = monotonic() + self._dpi_refresh_s
        while not self._stop.is_set():
            self._wake.wait(self._refresh_s)
            self._wake.clear()
            if self._stop.is_set():
                break
            full = self._need_dpi.is_set() or monotonic() >= next_dpi
            self._need_dpi.clear()
            try:
                fresh = self._reader(include_dpi=full)
                with self._lock:
                    previous = self._snapshot
                    recovered = self.last_error is not None
                    if not full and previous:
                        old_layout = (previous.virtual, tuple((m.name, m.bounds) for m in previous.monitors))
                        new_layout = (fresh.virtual, tuple((m.name, m.bounds) for m in fresh.monitors))
                        if old_layout != new_layout:
                            self._need_dpi.set()
                            self._wake.set()
                        dpi = {(m.name, m.bounds): m.dpi for m in previous.monitors}
                        fresh = replace(fresh, monitors=tuple(
                            replace(m, dpi=dpi.get((m.name, m.bounds))) for m in fresh.monitors))
                    self._snapshot = fresh
                    self.last_error = None
                if recovered:
                    _LOG.info("Display geometry available again.")
                if full:
                    next_dpi = monotonic() + self._dpi_refresh_s
            except Exception as exc:
                error = f"{type(exc).__name__}: {exc}"
                with self._lock:
                    changed = self.last_error != error
                    self._snapshot = None
                    self.last_error = error
                if changed:
                    _LOG.warning("Display geometry unavailable: %s", error)

    def stop(self, timeout_s=3):
        self._stop.set()
        self._wake.set()
        if self._thread:
            self._thread.join(timeout_s)
            if self._thread.is_alive():
                raise TimeoutError("Display geometry worker did not stop.")
        self._thread = None
        with self._lock:
            self._snapshot = None
