"""Optional adapter that reuses phase 03's synthetic tremor generator."""

from __future__ import annotations

from dataclasses import replace
import importlib
from pathlib import Path
import sys
from typing import Iterable

from .replay import ReplayObservation, ReplayTrajectory
from .types import MouseSample, ValidationError, _finite


def add_synthetic_tremor(
    samples: Iterable[MouseSample],
    *,
    frequency_hz: float,
    amplitude_px: float,
    phase_rad: float,
    seed: int,
) -> ReplayTrajectory:
    """Return a seeded trajectory with normal-to-path tremor added.

    This is a fixture utility, not a detector, live processing feature, or
    prediction source. It imports the phase 03 NumPy/pandas-based generator
    lazily so normal contract/replay use has no extra runtime dependency.
    """
    _finite("frequency_hz", frequency_hz)
    _finite("amplitude_px", amplitude_px)
    _finite("phase_rad", phase_rad)
    if frequency_hz <= 0:
        raise ValidationError("frequency_hz must be greater than zero.")
    if amplitude_px < 0:
        raise ValidationError("amplitude_px must be nonnegative.")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValidationError("seed must be an integer.")

    base = ReplayTrajectory(samples)
    points = tuple(frame.sample for frame in base.replay())
    try:
        import numpy as np
        from importlib.util import find_spec

        if find_spec("pandas") is None:
            raise ImportError("pandas is not installed")
        repository_root = str(Path(__file__).resolve().parents[3])
        inserted_root = repository_root not in sys.path
        if inserted_root:
            sys.path.insert(0, repository_root)
        try:
            generator = importlib.import_module(
                "03_SYNTHETIC_TREMOR_GENERATION.src.tremor_model"
            )
        finally:
            if inserted_root:
                sys.path.remove(repository_root)
    except (ImportError, ModuleNotFoundError, ValueError) as exc:
        raise RuntimeError(
            "Synthetic tremor fixtures require the repository's phase 03 "
            "generator plus its NumPy and pandas dependencies."
        ) from exc

    times = np.asarray([point.timestamp_s for point in points], dtype=float)
    dt = np.zeros(len(points), dtype=float)
    if len(points) > 1:
        dt[1:] = np.diff(times)
    local_time = times - times[0]
    x = np.asarray([point.x_px for point in points], dtype=float)
    y = np.asarray([point.y_px for point in points], dtype=float)
    normal_x, normal_y = generator._unit_normals(x, y, dt)
    rng = np.random.default_rng(seed)
    offset = generator.generate_tremor(
        dt, frequency_hz, amplitude_px, phase_rad, local_time, rng
    )
    tremored = tuple(
        ReplayObservation(
            sample=replace(
                point,
                x_px=point.x_px + float(offset[index] * normal_x[index]),
                y_px=point.y_px + float(offset[index] * normal_y[index]),
            ),
            intended_x_px=point.x_px,
            intended_y_px=point.y_px,
        )
        for index, point in enumerate(points)
    )
    return ReplayTrajectory(tremored)
