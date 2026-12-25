"""Passive Windows mouse/geometry diagnostic. Never creates cursor output."""
import argparse
from dataclasses import asdict
import json
import math
from pathlib import Path
from queue import Empty, Full, Queue
import sys
from threading import Lock
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "07_DESKTOP_APPLICATION/src"))
sys.path.insert(0, str(ROOT / "06_ADAPTIVE_KALMAN_FILTER/src"))
from tremorshield_desktop.services.coordinate_diagnostics import (
    ClickObserver, read_windows_geometry, experimental_coordinates,
)
from tremorshield_desktop.services.live_features import LiveFeatureBuffer, ViewportFrame
from tremorshield_desktop.services.ml_contract import FEATURE_COLUMNS_V1
from tremorshield_filter.windows_io.win32 import Win32MouseInputSource


def poll_event(pending, clock=perf_counter):
    """Snapshot the same monotonic clock after the potentially blocking read."""
    try:
        generation, event = pending.get(timeout=0.05)
    except Empty:
        generation, event = None, None
    return generation, event, clock()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=float, default=30)
    parser.add_argument("--events", action="store_true", help="Print raw coordinates and transitions")
    parser.add_argument("--vectors", action="store_true", help="Print experimental feature vectors")
    parser.add_argument("--mapping", choices=("virtual", "monitor", "primary"))
    args = parser.parse_args()
    if not math.isfinite(args.seconds) or args.seconds <= 0:
        parser.error("--seconds must be finite and positive")
    if args.vectors and not args.mapping:
        parser.error("--vectors requires an explicit experimental --mapping")
    try:
        geometry = read_windows_geometry()
        source = Win32MouseInputSource(hotkey_enabled=False)
    except OSError as exc:
        parser.exit(1, f"Native diagnostics unavailable: {exc}\n")

    pending, lock = Queue(maxsize=2048), Lock()
    state = {"generation": 0, "dropped": 0}

    def observe(event):
        if not event.injected:
            with lock:
                try:
                    pending.put_nowait((state["generation"], event))
                except Full:
                    state["generation"] += 1
                    state["dropped"] += 1
        return False

    def show_geometry():
        print(json.dumps({"geometry": asdict(geometry),
            "hook_pm_v2": source.dpi_awareness_applied,
            "dpi_note": "DPI from temporary invisible PMv2 windows"}), flush=True)

    detector = ClickObserver(geometry.double_click_ms, geometry.double_click_width,
                             geometry.double_click_height)
    buffer, frame_key = None, None
    generation = 0
    count = doubles = vectors = 0
    last_event_s, last_buttons = None, []
    start = last_report = last_geometry = perf_counter()
    try:
        source.start(observe)
        show_geometry()
        while perf_counter() - start < args.seconds:
            now = perf_counter()
            if now - last_geometry >= 2:
                refreshed = read_windows_geometry()
                last_geometry = now
                if refreshed != geometry:
                    geometry = refreshed
                    detector = ClickObserver(geometry.double_click_ms, geometry.double_click_width,
                                             geometry.double_click_height)
                    buffer, frame_key = None, None
                    with lock:
                        state["generation"] += 1
                    show_geometry()
            current, event, now = poll_event(pending)
            with lock:
                latest_generation = state["generation"]
                dropped = state["dropped"]
            if current is not None and current == latest_generation:
                if current != generation:
                    detector.reset()
                    buffer, frame_key = None, None
                    generation = current
                double = detector.observe(event)
                count += 1
                doubles += int(double)
                last_event_s = event.timestamp_s
                last_buttons = sorted(event.buttons)
                if args.events:
                    record = {"event": event.kind, "x": event.x_px, "y": event.y_px,
                        "timestamp_s": event.timestamp_s, "sequence": event.sequence,
                        "buttons": last_buttons, "candidate_double": double}
                    if args.mapping:
                        try:
                            xy, key = experimental_coordinates(args.mapping, geometry.topology,
                                                               event.x_px, event.y_px)
                            record["experimental_fraction"] = xy
                            record["frame"] = key
                        except ValueError:
                            record["experimental_fraction"] = None
                    print(json.dumps(record), flush=True)
                if args.vectors:
                    try:
                        _, key = experimental_coordinates(args.mapping, geometry.topology,
                                                          event.x_px, event.y_px)
                        if key != frame_key:
                            r = (geometry.topology.virtual if args.mapping == "virtual" else
                                 geometry.topology.monitor_at(event.x_px, event.y_px).bounds)
                            buffer = LiveFeatureBuffer(ViewportFrame(r.left, r.top, r.width, r.height,
                                r.width, r.height), browser_double_click=False)
                            frame_key = key
                        for window in buffer.push(event):
                            vectors += 1
                            values = [v if math.isfinite(v) else None for v in window.vector.values]
                            print(json.dumps({"experimental_mapping": args.mapping, "end_s": window.end_s,
                                "names": FEATURE_COLUMNS_V1, "values": values}), flush=True)
                    except ValueError:
                        buffer, frame_key = None, None
            if now - last_report >= 1:
                print(json.dumps({"elapsed_s": round(now-start, 2), "events": count,
                    "candidate_double_clicks": doubles, "vectors": vectors,
                    "dropped": dropped, "quiet": current is None,
                    "seconds_since_last_event": None if last_event_s is None else round(now-last_event_s, 3),
                    "buttons_last_seen": last_buttons}), flush=True)
                last_report = now
            if not source.input_alive:
                raise RuntimeError("Native hook stopped unexpectedly.")
    except KeyboardInterrupt:
        pass
    finally:
        source.stop()


if __name__ == "__main__":
    main()
