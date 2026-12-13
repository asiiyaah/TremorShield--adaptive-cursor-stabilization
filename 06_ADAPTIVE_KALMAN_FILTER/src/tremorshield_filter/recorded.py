"""Provenance-gated loading for consented recorded mouse trajectories."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
from typing import Optional

from .replay import ReplayTrajectory
from .types import ValidationError, _finite


_PSEUDONYM = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{2,63}$")


@dataclass(frozen=True)
class DatasetProvenance:
    """Required provenance and consent metadata; identifiers must be pseudonyms."""

    dataset_id: str
    source_description: str
    source_reference: str
    participant_pseudonym: str
    session_pseudonym: str
    consent_confirmed: bool
    permitted_use: str
    coordinate_space: str
    timestamp_clock: str
    expected_sha256: Optional[str] = None

    def __post_init__(self) -> None:
        for name in ("dataset_id", "source_description", "source_reference", "permitted_use",
                     "coordinate_space", "timestamp_clock"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValidationError(f"{name} must be a nonempty string.")
        for name in ("participant_pseudonym", "session_pseudonym"):
            value = getattr(self, name)
            if not isinstance(value, str) or not _PSEUDONYM.fullmatch(value):
                raise ValidationError(f"{name} must be a pseudonymous identifier (3-64 safe characters).")
        if self.participant_pseudonym.casefold() == self.session_pseudonym.casefold():
            raise ValidationError("Participant and session pseudonyms must be distinct.")
        if not isinstance(self.consent_confirmed, bool) or not self.consent_confirmed:
            raise ValidationError("Recorded replay requires explicit consent_confirmed=true.")
        if self.expected_sha256 is not None:
            if not isinstance(self.expected_sha256, str) or not re.fullmatch(r"[a-fA-F0-9]{64}", self.expected_sha256):
                raise ValidationError("expected_sha256 must contain exactly 64 hexadecimal characters.")

    @classmethod
    def from_json(cls, path: str | Path) -> "DatasetProvenance":
        try:
            values = json.loads(Path(path).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ValidationError(f"Unable to read provenance JSON: {exc}") from exc
        if not isinstance(values, dict):
            raise ValidationError("Provenance JSON must contain an object.")
        allowed = {field for field in cls.__dataclass_fields__}
        extra = set(values) - allowed
        missing = allowed - {"expected_sha256"} - set(values)
        if extra or missing:
            raise ValidationError(f"Invalid provenance fields; missing={sorted(missing)}, extra={sorted(extra)}.")
        return cls(**values)

    def to_dict(self) -> dict:
        return {
            "dataset_id": self.dataset_id,
            "source_description": self.source_description,
            "source_reference": self.source_reference,
            "participant_pseudonym": self.participant_pseudonym,
            "session_pseudonym": self.session_pseudonym,
            "consent_confirmed": self.consent_confirmed,
            "permitted_use": self.permitted_use,
            "coordinate_space": self.coordinate_space,
            "timestamp_clock": self.timestamp_clock,
            "expected_sha256": self.expected_sha256,
        }


@dataclass(frozen=True)
class RecordedTrajectory:
    """A validated recorded replay plus provenance and content digest."""

    trajectory: ReplayTrajectory
    provenance: DatasetProvenance
    sha256: str
    sample_count: int
    intended_sample_count: int
    timestamp_start_s: float
    timestamp_end_s: float

    @classmethod
    def from_csv(
        cls,
        csv_path: str | Path,
        provenance: DatasetProvenance | str | Path,
        *,
        max_gap_s: Optional[float] = None,
    ) -> "RecordedTrajectory":
        metadata = provenance if isinstance(provenance, DatasetProvenance) else DatasetProvenance.from_json(provenance)
        path = Path(csv_path)
        try:
            raw = path.read_bytes()
        except OSError as exc:
            raise ValidationError(f"Unable to read recorded trajectory CSV: {exc}") from exc
        digest = hashlib.sha256(raw).hexdigest()
        if metadata.expected_sha256 is not None and digest.casefold() != metadata.expected_sha256.casefold():
            raise ValidationError("Recorded trajectory SHA-256 does not match provenance metadata.")
        trajectory = ReplayTrajectory.from_csv(path, max_gap_s=max_gap_s)
        frames = tuple(trajectory.replay())
        intended_count = sum(frame.intended_x_px is not None for frame in frames)
        return cls(
            trajectory=trajectory,
            provenance=metadata,
            sha256=digest,
            sample_count=len(frames),
            intended_sample_count=intended_count,
            timestamp_start_s=frames[0].sample.timestamp_s,
            timestamp_end_s=frames[-1].sample.timestamp_s,
        )

    def to_dict(self) -> dict:
        return {
            "trajectory_source": "recorded",
            "provenance": self.provenance.to_dict(),
            "content_sha256": self.sha256,
            "sample_count": self.sample_count,
            "intended_sample_count": self.intended_sample_count,
            "timestamp_start_s": self.timestamp_start_s,
            "timestamp_end_s": self.timestamp_end_s,
            "intended_coordinates_note": (
                "Intended coordinates exist only for rows explicitly supplied in the CSV; "
                "observed coordinates are never promoted to ground truth."
            ),
        }

