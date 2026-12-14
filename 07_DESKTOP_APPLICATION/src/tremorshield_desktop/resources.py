"""Resolve packaged and source-tree desktop resources consistently."""

from __future__ import annotations

from pathlib import Path
import sys


def resource_path(relative_path: str | Path) -> Path:
    """Return a bundled resource path or the corresponding repository path."""
    relative = Path(relative_path)
    if relative.is_absolute():
        raise ValueError("resource_path expects a relative resource path.")
    if getattr(sys, "frozen", False):
        base = Path(getattr(sys, "_MEIPASS"))
    else:
        base = Path(__file__).resolve().parents[3] / "07_DESKTOP_APPLICATION"
    return base / relative
