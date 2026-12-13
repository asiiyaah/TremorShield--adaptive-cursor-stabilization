"""Desktop orchestration for Phase 06 calibration and profile APIs."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import math
from pathlib import Path
import re
from typing import Protocol

from ..runtime_controller import RuntimeController, RuntimeStatus
from ..runtime_factory import ensure_phase06_importable

ensure_phase06_importable()

from tremorshield_filter.calibration import CalibrationResult, CalibrationState  # noqa: E402
from tremorshield_filter.profiles import (  # noqa: E402
    ProfileLoadResult,
    ProfileStore,
    UserCalibrationProfile,
    create_profile,
    recalibrate_profile,
)
from tremorshield_filter.types import FilterParameters, ValidationError  # noqa: E402

from .calibration_capture import CalibrationCaptureService, CalibrationProgress  # noqa: E402


_PROFILE_ID = re.compile(r"^[A-Za-z0-9_-]{1,128}$")


@dataclass(frozen=True)
class ProfileListEntry:
    profile_id: str
    loaded: ProfileLoadResult


class PipelineLike(Protocol):
    def apply_profile(self, loaded: ProfileLoadResult) -> None: ...
    def reset_personalization(self) -> None: ...


class CalibrationProfileService:
    """Join capture, Phase 06 persistence and an explicitly gated runtime.

    This service never activates the runtime. Loading a profile is read-only;
    applying stores a pending validated result for a future runtime or applies
    it to an already-created but disabled pipeline.
    """

    def __init__(
        self,
        capture: CalibrationCaptureService,
        profile_store: ProfileStore,
        runtime_controller: RuntimeController,
        defaults: FilterParameters,
        *,
        max_profile_age_days: float | None = 365.0,
    ) -> None:
        if not isinstance(profile_store, ProfileStore):
            raise TypeError("profile_store must be Phase 06 ProfileStore.")
        if not isinstance(defaults, FilterParameters):
            raise TypeError("defaults must be Phase 06 FilterParameters.")
        if max_profile_age_days is not None and (
            isinstance(max_profile_age_days, bool)
            or not isinstance(max_profile_age_days, (int, float))
            or not math.isfinite(max_profile_age_days)
            or max_profile_age_days <= 0
        ):
            raise ValueError("max_profile_age_days must be positive or None.")
        self.capture = capture
        self.profile_store = profile_store
        self.runtime_controller = runtime_controller
        self.defaults = defaults
        self.max_profile_age_days = max_profile_age_days
        self.calibration_result: CalibrationResult | None = None
        self.saved_calibration_session_id: str | None = None
        self.loaded_profile: ProfileLoadResult | None = None
        self.pending_profile: ProfileLoadResult | None = None

    @property
    def has_unsaved_calibration(self) -> bool:
        return (
            self.calibration_result is not None
            and self.saved_calibration_session_id != self.calibration_result.session_id
        )

    @property
    def has_active_calibration(self) -> bool:
        return self.capture.progress().state in {CalibrationState.COLLECTING, CalibrationState.READY}

    def begin_calibration(self) -> CalibrationProgress:
        self.calibration_result = None
        self.saved_calibration_session_id = None
        return self.capture.begin()

    def end_calibration_task(self):
        return self.capture.end_task()

    def calibration_progress(self) -> CalibrationProgress:
        return self.capture.progress()

    def finish_calibration(self) -> CalibrationResult:
        result = self.capture.finalize()
        self.calibration_result = result
        return result

    def cancel_calibration(self) -> None:
        self.capture.cancel()
        self.calibration_result = None

    def save_calibration(self, profile_id: str) -> UserCalibrationProfile:
        result = self.calibration_result
        if result is None:
            raise RuntimeError("Complete calibration before saving a profile.")
        if not isinstance(profile_id, str) or not _PROFILE_ID.fullmatch(profile_id):
            raise ValidationError("Profile ID must use 1–128 letters, numbers, underscores or hyphens.")
        existing = self.profile_store.load(profile_id)
        if existing.status == "corrupt":
            raise ValueError(f"Cannot overwrite an invalid profile: {existing.message}")
        if existing.profile is None:
            profile = create_profile(result, self.defaults, profile_id=profile_id)
        else:
            profile = recalibrate_profile(existing.profile, result, self.defaults)
        self.profile_store.save(profile)
        self.saved_calibration_session_id = result.session_id
        return profile

    def list_profiles(self, *, now_utc: datetime | None = None) -> tuple[ProfileListEntry, ...]:
        directory: Path = self.profile_store.directory
        if not directory.exists():
            return ()
        entries: list[ProfileListEntry] = []
        for path in sorted(directory.glob("*.json"), key=lambda item: item.name.casefold()):
            profile_id = path.stem
            try:
                loaded = self.profile_store.load(
                    profile_id,
                    now_utc=now_utc,
                    max_age_days=self.max_profile_age_days,
                )
            except (ValueError, ValidationError) as exc:
                loaded = ProfileLoadResult(None, "corrupt", str(exc))
            entries.append(ProfileListEntry(profile_id, loaded))
        return tuple(entries)

    def load_profile(self, profile_id: str, *, now_utc: datetime | None = None) -> ProfileLoadResult:
        loaded = self.profile_store.load(
            profile_id,
            now_utc=now_utc,
            max_age_days=self.max_profile_age_days,
        )
        self.loaded_profile = loaded
        return loaded

    def apply_loaded_profile(self, loaded: ProfileLoadResult | None = None) -> None:
        loaded = loaded or self.loaded_profile
        if not isinstance(loaded, ProfileLoadResult):
            raise RuntimeError("Load a profile before applying it.")
        if loaded.status != "loaded" or loaded.profile is None:
            raise ValueError(f"This profile cannot be applied (status={loaded.status}).")
        status = self.runtime_controller.snapshot.status
        if status not in {RuntimeStatus.OFF, RuntimeStatus.BYPASS}:
            raise RuntimeError("Profiles can only be applied while stabilization is OFF or bypassed.")
        runtime = self.runtime_controller.runtime
        pipeline = None
        if runtime is not None:
            if getattr(runtime, "enabled", False):
                raise RuntimeError("Cannot apply a profile while filtering is enabled.")
            pipeline = getattr(runtime, "pipeline", None)
            if pipeline is None:
                raise RuntimeError("The disabled runtime does not expose a profile-capable pipeline.")
        if pipeline is not None:
            pipeline.apply_profile(loaded)
        self.pending_profile = loaded

    def reset_personalization(self) -> None:
        status = self.runtime_controller.snapshot.status
        if status not in {RuntimeStatus.OFF, RuntimeStatus.BYPASS}:
            raise RuntimeError("Personalization can only be reset while stabilization is OFF or bypassed.")
        runtime = self.runtime_controller.runtime
        if runtime is not None:
            if getattr(runtime, "enabled", False):
                raise RuntimeError("Cannot reset personalization while filtering is enabled.")
            pipeline = getattr(runtime, "pipeline", None)
            if pipeline is None:
                raise RuntimeError("The disabled runtime does not expose a resettable pipeline.")
            pipeline.reset_personalization()
        self.pending_profile = None


def default_profile_store(config_directory: str | Path) -> ProfileStore:
    """Use Phase 06 JSON profile storage under the per-user desktop config."""
    return ProfileStore(Path(config_directory) / "profiles")
