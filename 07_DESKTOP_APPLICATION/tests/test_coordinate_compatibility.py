"""Deterministic coordinate sensitivity and passive compatibility tests."""
from pathlib import Path
import sys
import unittest

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "07_DESKTOP_APPLICATION/src"))
sys.path.insert(0, str(ROOT / "06_ADAPTIVE_KALMAN_FILTER/src"))
sys.path.insert(0, str(ROOT))
from tremorshield_desktop.services.coordinate_diagnostics import (
    Rect, Monitor, Topology, experimental_coordinates, ClickObserver,
)
from tremorshield_desktop.services.live_features import (
    LiveFeatureBuffer, ViewportFrame, _features, _kinematics,
)
from tremorshield_desktop.services.ml_contract import FEATURE_COLUMNS_V1
from tremorshield_filter.windows_io.events import MouseIoEvent


def topology():
    return Topology(Rect(-1280, 0, 3200, 1080), (
        Monitor("primary", Rect(0, 0, 1920, 1080), 96, 96, True),
        Monitor("left", Rect(-1280, 0, 1280, 1024), 144, 144),
    ))


def mouse(t, seq, x, y, kind="move"):
    return MouseIoEvent(t, x, y, seq, kind)


def coordinates():
    return [(200+i*18, 200+(i % 7)*11+i*2) for i in range(25)]


def extract(points, events):
    df = pd.DataFrame({"elapsed_sec": np.arange(len(points)) * .025,
                       "observed_x": [p[0] for p in points],
                       "observed_y": [p[1] for p in points], "event": events})
    df["dt"] = df.elapsed_sec.diff()
    df = _kinematics.recalculate_features(df)
    result = _features.extract_trial_feature_windows(
        df, timestamp_unit="seconds", time_column="elapsed_sec",
        coordinate_unit="experimental")
    return [w for w in result.windows if w.window_end_sec <= df.elapsed_sec.iloc[-1]]


def compatibility_results():
    points = coordinates()
    events = ["move"] * len(points)
    for i, kind in ((3, "press"), (4, "release"), (9, "press"), (19, "release")):
        events[i] = kind
    client = Rect(100, 100, 800, 600)
    base = [client.fraction(x, y) for x, y in points]
    variants = {
        "resolution_scaled": [Rect(200, 200, 1600, 1200).fraction(x*2, y*2)
                              for x, y in points],
        "aspect_resized_normalized": [Rect(100, 100, 1200, 450).fraction(
            100+(x-100)*1.5, 100+(y-100)*.75) for x, y in points],
        "monitor_vs_client": [experimental_coordinates("monitor", topology(), x, y)[0]
                              for x, y in points],
        "logical_vs_monitor": [experimental_coordinates("logical_monitor", topology(), x, y)[0]
                               for x, y in points],
        "translation": [(x+2, y-3) for x, y in base],
        "uniform_scale": [(x*2, y*2) for x, y in base],
        "aspect_change": [(x*1.5, y*.75) for x, y in base],
        "virtual_vs_client": [experimental_coordinates("virtual", topology(), x, y)[0]
                              for x, y in points],
        "resize_vs_frozen": [Rect(100, 100, 1000 if i >= 12 else 800, 600).fraction(x, y)
                             for i, (x, y) in enumerate(points)],
        "physical_vs_client": [(float(x), float(y)) for x, y in points],
    }
    reference = extract(base, events)
    crossing = [(-100+i*10, 200+(i % 5)*4) for i in range(25)]
    variants["monitor_boundary"] = [experimental_coordinates("monitor", topology(), x, y)[0]
                                    for x, y in crossing]
    references = {
        "logical_vs_monitor": extract([experimental_coordinates("monitor", topology(), x, y)[0]
                                       for x, y in points], events),
        "monitor_boundary": extract([experimental_coordinates("virtual", topology(), x, y)[0]
                                     for x, y in crossing], events),
    }
    report = {}
    for name, mapped in variants.items():
        candidate = extract(mapped, events)
        comparison = references.get(name, reference)
        assert len(candidate) == len(comparison)
        maxima = np.zeros(len(FEATURE_COLUMNS_V1))
        nan_changes = np.zeros(len(FEATURE_COLUMNS_V1), dtype=int)
        for a, b in zip(comparison, candidate):
            assert a.feature_names == b.feature_names == FEATURE_COLUMNS_V1
            x, y = np.asarray(a.values), np.asarray(b.values)
            nan_changes += np.isnan(x) != np.isnan(y)
            finite = np.isfinite(x) & np.isfinite(y)
            maxima[finite] = np.maximum(maxima[finite], np.abs(x[finite]-y[finite]))
        report[name] = {f: {"max_abs": float(d), "nan_changes": int(n)}
                        for f, d, n in zip(FEATURE_COLUMNS_V1, maxima, nan_changes)}
    return report


