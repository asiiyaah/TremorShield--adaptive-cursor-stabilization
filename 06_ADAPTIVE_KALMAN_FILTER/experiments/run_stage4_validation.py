"""Generate the reproducible Stage 4 synthetic validation bundle."""

from __future__ import annotations

import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys

FILTER_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FILTER_ROOT / "src"))

from tremorshield_filter.experiments import build_reference_scenarios, default_stage2_parameters  # noqa: E402
from tremorshield_filter.replay import ReplayObservation, ReplayTrajectory  # noqa: E402
from tremorshield_filter.spectral import analyze_tremor_band  # noqa: E402
from tremorshield_filter.stage3_comparison import compare_stage3_trajectory  # noqa: E402
from tremorshield_filter.stage3_experiments import (
    _aggregate_reports,
    run_stage3_suite,
    stage3_results_payload,
)  # noqa: E402
from tremorshield_filter.types import InteractionContext, MouseSample  # noqa: E402


def _curved_path():
    """Deterministic synthetic arc fixture with separately stored intended path."""
    import math

    observations = []
    for index in range(121):
        time_s = index / 60.0
        angle = index * math.pi / 120.0
        intended_x = 100.0 + 80.0 * math.cos(angle)
        intended_y = 100.0 + 80.0 * math.sin(angle)
        # Keep this curved-path case noise-free; a separate seeded tremor case
        # exercises observation perturbation.
        sample = MouseSample(time_s, intended_x, intended_y, index)
        observations.append(ReplayObservation(sample, intended_x, intended_y))
    return ReplayTrajectory(observations, max_gap_s=0.20)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=FILTER_ROOT / "experiments" / "results" / "stage4_validation.json",
    )
    parser.add_argument("--seed", type=int, default=2027)
    args = parser.parse_args()

    reports = run_stage3_suite(seed=args.seed)
    payload = stage3_results_payload(reports, seed=args.seed)
    curved_report = compare_stage3_trajectory(
        _curved_path(),
        default_stage2_parameters(),
        contexts=(InteractionContext("navigation", "simulated", 0.0, 5.0),),
        scenario="curved_motion",
        trajectory_source="synthetic",
    )
    reports["curved_motion"] = curved_report
    payload["aggregate"] = _aggregate_reports(reports)
    payload["scenarios"]["curved_motion"] = curved_report.to_dict()
    tremor_trajectory = build_reference_scenarios(args.seed)["synthetic_tremor"]
    spectral_report = compare_stage3_trajectory(
        tremor_trajectory,
        default_stage2_parameters(),
        scenario="synthetic_tremor_spectral_residual",
        trajectory_source="synthetic",
        spectral_band_hz=(5.0, 7.0),
        spectral_min_samples=60,
    )
    input_diagnostic = analyze_tremor_band(
        tuple(frame.sample for frame in tremor_trajectory.replay()),
        band_hz=(5.0, 7.0),
        min_samples=60,
    )
    payload["stage4_validation"] = {
        "methodology": "five independent methods receive identical immutable replay frames, timestamps and resets; Stage 4 adds a seeded curved path to the 18 Stage 3 fixtures",
        "synthetic_fixture": {
            "seed": args.seed,
            "scenario": "synthetic_tremor",
            "frequency_hz": 6.0,
            "amplitude_px": 2.0,
            "spectral_band_hz": [5.0, 7.0],
            "band_note": "fixture-specific measurement band surrounding the generated 6 Hz component; not clinically selected",
            "observed_input_spectral_diagnostic": asdict(input_diagnostic),
            "output_minus_intended_spectral_diagnostics_by_method": spectral_report.spectral_residual_diagnostics,
        },
        "recorded_dataset_status": {
            "status": "BLOCKED",
            "reason": "No approved, consented recorded trajectory dataset is present in this repository workspace.",
            "infrastructure": "provenance-validated CSV replay and comparison runner implemented; no participant data created or bundled",
        },
        "interaction_confidence_score": {
            "status": "DEFERRED_UNAVAILABLE",
            "value": None,
            "reason": (
                "No validated target construct, labeled reference outcome, or independent calibration data exists. "
                "A numeric combination/weighting would be arbitrary."
            ),
            "required_before_calibration": [
                "define whether the score represents motion-estimate quality, interaction certainty, or user benefit",
                "collect consented and independently annotated reference outcomes",
                "pre-register candidate features and fit/calibrate only on training participants/sessions",
                "evaluate calibration and subgroup/session generalization on held-out participants/sessions",
            ],
            "classifier_confidence": "separate future field; never substituted for this score",
        },
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Wrote {len(reports)} scenario reports to {args.output.resolve()}")


if __name__ == "__main__":
    main()
