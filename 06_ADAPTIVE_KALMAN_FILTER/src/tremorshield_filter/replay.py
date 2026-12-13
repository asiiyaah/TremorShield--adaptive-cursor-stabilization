"""Deterministic, timestamp-preserving trajectory validation and replay."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Iterator, Optional, Tuple

from .types import DiscontinuityReason, MouseSample, ValidationError, _finite


@dataclass(frozen=True)
class ReplayFrame:
    sample: MouseSample
    reset_reason: Optional[DiscontinuityReason] = None


class SampleSequenceValidator:
    """Validate order and flag large timestamp gaps as explicit new segments."""

    def __init__(self, max_gap_s: Optional[float] = None) -> None:
        if max_gap_s is not None:
            _finite("max_gap_s", max_gap_s)
            if max_gap_s <= 0:
                raise ValidationError("max_gap_s must be greater than zero.")
        self.max_gap_s = max_gap_s
        self._last: Optional[MouseSample] = None
        self._pending_reset: Optional[DiscontinuityReason] = None

    def reset(self, reason: DiscontinuityReason = DiscontinuityReason.MANUAL_RESET) -> None:
        if not isinstance(reason, DiscontinuityReason):
            raise ValidationError("reason must be a DiscontinuityReason.")
        self._last = None
        self._pending_reset = reason

    def validate(self, sample: MouseSample) -> Optional[DiscontinuityReason]:
        if not isinstance(sample, MouseSample):
            raise ValidationError("sample must be a MouseSample.")

        reason = self._pending_reset
        if self._last is not None:
            if sample.sequence <= self._last.sequence:
                raise ValidationError(
                    f"sequence must increase strictly ({sample.sequence} <= {self._last.sequence})."
                )
            delta = sample.timestamp_s - self._last.timestamp_s
            if delta <= 0:
                raise ValidationError("timestamp_s must increase strictly within a segment.")
            if self.max_gap_s is not None and delta > self.max_gap_s:
                reason = DiscontinuityReason.TIMESTAMP_GAP

        # A gap starts a new processing segment at this sample. Sequence remains
        # globally increasing; an explicit reset permits a new session sequence.
        self._last = sample
        self._pending_reset = None
        return reason


class ReplayTrajectory:
    """Validated immutable input trajectory replayed identically on each pass."""

    def __init__(self, samples: Iterable[MouseSample], max_gap_s: Optional[float] = None) -> None:
        validator = SampleSequenceValidator(max_gap_s=max_gap_s)
        frames = []
        for sample in samples:
            frames.append(ReplayFrame(sample=sample, reset_reason=validator.validate(sample)))
        if not frames:
            raise ValidationError("A replay trajectory must contain at least one sample.")
        self._frames: Tuple[ReplayFrame, ...] = tuple(frames)

    @classmethod
    def from_csv(cls, path: str | Path, max_gap_s: Optional[float] = None) -> "ReplayTrajectory":
        """Load CSV columns timestamp_s,x_px,y_px,sequence; buttons are optional.

        Optional ``buttons`` is a comma-separated list (for example ``left``).
        Optional ``injected`` accepts true/false or 1/0. CSV coordinate meaning
        is intentionally left to the caller; browser viewport and desktop
        coordinates are not interchangeable by assumption.
        """
        samples = []
        with Path(path).open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            required = {"timestamp_s", "x_px", "y_px", "sequence"}
            if reader.fieldnames is None or not required.issubset(reader.fieldnames):
                raise ValidationError(f"CSV must include columns: {sorted(required)}.")
            for row_number, row in enumerate(reader, start=2):
                try:
                    buttons = frozenset(
                        value.strip() for value in (row.get("buttons") or "").split(",") if value.strip()
                    )
                    injected_text = (row.get("injected") or "false").strip().casefold()
                    if injected_text not in {"true", "false", "1", "0"}:
                        raise ValueError("injected must be true/false or 1/0")
                    samples.append(MouseSample(
                        timestamp_s=float(row["timestamp_s"]),
                        x_px=float(row["x_px"]),
                        y_px=float(row["y_px"]),
                        sequence=int(row["sequence"]),
                        buttons=buttons,
                        injected=injected_text in {"true", "1"},
                    ))
                except (KeyError, TypeError, ValueError, ValidationError) as exc:
                    raise ValidationError(f"Invalid trajectory CSV row {row_number}: {exc}") from exc
        return cls(samples, max_gap_s=max_gap_s)

    def replay(self) -> Iterator[ReplayFrame]:
        """Yield a fresh deterministic pass; gap frames carry reset metadata."""
        return iter(self._frames)

    def __len__(self) -> int:
        return len(self._frames)