class CoordinateTests(unittest.TestCase):
    def test_all_features_coordinate_sensitivity(self):
        report = compatibility_results()
        for name, values in report.items():
            self.assertEqual(tuple(values), FEATURE_COLUMNS_V1)
            self.assertEqual(len(values), 46)
        for name in ("resolution_scaled", "aspect_resized_normalized"):
            for item in report[name].values():
                self.assertLess(item["max_abs"], 1e-9)
                self.assertEqual(item["nan_changes"], 0)
        for item in report["logical_vs_monitor"].values():
            self.assertLess(item["max_abs"], 1e-9)
            self.assertEqual(item["nan_changes"], 0)
        self.assertGreater(report["monitor_boundary"]["path_length"]["max_abs"], 0)
        for item in report["translation"].values():
            self.assertLess(item["max_abs"], 1e-9)
            self.assertEqual(item["nan_changes"], 0)
        for feature in ("n_events", "window_duration_sec", "held_fraction",
                        "direction_change_mean", "path_straightness", "held_move_ratio"):
            self.assertLess(report["uniform_scale"][feature]["max_abs"], 1e-9)
        self.assertGreater(report["uniform_scale"]["path_length"]["max_abs"], 0)
        self.assertGreater(report["aspect_change"]["direction_change_mean"]["max_abs"], 0)
        self.assertGreater(report["resize_vs_frozen"]["x_range"]["max_abs"], 0)

    def test_resolution_dpi_and_monitor_boundaries(self):
        t = topology()
        self.assertEqual(experimental_coordinates("monitor", t, -640, 512)[0], (.5, .5))
        self.assertEqual(experimental_coordinates("logical_monitor", t, -640, 512)[0], (.5, .5))
        self.assertEqual(experimental_coordinates("monitor", t, 0, 0)[1], "primary")
        with self.assertRaises(ValueError):
            experimental_coordinates("primary", t, -1, 0)
        with self.assertRaises(ValueError):
            experimental_coordinates("virtual", t, -1, 1079)  # gap below left monitor
        with self.assertRaises(ValueError):
            experimental_coordinates("client", t, 10, 10)
        a = Rect(-100, -50, 800, 600).fraction(100, 100)
        b = Rect(-200, -100, 1600, 1200).fraction(200, 200)
        self.assertEqual(a, b)
        # Per-monitor fractions jump at a boundary; frame identity changes.
        left, key1 = experimental_coordinates("monitor", t, -1, 100)
        right, key2 = experimental_coordinates("monitor", t, 0, 100)
        self.assertNotEqual(key1, key2)
        self.assertGreater(left[0] - right[0], .99)

    def test_clicks_drag_and_interruption(self):
        detector = ClickObserver(500, 8, 8)
        stream = [
            mouse(1, 1, 20, 20, "left_down"), mouse(1.1, 2, 20, 20, "left_up"),
            mouse(1.2, 3, 21, 20, "left_down"), mouse(1.3, 4, 21, 20, "left_up"),
            mouse(1.4, 5, 21, 20, "right_down"), mouse(1.5, 6, 21, 20, "right_up"),
            mouse(1.6, 7, 21, 20, "left_down"), mouse(1.7, 8, 50, 20),
            mouse(1.8, 9, 50, 20, "left_up"), mouse(1.9, 10, 21, 20, "left_down"),
        ]
        self.assertEqual([i for i, e in enumerate(stream) if detector.observe(e)], [2])
        detector.reset()
        self.assertFalse(detector.observe(mouse(2, 11, 21, 20, "left_down")))

    def test_pilot_reproduces_phase2_differences(self):
        from scripts.coordinate_pilot import phase2_details
        previous = compatibility_results()["virtual_vs_client"]
        rows = phase2_details()
        expected = {name for name, v in previous.items() if v["max_abs"] > 1e-9}
        self.assertEqual({r["feature"] for r in rows}, expected)
        self.assertEqual(len(rows), 28)
        for row in rows:
            self.assertAlmostEqual(row["absolute"], previous[row["feature"]]["max_abs"])

    def test_pilot_layouts_and_coverage(self):
        from scripts.coordinate_pilot import pilot_results
        rows = pilot_results()
        self.assertEqual(len(rows), 64)
        self.assertTrue(all(r["changed"] == 0 for r in rows if r["policy"] == "client"))
        self.assertEqual(sum(r["status"] == "outside_frame" for r in rows), 8)
        self.assertTrue(all(r["changed"] == 0 for r in rows
                            if r["mode"] == "idle" and r["status"] == "compared"))

    def test_diagnostic_clock_is_sampled_after_queue_wait(self):
        from scripts.coordinate_diagnostic import poll_event
        calls = []
        class DelayedQueue:
            def get(self, timeout):
                calls.append("dequeue")
                return 0, mouse(10.043, 1, 20, 20)
        def clock():
            calls.append("clock")
            return 10.050
        generation, event, snapshot = poll_event(DelayedQueue(), clock)
        self.assertEqual(calls, ["dequeue", "clock"])
        self.assertAlmostEqual(snapshot - event.timestamp_s, .007)

    def test_native_candidate_is_not_a_training_double_click_row(self):
        detector = ClickObserver(500, 4, 4)
        buffer = LiveFeatureBuffer(ViewportFrame(0, 0, 1000, 800, 1000, 800),
                                   browser_double_click=False)
        windows, candidates = [], 0
        for i in range(25):
            kind = {3: "left_down", 4: "left_up", 9: "left_down",
                    10: "left_up"}.get(i, "move")
            e = mouse(1+i*.025, i, 100, 100, kind)
            candidates += int(detector.observe(e))
            windows.extend(buffer.push(e))
        self.assertEqual(candidates, 1)
        self.assertTrue(windows)
        values = [dict(zip(FEATURE_COLUMNS_V1, w.vector.values)) for w in windows]
        self.assertTrue(any(v["n_press_events"] == 2 for v in values))
        self.assertTrue(all(v["n_double_click_events"] == 0 for v in values))

    def test_training_double_click_is_an_extra_event(self):
        points = [(i*.001, .1) for i in range(25)]
        events = ["move"] * 25
        events[3] = events[7] = "press"
        events[4] = events[8] = "release"
        without = extract(points, events)[0].as_mapping()
        df = pd.DataFrame({"elapsed_sec": np.arange(25)*.025,
                           "observed_x": [p[0] for p in points],
                           "observed_y": [p[1] for p in points], "event": events})
        extra = df.iloc[[7]].copy()
        extra["event"] = "double_click"
        df = pd.concat([df.iloc[:8], extra, df.iloc[8:]], ignore_index=True)
        df["dt"] = df.elapsed_sec.diff()
        df = _kinematics.recalculate_features(df)
        result = _features.extract_trial_feature_windows(
            df, timestamp_unit="seconds", time_column="elapsed_sec").windows[0].as_mapping()
        self.assertEqual(result["n_events"], without["n_events"] + 1)
        self.assertEqual(result["n_press_events"], without["n_press_events"])
        self.assertEqual(result["n_double_click_events"], 1)

    def test_idle_and_stationary_held_do_not_invent_samples(self):
        b = LiveFeatureBuffer(ViewportFrame(0, 0, 1000, 800, 1000, 800),
                              browser_double_click=False)
        self.assertEqual(b.push(mouse(1, 1, 100, 100, "left_down")), ())
        self.assertEqual(b.push(mouse(30, 2, 100, 100, "left_up")), ())
        # Training's reconstructed stationary rows carry no move event.
        windows = extract([(0.1, 0.1)] * 25, ["press"] + [None] * 24)
        first = windows[0].as_mapping()
        self.assertEqual(first["n_move_events"], 0)
        self.assertEqual(first["held_fraction"], 1)
        self.assertEqual(first["n_events"], 20)


if __name__ == "__main__":
    unittest.main()
