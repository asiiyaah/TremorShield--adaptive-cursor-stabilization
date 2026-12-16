

from pathlib import Path
from typing import Dict, List, Tuple
from datetime import datetime, timezone
from time import perf_counter
import hashlib
import json
import subprocess

import numpy as np
import pandas as pd

try:
    from .schema import load_ml_schema
except ImportError:  # Script execution: python 05_ML_MODELS/common/windowing.py
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from schema import load_ml_schema

try:
    from .feature_extraction import extract_prepared_feature_window
except ImportError:  # Script execution or direct common/ import
    from feature_extraction import extract_prepared_feature_window


# CONFIGURATION


_ML_SCHEMA = load_ml_schema()
WINDOW_SIZE_SEC = _ML_SCHEMA.windowing["window_ms"] / 1000
STRIDE_SEC = _ML_SCHEMA.windowing["stride_ms"] / 1000
MIN_EVENTS = _ML_SCHEMA.windowing["min_events"]
MIN_WINDOW_DURATION_SEC = _ML_SCHEMA.windowing["min_duration_ms"] / 1000

TRIAL_KEYS = [
    "participant_id",
    "session_id",
    "trial_id",
]


TASK_TO_FINAL_LABEL = _ML_SCHEMA.task_mapping
FINAL_LABELS = list(_ML_SCHEMA.class_labels)

# REQUIRED SOURCE COLUMNS

REQUIRED_COLUMNS = [
    "participant_id",
    "session_id",
    "trial_id",
    "task",
    "timestamp",
    "event",
]


# OBSERVED FEATURE COLUMNS

OBSERVED_KINEMATIC_COLUMNS = [
    "dx_observed",
    "dy_observed",
    "vx_observed",
    "vy_observed",
    "velocity_observed",
    "acceleration_observed",
    "direction_change_observed",
]


# TIMESTAMP HANDLING

def add_elapsed_seconds(
    trial_df: pd.DataFrame,
    timestamp_unit: str,
) -> pd.DataFrame:
    """
    Create elapsed_sec relative to the beginning of one trial.

    The caller must declare whether source timestamps are seconds
    or milliseconds. The unit is never inferred from sample intervals.
    """

    if timestamp_unit not in {"seconds", "milliseconds"}:
        raise ValueError(
            "timestamp_unit must be 'seconds' or 'milliseconds'."
        )

    df = trial_df.copy()

    timestamp = pd.to_numeric(
        df["timestamp"],
        errors="coerce",
    )

    if timestamp.isna().any() or not np.isfinite(timestamp.to_numpy(dtype=float)).all():
        raise ValueError(
            "Timestamp column must contain only finite numeric values."
        )

    df["_timestamp_numeric"] = timestamp

    df = df.sort_values(
        "_timestamp_numeric",
        kind="mergesort",
    ).copy()

    t = df["_timestamp_numeric"].to_numpy(
        dtype=float
    )

    scale = 1000.0 if timestamp_unit == "milliseconds" else 1.0

    df["elapsed_sec"] = (
        df["_timestamp_numeric"]
        - df["_timestamp_numeric"].iloc[0]
    ) / scale

    df = df.drop(
        columns=["_timestamp_numeric"]
    )

    return df


# SAFE NUMERIC HELPERS

def numeric_array(
    df: pd.DataFrame,
    column: str,
) -> np.ndarray:

    if column not in df.columns:
        return np.array([], dtype=float)

    values = pd.to_numeric(
        df[column],
        errors="coerce",
    ).to_numpy(dtype=float)

    return values[np.isfinite(values)]


def safe_mean(values):
    if len(values) == 0:
        return np.nan
    return float(np.mean(values))


def safe_std(values):
    if len(values) == 0:
        return np.nan
    return float(np.std(values))


def safe_median(values):
    if len(values) == 0:
        return np.nan
    return float(np.median(values))


def safe_percentile(values, percentile):
    if len(values) == 0:
        return np.nan
    return float(
        np.percentile(values, percentile)
    )


def safe_min(values):
    if len(values) == 0:
        return np.nan
    return float(np.min(values))


def safe_max(values):
    if len(values) == 0:
        return np.nan
    return float(np.max(values))


# BUTTON STATE (computed on the whole trial, before windowing)

MAX_TIME_SEC = 5.0   # cap for "never pressed/released yet"


