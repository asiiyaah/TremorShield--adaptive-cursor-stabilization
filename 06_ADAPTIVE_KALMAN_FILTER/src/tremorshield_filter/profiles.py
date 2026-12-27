"""Versioned JSON calibration profiles with validated, atomic persistence."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from enum import Enum
import json
import math
import os
from pathlib import Path
import re
import tempfile
from typing import Optional
from uuid import uuid4

from .calibration import (
    CalibrationMetrics,
    CalibrationResult,
    CalibrationTask,
    SamplingQuality,
)
from .personalization import (
    PersonalizedParameters,
    PersonalizationBounds,
    estimate_personalized_parameters,
)
from .policy import ParameterPolicyConfig
from .spectral import SamplingDiagnostics, TremorBandDiagnostic
from .types import FilterParameters, ValidationError


PROFILE_SCHEMA_VERSION = 1
_PROFILE_ID = re.compile(r"^[A-Za-z0-9_-]{1,128}$")


class ProfileError(ValueError):
    """A profile is corrupt, incompatible or violates the storage contract."""


@dataclass(frozen=True)
class UserCalibrationProfile:
    profile_id: str
    schema_version: int
    created_at_utc: str
    last_calibrated_at_utc: str
    calibration_session_id: str
    calibration_started_at_utc: str
    calibration_completed_at_utc: str
    task_metrics: tuple[CalibrationMetrics, ...]
    personalized_parameters: PersonalizedParameters
    status: str
    quality_indicators: tuple[str, ...]
    recalibration_required: bool

    def __post_init__(self) -> None:
        _validate_profile_id(self.profile_id)
        if self.schema_version != PROFILE_SCHEMA_VERSION:
            raise ProfileError(f"Unsupported profile schema version: {self.schema_version!r}.")
        for name in (
            "created_at_utc", "last_calibrated_at_utc",
            "calibration_started_at_utc", "calibration_completed_at_utc",
        ):
            _parse_utc(name, getattr(self, name))
        if _parse_utc("calibration_completed_at_utc", self.calibration_completed_at_utc) < _parse_utc(
            "calibration_started_at_utc", self.calibration_started_at_utc,
        ):
            raise ProfileError("Calibration completion cannot precede calibration start.")
        _validate_profile_id(self.calibration_session_id)
        if not isinstance(self.personalized_parameters, PersonalizedParameters):
            raise ProfileError("personalized_parameters must be PersonalizedParameters.")
        if not isinstance(self.status, str) or self.status not in {"ready", "ready_with_fallbacks", "needs_recalibration"}:
            raise ProfileError("Unknown profile status.")
        if not isinstance(self.recalibration_required, bool):
            raise ProfileError("recalibration_required must be bool.")
        if not isinstance(self.quality_indicators, tuple) or any(not isinstance(v, str) for v in self.quality_indicators):
            raise ProfileError("quality_indicators must be a tuple of strings.")
        if not isinstance(self.task_metrics, tuple):
            raise ProfileError("task_metrics must be an immutable tuple.")
        tasks = [metric.task for metric in self.task_metrics]
        if len(tasks) != 4 or set(tasks) != set(CalibrationTask):
            raise ProfileError("A profile must contain metrics for all four calibration tasks.")
        for metric in self.task_metrics:
            _validate_metric(metric)
        has_unreliable = any(not metric.reliable for metric in self.task_metrics)
        if self.status == "ready" and (has_unreliable or self.recalibration_required):
            raise ProfileError("A ready profile cannot have unreliable metrics or require recalibration.")
        if self.status == "ready_with_fallbacks" and self.recalibration_required:
            raise ProfileError("A ready_with_fallbacks profile cannot also require recalibration.")
        if self.status == "needs_recalibration" and not self.recalibration_required:
            raise ProfileError("A needs_recalibration profile must set recalibration_required.")

    def to_dict(self) -> dict:
        metrics = []
        for metric in self.task_metrics:
            data = metric.to_dict()
            metrics.append(data)
        return {
            "profile_id": self.profile_id,
            "schema_version": self.schema_version,
            "created_at_utc": self.created_at_utc,
            "last_calibrated_at_utc": self.last_calibrated_at_utc,
            "calibration_session": {
                "session_id": self.calibration_session_id,
                "started_at_utc": self.calibration_started_at_utc,
                "completed_at_utc": self.calibration_completed_at_utc,
                "source": "user_calibration_observations",
            },
            "task_metrics": metrics,
            "personalized_parameters": asdict(self.personalized_parameters),
            "status": self.status,
            "quality_indicators": list(self.quality_indicators),
            "recalibration_required": self.recalibration_required,
        }

    @classmethod
    def from_dict(cls, data: object) -> "UserCalibrationProfile":
        if not isinstance(data, dict):
            raise ProfileError("Profile document must be a JSON object.")
        expected_fields = {
            "profile_id", "schema_version", "created_at_utc", "last_calibrated_at_utc",
            "calibration_session", "task_metrics", "personalized_parameters", "status",
            "quality_indicators", "recalibration_required",
        }
        if set(data) != expected_fields:
            raise ProfileError("Profile fields do not match schema version 1.")
        version = data.get("schema_version")
        if version != PROFILE_SCHEMA_VERSION:
            raise ProfileError(f"Unsupported profile schema version: {version!r}.")
        session = data.get("calibration_session")
        if not isinstance(session, dict) or session.get("source") != "user_calibration_observations":
            raise ProfileError("Calibration session metadata is missing or invalid.")
        if set(session) != {"session_id", "started_at_utc", "completed_at_utc", "source"}:
            raise ProfileError("Calibration session fields do not match schema version 1.")
        try:
            parameters = PersonalizedParameters(**data["personalized_parameters"])
            metrics_data = data["task_metrics"]
            if not isinstance(metrics_data, list):
                raise ProfileError("task_metrics must be a list.")
            metrics = tuple(_metric_from_dict(item) for item in metrics_data)
            return cls(
                profile_id=data["profile_id"],
                schema_version=version,
                created_at_utc=data["created_at_utc"],
                last_calibrated_at_utc=data["last_calibrated_at_utc"],
                calibration_session_id=session["session_id"],
                calibration_started_at_utc=session["started_at_utc"],
                calibration_completed_at_utc=session["completed_at_utc"],
                task_metrics=metrics,
                personalized_parameters=parameters,
                status=data["status"],
                quality_indicators=_quality_indicators(data["quality_indicators"]),
                recalibration_required=data["recalibration_required"],
            )
        except ProfileError:
            raise
        except (KeyError, TypeError, ValueError, ValidationError) as exc:
            raise ProfileError(f"Profile data failed validation: {exc}") from exc


@dataclass(frozen=True)
class ProfileLoadResult:
    profile: Optional[UserCalibrationProfile]
    status: str
    message: Optional[str] = None


def create_profile(
    result: CalibrationResult,
    defaults: FilterParameters,
    *,
    profile_id: Optional[str] = None,
    created_at_utc: Optional[datetime] = None,
    policy_defaults: ParameterPolicyConfig = ParameterPolicyConfig(),
    bounds: PersonalizationBounds = PersonalizationBounds(),
) -> UserCalibrationProfile:
    if not isinstance(result, CalibrationResult):
        raise ValidationError("result must be CalibrationResult.")
    if not isinstance(defaults, FilterParameters):
        raise ValidationError("defaults must be FilterParameters.")
    now = _utc_iso(created_at_utc or datetime.now(timezone.utc))
    parameters = estimate_personalized_parameters(
        result, defaults, policy_defaults=policy_defaults, bounds=bounds,
    )
    indicators = tuple(
        f"{metric.task.value}:{reason}"
        for metric in result.metrics for reason in metric.quality_reasons
    )
    used_fallbacks = any(source.startswith("safe_default") for source in (
        parameters.process_noise_source,
        parameters.measurement_noise_source,
        parameters.initial_velocity_source,
    ))
    quality_failure = len(result.metrics) != 4 or any(not item.reliable for item in result.metrics)
    status = "ready_with_fallbacks" if quality_failure or used_fallbacks else "ready"
    required = False
    return UserCalibrationProfile(
        profile_id=profile_id or str(uuid4()),
        schema_version=PROFILE_SCHEMA_VERSION,
        created_at_utc=now,
        last_calibrated_at_utc=result.completed_at_utc,
        calibration_session_id=result.session_id,
        calibration_started_at_utc=result.started_at_utc,
        calibration_completed_at_utc=result.completed_at_utc,
        task_metrics=result.metrics,
        personalized_parameters=parameters,
        status=status,
        quality_indicators=indicators,
        recalibration_required=required,
    )


def recalibrate_profile(
    existing: UserCalibrationProfile,
    result: CalibrationResult,
    defaults: FilterParameters,
    **options,
) -> UserCalibrationProfile:
    if not isinstance(existing, UserCalibrationProfile):
        raise ValidationError("existing must be UserCalibrationProfile.")
    options.pop("created_at_utc", None)
    replacement = create_profile(
        result, defaults, profile_id=existing.profile_id,
        created_at_utc=_parse_utc("created_at_utc", existing.created_at_utc), **options,
    )
    return replacement


class ProfileStore:
    """Filesystem JSON store; callers choose the local application-data folder."""

    def __init__(self, directory: str | os.PathLike[str]) -> None:
        self.directory = Path(directory)

    def save(self, profile: UserCalibrationProfile) -> Path:
        if not isinstance(profile, UserCalibrationProfile):
            raise ValidationError("profile must be UserCalibrationProfile.")
        self.directory.mkdir(parents=True, exist_ok=True)
        destination = self._path(profile.profile_id)
        payload = json.dumps(profile.to_dict(), allow_nan=False, indent=2, sort_keys=True) + "\n"
        temp_name: Optional[str] = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", newline="\n", dir=self.directory,
                prefix=f".{profile.profile_id}.", suffix=".tmp", delete=False,
            ) as stream:
                temp_name = stream.name
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temp_name, destination)
        except OSError as exc:
            if temp_name is not None:
                try:
                    os.unlink(temp_name)
                except OSError:
                    pass
            raise ProfileError(f"Could not atomically save profile: {exc}") from exc
        return destination

    def load(
        self,
        profile_id: str,
        *,
        now_utc: Optional[datetime] = None,
        max_age_days: Optional[float] = None,
    ) -> ProfileLoadResult:
        path = self._path(profile_id)
        if not path.exists():
            return ProfileLoadResult(None, "missing", "No profile exists for this identifier.")
        try:
            data = json.loads(path.read_text(encoding="utf-8"), parse_constant=_reject_json_constant)
            profile = UserCalibrationProfile.from_dict(data)
        except (OSError, UnicodeError, json.JSONDecodeError, ProfileError, ValueError) as exc:
            return ProfileLoadResult(None, "corrupt", str(exc))
        if profile.profile_id != profile_id:
            return ProfileLoadResult(None, "corrupt", "Profile identifier does not match its filename.")
        if profile.recalibration_required or profile.status == "needs_recalibration":
            return ProfileLoadResult(profile, "recalibration_required", "Profile quality requires recalibration.")
        if max_age_days is not None:
            if isinstance(max_age_days, bool) or not isinstance(max_age_days, (int, float)) or not math.isfinite(max_age_days) or max_age_days <= 0:
                raise ValidationError("max_age_days must be finite and positive when supplied.")
            now = now_utc or datetime.now(timezone.utc)
            if not isinstance(now, datetime) or now.tzinfo is None:
                raise ValidationError("now_utc must be timezone-aware.")
            calibrated = _parse_utc("last_calibrated_at_utc", profile.last_calibrated_at_utc)
            if now.astimezone(timezone.utc) - calibrated > timedelta(days=max_age_days):
                return ProfileLoadResult(profile, "expired", "Profile exceeded the configured recalibration age.")
        return ProfileLoadResult(profile, "loaded")

    def load_or_default(self, profile_id: str, *, now_utc: Optional[datetime] = None, max_age_days: Optional[float] = None) -> ProfileLoadResult:
        result = self.load(profile_id, now_utc=now_utc, max_age_days=max_age_days)
        if result.profile is None or result.status in {"expired", "recalibration_required", "corrupt"}:
            return ProfileLoadResult(None, result.status, result.message)
        return result

    def delete(self, profile_id: str) -> bool:
        path = self._path(profile_id)
        try:
            path.unlink()
            return True
        except FileNotFoundError:
            return False

    def _path(self, profile_id: str) -> Path:
        _validate_profile_id(profile_id)
        return self.directory / f"{profile_id}.json"


def _metric_from_dict(data: object) -> CalibrationMetrics:
    if not isinstance(data, dict):
        raise ProfileError("Each calibration metric must be an object.")
    expected = {
        "task", "sample_count", "sampling", "reliable", "quality_reasons",
        "mean_speed_px_s", "median_speed_px_s", "p90_speed_px_s",
        "mean_abs_acceleration_px_s2", "p90_abs_acceleration_px_s2",
        "positional_variability_px", "stationary_x_variance_px2", "stationary_y_variance_px2",
        "directional_consistency", "direction_change_count", "high_frequency_sample_energy_px2", "spectral",
    }
    if set(data) != expected:
        raise ProfileError("Calibration metric fields do not match schema version 1.")
    try:
        task = CalibrationTask(data["task"])
        sampling_data = data["sampling"]
        if not isinstance(sampling_data, dict) or set(sampling_data) != set(SamplingQuality.__dataclass_fields__):
            raise ProfileError("Sampling quality fields do not match schema version 1.")
        sampling = SamplingQuality(**sampling_data)
        spectral_data = data.get("spectral")
        spectral = None
        if spectral_data is not None:
            spectral_fields = set(TremorBandDiagnostic.__dataclass_fields__)
            if not isinstance(spectral_data, dict) or set(spectral_data) != spectral_fields:
                raise ProfileError("Spectral diagnostic fields do not match schema version 1.")
            if not isinstance(spectral_data.get("sampling"), dict) or set(spectral_data["sampling"]) != set(SamplingDiagnostics.__dataclass_fields__):
                raise ProfileError("Spectral sampling fields do not match schema version 1.")
            sampling_diagnostic = SamplingDiagnostics(**spectral_data["sampling"])
            spectral = TremorBandDiagnostic(
                available=spectral_data["available"],
                unavailable_reason=spectral_data.get("unavailable_reason"),
                band_hz=tuple(spectral_data["band_hz"]),
                sampling=sampling_diagnostic,
                x_band_energy_px2=spectral_data.get("x_band_energy_px2"),
                y_band_energy_px2=spectral_data.get("y_band_energy_px2"),
                combined_band_energy_px2=spectral_data.get("combined_band_energy_px2"),
                detrending=spectral_data.get("detrending", ""),
                window=spectral_data.get("window", ""),
            )
        reasons = data["quality_reasons"]
        if not isinstance(reasons, list) or any(not isinstance(value, str) for value in reasons):
            raise ProfileError("quality_reasons must be a JSON list of strings.")
        metric = CalibrationMetrics(
            task=task,
            sample_count=data["sample_count"],
            sampling=sampling,
            reliable=data["reliable"],
            quality_reasons=tuple(reasons),
            **{name: data.get(name) for name in (
                "mean_speed_px_s", "median_speed_px_s", "p90_speed_px_s",
                "mean_abs_acceleration_px_s2", "p90_abs_acceleration_px_s2",
                "positional_variability_px", "stationary_x_variance_px2",
                "stationary_y_variance_px2", "directional_consistency",
                "direction_change_count", "high_frequency_sample_energy_px2",
            )},
            spectral=spectral,
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise ProfileError(f"Calibration metrics failed validation: {exc}") from exc
    _validate_metric(metric)
    return metric


def _validate_metric(metric: CalibrationMetrics) -> None:
    if not isinstance(metric, CalibrationMetrics) or not isinstance(metric.task, CalibrationTask):
        raise ProfileError("Invalid calibration metric record.")
    if isinstance(metric.sample_count, bool) or not isinstance(metric.sample_count, int) or metric.sample_count < 0:
        raise ProfileError("Invalid calibration metric sample_count.")
    if not isinstance(metric.sampling, SamplingQuality) or not isinstance(metric.reliable, bool):
        raise ProfileError("Invalid calibration quality record.")
    if any(not isinstance(reason, str) for reason in metric.quality_reasons):
        raise ProfileError("Invalid calibration quality reasons.")
    if metric.sampling.sample_count != metric.sample_count or not isinstance(metric.sampling.sufficiently_regular, bool):
        raise ProfileError("Sampling quality does not match its calibration metric.")
    if isinstance(metric.sampling.sample_count, bool) or not isinstance(metric.sampling.sample_count, int) or metric.sampling.sample_count < 0:
        raise ProfileError("Invalid sampling quality sample count.")
    for name in ("duration_s", "mean_interval_s", "median_interval_s", "sample_rate_hz", "interval_jitter_fraction"):
        value = getattr(metric.sampling, name)
        if value is not None and (not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value)):
            raise ProfileError(f"Invalid sampling metric {name}.")
    for name in (
        "duration_s", "mean_interval_s", "median_interval_s", "sample_rate_hz", "interval_jitter_fraction",
        "mean_speed_px_s", "median_speed_px_s", "p90_speed_px_s", "mean_abs_acceleration_px_s2",
        "p90_abs_acceleration_px_s2", "positional_variability_px", "stationary_x_variance_px2",
        "stationary_y_variance_px2", "high_frequency_sample_energy_px2",
    ):
        value = getattr(metric.sampling, name) if name in {
            "duration_s", "mean_interval_s", "median_interval_s", "sample_rate_hz", "interval_jitter_fraction"
        } else getattr(metric, name)
        if value is not None:
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                raise ProfileError(f"Invalid calibration metric {name}.")
            if value < 0:
                raise ProfileError(f"Invalid negative calibration metric {name}.")
    if metric.directional_consistency is not None and not 0.0 <= metric.directional_consistency <= 1.0:
        raise ProfileError("directional_consistency must be in [0, 1].")
    if isinstance(metric.direction_change_count, bool) or not isinstance(metric.direction_change_count, int) or metric.direction_change_count < 0:
        raise ProfileError("direction_change_count must be a nonnegative integer.")
    if metric.spectral is not None:
        if not isinstance(metric.spectral, TremorBandDiagnostic) or not isinstance(metric.spectral.available, bool):
            raise ProfileError("Invalid spectral calibration diagnostic.")
        if not isinstance(metric.spectral.sampling, SamplingDiagnostics):
            raise ProfileError("Invalid spectral sampling diagnostic.")
        low, high = metric.spectral.band_hz
        if not all(isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) for value in (low, high)) or low <= 0 or high <= low:
            raise ProfileError("Invalid calibration spectral band.")
        if not isinstance(metric.spectral.detrending, str) or not isinstance(metric.spectral.window, str):
            raise ProfileError("Spectral method descriptions must be strings.")
        for name in ("x_band_energy_px2", "y_band_energy_px2", "combined_band_energy_px2"):
            value = getattr(metric.spectral, name)
            if value is not None and (
                isinstance(value, bool) or not isinstance(value, (int, float))
                or not math.isfinite(value) or value < 0
            ):
                raise ProfileError(f"Invalid spectral metric {name}.")
        sampling = metric.spectral.sampling
        if isinstance(sampling.sample_count, bool) or not isinstance(sampling.sample_count, int) or sampling.sample_count < 0:
            raise ProfileError("Invalid spectral sampling sample count.")
        if not isinstance(sampling.sufficiently_regular, bool):
            raise ProfileError("Invalid spectral sampling regularity flag.")
        for name in (
            "duration_s", "median_interval_s", "sample_rate_hz",
            "maximum_relative_interval_deviation", "nyquist_hz", "frequency_resolution_hz",
        ):
            value = getattr(sampling, name)
            if value is not None and (
                isinstance(value, bool) or not isinstance(value, (int, float))
                or not math.isfinite(value) or value < 0
            ):
                raise ProfileError(f"Invalid spectral sampling metric {name}.")
    _finite_tree(asdict(metric))


def _finite_tree(value: object) -> None:
    if isinstance(value, bool) or value is None or isinstance(value, (str, Enum)):
        return
    if isinstance(value, (int, float)):
        if not math.isfinite(value):
            raise ProfileError("Profile numeric values must be finite.")
        return
    if isinstance(value, dict):
        for item in value.values():
            _finite_tree(item)
        return
    if isinstance(value, (list, tuple)):
        for item in value:
            _finite_tree(item)
        return


def _validate_profile_id(value: object) -> None:
    if not isinstance(value, str) or _PROFILE_ID.fullmatch(value) is None or value in {".", ".."}:
        raise ProfileError("Profile identifier must contain only letters, digits, underscore or hyphen.")


def _quality_indicators(value: object) -> tuple[str, ...]:
    if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
        raise ProfileError("quality_indicators must be a JSON list of strings.")
    return tuple(value)


def _parse_utc(name: str, value: object) -> datetime:
    if not isinstance(value, str):
        raise ProfileError(f"{name} must be an ISO-8601 timestamp string.")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ProfileError(f"{name} is not a valid ISO-8601 timestamp.") from exc
    if parsed.tzinfo is None:
        raise ProfileError(f"{name} must include a timezone.")
    return parsed.astimezone(timezone.utc)


def _utc_iso(value: datetime) -> str:
    if not isinstance(value, datetime) or value.tzinfo is None:
        raise ValidationError("created_at_utc must be a timezone-aware datetime.")
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _reject_json_constant(value: str):
    raise ProfileError(f"Invalid non-finite JSON constant {value!r}.")
