"""Add synthetic tremor while keeping normalized cursor positions in bounds."""

import numpy as np
import pandas as pd

from .tremor_model import generate_tremor, _unit_normals


BOUNDARY_METHOD = "radial_scale_to_normalized_bounds"


def _constrain_displacement_to_unit_square(
    ground_truth_x: np.ndarray,
    ground_truth_y: np.ndarray,
    offset_x: np.ndarray,
    offset_y: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Scale a 2D perturbation by one factor so it stays inside [0, 1]^2.

    A common scalar preserves perturbation direction. Unlike reflection, this
    does not reverse tremor at an edge; unlike per-axis clipping, it does not
    change perturbation direction. Only displacement that would cross a
    boundary is attenuated.
    """
    x = np.asarray(ground_truth_x, dtype=float)
    y = np.asarray(ground_truth_y, dtype=float)
    dx = np.asarray(offset_x, dtype=float)
    dy = np.asarray(offset_y, dtype=float)
    if not (x.shape == y.shape == dx.shape == dy.shape):
        raise ValueError("Coordinates and offsets must have matching shapes.")
    if not all(np.isfinite(value).all() for value in (x, y, dx, dy)):
        raise ValueError("Coordinates and tremor offsets must be finite.")
    if np.any((x < 0.0) | (x > 1.0) | (y < 0.0) | (y > 1.0)):
        raise ValueError("Ground-truth normalized coordinates must be within [0, 1].")

    scale = np.ones(x.shape, dtype=float)
    positive_x = dx > 0.0
    negative_x = dx < 0.0
    positive_y = dy > 0.0
    negative_y = dy < 0.0
    scale[positive_x] = np.minimum(scale[positive_x], (1.0 - x[positive_x]) / dx[positive_x])
    scale[negative_x] = np.minimum(scale[negative_x], x[negative_x] / -dx[negative_x])
    scale[positive_y] = np.minimum(scale[positive_y], (1.0 - y[positive_y]) / dy[positive_y])
    scale[negative_y] = np.minimum(scale[negative_y], y[negative_y] / -dy[negative_y])
    scale = np.clip(scale, 0.0, 1.0)
    return x + scale * dx, y + scale * dy, scale


def _peak_frequency_hz(times: np.ndarray, signal: np.ndarray) -> float | None:
    """Estimate a trial signal's dominant 2–12 Hz peak for before/after checks."""
    times = np.asarray(times, dtype=float)
    signal = np.asarray(signal, dtype=float)
    finite = np.isfinite(times) & np.isfinite(signal)
    times, signal = times[finite], signal[finite]
    if len(times) < 16:
        return None
    order = np.argsort(times, kind="stable")
    times, signal = times[order], signal[order]
    unique_times, inverse = np.unique(times, return_inverse=True)
    if len(unique_times) < 16:
        return None
    signal = np.bincount(inverse, weights=signal) / np.bincount(inverse)
    times = unique_times
    intervals = np.diff(times)
    intervals = intervals[intervals > 0.0]
    if not len(intervals) or times[-1] - times[0] < 0.5:
        return None
    sample_rate = 1.0 / float(np.median(intervals))
    if sample_rate < 4.0:
        return None
    uniform_times = np.arange(times[0], times[-1], 1.0 / sample_rate)
    if len(uniform_times) < 16:
        return None
    uniform_signal = np.interp(uniform_times, times, signal)
    window = np.hanning(len(uniform_signal))
    spectrum = np.abs(np.fft.rfft((uniform_signal - uniform_signal.mean()) * window)) ** 2
    frequencies = np.fft.rfftfreq(len(uniform_signal), d=1.0 / sample_rate)
    band = (frequencies >= 2.0) & (frequencies <= min(12.0, sample_rate / 2.0))
    if not band.any():
        return None
    return float(frequencies[band][np.argmax(spectrum[band])])


def inject_tremor_into_trial(
    trial_df: pd.DataFrame,
    freq,
    amplitude_px,
    phase,
    rng: np.random.Generator,
    tremor_status: int,
) -> pd.DataFrame:
    trial_df = trial_df.sort_values("elapsed_sec").reset_index(drop=True)

    gt_x_norm = trial_df["x_normalized"].to_numpy(dtype=float)
    gt_y_norm = trial_df["y_normalized"].to_numpy(dtype=float)
    width = trial_df["screen_width"].to_numpy(dtype=float)
    height = trial_df["screen_height"].to_numpy(dtype=float)
    if (
        not np.isfinite(width).all()
        or not np.isfinite(height).all()
        or np.any(width <= 0)
        or np.any(height <= 0)
    ):
        raise ValueError("screen_width and screen_height must be finite and positive.")
    if not np.isfinite(gt_x_norm).all() or not np.isfinite(gt_y_norm).all():
        raise ValueError("Ground-truth normalized coordinates must be finite.")
    if np.any((gt_x_norm < 0.0) | (gt_x_norm > 1.0) | (gt_y_norm < 0.0) | (gt_y_norm > 1.0)):
        raise ValueError("Ground-truth normalized coordinates must be within [0, 1].")

    gt_x_px = gt_x_norm * width
    gt_y_px = gt_y_norm * height
    obs_x_norm = gt_x_norm.copy()
    obs_y_norm = gt_y_norm.copy()

    trial_df["ground_truth_x"] = gt_x_norm
    trial_df["ground_truth_y"] = gt_y_norm
    trial_df["tremor_status"] = tremor_status

    boundary_metrics = {
        "boundary_method": BOUNDARY_METHOD,
        "boundary_rows_checked": 0,
        "boundary_adjusted_rows": 0,
        "boundary_minimum_scale_factor": 1.0,
        "boundary_mean_scale_factor": 1.0,
        "boundary_max_displacement_removed_px": 0.0,
        "requested_rms_amplitude_px": None,
        "realized_rms_amplitude_px": None,
        "rms_amplitude_retention": None,
        "requested_peak_frequency_hz": None,
        "realized_peak_frequency_hz": None,
    }

    if tremor_status == 1:
        dt = trial_df["dt"].fillna(0.0).to_numpy(dtype=float)
        local_time = trial_df["elapsed_sec"].to_numpy(dtype=float)
        nx, ny = _unit_normals(gt_x_px, gt_y_px, dt)
        requested_signal_px = generate_tremor(dt, freq, amplitude_px, phase, local_time, rng)

        event_mask = trial_df["event"].isin(["move", "press", "release", "double_click"]).to_numpy()
        requested_dx_norm = requested_signal_px[event_mask] * nx[event_mask] / width[event_mask]
        requested_dy_norm = requested_signal_px[event_mask] * ny[event_mask] / height[event_mask]
        bounded_x, bounded_y, scale = _constrain_displacement_to_unit_square(
            gt_x_norm[event_mask], gt_y_norm[event_mask],
            requested_dx_norm, requested_dy_norm,
        )
        obs_x_norm[event_mask] = bounded_x
        obs_y_norm[event_mask] = bounded_y
        realized_signal_px = requested_signal_px[event_mask] * scale

        selected_move_mask = trial_df["event"].eq("move").to_numpy()[event_mask]
        requested_move = requested_signal_px[event_mask][selected_move_mask]
        realized_move = realized_signal_px[selected_move_mask]
        move_times = local_time[event_mask][selected_move_mask]
        requested_rms = float(np.sqrt(np.mean(requested_move ** 2))) if len(requested_move) else 0.0
        realized_rms = float(np.sqrt(np.mean(realized_move ** 2))) if len(realized_move) else 0.0
        boundary_metrics.update({
            "boundary_rows_checked": int(event_mask.sum()),
            "boundary_adjusted_rows": int(np.count_nonzero(scale < 1.0 - 1e-12)),
            "boundary_minimum_scale_factor": float(scale.min()) if len(scale) else 1.0,
            "boundary_mean_scale_factor": float(scale.mean()) if len(scale) else 1.0,
            "boundary_max_displacement_removed_px": (
                float(np.max(np.abs(requested_signal_px[event_mask] - realized_signal_px))) if len(scale) else 0.0
            ),
            "requested_rms_amplitude_px": requested_rms,
            "realized_rms_amplitude_px": realized_rms,
            "rms_amplitude_retention": realized_rms / requested_rms if requested_rms > 0.0 else 1.0,
            "requested_peak_frequency_hz": _peak_frequency_hz(move_times, requested_move),
            "realized_peak_frequency_hz": _peak_frequency_hz(move_times, realized_move),
        })
        trial_df["tremor_frequency_hz"] = freq
        trial_df["tremor_amplitude_px"] = amplitude_px
        trial_df["tremor_phase_rad"] = phase
    else:
        trial_df["tremor_frequency_hz"] = np.nan
        trial_df["tremor_amplitude_px"] = np.nan
        trial_df["tremor_phase_rad"] = np.nan

    trial_df["observed_x"] = obs_x_norm
    trial_df["observed_y"] = obs_y_norm
    trial_df.attrs["boundary_handling_metrics"] = boundary_metrics
    return trial_df
