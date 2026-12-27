"""Optional runtime diagnostics for GC overlap and Windows thread cycles."""
from collections import deque
import gc
import sys
from time import perf_counter_ns


class LatencyProbe:
    def __init__(self):
        self._pauses = deque(maxlen=256)
        self._gc_start = None
        self._cycle_reader = None
        self._registered = False
        if sys.platform == 'win32':
            import ctypes
            from ctypes import wintypes
            try:
                kernel = ctypes.WinDLL('kernel32', use_last_error=True)
                kernel.GetCurrentThread.restype = wintypes.HANDLE
                kernel.QueryThreadCycleTime.argtypes = [wintypes.HANDLE, ctypes.POINTER(ctypes.c_ulonglong)]
                kernel.QueryThreadCycleTime.restype = wintypes.BOOL
                thread = kernel.GetCurrentThread()  # pseudo-handle resolves on the calling thread
                value = ctypes.c_ulonglong()
                def read_cycles():
                    return value.value if kernel.QueryThreadCycleTime(thread, ctypes.byref(value)) else None
                self._cycle_reader = read_cycles
            except (AttributeError, OSError):
                pass

    def _gc_callback(self, phase, info):
        if phase == 'start':
            self._gc_start = perf_counter_ns()
        elif self._gc_start is not None:
            self._pauses.append((self._gc_start, perf_counter_ns(), info['generation']))
            self._gc_start = None

    def start(self):
        if not self._registered:
            gc.callbacks.append(self._gc_callback)
            self._registered = True

    def stop(self):
        if self._registered:
            gc.callbacks.remove(self._gc_callback)
            self._registered = False

    def cycles(self):
        return self._cycle_reader() if self._cycle_reader else None

    def overlap(self, start, end):
        # Called only for slow updates. These are process-wide GC intervals.
        return sum(max(0, min(end, b)-max(start, a)) for a, b, _ in tuple(self._pauses)) / 1e6
