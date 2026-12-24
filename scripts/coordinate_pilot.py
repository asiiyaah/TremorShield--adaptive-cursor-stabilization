"""Reproduce Phase 2.1 coordinate experiments without loading any model.

All trajectories and display layouts are synthetic. This measures feature
changes, not classification accuracy or native Windows compatibility.
"""
import argparse
import csv
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "07_DESKTOP_APPLICATION/src"))
from tremorshield_desktop.services.coordinate_diagnostics import (
    Rect, Monitor, Topology, experimental_coordinates,
)
from tremorshield_desktop.services.live_features import _features, _kinematics
from tremorshield_desktop.services.ml_contract import FEATURE_COLUMNS_V1


def extract(points, events):
    df = pd.DataFrame({"elapsed_sec": np.arange(len(points)) * .025,
                       "observed_x": [p[0] for p in points],
                       "observed_y": [p[1] for p in points], "event": events})
    df["dt"] = df.elapsed_sec.diff()
    df = _kinematics.recalculate_features(df)
    windows = _features.extract_trial_feature_windows(
        df, timestamp_unit="seconds", time_column="elapsed_sec",
        coordinate_unit="experimental").windows
    return {round(w.window_start_sec, 6): np.asarray(w.values, dtype=float)
            for w in windows if w.window_end_sec <= df.elapsed_sec.iloc[-1]}


def phase2_details():
    """Exact virtual-vs-client fixture from the Phase 2 compatibility test."""
    points = [(200+i*18, 200+(i % 7)*11+i*2) for i in range(25)]
    events = ["move"] * len(points)
    for i, kind in ((3, "press"), (4, "release"), (9, "press"), (19, "release")):
        events[i] = kind
    original = extract([Rect(100, 100, 800, 600).fraction(x, y) for x, y in points], events)
    mapped = extract([Rect(-1280, 0, 3200, 1080).fraction(x, y) for x, y in points], events)
    run = ROOT / "05_ML_MODELS/runs/actual_final_windows_4model_actualFinalML"
    with (run / "random_forest_feature_importance.csv").open(encoding="utf-8-sig", newline="") as f:
        importance = {r["Feature"]: float(r["Importance"]) for r in csv.DictReader(f)}
    ranks = {name: rank for rank, name in enumerate(
        sorted(importance, key=importance.get, reverse=True), 1)}
    rows = []
    for i, name in enumerate(FEATURE_COLUMNS_V1):
        pairs = [(start, float(a[i]), float(mapped[start][i]))
                 for start, a in original.items()
                 if np.isfinite(a[i]) and np.isfinite(mapped[start][i])]
        if not pairs:
            continue
        start, a, b = max(pairs, key=lambda p: abs(p[1]-p[2]))
        delta = abs(a-b)
        if delta > 1e-9:
            rows.append(dict(feature=name, window_start_s=start, original=a, mapped=b,
                             absolute=delta, relative=None if a == 0 else delta/abs(a),
                             rf_importance=importance.get(name), rf_rank=ranks.get(name)))
    return rows


def layouts():
    return {
        "single_1920": (Topology(Rect(0, 0, 1920, 1080),
            (Monitor("primary", Rect(0, 0, 1920, 1080), 96, 96, True),)),
            Rect(100, 100, 800, 600)),
        "single_2560": (Topology(Rect(0, 0, 2560, 1440),
            (Monitor("primary", Rect(0, 0, 2560, 1440), 144, 144, True),)),
            Rect(500, 200, 1200, 800)),
        "portrait_left_mixed": (Topology(Rect(-1080, 0, 3000, 1920),
            (Monitor("primary", Rect(0, 0, 1920, 1080), 96, 96, True),
             Monitor("portrait", Rect(-1080, 0, 1080, 1920), 144, 144))),
            Rect(-1000, 200, 800, 1000)),
        "landscape_right_mixed": (Topology(Rect(0, -200, 4480, 1440),
            (Monitor("primary", Rect(0, 0, 1920, 1080), 120, 120, True),
             Monitor("right", Rect(1920, -200, 2560, 1440), 96, 96))),
            Rect(2100, 0, 1200, 900)),
    }


def trajectory(mode, viewport):
    """Generate matched synthetic physical points; idle rows model training only."""
    points, events = [], []
    for i in range(41):
        u = i / 40
        if mode == "navigation":
            x, y = .12+.72*u, .25+.35*np.sin(u*4)**2
        elif mode == "clicking":
            x, y = .48+.03*np.sin(u*12), .45+.02*np.cos(u*9)
        elif mode == "dragging":
            x, y = .15+.65*u, .3+.2*u
        else:
            x, y = .5, .5
        points.append((round(viewport.left+x*viewport.width),
                       round(viewport.top+y*viewport.height)))
        events.append("move" if mode != "idle" else None)
    if mode == "clicking":
        for i, e in ((5, "press"), (6, "release"), (18, "press"), (19, "release")):
            events[i] = e
    elif mode == "dragging":
        events[3], events[35] = "press", "release"
    return points, events


def pilot_results():
    results = []
    for layout, (topology, viewport) in layouts().items():
        for mode in ("navigation", "clicking", "dragging", "idle"):
            points, events = trajectory(mode, viewport)
            reference = extract([viewport.fraction(x, y) for x, y in points], events)
            cache = {}
            for policy in ("client", "primary", "virtual", "monitor"):
                try:
                    mapped = [experimental_coordinates(policy, topology, x, y,
                                                       client=viewport)[0] for x, y in points]
                except ValueError:
                    results.append(dict(layout=layout, mode=mode, policy=policy,
                                        status="outside_frame"))
                    continue
                key = tuple(mapped)
                if key not in cache:
                    cache[key] = extract(mapped, events)
                candidate = cache[key]
                changed = np.zeros(46, dtype=bool)
                nan_changes = np.zeros(46, dtype=bool)
                for start, a in reference.items():
                    b = candidate[start]
                    nan_changes |= np.isnan(a) != np.isnan(b)
                    finite = np.isfinite(a) & np.isfinite(b)
                    changed[finite] |= np.abs(a[finite]-b[finite]) > 1e-9
                results.append(dict(layout=layout, mode=mode, policy=policy, status="compared",
                                    windows=len(reference), changed=int((changed | nan_changes).sum()),
                                    nan_changes=int(nan_changes.sum())))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--details", action="store_true", help="Include Phase 2 feature pairs and RF importance")
    args = parser.parse_args()
    result = {"pilot": pilot_results()}
    if args.details:
        result["phase2_features"] = phase2_details()
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
