"""Observational inactivity based on physical input and a healthy capture probe."""
from dataclasses import dataclass
import ctypes
import os
from threading import Lock
from time import perf_counter


@dataclass(frozen=True)
class InactivityContext:
    observed_at_s: float
    valid_until_s: float
    label: str = "idle"
    source: str = "inactivity"
    confidence: None = None
    prediction_sequence: None = None


class InactivityMonitor:
    """Require two feature windows of silence and recent, healthy button checks."""
    def __init__(self, *, threshold_s=1.0, health_ttl_s=.5, metrics=None):
        self.threshold_s = threshold_s
        self.health_ttl_s = health_ttl_s
        self.metrics = metrics
        self._lock = Lock()
        self._last_activity = self._position = self._checked = None
        self._buttons = None
        self._healthy = False
        self._position_matches = False
        self._idle = False
        self._cutoff = 0.0
        self._probe_failures = self._overlapping_probes = 0
        self._health_reason = "not_checked"

    def activity(self, event):
        if event.injected:
            return
        with self._lock:
            if self._last_activity is not None and event.timestamp_s < self._last_activity:
                self._healthy = False
                self._health_reason = "capture_event_out_of_order"
                return
            self._last_activity = event.timestamp_s
            self._position = (event.x_px, event.y_px)
            # A new transition invalidates the last button probe immediately.
            if event.kind != "move":
                self._buttons = None
            if self._idle:
                self._idle = False
                self._cutoff = event.timestamp_s
                if self.metrics: self.metrics.count("inactivity_resumed")

    def check(self, *, healthy, buttons_down, position, checked_at, reason=None):
        with self._lock:
            if self._checked is not None and checked_at < self._checked:
                return
            if self._healthy and not healthy:
                self._cutoff = checked_at
            self._healthy = bool(healthy)
            self._health_reason = "healthy" if healthy else (reason or "native_probe_failed")
            self._checked = checked_at
            if not healthy:
                self._probe_failures += 1
            # A newer hook event invalidates idle confirmation only. The probe
            # still established desktop/capture health at checked_at.
            if self._last_activity is not None and checked_at < self._last_activity:
                self._overlapping_probes += 1
                self._position_matches = False
                self._buttons = None
                return
            self._position_matches = position is not None and position == self._position
            self._buttons = buttons_down if isinstance(buttons_down, bool) else None

    def diagnostic_health(self):
        with self._lock:
            return dict(probe_failures=self._probe_failures,
                        probes_overlapping_input=self._overlapping_probes)

    def health_reason(self, now):
        with self._lock:
            if self._checked is None:
                return "capture_not_checked"
            if not self._healthy:
                return self._health_reason
            if not 0 <= now - self._checked < self.health_ttl_s:
                return "capture_probe_expired"
            return "healthy"

    def current(self, now):
        with self._lock:
            confirmed = (self._healthy and self._position_matches and self._buttons is False and self._checked is not None
                         and 0 <= now - self._checked < self.health_ttl_s
                         and self._last_activity is not None
                         and now - self._last_activity >= self.threshold_s)
            if confirmed:
                if not self._idle:
                    self._idle = True
                    if self.metrics: self.metrics.count("inactivity_entries")
                return InactivityContext(self._last_activity + self.threshold_s,
                                         self._checked + self.health_ttl_s)
            if self._idle:
                self._idle = False
                self._cutoff = now
            return None

    def capture_available(self, now):
        with self._lock:
            if self._checked is None:
                return None
            return self._healthy and 0 <= now - self._checked < self.health_ttl_s

    def accepts(self, observed_at):
        with self._lock:
            return not self._idle and observed_at >= self._cutoff


def probe_windows_capture(source):
    """Read the input desktop, physical cursor and current button state."""
    if os.name != "nt" or not source.input_alive:
        return False, None, None
    from ctypes import wintypes as w
    user = ctypes.WinDLL("user32", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    user.OpenInputDesktop.argtypes = [w.DWORD, w.BOOL, w.DWORD]
    user.OpenInputDesktop.restype = w.HANDLE
    user.CloseDesktop.argtypes = [w.HANDLE]
    user.CloseDesktop.restype = w.BOOL
    user.GetThreadDesktop.argtypes = [w.DWORD]
    user.GetThreadDesktop.restype = w.HANDLE
    kernel.GetCurrentThreadId.restype = w.DWORD
    user.GetUserObjectInformationW.argtypes = [w.HANDLE, ctypes.c_int, w.LPVOID,
                                               w.DWORD, ctypes.POINTER(w.DWORD)]
    user.GetUserObjectInformationW.restype = w.BOOL
    def desktop_name(handle):
        size = w.DWORD()
        user.GetUserObjectInformationW(handle, 2, None, 0, ctypes.byref(size))
        if not size.value:
            return None
        buf = ctypes.create_unicode_buffer(size.value // ctypes.sizeof(ctypes.c_wchar))
        if not user.GetUserObjectInformationW(handle, 2, buf, size.value, ctypes.byref(size)):
            return None
        return buf.value
    desktop = user.OpenInputDesktop(0, False, 1)
    if not desktop:
        return False, None, None
    try:
        name = desktop_name(desktop)
        current = desktop_name(user.GetThreadDesktop(kernel.GetCurrentThreadId()))
        if not name or name != current:
            return False, None, None
        point = w.POINT()
        get_pos = getattr(user, "GetPhysicalCursorPos", None)
        if get_pos is None:
            return False, None, None
        get_pos.argtypes, get_pos.restype = [ctypes.POINTER(w.POINT)], w.BOOL
        if not get_pos(ctypes.byref(point)):
            return False, None, None
        user.GetAsyncKeyState.argtypes = [ctypes.c_int]
        user.GetAsyncKeyState.restype = ctypes.c_short
        down = any(user.GetAsyncKeyState(key) & 0x8000 for key in (1, 2, 4, 5, 6))
        return True, down, (point.x, point.y)
    finally:
        user.CloseDesktop(desktop)
