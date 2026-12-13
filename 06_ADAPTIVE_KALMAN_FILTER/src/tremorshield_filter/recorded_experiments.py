"""Reproducible five-path evaluation for an explicitly consented recording."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

from .experiments import default_stage2_parameters
from .personalization import PersonalizedParameters
from .recorded import RecordedTrajectory
from .stage3_comparison import compare_stage3_trajectory
from .types import FilterParameters, InteractionContext, ValidationError


def compare_recorded_trajectory(
    dataset: RecordedTrajectory,
    *,
    parameters: FilterParameters | None = None,
    contexts: Iterable[InteractionContext] = (),
    max_lag_s: float = 0.5,
    settling_tolerance_px: float = 2.0,
    personalized_parameters: PersonalizedParameters | None = None,
) -> dict:
    if not isinstance(dataset, RecordedTrajectory):
        raise ValidationError("dataset must be a provenance-validated RecordedTrajectory.")
    params = parameters or default_stage2_parameters()
    if personalized_parameters is not None and not isinstance(personalized_parameters, PersonalizedParameters):
        raise ValidationError("personalized_parameters must be PersonalizedParameters or None.")
    context_rows = tuple(contexts)
    report = compare_stage3_trajectory(
        dataset.trajectory,
        params,
        contexts=context_rows,
        scenario=dataset.provenance.dataset_id,
        trajectory_source="recorded",
        max_lag_s=max_lag_s,
        settling_tolerance_px=settling_tolerance_px,
        personalized_parameters=personalized_parameters,
    )
    return {
        "schema_version": 1,
        "dataset": dataset.to_dict(),
        "replay_configuration": {
            "filter_parameters": {
                "process_noise_px2_per_s3": params.process_noise,
                "measurement_noise_px2": params.measurement_noise_px2,
                "ema_alpha_at_reference_interval": params.ema_alpha,
                "min_dt_s": params.min_dt_s,
                "max_dt_s": params.max_dt_s,
                "ema_reference_dt_s": 1.0 / 60.0,
            },
            "max_lag_s": max_lag_s,
            "settling_tolerance_px": settling_tolerance_px,
            "personalized_parameters": None if personalized_parameters is None else {
                name: getattr(personalized_parameters, name)
                for name in PersonalizedParameters.__dataclass_fields__
            },
            "context_script": [
                {
                    "label": item.label,
                    "source": item.source,
                    "observed_at_s": item.observed_at_s,
                    "valid_until_s": item.valid_until_s,
                }
                for item in context_rows
            ],
            "note": "Labels in context_script are supplied experiment inputs, not ML predictions.",
        },
        "report": report.to_dict(),
    }


def write_recorded_comparison(path: str | Path, result: dict) -> None:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
