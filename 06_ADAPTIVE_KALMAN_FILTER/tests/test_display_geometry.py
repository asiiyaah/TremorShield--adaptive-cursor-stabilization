"""Portable tests for physical monitor topology and guarded Windows output."""
from dataclasses import replace
from pathlib import Path
from threading import Event
from time import monotonic, sleep
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from tremorshield_filter.windows_io.coordinates import VirtualDesktop, CoordinateOutOfBoundsError
from tremorshield_filter.windows_io.display_geometry import (
    DisplayMonitor, DisplayTopology, DisplayTopologyCache, DisplayGeometryUnavailable,
)
from tremorshield_filter.windows_io.win32 import Win32CursorOutput


def single(width, height, dpi=96):
    rect = VirtualDesktop(0, 0, width, height)
    return DisplayTopology(rect, (DisplayMonitor("main", rect, dpi, True),))


def arrangement():
    return DisplayTopology(VirtualDesktop(-1280, -200, 3200, 1280), (
        DisplayMonitor("left", VirtualDesktop(-1280, -200, 1280, 1024), 144),
        DisplayMonitor("main", VirtualDesktop(0, 0, 1920, 1080), 96, True),
    ))


class CacheStub:
    def __init__(self, snapshot):
        self.snapshot = snapshot
    def invalidate(self):
        self.snapshot = None


def fake_output(topology):
    output = Win32CursorOutput.__new__(Win32CursorOutput)
    output.display_cache = CacheStub(topology)
    output._set_thread_dpi = lambda _: 1
    output._virtual_desktop = lambda: topology.virtual
    output._point_type = lambda x, y: (x, y)
    output._user32 = type("User", (), {"MonitorFromPoint": staticmethod(lambda p, _: topology.contains(*p))})()
    output.sent = []
    output._send = lambda *args: output.sent.append(args)
    return output


class DisplayGeometryTests(unittest.TestCase):
    def test_resolutions_all_corners_and_one_pixel_outside(self):
        for width, height in ((1366, 768), (1920, 1080), (2560, 1440), (3840, 2160)):
            with self.subTest(width=width, height=height):
                t = single(width, height)
                out = fake_output(t)
                for x, y in ((0, 0), (width-1, 0), (0, height-1), (width-1, height-1)):
                    out.move_to(x, y)
                self.assertEqual([p[:2] for p in out.sent],
                    [(0, 0), (65535, 0), (0, 65535), (65535, 65535)])
                for x, y in ((-1, 0), (width, 0), (0, -1), (0, height), (10**8, -10**8)):
                    with self.assertRaises(CoordinateOutOfBoundsError):
                        out.move_to(x, y)
                self.assertEqual(len(out.sent), 4)

    def test_negative_origins_gaps_and_scaling(self):
        t = arrangement()
        out = fake_output(t)
        for point in ((-1280, -200), (-1, 823), (0, 0), (1919, 1079)):
            out.move_to(*point)
        for point in ((-1, 900), (100, -1), (-1281, 0)):
            with self.assertRaises(CoordinateOutOfBoundsError):
                out.move_to(*point)
        for dpi in (96, 120, 144, 192, 240):
            scaled = fake_output(single(3840, 2160, dpi))
            scaled.move_to(3839, 2159)
            self.assertEqual(scaled.sent[0][:2], (65535, 65535))

    def test_resolution_or_live_monitor_change_prevents_send(self):
        out = fake_output(single(1366, 768))
        out._virtual_desktop = lambda: VirtualDesktop(0, 0, 1920, 1080)
        with self.assertRaises(DisplayGeometryUnavailable):
            out.move_to(10, 10)
        self.assertIsNone(out.display_cache.snapshot)
        self.assertFalse(out.sent)
        out = fake_output(arrangement())
        out._user32 = type("User", (), {"MonitorFromPoint": staticmethod(lambda *_: 0)})()
        with self.assertRaises(DisplayGeometryUnavailable):
            out.move_to(10, 10)
        self.assertFalse(out.sent)

    def test_invalid_raw_blocks_even_valid_filtered_position(self):
        out = fake_output(single(1366, 768))
        with self.assertRaises(DisplayGeometryUnavailable):
            out.move_filtered_to(408, 767, 412, 777)
        self.assertIsNone(out.display_cache.snapshot)
        self.assertFalse(out.sent)

    def test_cache_refresh_and_failure(self):
        state = [single(1366, 768)]
        def reader(*, include_dpi):
            if state[0] is None:
                raise OSError("display unavailable")
            return state[0]
        cache = DisplayTopologyCache(reader, refresh_s=.02, dpi_refresh_s=.04)
        cache.start()
        self.addCleanup(cache.stop)
        def wait_for(predicate):
            end = monotonic() + 2
            while monotonic() < end:
                if predicate():
                    return True
                sleep(.005)
            return False
        state[0] = single(1920, 1080, 144)
        cache.invalidate()
        self.assertTrue(wait_for(lambda: cache.snapshot == state[0]))
        state[0] = None
        cache.invalidate()
        self.assertTrue(wait_for(lambda: cache.last_error is not None))
        self.assertIsNone(cache.snapshot)
        state[0] = arrangement()
        cache.invalidate()
        self.assertTrue(wait_for(lambda: cache.snapshot == state[0]))

if __name__ == "__main__":
    unittest.main()
