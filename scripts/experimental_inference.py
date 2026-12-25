"""Passive, opt-in single-monitor ML observation. Never starts cursor stabilization."""
import argparse
from pathlib import Path
import sys
from time import perf_counter, sleep

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "07_DESKTOP_APPLICATION/src"))
sys.path.insert(0, str(ROOT / "06_ADAPTIVE_KALMAN_FILTER/src"))

from tremorshield_desktop.services.coordinate_diagnostics import read_windows_geometry
from tremorshield_desktop.services.experimental_inference import ExperimentalInference
from tremorshield_desktop.services.live_features import ViewportFrame
from tremorshield_desktop.services.model_config import MODEL_DEPLOYMENT_CONFIG
from tremorshield_desktop.services.model_manager import ModelManager
from tremorshield_desktop.services.local_model import LocalRFManager
from tremorshield_filter.windows_io.win32 import Win32MouseInputSource


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--experimental-inference", action="store_true",
                        help="Explicit observation mode (also implied by running this script).")
    parser.add_argument("--allow-download", action="store_true")
    parser.add_argument("--seconds", type=float, default=30)
    args = parser.parse_args()
    if not 0 < args.seconds < float("inf"):
        parser.error("--seconds must be positive and finite")
    manager = (ModelManager(MODEL_DEPLOYMENT_CONFIG) if MODEL_DEPLOYMENT_CONFIG is not None
               else LocalRFManager())
    geometry = read_windows_geometry()
    if len(geometry.topology.monitors) != 1:
        parser.exit(1, "Experimental observation requires one monitor.\n")
    r = geometry.topology.virtual
    session = ExperimentalInference(manager,
        ViewportFrame(r.left, r.top, r.width, r.height, r.width, r.height))
    source = Win32MouseInputSource(hotkey_enabled=False)
    try:
        session.start(allow_download=args.allow_download)
        source.start(session.offer)
        end = perf_counter() + args.seconds
        while perf_counter() < end and source.input_alive:
            state, prediction, error = session.snapshot()
            print(f"state={state.state.value} label={None if prediction is None else prediction.label} "
                  f"confidence={None if prediction is None else state.last_confidence} latency_s={state.last_latency_s} "
                  f"prediction_age_s={None if prediction is None else round(perf_counter() - prediction.observed_at_s, 3)} "
                  f"invalid={state.invalid_windows} rejected_windows={session.features.buffer.rejected_windows} expired={state.expired_windows} "
                  f"failures={state.inference_failures} dropped={state.dropped_feature_count} "
                  f"error={error or state.error}", flush=True)
            if error or state.error:
                break
            if read_windows_geometry() != geometry:
                print("Display geometry changed; stopping observation.")
                break
            sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        source.stop()
        if not session.stop():
            print("A worker is still stopping.", file=sys.stderr)


if __name__ == "__main__":
    main()
