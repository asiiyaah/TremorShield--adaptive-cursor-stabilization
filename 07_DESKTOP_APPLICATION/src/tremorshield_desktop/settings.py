"""Validated, local desktop application settings."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import json
import os
from pathlib import Path
import tempfile
from typing import Any


SETTINGS_SCHEMA_VERSION = 1
FILTER_MODES = frozenset({"context_aware", "adaptive_kalman", "kalman", "ema"})


@dataclass(frozen=True)
class AppSettings:
    """Persisted preferences. Runtime activation is deliberately not stored."""

    start_with_windows: bool = False
    minimize_to_tray: bool = True
    notifications_enabled: bool = True
    filter_mode: str = "context_aware"
    filter_strength: int = 50
    profile_directory: str | None = None
    log_level: str = "INFO"

    def __post_init__(self) -> None:
        for name in ("start_with_windows", "minimize_to_tray", "notifications_enabled"):
            if not isinstance(getattr(self, name), bool):
                raise ValueError(f"{name} must be bool.")
        if self.filter_mode not in FILTER_MODES:
            raise ValueError(f"filter_mode must be one of {sorted(FILTER_MODES)}.")
        if isinstance(self.filter_strength, bool) or not isinstance(self.filter_strength, int):
            raise ValueError("filter_strength must be an integer from 0 through 100.")
        if not 0 <= self.filter_strength <= 100:
            raise ValueError("filter_strength must be an integer from 0 through 100.")
        if self.profile_directory is not None and not isinstance(self.profile_directory, str):
            raise ValueError("profile_directory must be a path string or None.")
        if self.log_level not in {"DEBUG", "INFO", "WARNING", "ERROR"}:
            raise ValueError("log_level must be DEBUG, INFO, WARNING or ERROR.")


def default_config_directory(environ: dict[str, str] | None = None, home: Path | None = None) -> Path:
    """Return the conventional per-user config directory without creating it."""
    env = os.environ if environ is None else environ
    if env.get("APPDATA"):
        return Path(env["APPDATA"]) / "TREMORSHIELD"
    if env.get("XDG_CONFIG_HOME"):
        return Path(env["XDG_CONFIG_HOME"]) / "tremorshield"
    return (home or Path.home()) / ".config" / "tremorshield"


class SettingsStore:
    """Versioned JSON settings with atomic replacement and safe defaults."""

    def __init__(self, path: str | Path):
        self.path = Path(path)

    def load(self) -> AppSettings:
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict) or raw.get("schema_version") != SETTINGS_SCHEMA_VERSION:
                return AppSettings()
            values = raw.get("settings")
            if not isinstance(values, dict):
                return AppSettings()
            allowed = set(AppSettings.__dataclass_fields__)
            return AppSettings(**{key: value for key, value in values.items() if key in allowed})
        except (OSError, UnicodeError, json.JSONDecodeError, TypeError, ValueError):
            return AppSettings()

    def save(self, settings: AppSettings) -> None:
        if not isinstance(settings, AppSettings):
            raise TypeError("settings must be an AppSettings instance.")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload: dict[str, Any] = {
            "schema_version": SETTINGS_SCHEMA_VERSION,
            "settings": asdict(settings),
        }
        temp_name: str | None = None
        try:
            with tempfile.NamedTemporaryFile(
                "w", encoding="utf-8", dir=self.path.parent,
                prefix=f".{self.path.name}.", suffix=".tmp", delete=False,
            ) as stream:
                temp_name = stream.name
                json.dump(payload, stream, ensure_ascii=False, indent=2, sort_keys=True)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temp_name, self.path)
        finally:
            if temp_name and os.path.exists(temp_name):
                os.unlink(temp_name)

