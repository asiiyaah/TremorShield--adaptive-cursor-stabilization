"""Passive Windows diagnostic. Progress goes to stderr and JSON to stdout."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
from time import perf_counter, sleep
import warnings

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


def progress(message):
    print(message, file=sys.stderr, flush=True)


def observe(args):
    manager = (ModelManager(MODEL_DEPLOYMENT_CONFIG) if MODEL_DEPLOYMENT_CONFIG is not None
               else LocalRFManager())
    metrics = InferenceMetrics()
    result = dict(activity_seconds=0, queue_capacity=dict(raw=1024, feature=1, inference=1),
                  shutdown={}, errors=[], activity_labels_are_ground_truth=False)
    session = source = None
    started = None
    try:
        geometry = read_windows_geometry()
        if len(geometry.topology.monitors) != 1:
            raise RuntimeError("Experimental observation requires one monitor.")
        r = geometry.topology.virtual
        session = ExperimentalInference(manager,
            ViewportFrame(r.left, r.top, r.width, r.height, r.width, r.height), metrics=metrics)
        source = Win32MouseInputSource(hotkey_enabled=False)
        progress("Starting verification and loading.")
        session.start(allow_download=args.allow_download)
        deadline = perf_counter() + args.startup_timeout
        reported = set()
        while not session.inference.ready:
            state, _, error = session.snapshot()
            for name, (offset, duration) in metrics.snapshot()["stages"].items():
                if name not in reported:
                    progress(f"startup t={offset:.3f}s stage={name} duration={duration:.3f}s")
                    reported.add(name)
            if error or state.error:
                raise RuntimeError(error or state.error)
            if perf_counter() >= deadline:
                raise TimeoutError("Model startup timed out.")
            sleep(.05)
        result["ready_seconds"] = perf_counter() - metrics.started
        progress(f"Model ready after {result['ready_seconds']:.3f}s")
        source.start(session.offer)
        started = perf_counter()
        metrics.set_activity(started, args.seconds)
        phase = -1
        next_print = started
        next_probe = started
        next_geometry = started + 2
        while perf_counter() - started < args.seconds:
            now = perf_counter()
            current = min(3, int(4 * (now - started) / args.seconds))
            if args.guided and current != phase:
                phase = current
                progress("Activity: " + ("Navigation - move freely", "Clicking - click repeatedly",
                    "Dragging - hold and move, then release", "Idle - leave the mouse still")[phase])
            if now >= next_probe:
                session.poll_capture(source)
                next_probe = now + .2
            state, prediction, error = session.snapshot()
            if error or state.error or not source.input_alive:
                raise RuntimeError(error or state.error or "Mouse observer stopped.")
            activity = metrics.activity_at(now)
            origin = getattr(prediction, "source", "missing") if prediction else "unavailable"
            metrics.count(f"activity_{activity}_availability_{origin}")
            if now >= next_print:
                if prediction:
                    progress(f"t={now-started:.1f}s source={origin} label={prediction.label} "
                             f"seq={prediction.prediction_sequence} confidence={state.last_confidence} "
                             f"latency_s={state.last_latency_s}")
                else:
                    progress(f"t={now-started:.1f}s context unavailable")
                next_print = now + 1
            if now >= next_geometry:
                if read_windows_geometry() != geometry:
                    raise RuntimeError("Display geometry changed; restart observation.")
                next_geometry = now + 2
            sleep(.1)
    except KeyboardInterrupt:
        result["errors"].append("Observation interrupted.")
    except Exception as exc:
        result["errors"].append(f"{type(exc).__name__}: {exc}")
    finally:
        if started is not None:
            result["activity_seconds"] = round(perf_counter() - started, 3)
        if source is not None:
            try:
                source.stop()
                result["shutdown"]["hook"] = not source.input_alive
            except Exception as exc:
                result["shutdown"]["hook"] = False
                result["errors"].append(f"Hook shutdown: {exc}")
        if session is not None:
            session.stop(timeout_s=5)
            result["shutdown"].update(session.shutdown_status())
    result.update(metrics.snapshot())
    counts = result["counts"]
    availability = {}
    for activity in ("navigation", "clicking", "dragging", "idle", "unguided"):
        prefix = f"activity_{activity}_availability_"
        samples = {key[len(prefix):]: value for key, value in counts.items() if key.startswith(prefix)}
        if samples:
            total = sum(samples.values())
            availability[activity] = dict(samples=samples,
                available_fraction=(total - samples.get("unavailable", 0)) / total)
    result["activity_availability"] = availability
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--experimental-inference", action="store_true")
    parser.add_argument("--allow-download", action="store_true")
    parser.add_argument("--seconds", type=float, default=30)
    parser.add_argument("--startup-timeout", type=float, default=60)
    parser.add_argument("--guided", action="store_true")
    args = parser.parse_args()
    if not all(0 < v < float("inf") for v in (args.seconds, args.startup_timeout)):
        parser.error("Durations must be positive and finite.")
    with warnings.catch_warnings(record=True) as captured:
        warnings.simplefilter("always")
        result = observe(args)
    result["warnings"] = dict(Counter(f"{w.category.__name__}: {w.message}" for w in captured))
    print(json.dumps(result, indent=2, allow_nan=False), flush=True)
    return int(bool(result["errors"]) or any(not v for v in result["shutdown"].values()))


if __name__ == "__main__":
    sys.exit(main())
