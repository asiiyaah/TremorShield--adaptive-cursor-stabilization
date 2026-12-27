"""Optional, offline user calibration with task-labelled movement metrics.

Calibration describes movement observed during explicit tasks. It does not
diagnose tremor, infer interaction labels, retain raw traces in profiles, or
enable native cursor output.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from enum import Enum
import math
import statistics
from typing import Optional, Sequence
from uuid import uuid4

from .analysis import MotionAnalyzer
from .spectral import TremorBandDiagnostic, analyze_tremor_band, sampling_diagnostics
from .types import MouseSample, ValidationError


def _is_finite(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _unit_interval(name: str, value: object, *, allow_one: bool = False) -> None:
    if not _is_finite(value) or value < 0 or (value > 1 if allow_one else value >= 1):
        upper = "[0, 1]" if allow_one else "[0, 1)"
        raise ValidationError(f"{name} must be finite and in {upper}.")


def _positive(name: str, value: object, *, allow_zero: bool = False) -> None:
    if not _is_finite(value) or (value < 0 if allow_zero else value <= 0):
        comparator = "nonnegative" if allow_zero else "positive"
        raise ValidationError(f"{name} must be finite and {comparator}.")


class CalibrationTask(str, Enum):
    BASELINE = "baseline_movement"
    PRECISION = "precision_movement"
    GENERAL = "general_movement"
    STATIONARY = "stationary_observation"


class CalibrationState(str, Enum):
    CREATED = "created"
    COLLECTING = "collecting"
    READY = "ready"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass(frozen=True)
class CalibrationConfig:
    """Collection requirements; no fixed task duration is assumed by default."""

    minimum_samples: tuple[int, int, int, int] = (20, 20, 20, 64)
    minimum_duration_s: Optional[float] = None
    maximum_interval_jitter: float = 0.10
    spectral_band_hz: Optional[tuple[float, float]] = None
    spectral_min_samples: int = 64
    spectral_regularity_tolerance: float = 0.05
    direction_change_threshold_rad: float = math.pi / 4.0
    minimum_task_median_speed_px_s: float = 1.0
    minimum_precision_path_length_px: float = 1.0
    maximum_stationary_mean_speed_px_s: float = 50.0

    def __post_init__(self) -> None:
        if not isinstance(self.minimum_samples, tuple) or len(self.minimum_samples) != 4:
            raise ValidationError("minimum_samples must contain one integer for each calibration task.")
        if any(isinstance(v, bool) or not isinstance(v, int) or v < 2 for v in self.minimum_samples):
            raise ValidationError("Each calibration task requires at least 2 samples.")
        if self.minimum_duration_s is not None:
            _positive("minimum_duration_s", self.minimum_duration_s, allow_zero=True)
        _unit_interval("maximum_interval_jitter", self.maximum_interval_jitter)
        _unit_interval("spectral_regularity_tolerance", self.spectral_regularity_tolerance, allow_one=True)
        _positive("direction_change_threshold_rad", self.direction_change_threshold_rad)
        if self.direction_change_threshold_rad >= math.pi:
            raise ValidationError("direction_change_threshold_rad must be less than pi.")
        _positive("minimum_task_median_speed_px_s", self.minimum_task_median_speed_px_s, allow_zero=True)
        _positive("minimum_precision_path_length_px", self.minimum_precision_path_length_px, allow_zero=True)
        _positive("maximum_stationary_mean_speed_px_s", self.maximum_stationary_mean_speed_px_s, allow_zero=True)
        if isinstance(self.spectral_min_samples, bool) or not isinstance(self.spectral_min_samples, int) or self.spectral_min_samples < 8:
            raise ValidationError("spectral_min_samples must be an integer of at least 8.")
        if self.spectral_band_hz is not None:
            if not isinstance(self.spectral_band_hz, tuple) or len(self.spectral_band_hz) != 2:
                raise ValidationError("spectral_band_hz must be a (low, high) tuple or None.")
            low, high = self.spectral_band_hz
            if not _is_finite(low) or not _is_finite(high) or low <= 0 or high <= low:
                raise ValidationError("spectral_band_hz must satisfy 0 < low < high.")

    def minimum_for(self, task: CalibrationTask) -> int:
        return self.minimum_samples[_task_index(task)]


@dataclass(frozen=True)
class SamplingQuality:
    sample_count: int
    duration_s: Optional[float]
    mean_interval_s: Optional[float]
    median_interval_s: Optional[float]
    sample_rate_hz: Optional[float]
    interval_jitter_fraction: Optional[float]
    sufficiently_regular: bool

    def __post_init__(self) -> None:
        if isinstance(self.sample_count, bool) or not isinstance(self.sample_count, int) or self.sample_count < 0:
            raise ValidationError("sampling sample_count must be a nonnegative integer.")
        if not isinstance(self.sufficiently_regular, bool):
            raise ValidationError("sufficiently_regular must be bool.")
        for name in ("duration_s", "mean_interval_s", "median_interval_s", "sample_rate_hz", "interval_jitter_fraction"):
            value = getattr(self, name)
            if value is not None:
                _positive(name, value, allow_zero=(name in {"duration_s", "interval_jitter_fraction"}))


@dataclass(frozen=True)
class CalibrationMetrics:
    task: CalibrationTask
    sample_count: int
    sampling: SamplingQuality
    reliable: bool
    quality_reasons: tuple[str, ...]
    mean_speed_px_s: Optional[float] = None
    median_speed_px_s: Optional[float] = None
    p90_speed_px_s: Optional[float] = None
    mean_abs_acceleration_px_s2: Optional[float] = None
    p90_abs_acceleration_px_s2: Optional[float] = None
    positional_variability_px: Optional[float] = None
    stationary_x_variance_px2: Optional[float] = None
    stationary_y_variance_px2: Optional[float] = None
    directional_consistency: Optional[float] = None
    direction_change_count: int = 0
    high_frequency_sample_energy_px2: Optional[float] = None
    spectral: Optional[TremorBandDiagnostic] = None

    def __post_init__(self) -> None:
        if not isinstance(self.task, CalibrationTask):
            raise ValidationError("task must be CalibrationTask.")
        if isinstance(self.sample_count, bool) or not isinstance(self.sample_count, int) or self.sample_count < 1:
            raise ValidationError("sample_count must be a positive integer.")
        if not isinstance(self.sampling, SamplingQuality) or self.sampling.sample_count != self.sample_count:
            raise ValidationError("sampling quality must match the metric sample count.")
        if not isinstance(self.reliable, bool):
            raise ValidationError("reliable must be bool.")
        if not isinstance(self.quality_reasons, tuple) or any(not isinstance(v, str) for v in self.quality_reasons):
            raise ValidationError("quality_reasons must be a tuple of strings.")
        for name in (
            "mean_speed_px_s", "median_speed_px_s", "p90_speed_px_s",
            "mean_abs_acceleration_px_s2", "p90_abs_acceleration_px_s2",
            "positional_variability_px", "stationary_x_variance_px2",
            "stationary_y_variance_px2", "high_frequency_sample_energy_px2",
        ):
            value = getattr(self, name)
            if value is not None:
                _positive(name, value, allow_zero=True)
        if self.directional_consistency is not None:
            _unit_interval("directional_consistency", self.directional_consistency, allow_one=True)
        if isinstance(self.direction_change_count, bool) or not isinstance(self.direction_change_count, int) or self.direction_change_count < 0:
            raise ValidationError("direction_change_count must be a nonnegative integer.")
        if self.spectral is not None and not isinstance(self.spectral, TremorBandDiagnostic):
            raise ValidationError("spectral must be TremorBandDiagnostic or None.")

    def to_dict(self) -> dict:
        result = asdict(self)
        result["task"] = self.task.value
        return result


@dataclass(frozen=True)
class CalibrationResult:
    session_id: str
    started_at_utc: str
    completed_at_utc: str
    metrics: tuple[CalibrationMetrics, ...]
    source: str = "user_calibration_observations"

    def __post_init__(self) -> None:
        if not isinstance(self.session_id, str) or not self.session_id or len(self.session_id) > 128:
            raise ValidationError("session_id must be a nonempty string of at most 128 characters.")
        started = _parse_calibration_time("started_at_utc", self.started_at_utc)
        completed = _parse_calibration_time("completed_at_utc", self.completed_at_utc)
        if completed < started:
            raise ValidationError("completed_at_utc cannot precede started_at_utc.")
        if not isinstance(self.metrics, tuple) or len(self.metrics) != len(CalibrationTask):
            raise ValidationError("metrics must contain one record for each calibration task.")
        if any(not isinstance(metric, CalibrationMetrics) for metric in self.metrics):
            raise ValidationError("metrics must contain CalibrationMetrics records.")
        if {metric.task for metric in self.metrics} != set(CalibrationTask):
            raise ValidationError("metrics must cover each calibration task exactly once.")
        if self.source != "user_calibration_observations":
            raise ValidationError("source must identify user calibration observations.")

    def metric_for(self, task: CalibrationTask) -> Optional[CalibrationMetrics]:
        return next((metric for metric in self.metrics if metric.task == task), None)

    @property
    def reliable_task_count(self) -> int:
        return sum(metric.reliable for metric in self.metrics)


@dataclass(frozen=True)
class CalibrationValidation:
    ready: bool
    issues: tuple[str, ...]
    missing_tasks: tuple[str, ...]
    unreliable_tasks: tuple[str, ...]


class CalibrationIncompleteError(RuntimeError):
    """Raised when a task or session has not met its configured requirements."""


class CalibrationSession:
    """Stateful calibration manager; raw samples are discarded after each task."""

    REQUIRED_TASKS = tuple(CalibrationTask)

    def __init__(
        self,
        config: CalibrationConfig = CalibrationConfig(),
        *,
        session_id: Optional[str] = None,
        now_utc: Optional[datetime] = None,
    ) -> None:
        if not isinstance(config, CalibrationConfig):
            raise ValidationError("config must be CalibrationConfig.")
        if now_utc is not None and (not isinstance(now_utc, datetime) or now_utc.tzinfo is None):
            raise ValidationError("now_utc must be a timezone-aware datetime.")
        self.config = config
        self.session_id = session_id or str(uuid4())
        if not isinstance(self.session_id, str) or not self.session_id or len(self.session_id) > 128:
            raise ValidationError("session_id must be a nonempty string of at most 128 characters.")
        self._created_at = _utc_iso(now_utc or datetime.now(timezone.utc))
        self._completed_at: Optional[str] = None
        self._state = CalibrationState.CREATED
        self._active_task: Optional[CalibrationTask] = None
        self._samples: list[MouseSample] = []
        self._metrics: dict[CalibrationTask, CalibrationMetrics] = {}
        self._last_sequence: Optional[int] = None
        self._last_timestamp_s: Optional[float] = None
        self._failure_reason: Optional[str] = None

    @property
    def state(self) -> CalibrationState:
        return self._state

    @property
    def active_task(self) -> Optional[CalibrationTask]:
        return self._active_task

    @property
    def progress(self) -> dict[str, object]:
        task = self._active_task
        return {
            "state": self._state.value,
            "active_task": None if task is None else task.value,
            "active_sample_count": len(self._samples),
            "active_duration_s": (
                None if len(self._samples) < 2
                else self._samples[-1].timestamp_s - self._samples[0].timestamp_s
            ),
            "active_minimum_samples": None if task is None else self.config.minimum_for(task),
            "completed_tasks": tuple(t.value for t in self.REQUIRED_TASKS if t in self._metrics),
            "required_tasks": tuple(t.value for t in self.REQUIRED_TASKS),
            "failure_reason": self._failure_reason,
        }

    def start(self) -> None:
        if self._state != CalibrationState.CREATED:
            raise RuntimeError("A calibration session can only be started once.")
        self._state = CalibrationState.COLLECTING

    def start_task(self, task: CalibrationTask) -> None:
        self._require_state(CalibrationState.COLLECTING)
        if not isinstance(task, CalibrationTask):
            raise ValidationError("task must be CalibrationTask.")
        if self._active_task is not None:
            raise RuntimeError("End the active calibration task before starting another.")
        if task in self._metrics:
            raise RuntimeError(f"Calibration task {task.value!r} is already complete.")
        self._active_task = task
        self._samples.clear()

    def add_sample(self, sample: MouseSample) -> None:
        self._require_state(CalibrationState.COLLECTING)
        if self._active_task is None:
            raise RuntimeError("Start a calibration task before collecting samples.")
        if not isinstance(sample, MouseSample):
            raise ValidationError("sample must be MouseSample.")
        if sample.injected:
            raise ValidationError("Injected mouse samples cannot be used for calibration.")
        if self._last_sequence is not None and sample.sequence <= self._last_sequence:
            raise ValidationError("Calibration sequence numbers must increase strictly across the session.")
        if self._last_timestamp_s is not None and sample.timestamp_s <= self._last_timestamp_s:
            raise ValidationError("Calibration timestamps must increase strictly across the session.")
        self._samples.append(sample)
        self._last_sequence = sample.sequence
        self._last_timestamp_s = sample.timestamp_s

    def end_task(self) -> CalibrationMetrics:
        self._require_state(CalibrationState.COLLECTING)
        if self._active_task is None:
            raise RuntimeError("No calibration task is active.")
        task = self._active_task
        minimum = self.config.minimum_for(task)
        if len(self._samples) < minimum:
            raise CalibrationIncompleteError(
                f"{task.value} has {len(self._samples)} samples; {minimum} are required."
            )
        samples = tuple(self._samples)
        metrics = calculate_calibration_metrics(task, samples, self.config)
        self._metrics[task] = metrics
        self._samples.clear()
        self._active_task = None
        if all(required in self._metrics for required in self.REQUIRED_TASKS):
            self._state = CalibrationState.READY
        return metrics

    def validate(self) -> CalibrationValidation:
        """Report completion and quality conditions without finalizing."""
        missing = tuple(task.value for task in self.REQUIRED_TASKS if task not in self._metrics)
        issues: list[str] = []
        if self._state == CalibrationState.CREATED:
            issues.append("session_not_started")
        if self._state == CalibrationState.FAILED:
            issues.append("session_failed")
        if self._active_task is not None:
            minimum = self.config.minimum_for(self._active_task)
            if len(self._samples) < minimum:
                issues.append(f"active_task_insufficient_samples:{self._active_task.value}")
            else:
                issues.append(f"active_task_not_ended:{self._active_task.value}")
        if missing:
            issues.append("required_tasks_incomplete")
        unreliable = tuple(metric.task.value for metric in self._metrics.values() if not metric.reliable)
        return CalibrationValidation(
            ready=not issues and self._state in {CalibrationState.COLLECTING, CalibrationState.READY},
            issues=tuple(issues),
            missing_tasks=missing,
            unreliable_tasks=unreliable,
        )

    def finalize(self, *, now_utc: Optional[datetime] = None) -> CalibrationResult:
        if self._state not in {CalibrationState.COLLECTING, CalibrationState.READY}:
            raise RuntimeError(f"Calibration state is {self._state.value}; expected collecting or ready.")
        validation = self.validate()
        if not validation.ready:
            raise CalibrationIncompleteError(f"Calibration is not ready: {', '.join(validation.issues)}.")
        if now_utc is not None and (not isinstance(now_utc, datetime) or now_utc.tzinfo is None):
            raise ValidationError("now_utc must be a timezone-aware datetime.")
        self._completed_at = _utc_iso(now_utc or datetime.now(timezone.utc))
        self._state = CalibrationState.COMPLETED
        return CalibrationResult(
            self.session_id, self._created_at, self._completed_at,
            tuple(self._metrics[task] for task in self.REQUIRED_TASKS),
        )

    def fail(self, reason: str) -> None:
        if not isinstance(reason, str) or not reason.strip():
            raise ValidationError("failure reason must be a nonempty string.")
        if self._state in {CalibrationState.COMPLETED, CalibrationState.FAILED}:
            raise RuntimeError("A completed or failed calibration session cannot be changed.")
        self._failure_reason = reason.strip()
        self._samples.clear()
        self._active_task = None
        self._state = CalibrationState.FAILED

    def _require_state(self, expected: CalibrationState) -> None:
        if self._state != expected:
            raise RuntimeError(f"Calibration state is {self._state.value}; expected {expected.value}.")


def calculate_calibration_metrics(
    task: CalibrationTask,
    samples: Sequence[MouseSample],
    config: CalibrationConfig = CalibrationConfig(),
) -> CalibrationMetrics:
    """Calculate task-aware descriptive metrics with explicit quality flags."""
    if not isinstance(task, CalibrationTask):
        raise ValidationError("task must be CalibrationTask.")
    if not isinstance(config, CalibrationConfig):
        raise ValidationError("config must be CalibrationConfig.")
    values = tuple(samples)
    if any(not isinstance(sample, MouseSample) for sample in values):
        raise ValidationError("samples must contain only MouseSample records.")
    if not values:
        raise CalibrationIncompleteError("At least one sample is required to calculate metrics.")
    for previous, current in zip(values, values[1:]):
        if current.timestamp_s <= previous.timestamp_s:
            raise ValidationError("Calibration timestamps must increase strictly.")
        if current.sequence <= previous.sequence:
            raise ValidationError("Calibration sequence numbers must increase strictly.")
    if any(sample.injected for sample in values):
        raise ValidationError("Injected mouse samples cannot be used for calibration.")

    sampling = _sampling_quality(values, config)
    reasons: list[str] = []
    if len(values) < config.minimum_for(task):
        reasons.append("insufficient_samples")
    if not sampling.sufficiently_regular:
        reasons.append("irregular_sampling")
    if config.minimum_duration_s is not None and sampling.duration_s is not None and sampling.duration_s < config.minimum_duration_s:
        reasons.append("insufficient_duration")

    analyzer = MotionAnalyzer(history_size=max(2, len(values)))
    speeds: list[float] = []
    accelerations: list[float] = []
    for sample in values:
        metric = analyzer.update(sample)
        if metric.dt_s > 0:
            speeds.append(metric.speed_px_s)
            accelerations.append(abs(metric.acceleration_px_s2))

    xs = [sample.x_px for sample in values]
    ys = [sample.y_px for sample in values]
    path_length = sum(math.hypot(b.x_px - a.x_px, b.y_px - a.y_px) for a, b in zip(values, values[1:]))
    net_length = math.hypot(xs[-1] - xs[0], ys[-1] - ys[0])
    direction = min(1.0, net_length / path_length) if path_length > 0 else 0.0
    direction_changes = _direction_change_count(values, config.direction_change_threshold_rad)
    stationary_x_var = statistics.pvariance(xs) if task == CalibrationTask.STATIONARY else None
    stationary_y_var = statistics.pvariance(ys) if task == CalibrationTask.STATIONARY else None
    variability = _movement_variability(task, values)
    high_frequency = _second_difference_energy(values)
    if task in {CalibrationTask.BASELINE, CalibrationTask.GENERAL} and (
        not speeds or statistics.median(speeds) <= 1e-12
        or statistics.median(speeds) < config.minimum_task_median_speed_px_s
    ):
        reasons.append("movement_below_task_threshold")
    if task == CalibrationTask.PRECISION and (
        path_length <= 1e-12 or path_length < config.minimum_precision_path_length_px
    ):
        reasons.append("precision_path_too_short")
    if task == CalibrationTask.STATIONARY and (
        not speeds or statistics.fmean(speeds) > config.maximum_stationary_mean_speed_px_s
    ):
        reasons.append("stationary_task_movement_above_threshold")

    spectral: Optional[TremorBandDiagnostic] = None
    if task == CalibrationTask.STATIONARY and config.spectral_band_hz is not None:
        spectral = analyze_tremor_band(
            values,
            band_hz=config.spectral_band_hz,
            regularity_tolerance=config.spectral_regularity_tolerance,
            min_samples=config.spectral_min_samples,
        )
        if not spectral.available:
            reasons.append(f"spectral_unavailable:{spectral.unavailable_reason}")

    return CalibrationMetrics(
        task=task,
        sample_count=len(values),
        sampling=sampling,
        reliable=not any(reason in {
            "insufficient_samples", "irregular_sampling", "insufficient_duration",
            "movement_below_task_threshold", "precision_path_too_short",
            "stationary_task_movement_above_threshold",
        } for reason in reasons),
        quality_reasons=tuple(reasons),
        mean_speed_px_s=statistics.fmean(speeds) if speeds else None,
        median_speed_px_s=statistics.median(speeds) if speeds else None,
        p90_speed_px_s=_percentile(speeds, 0.90),
        mean_abs_acceleration_px_s2=statistics.fmean(accelerations) if accelerations else None,
        p90_abs_acceleration_px_s2=_percentile(accelerations, 0.90),
        positional_variability_px=variability,
        stationary_x_variance_px2=stationary_x_var,
        stationary_y_variance_px2=stationary_y_var,
        directional_consistency=direction,
        direction_change_count=direction_changes,
        high_frequency_sample_energy_px2=high_frequency,
        spectral=spectral,
    )


def _sampling_quality(samples: Sequence[MouseSample], config: CalibrationConfig) -> SamplingQuality:
    diagnostic = sampling_diagnostics(samples, regularity_tolerance=config.maximum_interval_jitter)
    if len(samples) < 2:
        return SamplingQuality(len(samples), None, None, None, None, None, False)
    intervals = [b.timestamp_s - a.timestamp_s for a, b in zip(samples, samples[1:])]
    median_interval = statistics.median(intervals)
    jitter = max(abs(interval - median_interval) for interval in intervals) / median_interval
    return SamplingQuality(
        sample_count=len(samples),
        duration_s=samples[-1].timestamp_s - samples[0].timestamp_s,
        mean_interval_s=statistics.fmean(intervals),
        median_interval_s=median_interval,
        sample_rate_hz=1.0 / median_interval,
        interval_jitter_fraction=jitter,
        sufficiently_regular=diagnostic.sufficiently_regular,
    )


def _movement_variability(task: CalibrationTask, samples: Sequence[MouseSample]) -> Optional[float]:
    if len(samples) < 3:
        return None
    if task == CalibrationTask.STATIONARY:
        cx = statistics.fmean(sample.x_px for sample in samples)
        cy = statistics.fmean(sample.y_px for sample in samples)
        return math.sqrt(statistics.fmean((s.x_px - cx) ** 2 + (s.y_px - cy) ** 2 for s in samples))
    if task == CalibrationTask.PRECISION:
        start, end = samples[0], samples[-1]
        dx, dy = end.x_px - start.x_px, end.y_px - start.y_px
        norm = math.hypot(dx, dy)
        if norm <= 1e-12:
            return None
        residuals = [abs(dx * (s.y_px - start.y_px) - dy * (s.x_px - start.x_px)) / norm for s in samples]
        return math.sqrt(statistics.fmean(value * value for value in residuals))
    # Baseline/general variation is residual around a least-squares linear
    # intentional path, so ordinary slow motion is not called tremor.
    times = [sample.timestamp_s - samples[0].timestamp_s for sample in samples]
    mean_t = statistics.fmean(times)
    denom = sum((t - mean_t) ** 2 for t in times)
    if denom <= 1e-15:
        return None
    mean_x = statistics.fmean(s.x_px for s in samples)
    mean_y = statistics.fmean(s.y_px for s in samples)
    slope_x = sum((t - mean_t) * (s.x_px - mean_x) for t, s in zip(times, samples)) / denom
    slope_y = sum((t - mean_t) * (s.y_px - mean_y) for t, s in zip(times, samples)) / denom
    residuals = [
        (s.x_px - (mean_x + slope_x * (t - mean_t))) ** 2
        + (s.y_px - (mean_y + slope_y * (t - mean_t))) ** 2
        for t, s in zip(times, samples)
    ]
    return math.sqrt(statistics.fmean(residuals))


def _second_difference_energy(samples: Sequence[MouseSample]) -> Optional[float]:
    if len(samples) < 3:
        return None
    values = [
        (b.x_px - 2.0 * a.x_px + p.x_px) ** 2 + (b.y_px - 2.0 * a.y_px + p.y_px) ** 2
        for p, a, b in zip(samples, samples[1:], samples[2:])
    ]
    return statistics.fmean(values) / 2.0


def _direction_change_count(samples: Sequence[MouseSample], threshold_rad: float) -> int:
    vectors = [
        (right.x_px - left.x_px, right.y_px - left.y_px)
        for left, right in zip(samples, samples[1:])
    ]
    vectors = [vector for vector in vectors if math.hypot(*vector) > 1e-12]
    turns = 0
    for first, second in zip(vectors, vectors[1:]):
        cosine = (first[0] * second[0] + first[1] * second[1]) / (math.hypot(*first) * math.hypot(*second))
        if math.acos(max(-1.0, min(1.0, cosine))) >= threshold_rad:
            turns += 1
    return turns


def _percentile(values: Sequence[float], quantile: float) -> Optional[float]:
    if not values:
        return None
    ordered = sorted(values)
    index = (len(ordered) - 1) * quantile
    low = int(math.floor(index))
    high = int(math.ceil(index))
    if low == high:
        return ordered[low]
    return ordered[low] + (ordered[high] - ordered[low]) * (index - low)


def _task_index(task: CalibrationTask) -> int:
    try:
        return tuple(CalibrationTask).index(task)
    except (ValueError, TypeError) as exc:
        raise ValidationError("task must be CalibrationTask.") from exc


def _is_finite(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _positive(name: str, value: object, *, allow_zero: bool = False) -> None:
    if not _is_finite(value) or (value < 0 if allow_zero else value <= 0):
        comparator = "nonnegative" if allow_zero else "positive"
        raise ValidationError(f"{name} must be finite and {comparator}.")


def _unit_interval(name: str, value: object, *, allow_one: bool = False) -> None:
    if not _is_finite(value) or value < 0 or (value > 1 if allow_one else value >= 1):
        upper = "[0, 1]" if allow_one else "[0, 1)"
        raise ValidationError(f"{name} must be finite and in {upper}.")


def _utc_iso(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _parse_calibration_time(name: str, value: object) -> datetime:
    if not isinstance(value, str):
        raise ValidationError(f"{name} must be an ISO-8601 timestamp.")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValidationError(f"{name} must be valid ISO-8601.") from exc
    if parsed.tzinfo is None:
        raise ValidationError(f"{name} must include a timezone.")
    return parsed.astimezone(timezone.utc)
