"""Read and apply existing personalized profiles without collecting calibration data."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import math
from pathlib import Path

from ..runtime_controller import RuntimeController, RuntimeStatus
from ..runtime_factory import ensure_phase06_importable

ensure_phase06_importable()
from tremorshield_filter.profiles import ProfileLoadResult, ProfileStore  # noqa: E402
from tremorshield_filter.types import ValidationError  # noqa: E402


@dataclass(frozen=True)
class ProfileListEntry:
    profile_id: str
    loaded: ProfileLoadResult


class ProfileService:
    """Existing profiles remain opt-in and can only be applied while filtering is off."""

    def __init__(self, profile_store: ProfileStore, runtime_controller: RuntimeController,
                 *, max_profile_age_days: float | None = 365.0):
        if not isinstance(profile_store, ProfileStore):
            raise TypeError("profile_store must be a Phase 06 ProfileStore.")
        if max_profile_age_days is not None and (isinstance(max_profile_age_days, bool)
                or not isinstance(max_profile_age_days, (int, float))
                or not math.isfinite(max_profile_age_days) or max_profile_age_days <= 0):
            raise ValueError("max_profile_age_days must be positive or None.")
        self.profile_store = profile_store
        self.runtime_controller = runtime_controller
        self.max_profile_age_days = max_profile_age_days
        self.loaded_profile: ProfileLoadResult | None = None
        self.pending_profile: ProfileLoadResult | None = None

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
    return ProfileStore(Path(config_directory) / "profiles")
