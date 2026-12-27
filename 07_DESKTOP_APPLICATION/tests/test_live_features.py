"""Simulated raw events only. No native hooks, output or model loading."""
from pathlib import Path
import sys
import time
import unittest

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "07_DESKTOP_APPLICATION/src"))
sys.path.insert(0, str(ROOT / "06_ADAPTIVE_KALMAN_FILTER/src"))
sys.path.insert(0, str(ROOT))

from tremorshield_filter.windows_io.events import MouseIoEvent
from tremorshield_desktop.services.live_features import (
    ViewportFrame, LiveFeatureBuffer, LiveFeatureWorker, _features, _kinematics,
)
from tremorshield_desktop.services.ml_contract import FEATURE_COLUMNS_V1


def event(t, seq, x, y, kind="move", buttons=frozenset(), injected=False):
    return MouseIoEvent(t, x, y, seq, kind, buttons, injected)


class LiveFeatureTests(unittest.TestCase):
    def setUp(self):
        self.frame = ViewportFrame(-1200, -200, 1200, 800, 600, 400)

    def compare_sequence(self, events):
        buffer = LiveFeatureBuffer(self.frame, browser_double_click=False)
        live = [w for e in events for w in buffer.push(e)]
        origin = events[0].timestamp_s
        rows = []
        for e in events:
            rows.append(dict(
                elapsed_sec=e.timestamp_s-origin,
                observed_x=(e.x_px+1200)/1200,
                observed_y=(e.y_px+200)/800,
                event="move" if e.kind == "move" else
                      "press" if e.kind.endswith("_down") else "release"))
        frame = pd.DataFrame(rows)
        frame["dt"] = frame.elapsed_sec.diff()
        frame = _kinematics.recalculate_features(frame)
        offline = _features.extract_trial_feature_windows(
            frame, timestamp_unit="seconds", time_column="elapsed_sec",
            coordinate_unit="viewport_fraction")
        horizon = events[-1].timestamp_s - origin
        expected = [w for w in offline.windows if w.window_end_sec <= horizon]
        self.assertEqual(len(live), len(expected))
        self.assertGreater(len(live), 0)
        for actual, reference in zip(live, expected):
            self.assertEqual(reference.feature_names, FEATURE_COLUMNS_V1)
            self.assertAlmostEqual(actual.start_s-origin, reference.window_start_sec)
            np.testing.assert_allclose(actual.vector.values, reference.values,
                                       rtol=1e-10, atol=1e-12, equal_nan=True)

    def test_navigation_click_drag_idle_parity(self):
        for mode in ("navigation", "clicking", "dragging", "idle"):
            with self.subTest(mode=mode):
                events = []
                for i in range(31):
                    t = 10 + i * 0.037 + (i % 3) * 0.001
                    x = -900 if mode == "idle" else -1100 + i * 7
                    y = 0 if mode == "idle" else -100 + i * 3
                    kind = "move"
                    if mode == "clicking" and i in (4, 12, 20):
                        kind = "left_down"
                    elif mode == "clicking" and i in (5, 13, 21):
                        kind = "left_up"
                    elif mode == "dragging" and i == 3:
                        kind = "left_down"
                    elif mode == "dragging" and i == 26:
                        kind = "left_up"
                    events.append(event(t, i, x, y, kind))
                self.compare_sequence(events)

    def test_button_history_and_kinematics_after_trimming(self):
        events = [event(20+i*0.1, i, -1100+i%100, -100+i%80,
                        "left_down" if i == 2 else "left_up" if i == 65 else "move")
                  for i in range(76)]
        self.compare_sequence(events)

    def test_bounds_loss_and_reset(self):
        self.assertEqual(self.frame.normalize(-1200, -200), (0, 0))
        self.assertEqual(self.frame.normalize(-1, 599), (1199/1200, 799/800))
        with self.assertRaises(ValueError):
            self.frame.normalize(0, 0)
        b = LiveFeatureBuffer(self.frame, browser_double_click=False)
        self.assertFalse(b.push(event(1, 1, -1000, 0, injected=True)))
        self.assertFalse(b.push(event(1, 2, -1000, 0)))
        self.assertFalse(b.push(event(0.9, 3, -1000, 0)))
        self.assertIsNone(b.origin)
        self.assertFalse(b.push(event(2, 4, 0, 0)))
        self.assertIsNone(b.origin)
        for i in range(4):
            self.assertFalse(b.push(event(3+i*.05, i+5, -1000, 0)))
        b.reset()
        self.assertIsNone(b.origin)

    def test_explicit_double_click_heuristic(self):
        b = LiveFeatureBuffer(self.frame, browser_double_click=True)
        b.push(event(1, 1, -1000, 0, "left_down"))
        b.push(event(1.1, 2, -1000, 0, "left_up"))
        b.push(event(1.2, 3, -999, 0, "left_down"))
        self.assertEqual([r["event"] for r in b.rows],
                         ["press", "release", "press", "double_click"])

    def test_worker_emits_vector_without_native_output(self):
        worker = LiveFeatureWorker(LiveFeatureBuffer(self.frame, browser_double_click=False))
        worker.start()
        try:
            for i in range(20):
                worker.offer(event(10+i*.04, i, -1000+i, 0))
            deadline = time.monotonic() + 3
            result = None
            while time.monotonic() < deadline and result is None:
                result = worker.latest()
                if result is None:
                    time.sleep(.01)
            self.assertIsNotNone(result, worker.error)
            self.assertEqual(len(result.vector.values), len(FEATURE_COLUMNS_V1))
            worker.discontinuity()
            self.assertIsNone(worker.latest())
        finally:
            self.assertTrue(worker.stop())

    def test_runtime_taps_raw_events_and_isolates_sink_failure(self):
        from tremorshield_filter import FilterParameters
        from tremorshield_filter.windows_io import MouseIoRuntime

        class Input:
            def start(self, callback): self.callback = callback
            def stop(self): pass

        class Output:
            def move_to(self, x, y): pass
            def button_event(self, kind): pass

        class Pipeline:
            def update(self, sample, parameters): return sample
            def reset(self): pass

        class Sink:
            def __init__(self): self.events, self.resets = [], 0
            def discontinuity(self): self.resets += 1
            def offer(self, value):
                self.events.append(value)
                if value.sequence == 3:
                    raise RuntimeError("sink failed")

        sink = Sink()
        runtime = MouseIoRuntime(Input(), Output(), Pipeline(),
            FilterParameters(600, 4, .3, .001, .2), raw_event_sink=sink)
        runtime.start()
        try:
            runtime.enable()
            from time import perf_counter
            now = perf_counter()
            for i in range(4):
                runtime.handle_native_event(event(now+i*.001, i, -1000, 0, injected=(i == 1)))
            self.assertEqual([e.sequence for e in sink.events], [0, 2, 3])
            self.assertIsNone(runtime.raw_event_sink)
        finally:
            runtime.stop()

    def test_worker_shutdown_and_discontinuity(self):
        worker = LiveFeatureWorker(LiveFeatureBuffer(self.frame, browser_double_click=False))
        worker.start()
        try:
            worker.offer(event(1, 1, -1000, 0))
            worker.discontinuity()
            self.assertIsNone(worker.latest())
        finally:
            self.assertTrue(worker.stop())
        self.assertIsNone(worker.error)
        self.assertIsNone(worker.buffer.origin)


if __name__ == "__main__":
    unittest.main()
