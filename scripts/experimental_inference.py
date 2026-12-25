"""Passive, opt-in single-monitor live inference diagnostic."""
import argparse
import json
from pathlib import Path
import sys
from time import perf_counter, sleep

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "07_DESKTOP_APPLICATION/src"))
sys.path.insert(0, str(ROOT / "06_ADAPTIVE_KALMAN_FILTER/src"))

from tremorshield_desktop.services.coordinate_diagnostics import read_windows_geometry
from tremorshield_desktop.services.experimental_inference import ExperimentalInference
from tremorshield_desktop.services.inference_metrics import InferenceMetrics
from tremorshield_desktop.services.live_features import ViewportFrame
from tremorshield_desktop.services.model_config import MODEL_DEPLOYMENT_CONFIG
from tremorshield_desktop.services.model_manager import ModelManager
from tremorshield_desktop.services.local_model import LocalRFManager
from tremorshield_filter.windows_io.win32 import Win32MouseInputSource


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--experimental-inference", action="store_true")
    parser.add_argument("--allow-download", action="store_true")
    parser.add_argument("--seconds", type=float, default=30)
    parser.add_argument("--startup-timeout", type=float, default=60)
    parser.add_argument("--guided", action="store_true",
                        help="Announce four equal activity periods after readiness.")
    args = parser.parse_args()
    for value in (args.seconds, args.startup_timeout):
        if not 0 < value < float("inf"):
            parser.error("Durations must be positive and finite.")
    manager = (ModelManager(MODEL_DEPLOYMENT_CONFIG) if MODEL_DEPLOYMENT_CONFIG is not None
               else LocalRFManager())
    geometry = read_windows_geometry()
    if len(geometry.topology.monitors) != 1:
        parser.exit(1, "Experimental observation requires one monitor.\n")
    r = geometry.topology.virtual
    metrics = InferenceMetrics()
    session = ExperimentalInference(manager,
        ViewportFrame(r.left, r.top, r.width, r.height, r.width, r.height), metrics=metrics)
    source = Win32MouseInputSource(hotkey_enabled=False)
    started = None
    source_started = False
    exit_code = 0
    try:
        print("Starting verification and loading. Activity timer begins when ready.", flush=True)
        session.start(allow_download=args.allow_download)
        deadline = perf_counter() + args.startup_timeout
        previous = None
        reported_stages = set()
        while not session.inference.ready:
            state, _, error = session.snapshot()
            timing = metrics.snapshot()
            for name, (offset, duration) in timing["stages"].items():
                if name not in reported_stages:
                    print(f"startup t={offset:.3f}s stage={name} duration={duration:.3f}s", flush=True)
                    reported_stages.add(name)
            stages = timing["active_stages"]
            status = (state.state.value, tuple(stages))
            if status != previous:
                print(f"startup t={perf_counter() - metrics.started:.3f}s state={status[0]} stages={stages}", flush=True)
                previous = status
            if error or state.error:
                raise RuntimeError(error or state.error)
            if perf_counter() >= deadline:
                raise TimeoutError("Model startup timed out.")
            sleep(.05)
        print(f"Model ready after {perf_counter() - metrics.started:.3f}s", flush=True)
        source.start(session.offer)
        source_started = True
        started = perf_counter()
        end = started + args.seconds
        phase = -1
        last_sequence = None
        expired_sequence = None
        while perf_counter() < end:
            elapsed = perf_counter() - started
            if args.guided:
                current = min(3, int(4 * elapsed / args.seconds))
                if current != phase:
                    phase = current
                    print("Activity: " + (
                        "Navigation — move freely", "Clicking — click repeatedly",
                        "Dragging — hold a button and move, then release",
                        "Idle — leave the mouse still")[phase], flush=True)
            state, prediction, error = session.snapshot()
            if error or state.error or not source.input_alive:
                raise RuntimeError(error or state.error or "Mouse observer stopped.")
            if prediction is not None:
                last_sequence = prediction.prediction_sequence
                print(f"t={elapsed:.1f}s seq={last_sequence} label={prediction.label} "
                      f"confidence={state.last_confidence} latency_s={state.last_latency_s} "
                      f"age_s={perf_counter() - prediction.observed_at_s:.3f}", flush=True)
            elif last_sequence is not None and expired_sequence != last_sequence:
                expired_sequence = last_sequence
                metrics.count("observed_published_prediction_expiry")
                print(f"t={elapsed:.1f}s no fresh prediction", flush=True)
            if read_windows_geometry() != geometry:
                raise RuntimeError("Display geometry changed; restart observation.")
            sleep(min(1, max(0, end - perf_counter())))
    except KeyboardInterrupt:
        print("Observation interrupted.", flush=True)
    except (RuntimeError, TimeoutError, OSError) as exc:
        print(f"Diagnostic failed: {exc}", file=sys.stderr, flush=True)
        exit_code = 1
    finally:
        duration = 0 if started is None else perf_counter() - started
        if source_started:
            source.stop()
        if not session.stop():
            print("A worker is still stopping.", file=sys.stderr)
            exit_code = 1
        print(json.dumps(dict(activity_seconds=round(duration, 3),
                              queue_capacity=dict(raw=1024, feature=1, inference=1),
                              **metrics.snapshot()), indent=2), flush=True)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
