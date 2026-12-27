"""Replay portable synthetic mouse events through two Git revisions of the runtime.

No Windows hooks or cursor output are constructed.
"""
import argparse
import importlib
import json
from pathlib import Path
import subprocess
import sys
import threading
from time import perf_counter, sleep
import types

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"06_ADAPTIVE_KALMAN_FILTER/src"), str(ROOT/"07_DESKTOP_APPLICATION/src")]
from tremorshield_filter.windows_io.events import MouseIoEvent
from tremorshield_filter.windows_io.coordinates import CoordinateOutOfBoundsError
from tremorshield_desktop.runtime_factory import DesktopFilterPipeline, DEFAULT_FILTER_PARAMETERS

current = importlib.import_module("tremorshield_filter.windows_io.runtime")

def load_revision(revision):
    path = "06_ADAPTIVE_KALMAN_FILTER/src/tremorshield_filter/windows_io/runtime.py"
    source = subprocess.check_output(["git", "-c", f"safe.directory={ROOT.as_posix()}",
                                      "show", f"{revision}:{path}"], cwd=ROOT)
    name = "tremorshield_filter.windows_io._replay_baseline"
    module = types.ModuleType(name)
    module.__package__ = "tremorshield_filter.windows_io"
    sys.modules[name] = module
    exec(compile(source, path, "exec"), module.__dict__)
    return module

class Source:
    def start(self, callback): self.callback = callback
    def stop(self): pass
    def position_in_desktop(self, x, y): return 0 <= x < 1366 and 0 <= y < 768

class Output:
    def __init__(self):
        self.moves = []
        self.ready = threading.Condition()
    def move_to(self, x, y):
        if not (0 <= x < 1366 and 0 <= y < 768):
            raise CoordinateOutOfBoundsError("outside simulated display")
        with self.ready:
            self.moves.append((x, y))
            self.ready.notify_all()
    def move_filtered_to(self, x, y, raw_x, raw_y):
        if not self.position_in_bounds(raw_x, raw_y):
            raise CoordinateOutOfBoundsError("invalid raw")
        self.move_to(x, y)
    @staticmethod
    def position_in_bounds(x, y): return 0 <= x < 1366 and 0 <= y < 768
    def button_event(self, kind): pass

def cases():
    def line(dx, dy, n=30, dt=.008):
        return [(dt*i, 500+dx*i, 350+dy*i) for i in range(n)]
    return {
        "slow": line(2, 0), "rapid": line(12, 0, dt=.002),
        "vertical": line(0, -5), "diagonal": line(4, 3),
        "reversal": [(i*.008, 500+4*(i if i<15 else 30-i), 350) for i in range(30)],
        "stop_start": [(i*.02, 500+4*max(0, i-5) if i<15 else 540+3*(i-15), 350) for i in range(30)],
        "sub_ms": [(i*.0004, 500+2*i, 350) for i in range(30)],
        "repeated": [(i//2*.002, 500+2*i, 350) for i in range(30)],
        "invalid": [(i*.008, 1300+5*i, 760 if i<8 else 777 if i<15 else 760) for i in range(30)],
        "boundary": [(i*.008, 1335+3*i, 740+2*i) for i in range(30)],
    }

def replay(module, points):
    source, output = Source(), Output()
    pipeline = DesktopFilterPipeline("context_aware")
    runtime = module.MouseIoRuntime(source, output, pipeline, DEFAULT_FILTER_PARAMETERS,
                                     max_sample_age_s=1000, max_processing_s=10)
    runtime.start()
    runtime.enable()
    base = perf_counter()+.01
    rows = []
    try:
        for seq, (t, x, y) in enumerate(points, 1):
            before = len(output.moves)
            accepted = source.callback(MouseIoEvent(base+t, x, y, seq, "move"))
            if accepted:
                with output.ready:
                    output.ready.wait_for(lambda: len(output.moves)>before or not runtime.enabled, timeout=.01)
            held = accepted and runtime.enabled and len(output.moves) == before and bool(output.moves)
            state = pipeline._filter.filter.state
            rows.append({"seq": seq, "raw": [x, y], "time": t, "accepted": accepted,
                         "output": list(output.moves[-1]) if len(output.moves)>before or held else None,
                         "velocity": list(map(float, state[2:])) if state is not None else None,
                         "enabled": runtime.enabled})
            if not runtime.enabled:
                break
    finally:
        runtime.stop()
    return rows

def metrics(rows):
    prior = None
    wrong = 0
    distance = deviation = 0.
    count = 0
    for row in rows:
        if row["output"] is None:
            continue
        if prior:
            raw_delta = [row["raw"][k]-prior["raw"][k] for k in (0, 1)]
            out_delta = [row["output"][k]-prior["output"][k] for k in (0, 1)]
            wrong += sum(a*b < 0 for a, b in zip(raw_delta, out_delta)) > 0
            distance += sum(v*v for v in out_delta)**.5
        deviation += sum((row["output"][k]-row["raw"][k])**2 for k in (0, 1))**.5
        count += 1
        prior = row
    return {"outputs": count, "opposite_axis_steps": wrong, "path_px": round(distance, 2),
            "mean_raw_deviation_px": round(deviation/max(1,count), 2),
            "max_velocity_px_s": round(max((sum(v*v for v in r["velocity"])**.5
                for r in rows if r["velocity"]), default=0), 2),
            "enabled_at_end": rows[-1]["enabled"]}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline", default="b834a1c")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    baseline = load_revision(args.baseline)
    results = {}
    for name, points in cases().items():
        results[name] = {"baseline": metrics(replay(baseline, points)),
                         "current": metrics(replay(current, points))}
    print(json.dumps(results, indent=2) if args.json else json.dumps(results))

if __name__ == "__main__":
    main()
