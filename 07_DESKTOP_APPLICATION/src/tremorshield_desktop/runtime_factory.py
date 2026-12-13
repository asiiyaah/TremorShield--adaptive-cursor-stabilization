"""Lazy adapter assembling the existing Phase 06 core with Win32 I/O."""

from __future__ import annotations

import sys
from pathlib import Path

def ensure_phase06_importable() -> Path:
    """Add the existing filter source tree to this process when needed."""
    repository_root = Path(__file__).resolve().parents[3]
    phase_source = repository_root / "06_ADAPTIVE_KALMAN_FILTER" / "src"
    source_text = str(phase_source)
    if source_text not in sys.path:
        sys.path.insert(0, source_text)
    return phase_source


ensure_phase06_importable()

from tremorshield_filter.types import FilterParameters  # noqa: E402


DEFAULT_FILTER_PARAMETERS = FilterParameters(
    process_noise=600.0,
    measurement_noise_px2=4.0,
    ema_alpha=0.30,
    min_dt_s=0.001,
    max_dt_s=0.20,
)


def create_default_runtime():
    """Create native runtime on demand; importing this module installs nothing."""
    ensure_phase06_importable()

    from tremorshield_filter.context import ScriptedContextProvider
    from tremorshield_filter.pipeline import ContextAwareAdaptiveFilter
    from tremorshield_filter.policy import ParameterPolicy
    from tremorshield_filter.windows_io.win32 import create_win32_runtime

    # Empty scripted provider deliberately yields fallback context. This is no
    # classifier output and keeps live ML inference outside filter/runtime code.
    pipeline = ContextAwareAdaptiveFilter(ScriptedContextProvider(()), ParameterPolicy())
    return create_win32_runtime(pipeline, DEFAULT_FILTER_PARAMETERS)
