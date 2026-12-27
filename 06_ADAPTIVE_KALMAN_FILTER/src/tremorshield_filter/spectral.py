"""Offline, explicitly configured spectral descriptors for mouse trajectories.

These diagnostics describe coordinate energy in a caller-selected band. They
are not clinical tremor measurements and are not used by the filter hot path.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Optional, Sequence, Tuple

import numpy as np

from .types import MouseSample, ValidationError, _finite


@dataclass(frozen=True)
class SamplingDiagnostics:
    sample_count: int
    duration_s: Optional[float]
    median_interval_s: Optional[float]
    sample_rate_hz: Optional[float]
    maximum_relative_interval_deviation: Optional[float]
    nyquist_hz: Optional[float]
    frequency_resolution_hz: Optional[float]
    sufficiently_regular: bool


@dataclass(frozen=True)
class TremorBandDiagnostic:
    available: bool
    unavailable_reason: Optional[str]
    band_hz: Tuple[float, float]
    sampling: SamplingDiagnostics
    x_band_energy_px2: Optional[float] = None
    y_band_energy_px2: Optional[float] = None
    combined_band_energy_px2: Optional[float] = None
    detrending: str = "independent linear least-squares trend removed per coordinate"
    window: str = "Hann window; one-sided periodogram normalized by window power"


def sampling_diagnostics(
    samples: Sequence[MouseSample], *, regularity_tolerance: float = 0.05
) -> SamplingDiagnostics:
    """Describe monotonic sampling; relative deviation is max |dt-median|/median."""
    _finite("regularity_tolerance", regularity_tolerance)
    if regularity_tolerance < 0:
        raise ValidationError("regularity_tolerance must be nonnegative.")
    _validate_samples(samples)
    if len(samples) < 2:
        return SamplingDiagnostics(len(samples), None, None, None, None, None, None, False)
    times = np.asarray([sample.timestamp_s for sample in samples], dtype=float)
    intervals = np.diff(times)
    median_dt = float(np.median(intervals))
    duration = float(times[-1] - times[0])
    deviation = float(np.max(np.abs(intervals - median_dt)) / median_dt)
    rate = 1.0 / median_dt
    return SamplingDiagnostics(
        len(samples), duration, median_dt, rate, deviation, rate / 2.0,
        rate / len(samples),
        deviation <= regularity_tolerance,
    )


def analyze_tremor_band(
    samples: Sequence[MouseSample],
    *,
    band_hz: Tuple[float, float],
    regularity_tolerance: float = 0.05,
    min_samples: int = 64,
) -> TremorBandDiagnostic:
    """Estimate detrended x/y band energy for suitable, near-uniform samples.

    No frequency band is selected by default. The caller must supply a band
    appropriate to the experiment; the output has no clinical interpretation.
    Irregular data is marked unavailable instead of silently resampled.
    """
    if not isinstance(band_hz, tuple) or len(band_hz) != 2:
        raise ValidationError("band_hz must be a (low, high) tuple.")
    low, high = band_hz
    _finite("band low frequency", low)
    _finite("band high frequency", high)
    if low <= 0 or high <= low:
        raise ValidationError("band_hz must satisfy 0 < low < high.")
    if isinstance(min_samples, bool) or not isinstance(min_samples, int) or min_samples < 8:
        raise ValidationError("min_samples must be an integer of at least 8.")
    diagnostics = sampling_diagnostics(samples, regularity_tolerance=regularity_tolerance)

    def unavailable(reason: str) -> TremorBandDiagnostic:
        return TremorBandDiagnostic(False, reason, band_hz, diagnostics)

    if len(samples) < min_samples:
        return unavailable("insufficient_samples")
    if not diagnostics.sufficiently_regular:
        return unavailable("irregular_sampling")
    assert diagnostics.nyquist_hz is not None and diagnostics.frequency_resolution_hz is not None
    if high > diagnostics.nyquist_hz:
        return unavailable("band_exceeds_nyquist")
    resolution = diagnostics.frequency_resolution_hz
    if high - low < resolution:
        return unavailable("band_narrower_than_frequency_resolution")

    times = np.asarray([sample.timestamp_s for sample in samples], dtype=float)
    values = np.asarray([[sample.x_px for sample in samples], [sample.y_px for sample in samples]], dtype=float)
    centered_t = times - times.mean()
    design = np.column_stack((centered_t, np.ones_like(centered_t)))
    detrended = values - (np.linalg.lstsq(design, values.T, rcond=None)[0].T @ design.T)
    window = np.hanning(len(samples))
    window_power = float(np.sum(window * window))
    if window_power <= 0 or not math.isfinite(window_power):
        return unavailable("invalid_window")
    spectra = np.fft.rfft(detrended * window[None, :], axis=1)
    psd = (np.abs(spectra) ** 2) / (diagnostics.sample_rate_hz * window_power)
    if len(samples) % 2 == 0:
        psd[:, 1:-1] *= 2.0
    else:
        psd[:, 1:] *= 2.0
    frequencies = np.fft.rfftfreq(len(samples), d=diagnostics.median_interval_s)
    selected = (frequencies >= low) & (frequencies <= high)
    if not np.any(selected):
        return unavailable("band_contains_no_frequency_bins")
    energies = np.sum(psd[:, selected], axis=1) * resolution
    x_energy, y_energy = float(energies[0]), float(energies[1])
    return TremorBandDiagnostic(
        True, None, band_hz, diagnostics,
        x_energy, y_energy, x_energy + y_energy,
    )


def _validate_samples(samples: Sequence[MouseSample]) -> None:
    if isinstance(samples, (str, bytes)):
        raise ValidationError("samples must be a sequence of MouseSample records.")
    previous = None
    for sample in samples:
        if not isinstance(sample, MouseSample):
            raise ValidationError("samples must contain only MouseSample records.")
        if previous is not None:
            if sample.timestamp_s <= previous.timestamp_s:
                raise ValidationError("sample timestamps must increase strictly.")
            if sample.sequence <= previous.sequence:
                raise ValidationError("sample sequence numbers must increase strictly.")
        previous = sample