def add_button_state_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Rebuild the button state from press/release events.
    Restarts at 0 for each trial and looks only backward in time.
    Expects df sorted by time with an 'elapsed_sec' column.
    """

    if "event" not in df.columns:
        df["button_down"] = 0.0
        df["time_since_press"] = MAX_TIME_SEC
        df["time_since_release"] = MAX_TIME_SEC
        df["hold_duration"] = 0.0
        return df

    ev = df["event"].astype(str).str.lower().to_numpy()
    t = df["elapsed_sec"].to_numpy(dtype=float)
    n = len(df)

    held = np.zeros(n)
    since_press = np.full(n, MAX_TIME_SEC)
    since_release = np.full(n, MAX_TIME_SEC)

    cur = 0
    last_press = None
    last_release = None

    for i in range(n):
        if ev[i] == "press":
            cur = 1
            last_press = t[i]
        elif ev[i] == "release":
            cur = 0
            last_release = t[i]

        held[i] = cur

        if last_press is not None:
            since_press[i] = min(t[i] - last_press, MAX_TIME_SEC)
        if last_release is not None:
            since_release[i] = min(t[i] - last_release, MAX_TIME_SEC)

    df["button_down"] = held
    df["time_since_press"] = since_press
    df["time_since_release"] = since_release
    df["hold_duration"] = np.where(held == 1, since_press, 0.0)

    return df

# WINDOW CREATION

def _prepare_trial_for_windowing(
    trial_df: pd.DataFrame,
    timestamp_unit: str,
    time_column: str = "timestamp",
) -> pd.DataFrame:
    """Sort once, compute elapsed time, and derive causal button state."""
    if trial_df.empty:
        return trial_df.copy()
    if time_column == "elapsed_sec":
        df = trial_df.copy()
        elapsed = pd.to_numeric(df["elapsed_sec"], errors="coerce")
        if elapsed.isna().any() or not np.isfinite(elapsed.to_numpy(dtype=float)).all():
            raise ValueError("elapsed_sec must contain only finite numeric values.")
        df["elapsed_sec"] = elapsed
        df = df.sort_values("elapsed_sec", kind="mergesort")
        df = df.reset_index(drop=False).rename(columns={"index": "_original_row_index"})
        return add_button_state_features(df)
    if time_column != "timestamp":
        raise ValueError("time_column must be 'timestamp' or 'elapsed_sec'.")
    df = add_elapsed_seconds(trial_df, timestamp_unit=timestamp_unit)
    df = df.reset_index(drop=False).rename(
        columns={"index": "_original_row_index"}
    )
    return add_button_state_features(df)


def _iter_trial_window_bounds(
    df: pd.DataFrame,
    window_size_sec: float = WINDOW_SIZE_SEC,
    stride_sec: float = STRIDE_SEC,
    min_events: int = MIN_EVENTS,
    min_duration_sec: float = MIN_WINDOW_DURATION_SEC,
):
    """Yield positional [start, stop) slices matching the legacy mask rules."""
    if df.empty:
        return

    times = df["elapsed_sec"].to_numpy(dtype=float)
    trial_start = float(times.min())
    trial_end = float(times.max())
    duration = trial_end - trial_start

    if duration < min_duration_sec:
        if len(df) >= min_events:
            yield 0, len(df), {
                "window_start_sec": trial_start,
                "window_end_sec": trial_end,
                "window_duration_sec": duration,
                "n_events": len(df),
            }
        return

    # times are sorted by add_elapsed_seconds(); searchsorted finds the same
    # inclusive-start/exclusive-end rows as the old full-column Boolean mask.
    for start in np.arange(trial_start, trial_end + stride_sec, stride_sec):
        end = start + window_size_sec
        lo = int(np.searchsorted(times, start, side="left"))
        hi = int(np.searchsorted(times, end, side="left"))
        if hi <= lo or hi - lo < min_events:
            continue
        actual_duration = float(times[hi - 1] - times[lo])
        if actual_duration < min_duration_sec:
            continue
        yield lo, hi, {
            "window_start_sec": float(start),
            "window_end_sec": float(end),
            "window_duration_sec": actual_duration,
            "n_events": hi - lo,
        }


def create_trial_windows(
    trial_df: pd.DataFrame,
    timestamp_unit: str,
    window_size_sec: float = WINDOW_SIZE_SEC,
    stride_sec: float = STRIDE_SEC,
    min_events: int = MIN_EVENTS,
    min_duration_sec: float = MIN_WINDOW_DURATION_SEC,
) -> Tuple[List[pd.DataFrame], List[Dict]]:
    """Return the existing DataFrame API using efficient sorted row slices."""
    df = _prepare_trial_for_windowing(trial_df, timestamp_unit)
    windows, metadata_rows = [], []
    for lo, hi, metadata in _iter_trial_window_bounds(
        df, window_size_sec, stride_sec, min_events, min_duration_sec
    ):
        windows.append(df.iloc[lo:hi].copy())
        metadata_rows.append(metadata)
    return windows, metadata_rows


# FEATURE EXTRACTION

def extract_window_features(
    window: pd.DataFrame,
) -> Dict:

    features = {}

    # Basic temporal information

    elapsed = pd.to_numeric(
        window["elapsed_sec"],
        errors="coerce",
    )

    elapsed = elapsed[
        np.isfinite(elapsed)
    ]

    if len(elapsed) > 0:

        duration = (
            float(elapsed.max())
            - float(elapsed.min())
        )

    else:

        duration = np.nan

    features[
        "window_duration_sec"
    ] = duration

    features[
        "n_events"
    ] = int(len(window))

    # Event statistics

    if "event" in window.columns:

        events = (
            window["event"]
            .astype(str)
            .str.lower()
        )

        features[
            "n_move_events"
        ] = int(
            (events == "move").sum()
        )

        features[
            "n_press_events"
        ] = int(
            (events == "press").sum()
        )

        features[
            "n_release_events"
        ] = int(
            (events == "release").sum()
        )

        features[
            "n_double_click_events"
        ] = int(
            (
                events
                == "double_click"
            ).sum()
        )

    else:

        features[
            "n_move_events"
        ] = 0

        features[
            "n_press_events"
        ] = 0

        features[
            "n_release_events"
        ] = 0

        features[
            "n_double_click_events"
        ] = 0

    # Velocity

    velocity = numeric_array(
        window,
        "velocity_observed",
    )

    features[
        "velocity_mean"
    ] = safe_mean(velocity)

    features[
        "velocity_std"
    ] = safe_std(velocity)

    features[
        "velocity_median"
    ] = safe_median(velocity)

    features[
        "velocity_p10"
    ] = safe_percentile(
        velocity,
        10,
    )

    features[
        "velocity_p90"
    ] = safe_percentile(
        velocity,
        90,
    )

    features[
        "velocity_max"
    ] = safe_max(velocity)

    # Velocity X/Y

    vx = numeric_array(
        window,
        "vx_observed",
    )

    vy = numeric_array(
        window,
        "vy_observed",
    )

    features[
        "vx_mean"
    ] = safe_mean(vx)

    features[
        "vx_std"
    ] = safe_std(vx)

    features[
        "vy_mean"
    ] = safe_mean(vy)

    features[
        "vy_std"
    ] = safe_std(vy)

    # Displacement increments

    dx = numeric_array(
        window,
        "dx_observed",
    )

    dy = numeric_array(
        window,
        "dy_observed",
    )

    features[
        "dx_mean"
    ] = safe_mean(dx)

    features[
        "dx_std"
    ] = safe_std(dx)

    features[
        "dy_mean"
    ] = safe_mean(dy)

    features[
        "dy_std"
    ] = safe_std(dy)

    # Acceleration

    acceleration = numeric_array(
        window,
        "acceleration_observed",
    )

    features[
        "acceleration_mean"
    ] = safe_mean(acceleration)

    features[
        "acceleration_std"
    ] = safe_std(acceleration)

    features[
        "acceleration_median"
    ] = safe_median(acceleration)

    features[
        "acceleration_p90"
    ] = safe_percentile(
        acceleration,
        90,
    )

    features[
        "acceleration_max"
    ] = safe_max(acceleration)

    # Direction changes
    

    direction_change = numeric_array(
        window,
        "direction_change_observed",
    )

    features[
        "direction_change_mean"
    ] = safe_mean(direction_change)

    features[
        "direction_change_std"
    ] = safe_std(direction_change)

    features[
        "direction_change_median"
    ] = safe_median(
        direction_change
    )

    features[
        "direction_change_p90"
    ] = safe_percentile(
        direction_change,
        90,
    )

    # Path length

    if (
        len(dx) > 0
        and len(dy) > 0
    ):

        n = min(
            len(dx),
            len(dy),
        )

        step_distance = np.sqrt(
            dx[:n] ** 2
            + dy[:n] ** 2
        )

        path_length = float(
            np.sum(step_distance)
        )

    else:

        path_length = np.nan

    features[
        "path_length"
    ] = path_length

    # Net displacement

    if (
        len(dx) > 0
        and len(dy) > 0
    ):

        net_dx = float(
            np.sum(dx)
        )

        net_dy = float(
            np.sum(dy)
        )

        net_displacement = float(
            np.sqrt(
                net_dx ** 2
                + net_dy ** 2
            )
        )

    else:

        net_displacement = np.nan

    features[
        "net_displacement"
    ] = net_displacement

    # Path straightness
    #
    # 1 = approximately straight
    # smaller = more curved/irregular

    if (
        np.isfinite(path_length)
        and np.isfinite(net_displacement)
        and path_length > 0
    ):

        features[
            "path_straightness"
        ] = (
            net_displacement
            / path_length
        )

    else:

        features[
            "path_straightness"
        ] = np.nan

    # Pause ratio

    if len(velocity) > 0:

        
        positive_velocity = velocity[
            velocity > 0
        ]

        if len(positive_velocity) > 0:

            threshold = (
                0.10
                * np.median(
                    positive_velocity
                )
            )

            pause_ratio = float(
                np.mean(
                    velocity
                    <= threshold
                )
            )

        else:

            pause_ratio = 1.0

    else:

        pause_ratio = np.nan

    features[
        "pause_ratio"
    ] = pause_ratio

    # Coordinate spread
    #

    x = numeric_array(
        window,
        "observed_x",
    )

    y = numeric_array(
        window,
        "observed_y",
    )

    features[
        "x_std"
    ] = safe_std(x)

    features[
        "y_std"
    ] = safe_std(y)

    if len(x) > 0:

        features[
            "x_range"
        ] = float(
            np.max(x)
            - np.min(x)
        )

    else:

        features[
            "x_range"
        ] = np.nan

    if len(y) > 0:

        features[
            "y_range"
        ] = float(
            np.max(y)
            - np.min(y)
        )

    else:

        features[
            "y_range"
        ] = np.nan
        # Button-state features

    if "button_down" in window.columns:

        bd = window["button_down"].to_numpy(dtype=float)

        features["held_fraction"] = float(np.mean(bd))
        features["held_at_start"] = float(bd[0])
        features["held_at_end"] = float(bd[-1])
        features["n_button_changes"] = int(
            np.abs(np.diff(bd)).sum()
        )

        features["hold_duration_end"] = float(
            window["hold_duration"].iloc[-1]
        )
        features["time_since_press_end"] = float(
            window["time_since_press"].iloc[-1]
        )
        features["time_since_release_end"] = float(
            window["time_since_release"].iloc[-1]
        )

        path_held = 0.0
        held_ratio = 0.0

        if (
            len(bd) > 1
            and "observed_x" in window.columns
            and "observed_y" in window.columns
        ):
            xs = pd.to_numeric(
                window["observed_x"], errors="coerce"
            ).to_numpy(dtype=float)
            ys = pd.to_numeric(
                window["observed_y"], errors="coerce"
            ).to_numpy(dtype=float)

            step = np.hypot(np.diff(xs), np.diff(ys))
            held_step = bd[1:] == 1

            path_held = float(np.nansum(step[held_step]))
            total_path = float(np.nansum(step))

            if total_path > 0:
                held_ratio = path_held / total_path

        features["path_while_held"] = path_held
        features["held_move_ratio"] = held_ratio
    return features


# PREPARED ARRAY FEATURE EXTRACTION

_FEATURE_NUMERIC_COLUMNS = (
    "elapsed_sec", "velocity_observed", "vx_observed", "vy_observed",
    "dx_observed", "dy_observed", "acceleration_observed",
    "direction_change_observed", "observed_x", "observed_y",
    "button_down", "hold_duration", "time_since_press",
    "time_since_release",
)


def _prepare_feature_arrays(df: pd.DataFrame) -> Dict[str, np.ndarray]:
    """Convert each trial column once instead of once per overlapping window."""
    prepared = {}
    for column in _FEATURE_NUMERIC_COLUMNS:
        if column in df.columns:
            prepared[column] = pd.to_numeric(
                df[column], errors="coerce"
            ).to_numpy(dtype=float, na_value=np.nan)
    if "event" in df.columns:
        prepared["_event_lower"] = (
            df["event"].astype(str).str.lower().to_numpy()
        )
    return prepared


def _feature_values(
    arrays: Dict[str, np.ndarray], column: str, start: int, stop: int
) -> np.ndarray:
    values = arrays.get(column)
    if values is None:
        return np.array([], dtype=float)
    values = values[start:stop]
    return values[np.isfinite(values)]


def _feature_mean(values: np.ndarray) -> float:
    return float(np.mean(values)) if len(values) else np.nan


def _feature_std(values: np.ndarray) -> float:
    return float(np.std(values)) if len(values) else np.nan


def _feature_median(values: np.ndarray) -> float:
    return float(np.median(values)) if len(values) else np.nan


def _feature_percentile(values: np.ndarray, percentile: float) -> float:
    return float(np.percentile(values, percentile)) if len(values) else np.nan


def _extract_window_features_from_arrays(
    arrays: Dict[str, np.ndarray], start: int, stop: int
) -> Dict:
    """Fast equivalent of extract_window_features over a prepared trial slice."""
    features = {}
    elapsed = _feature_values(arrays, "elapsed_sec", start, stop)
    features["window_duration_sec"] = (
        float(np.max(elapsed) - np.min(elapsed)) if len(elapsed) else np.nan
    )
    features["n_events"] = int(stop - start)

    events = arrays.get("_event_lower")
    if events is None:
        features["n_move_events"] = 0
        features["n_press_events"] = 0
        features["n_release_events"] = 0
        features["n_double_click_events"] = 0
    else:
        event_slice = events[start:stop]
        features["n_move_events"] = int(np.count_nonzero(event_slice == "move"))
        features["n_press_events"] = int(np.count_nonzero(event_slice == "press"))
        features["n_release_events"] = int(np.count_nonzero(event_slice == "release"))
        features["n_double_click_events"] = int(
            np.count_nonzero(event_slice == "double_click")
        )

    velocity = _feature_values(arrays, "velocity_observed", start, stop)
    features["velocity_mean"] = _feature_mean(velocity)
    features["velocity_std"] = _feature_std(velocity)
    features["velocity_median"] = _feature_median(velocity)
    features["velocity_p10"] = _feature_percentile(velocity, 10)
    features["velocity_p90"] = _feature_percentile(velocity, 90)
    features["velocity_max"] = float(np.max(velocity)) if len(velocity) else np.nan

    vx = _feature_values(arrays, "vx_observed", start, stop)
    vy = _feature_values(arrays, "vy_observed", start, stop)
    features["vx_mean"] = _feature_mean(vx)
    features["vx_std"] = _feature_std(vx)
    features["vy_mean"] = _feature_mean(vy)
    features["vy_std"] = _feature_std(vy)

    dx = _feature_values(arrays, "dx_observed", start, stop)
    dy = _feature_values(arrays, "dy_observed", start, stop)
    features["dx_mean"] = _feature_mean(dx)
    features["dx_std"] = _feature_std(dx)
    features["dy_mean"] = _feature_mean(dy)
    features["dy_std"] = _feature_std(dy)

    acceleration = _feature_values(arrays, "acceleration_observed", start, stop)
    features["acceleration_mean"] = _feature_mean(acceleration)
    features["acceleration_std"] = _feature_std(acceleration)
    features["acceleration_median"] = _feature_median(acceleration)
    features["acceleration_p90"] = _feature_percentile(acceleration, 90)
    features["acceleration_max"] = (
        float(np.max(acceleration)) if len(acceleration) else np.nan
    )

    direction = _feature_values(arrays, "direction_change_observed", start, stop)
    features["direction_change_mean"] = _feature_mean(direction)
    features["direction_change_std"] = _feature_std(direction)
    features["direction_change_median"] = _feature_median(direction)
    features["direction_change_p90"] = _feature_percentile(direction, 90)

    if len(dx) and len(dy):
        n = min(len(dx), len(dy))
        path_length = float(np.sum(np.sqrt(dx[:n] ** 2 + dy[:n] ** 2)))
        net_dx, net_dy = float(np.sum(dx)), float(np.sum(dy))
        net_displacement = float(np.sqrt(net_dx ** 2 + net_dy ** 2))
    else:
        path_length = np.nan
        net_displacement = np.nan
    features["path_length"] = path_length
    features["net_displacement"] = net_displacement
    features["path_straightness"] = (
        net_displacement / path_length
        if np.isfinite(path_length) and np.isfinite(net_displacement) and path_length > 0
        else np.nan
    )

    if len(velocity):
        positive_velocity = velocity[velocity > 0]
        if len(positive_velocity):
            threshold = 0.10 * np.median(positive_velocity)
            features["pause_ratio"] = float(np.mean(velocity <= threshold))
        else:
            features["pause_ratio"] = 1.0
    else:
        features["pause_ratio"] = np.nan

    x = _feature_values(arrays, "observed_x", start, stop)
    y = _feature_values(arrays, "observed_y", start, stop)
    features["x_std"] = _feature_std(x)
    features["y_std"] = _feature_std(y)
    features["x_range"] = float(np.max(x) - np.min(x)) if len(x) else np.nan
    features["y_range"] = float(np.max(y) - np.min(y)) if len(y) else np.nan

    if "button_down" in arrays:
        bd = arrays["button_down"][start:stop]
        features["held_fraction"] = float(np.mean(bd))
        features["held_at_start"] = float(bd[0])
        features["held_at_end"] = float(bd[-1])
        features["n_button_changes"] = int(np.abs(np.diff(bd)).sum())
        features["hold_duration_end"] = float(arrays["hold_duration"][stop - 1])
        features["time_since_press_end"] = float(arrays["time_since_press"][stop - 1])
        features["time_since_release_end"] = float(arrays["time_since_release"][stop - 1])

        path_held = 0.0
        held_ratio = 0.0
        if len(bd) > 1 and "observed_x" in arrays and "observed_y" in arrays:
            xs = arrays["observed_x"][start:stop]
            ys = arrays["observed_y"][start:stop]
            step = np.hypot(np.diff(xs), np.diff(ys))
            held_step = bd[1:] == 1
            path_held = float(np.nansum(step[held_step]))
            total_path = float(np.nansum(step))
            if total_path > 0:
                held_ratio = path_held / total_path
        features["path_while_held"] = path_held
        features["held_move_ratio"] = held_ratio
    return features


def _flush_event_window_batch(
    event_rows: List[pd.DataFrame],
    event_path: Path,
    append: bool,
) -> bool:
    if not event_rows:
        return append
    batch = pd.concat(event_rows, ignore_index=True)
    batch.to_csv(
        event_path,
        mode="a" if append else "w",
        header=not append,
        index=False,
    )
    event_rows.clear()
    return True


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _file_record(path: Path) -> Dict:
    record = {"path": path.name, "bytes": path.stat().st_size, "sha256": sha256_file(path)}
    if path.suffix.casefold() == ".csv":
        with path.open("r", encoding="utf-8-sig", newline="") as stream:
            record["rows"] = max(sum(1 for _ in stream) - 1, 0)
    return record


def _git_provenance(repo_root: Path) -> Dict:
    try:
        revision = subprocess.check_output(
            ["git", "-C", str(repo_root), "rev-parse", "HEAD"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        dirty = bool(subprocess.check_output(
            ["git", "-C", str(repo_root), "status", "--porcelain"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip())
        return {"git_revision": revision, "working_tree_dirty": dirty}
    except (OSError, subprocess.CalledProcessError):
        return {"git_revision": None, "working_tree_dirty": None}


# PROCESS ONE DATASET

def process_dataset(
    input_csv: str,
    output_dir: str,
    split_name: str,
    timestamp_unit: str,
    write_event_windows: bool = True,
    time_column: str = "timestamp",
) -> Dict:

    processing_started = perf_counter()
    input_path = Path(input_csv)
    output_path = Path(output_dir)

    output_path.mkdir(
        parents=True,
        exist_ok=True,
    )

    print()
    print("=" * 75)
    print(
        f"PROCESSING {split_name.upper()}"
    )
    print("=" * 75)

    df = pd.read_csv(
        input_path,
        dtype={"drag": "boolean"},
        low_memory=False,
    )

    print(
        f"Rows loaded: {len(df):,}"
    )

    # Required columns

    missing = [
        col
        for col in REQUIRED_COLUMNS
        if col not in df.columns
    ]

    if missing:
        raise ValueError(
            "Missing required columns: "
            f"{missing}"
        )
    if time_column not in {"timestamp", "elapsed_sec"}:
        raise ValueError("time_column must be 'timestamp' or 'elapsed_sec'.")
    if time_column not in df.columns:
        raise ValueError(f"Requested time column is missing: {time_column}")

    missing_identity = [
        column for column in TRIAL_KEYS + ["task"]
        if df[column].isna().any()
    ]
    if missing_identity:
        raise ValueError(
            "Participant/session/trial/task identifiers cannot be missing: "
            f"{missing_identity}"
        )

    # Check tasks

    tasks = (
        df["task"]
        .astype(str)
        .str.lower()
        .str.strip()
    )

    print()
    print("Original tasks:")
    print(
        tasks.value_counts(
            dropna=False
        )
    )

    unknown_tasks = sorted(
        set(tasks.unique())
        - set(TASK_TO_FINAL_LABEL.keys())
    )

    if unknown_tasks:
        raise ValueError(
            "Unknown task labels found: "
            f"{unknown_tasks}"
        )

    # Keep clean and synthetic-tremor renderings separate when a split contains
    # both versions of the same participant/session/trial (notably test A/B).
    condition_column = next(
        (name for name in ("tremor_status", "tremor_applied") if name in df.columns),
        None,
    )
    if condition_column is not None:
        condition_values = pd.to_numeric(df[condition_column], errors="coerce")
        if condition_values.isna().any() or not condition_values.isin([0, 1]).all():
            raise ValueError(
                f"{condition_column} must contain only non-missing 0/1 condition values."
            )
        df[condition_column] = condition_values.astype("int8")
    window_group_keys = list(TRIAL_KEYS)
    if condition_column is not None:
        window_group_keys.append(condition_column)

    # Deterministic ordering
    df = df.sort_values(
        window_group_keys + [time_column],
        kind="mergesort",
    ).reset_index(
        drop=True
    )

    # Window storage
    ml_rows = []
    event_window_rows = [] if write_event_windows else None
    window_index_rows = []
    event_path = output_path / f"{split_name}_windowed_events.csv"
    if write_event_windows and event_path.exists():
        raise FileExistsError(f"Refusing to overwrite existing event windows: {event_path}")
    event_file_started = False

    total_trials = 0
    trials_with_windows = 0

    total_windows = 0
    excluded_idle_windows = 0

    grouped = df.groupby(
        window_group_keys,
        sort=False,
        dropna=False,
    )

    # TRIAL LOOP

    for trial_key, trial_df in grouped:

        total_trials += 1

        original_task = trial_df["task"].iloc[0]
        if trial_df["task"].nunique(dropna=False) != 1:
            raise ValueError(
                "A participant/session/trial/condition group contains multiple "
                f"original task labels: {trial_key!r}"
            )
        task = str(original_task).lower().strip()

        final_label = (
            TASK_TO_FINAL_LABEL[
                task
            ]
            if task in TASK_TO_FINAL_LABEL
            else None
        )

        prepared_trial = _prepare_trial_for_windowing(
            trial_df,
            timestamp_unit=timestamp_unit,
            time_column=time_column,
        )
        window_bounds = list(_iter_trial_window_bounds(prepared_trial))

        if not window_bounds:
            continue

        trials_with_windows += 1
        feature_arrays = _prepare_feature_arrays(prepared_trial)

        participant_id = (
            trial_df[
                "participant_id"
            ].iloc[0]
        )

        session_id = (
            trial_df[
                "session_id"
            ].iloc[0]
        )

        trial_id = (
            trial_df[
                "trial_id"
            ].iloc[0]
        )

        # Tremor status

        if "tremor_status" in trial_df.columns:
            status_value = trial_df["tremor_status"].iloc[0]
            tremor_status = int(status_value) if pd.notna(status_value) else np.nan

        elif (
            "tremor_applied"
            in trial_df.columns
        ):
            status_value = trial_df["tremor_applied"].iloc[0]
            tremor_status = int(status_value) if pd.notna(status_value) else np.nan

        else:

            tremor_status = np.nan

        # Window loop

        for local_idx, (start_pos, stop_pos, meta) in enumerate(window_bounds):

            condition_token = (
                f"TS{int(tremor_status)}_"
                if pd.notna(tremor_status)
                else ""
            )
            window_id = (
                f"{split_name}_"
                f"{participant_id}_"
                f"{session_id}_"
                f"{trial_id}_"
                f"{condition_token}"
                f"W{local_idx:04d}"
            )

            total_windows += 1

            if condition_column is not None:
                source_conditions = trial_df[condition_column].iloc[start_pos:stop_pos]
                if source_conditions.nunique(dropna=False) != 1:
                    raise RuntimeError(
                        "Internal condition-boundary violation while constructing "
                        f"window {window_id}."
                    )

            # Event-level window data

            feature_record = extract_prepared_feature_window(
                feature_arrays,
                start_pos,
                stop_pos,
                window_start_sec=meta["window_start_sec"],
                window_end_sec=meta["window_end_sec"],
            )
            features = feature_record.as_mapping()
            if write_event_windows:
                event_window = prepared_trial.iloc[start_pos:stop_pos].copy()
                event_metadata = pd.DataFrame(
                    {
                        "window_id": window_id,
                        "window_task": original_task,
                        "final_label": final_label or "excluded",
                        "window_tremor_status": tremor_status,
                        "window_start_sec": meta["window_start_sec"],
                        "window_end_sec": meta["window_end_sec"],
                        "window_duration_sec": meta["window_duration_sec"],
                        "window_n_events": meta["n_events"],
                    },
                    index=event_window.index,
                )
                event_window = pd.concat([event_window, event_metadata], axis=1)
                event_window_rows.append(event_window)

            row = {
                "window_id": window_id,

                "split": split_name,

                "participant_id":
                    participant_id,

                "session_id":
                    session_id,

                "trial_id":
                    trial_id,

                # Original task retained
                # for traceability.
                "original_task":
                    original_task,

                # Approved final four-class label.
                "label":
                    final_label,

                "tremor_status":
                    tremor_status,

                "window_start_sec":
                    meta[
                        "window_start_sec"
                    ],

                "window_end_sec":
                    meta[
                        "window_end_sec"
                    ],
            }

            # Add extracted features.
            row.update(
                features
            )

            ml_rows.append(
                row
            )

            # ------------------------------------------------
            # Window index
            # ------------------------------------------------

            window_index_rows.append(
                {
                    "window_id":
                        window_id,

                    "split":
                        split_name,

                    "participant_id":
                        participant_id,

                    "session_id":
                        session_id,

                    "trial_id":
                        trial_id,

                    "original_task":
                        original_task,

                    "label":
                        final_label,

                    "tremor_status":
                        tremor_status,

                    "window_start_sec":
                        meta[
                            "window_start_sec"
                        ],

                    "window_end_sec":
                        meta[
                            "window_end_sec"
                        ],

                    "window_duration_sec":
                        meta[
                            "window_duration_sec"
                        ],

                    "n_events":
                        meta[
                            "n_events"
                        ],
                }
            )

            if write_event_windows and len(event_window_rows) >= 256:
                event_file_started = _flush_event_window_batch(
                    event_window_rows, event_path, event_file_started
                )

    # CREATE DATAFRAMES

    if not ml_rows:

        raise RuntimeError(
            f"No ML windows generated "
            f"for {split_name}."
        )

    ml_df = pd.DataFrame(
        ml_rows
    )

    if write_event_windows:
        event_file_started = _flush_event_window_batch(
            event_window_rows, event_path, event_file_started
        )

    index_df = pd.DataFrame(
        window_index_rows
    )

    if index_df["window_id"].duplicated().any():
        duplicates = index_df.loc[index_df["window_id"].duplicated(), "window_id"].head(5).tolist()
        raise RuntimeError(f"Window IDs are not unique; examples: {duplicates}")

    feature_order = list(_ML_SCHEMA.feature_columns)
    observed_feature_order = [column for column in ml_df.columns if column in feature_order]
    if observed_feature_order != feature_order:
        raise RuntimeError("Generated feature order does not match the approved ML schema.")
    if condition_column is not None and not set(
        ml_df["tremor_status"].dropna().astype(int).unique()
    ).issubset({0, 1}):
        raise RuntimeError("Generated window has a non-binary tremor condition.")

    # SAVE COMPLETE EVENT-LEVEL WINDOWS

    # SAVE ML DATASET

    ml_path = (
        output_path
        / f"{split_name}_ml_features.csv"
    )

    ml_df.to_csv(
        ml_path,
        index=False,
    )

    # SAVE WINDOW INDEX

    index_path = (
        output_path
        / f"{split_name}_window_index.csv"
    )

    index_df.to_csv(
        index_path,
        index=False,
    )

    # TREMOR / CLEAN ML DATASETS

    tremor_ml = ml_df[
        ml_df[
            "tremor_status"
        ] == 1
    ].copy()

    clean_ml = ml_df[
        ml_df[
            "tremor_status"
        ] == 0
    ].copy()

    tremor_path = (
        output_path
        / f"{split_name}_tremor_ml_features.csv"
    )

    clean_path = (
        output_path
        / f"{split_name}_clean_ml_features.csv"
    )

    tremor_ml.to_csv(
        tremor_path,
        index=False,
    )

    clean_ml.to_csv(
        clean_path,
        index=False,
    )

    if condition_column is not None:
        for condition_name, condition_value in (("clean", 0), ("tremor", 1)):
            condition_index_path = output_path / f"{split_name}_{condition_name}_window_index.csv"
            condition_index = index_df[index_df["tremor_status"] == condition_value]
            condition_index.to_csv(condition_index_path, index=False)

    # PRINT SUMMARY

    print()
    print("WINDOWING + FEATURE SUMMARY")
    print("-" * 75)

    print(
        f"Trials processed       : "
        f"{total_trials:,}"
    )

    print(
        f"Processing duration    : "
        f"{perf_counter() - processing_started:.2f} seconds"
    )

    print(
        f"Trials with windows    : "
        f"{trials_with_windows:,}"
    )

    print(
        f"Total windows          : "
        f"{total_windows:,}"
    )

    print(
        f"ML windows             : "
        f"{len(ml_df):,}"
    )

    print(
        f"Idle/excluded windows  : "
        f"{excluded_idle_windows:,}"
    )

    print()
    print("Final label distribution:")
    print(
        ml_df[
            "label"
        ].value_counts()
    )

    print()
    print("Tremor / clean:")
    print(
        ml_df[
            "tremor_status"
        ].value_counts(
            dropna=False
        )
    )

    print()
    print("Files written:")
    if write_event_windows:
        print(f"  {event_path}")

    print(
        f"  {ml_path}"
    )

    print(
        f"  {index_path}"
    )

    print(
        f"  {tremor_path}"
    )

    print(
        f"  {clean_path}"
    )

    print("=" * 75)

    feature_values = ml_df[feature_order].to_numpy(dtype=float)
    return {
        "input_path": str(input_path.resolve()),
        "time_column": time_column,
        "time_column_unit": "seconds" if time_column == "elapsed_sec" else timestamp_unit,
        "input_sha256": sha256_file(input_path),
        "input_rows": int(len(df)),
        "input_columns": list(df.columns),
        "input_participant_count": int(df["participant_id"].nunique()),
        "input_participants": sorted(df["participant_id"].astype(str).unique().tolist()),
        "input_task_counts": {
            str(key): int(value)
            for key, value in df["task"].value_counts(dropna=False).items()
        },
        "input_condition_counts": (
            {str(key): int(value) for key, value in df[condition_column].value_counts(dropna=False).items()}
            if condition_column is not None else None
        ),
        "windows": int(len(ml_df)),
        "participants": sorted(ml_df["participant_id"].astype(str).unique().tolist()),
        "participant_count": int(ml_df["participant_id"].nunique()),
        "class_counts": {
            str(key): int(value)
            for key, value in ml_df["label"].value_counts(dropna=False).items()
        },
        "condition_window_counts": (
            {str(int(key)): int(value) for key, value in ml_df["tremor_status"].value_counts(dropna=False).items()}
            if condition_column is not None else None
        ),
        "condition_class_counts": (
            {
                str(int(condition)): {
                    str(label): int(count)
                    for label, count in group["label"].value_counts(dropna=False).items()
                }
                for condition, group in ml_df.groupby("tremor_status", dropna=False)
            }
            if condition_column is not None else None
        ),
        "feature_count": len(feature_order),
        "feature_order": feature_order,
        "missing_feature_values": int(ml_df[feature_order].isna().sum().sum()),
        "infinite_feature_values": int(np.isinf(feature_values).sum()),
        "window_ids_unique": bool(index_df["window_id"].is_unique),
        "window_start_min_sec": float(index_df["window_start_sec"].min()),
        "window_start_max_sec": float(index_df["window_start_sec"].max()),
        "window_end_min_sec": float(index_df["window_end_sec"].min()),
        "window_end_max_sec": float(index_df["window_end_sec"].max()),
        "window_duration_min_sec": float(index_df["window_duration_sec"].min()),
        "window_duration_max_sec": float(index_df["window_duration_sec"].max()),
    }


# MAIN

def main():

    import argparse

    parser = argparse.ArgumentParser(
        description=(
            "TREMORSHIELD windowing + "
            "feature extraction"
        )
    )

    parser.add_argument(
        "--train",
        required=True,
        help="Path to train_combined.csv",
    )

    parser.add_argument(
        "--test",
        required=True,
        help="Path to test_combined.csv",
    )

    parser.add_argument(
        "--outdir",
        default=None,
        help="Output directory",
    )

    parser.add_argument(
        "--train-timestamp-unit",
        required=True,
        choices=("seconds", "milliseconds"),
        help="Declared unit for timestamps in the training combined CSV.",
    )

    parser.add_argument(
        "--test-timestamp-unit",
        required=True,
        choices=("seconds", "milliseconds"),
        help="Declared unit for timestamps in the test combined CSV.",
    )

    parser.add_argument(
        "--time-column",
        default="timestamp",
        choices=("timestamp", "elapsed_sec"),
        help=(
            "Column used for window bounds. elapsed_sec is already trial-relative seconds; "
            "timestamp uses the separately declared timestamp unit."
        ),
    )

    parser.add_argument(
        "--window-ms",
        type=float,
        default=500.0,
        help="Window length in milliseconds.",
    )

    parser.add_argument(
        "--stride-ms",
        type=float,
        default=100.0,
        help="Window stride in milliseconds.",
    )

    parser.add_argument(
        "--min-events",
        type=int,
        default=5,
        help="Minimum events per window.",
    )

    parser.add_argument(
        "--min-duration-ms",
        type=float,
        default=200.0,
        help="Minimum window duration.",
    )

    parser.add_argument(
        "--skip-event-windows",
        action="store_true",
        help=(
            "Skip the large event-level expanded CSV; feature rows and window "
            "index are unchanged."
        ),
    )

    args = parser.parse_args()

    ml_root = Path(__file__).resolve().parents[1]
    repo_root = ml_root.parent
    if args.outdir is None:
        output_dir = (
            ml_root / "runs"
            / ("windowing_" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ"))
        )
    else:
        output_dir = Path(args.outdir).expanduser()
        if not output_dir.is_absolute():
            output_dir = repo_root / output_dir
    output_dir = output_dir.resolve()
    if output_dir.exists() and any(output_dir.iterdir()):
        raise FileExistsError(
            f"Refusing to overwrite a non-empty window output directory: {output_dir}. "
            "Choose a new --outdir."
        )
    args.outdir = str(output_dir)

    # Global configuration.
    global WINDOW_SIZE_SEC
    global STRIDE_SEC
    global MIN_EVENTS
    global MIN_WINDOW_DURATION_SEC

    WINDOW_SIZE_SEC = (
        args.window_ms / 1000.0
    )

    STRIDE_SEC = (
        args.stride_ms / 1000.0
    )

    MIN_EVENTS = (
        args.min_events
    )

    MIN_WINDOW_DURATION_SEC = (
        args.min_duration_ms / 1000.0
    )

   

    train_summary = process_dataset(
        input_csv=args.train,
        output_dir=args.outdir,
        split_name="train",
        timestamp_unit=args.train_timestamp_unit,
        write_event_windows=not args.skip_event_windows,
        time_column=args.time_column,
    )

 

    test_summary = process_dataset(
        input_csv=args.test,
        output_dir=args.outdir,
        split_name="test",
        timestamp_unit=args.test_timestamp_unit,
        write_event_windows=not args.skip_event_windows,
        time_column=args.time_column,
    )

    train_participants = set(train_summary["input_participants"])
    test_participants = set(test_summary["input_participants"])
    participant_overlap = sorted(train_participants & test_participants)
    if participant_overlap:
        raise RuntimeError(
            "Participant leakage across training/testing inputs: "
            f"{participant_overlap[:10]}"
        )

    clean_index_path = output_dir / "test_clean_window_index.csv"
    tremor_index_path = output_dir / "test_tremor_window_index.csv"
    clean_test = pd.read_csv(output_dir / "test_clean_ml_features.csv")
    tremor_test = pd.read_csv(output_dir / "test_tremor_ml_features.csv")
    combined_test = pd.read_csv(output_dir / "test_ml_features.csv")
    clean_index = pd.read_csv(clean_index_path)
    tremor_index = pd.read_csv(tremor_index_path)
    if set(clean_test["tremor_status"].dropna().astype(int).unique()) != {0}:
        raise RuntimeError("Clean test output contains a non-clean window.")
    if set(tremor_test["tremor_status"].dropna().astype(int).unique()) != {1}:
        raise RuntimeError("Tremor test output contains a non-tremor window.")
    if set(clean_index["window_id"]) & set(tremor_index["window_id"]):
        raise RuntimeError("Clean and tremor test window IDs collide.")
    if len(clean_test) + len(tremor_test) != len(combined_test):
        raise RuntimeError("Condition-specific test outputs do not partition combined test rows.")
    if len(clean_index) + len(tremor_index) != len(combined_test):
        raise RuntimeError("Condition-specific test indexes do not partition combined test rows.")

    feature_order = list(_ML_SCHEMA.feature_columns)
    output_records = {
        path.name: _file_record(path)
        for path in sorted(output_dir.glob("*.csv"))
    }
    feature_schema_path = Path(__file__).resolve().parents[1] / "models" / "feature_columns.json"
    ml_schema_path = Path(__file__).resolve().parents[1] / "models" / "ml_schema.json"
    condition_column = next(
        (name for name in ("tremor_status", "tremor_applied") if name in train_summary["input_columns"]),
        None,
    )
    manifest_group_keys = list(TRIAL_KEYS) + ([condition_column] if condition_column else [])
    generation_manifest = {
        "manifest_version": "1.0.0",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "generated; pending owner review; upstream raw-data provenance not asserted",
        "inputs": {
            "train": train_summary,
            "test": test_summary,
        },
        "window_configuration": {
            "window_size_ms": args.window_ms,
            "stride_ms": args.stride_ms,
            "minimum_events": args.min_events,
            "minimum_duration_ms": args.min_duration_ms,
            "train_timestamp_unit": args.train_timestamp_unit,
            "test_timestamp_unit": args.test_timestamp_unit,
            "time_column": args.time_column,
            "time_column_unit": "seconds" if args.time_column == "elapsed_sec" else "declared per split",
            "timestamp_diagnostic": (
                "Window bounds use the supplied trial-relative elapsed_sec column because timestamp and elapsed_sec "
                "scales are inconsistent for some generated Idle records."
                if args.time_column == "elapsed_sec"
                else "Window bounds use timestamp with the declared unit."
            ),
            "grouping_keys": manifest_group_keys,
            "condition_column": condition_column,
        },
        "feature_schema": {
            "feature_schema_version": _ML_SCHEMA.feature_schema_version,
            "label_schema_version": _ML_SCHEMA.label_schema_version,
            "feature_columns_path": str(feature_schema_path.resolve()),
            "feature_columns_sha256": sha256_file(feature_schema_path),
            "ml_schema_path": str(ml_schema_path.resolve()),
            "ml_schema_sha256": sha256_file(ml_schema_path),
            "feature_count": len(feature_order),
            "ordered_features": feature_order,
        },
        "class_mapping": TASK_TO_FINAL_LABEL,
        "class_labels": FINAL_LABELS,
        "split_validation": {
            "train_participant_count": len(train_participants),
            "test_participant_count": len(test_participants),
            "participant_overlap": participant_overlap,
            "participant_separation_verified": not participant_overlap,
        },
        "condition_validation": {
            "training_condition_window_counts": train_summary["condition_window_counts"],
            "test_condition_window_counts": test_summary["condition_window_counts"],
            "clean_test_windows": int(len(clean_test)),
            "tremor_test_windows": int(len(tremor_test)),
            "combined_test_windows": int(len(combined_test)),
            "clean_test_status_values": sorted(clean_test["tremor_status"].dropna().astype(int).unique().tolist()),
            "tremor_test_status_values": sorted(tremor_test["tremor_status"].dropna().astype(int).unique().tolist()),
            "mixed_condition_windows": 0,
            "condition_test_ids_disjoint": True,
        },
        "validation": {
            "feature_order_matches_schema": train_summary["feature_order"] == feature_order and test_summary["feature_order"] == feature_order,
            "tremor_status_is_metadata": "tremor_status" not in feature_order,
            "window_ids_unique": train_summary["window_ids_unique"] and test_summary["window_ids_unique"],
            "class_names_valid": set(train_summary["class_counts"]).issubset(FINAL_LABELS) and set(test_summary["class_counts"]).issubset(FINAL_LABELS),
            "input_task_groups_have_single_label": True,
            "timestamp_bounds_and_durations_recorded": True,
            "infinite_feature_values": train_summary["infinite_feature_values"] + test_summary["infinite_feature_values"],
            "missing_feature_values": train_summary["missing_feature_values"] + test_summary["missing_feature_values"],
        },
        "code": {
            **_git_provenance(repo_root),
            "windowing_py_path": str(Path(__file__).resolve()),
            "windowing_py_sha256": sha256_file(Path(__file__)),
        },
        "outputs": output_records,
        "provenance_note": "Input hashes establish the exact files used for this run, not their upstream raw-data lineage.",
    }
    if generation_manifest["validation"]["infinite_feature_values"] != 0:
        raise RuntimeError("Infinite values found in generated feature outputs.")
    manifest_path = output_dir / "generation_manifest.json"
    manifest_path.write_text(
        json.dumps(generation_manifest, indent=2, allow_nan=False),
        encoding="utf-8",
    )
    print(f"Generation manifest written: {manifest_path}")

    print()
    print("=" * 75)
    print(
        "TREMORSHIELD WINDOWING + "
        "FEATURE EXTRACTION COMPLETE"
    )
    print("=" * 75)


if __name__ == "__main__":
    main()




