"""Lazy adapter assembling Phase 06 filters with optional Win32 I/O."""

from __future__ import annotations

from dataclasses import replace
import sys
from pathlib import Path


def ensure_phase06_importable() -> Path:
    """Add the existing filter source tree to this process when needed."""
    if getattr(sys, "frozen", False):
        # PyInstaller has already bundled imported Phase 06 modules.
        return Path(getattr(sys, "_MEIPASS"))
    repository_root = Path(__file__).resolve().parents[3]
    phase_source = repository_root / "06_ADAPTIVE_KALMAN_FILTER" / "src"
    source_text = str(phase_source)
    if source_text not in sys.path:
        sys.path.insert(0, source_text)
    return phase_source


ensure_phase06_importable()

from tremorshield_filter.context import ScriptedContextProvider  # noqa: E402
from tremorshield_filter.filters.adaptive_kalman import AdaptiveKalmanFilter, RSAKFConfig  # noqa: E402
from tremorshield_filter.filters.ema import EmaFilter  # noqa: E402
from tremorshield_filter.filters.kalman import StandardKalmanFilter  # noqa: E402
from tremorshield_filter.pipeline import ContextAwareAdaptiveFilter  # noqa: E402
from tremorshield_filter.policy import ParameterPolicy  # noqa: E402
from tremorshield_filter.profiles import ProfileLoadResult  # noqa: E402
from tremorshield_filter.types import DiscontinuityReason, FilterParameters, MouseSample  # noqa: E402

from .settings import AppSettings  # noqa: E402


DEFAULT_FILTER_PARAMETERS = FilterParameters(
    process_noise=600.0,
    measurement_noise_px2=4.0,
    ema_alpha=0.30,
    min_dt_s=0.001,
    max_dt_s=0.20,
)


def parameters_for_settings(settings: AppSettings) -> FilterParameters:
    """Map bounded smoothing preference to Q/R; 50 preserves the defaults."""
    if not isinstance(settings, AppSettings):
        raise TypeError("settings must be AppSettings.")
    scale = 0.5 + settings.filter_strength / 100.0
    return replace(
        DEFAULT_FILTER_PARAMETERS,
        process_noise=DEFAULT_FILTER_PARAMETERS.process_noise / scale,
        measurement_noise_px2=DEFAULT_FILTER_PARAMETERS.measurement_noise_px2 * scale,
    )


class DesktopFilterPipeline:
    """Desktop mode boundary over existing Phase 06 filter implementations."""

    def __init__(self, mode: str, *, context_provider=None):
        if mode not in {"context_aware", "adaptive_kalman", "kalman", "ema"}:
            raise ValueError(f"Unsupported desktop filter mode: {mode!r}.")
        self.mode = mode
        self._context_provider = context_provider
        self._personalized = None
        self._filter = self._create_filter()
        self.last_context_source = "fallback" if mode == "context_aware" else "unavailable"
        self.last_context_decision = None

    def _create_filter(self):
        if self.mode == "context_aware":
            # Scripted empty contexts produce fallback status; they are not ML predictions.
            return ContextAwareAdaptiveFilter(
                self._context_provider or ScriptedContextProvider(()), ParameterPolicy())
        if self.mode == "adaptive_kalman":
            if self._personalized is None:
                return AdaptiveKalmanFilter()
            return AdaptiveKalmanFilter(config=RSAKFConfig(
                initial_position_variance_px2=self._personalized.initial_position_variance_px2,
                initial_velocity_variance_px2_s2=self._personalized.initial_velocity_variance_px2_s2,
            ))
        if self.mode == "kalman":
            if self._personalized is None:
                return StandardKalmanFilter()
            return StandardKalmanFilter(
                initial_position_variance_px2=self._personalized.initial_position_variance_px2,
                initial_velocity_variance_px2_s2=self._personalized.initial_velocity_variance_px2_s2,
            )
        return EmaFilter()

    def update(self, sample: MouseSample, parameters: FilterParameters):
        return self._update(sample, parameters)

    def context_diagnostics(self):
        """Read-only background snapshot of the last policy decision."""
        if self.mode != "context_aware":
            return None, 0
        policy = self._filter.policy
        return self.last_context_decision, (policy.confirmation_resets, dict.copy(policy.confirmation_reset_reasons))

    def update_timed(self, sample, parameters, timings):
        return self._update(sample, parameters, timings)

    def update_detailed(self, sample, parameters, timings, kalman_details):
        return self._update(sample, parameters, timings, kalman_details)

    def _update(self, sample, parameters, timings=None, kalman_details=None):
        effective = parameters
        if self._personalized is not None and self.mode != "context_aware":
            effective = self._personalized.filter_parameters(parameters)
        timed_update = getattr(self._filter, "update_timed", None)
        detailed_update = getattr(self._filter, "update_detailed", None)
        if kalman_details is not None and callable(detailed_update):
            result = detailed_update(sample, effective, timings, kalman_details)
        elif timings is not None and callable(timed_update):
            result = timed_update(sample, effective, timings)
        else:
            result = self._filter.update(sample, effective)
        self.last_context_source = result.interaction_source or "fallback"
        if self.mode == "context_aware":
            self.last_context_decision = (
                result.interaction_label, result.interaction_source, result.confidence_score,
                self._filter.policy.active_label, result.parameters.process_noise,
                result.parameters.measurement_noise_px2,
            )
        return result

    def reset(self, reason: DiscontinuityReason = DiscontinuityReason.MANUAL_RESET) -> None:
        self._filter.reset(reason)
        self.last_context_decision = None
        self.last_context_source = "fallback" if self.mode == "context_aware" else "unavailable"

    def motion_debug_state(self):
        """Copy the existing state only when an opt-in trace requests it."""
        filt = self._filter.filter if self.mode == "context_aware" else self._filter
        state = getattr(filt, "state", None)
        return None if state is None else tuple(map(float, state))

    def resynchronize_motion(self):
        if self.mode == "context_aware":
            self._filter.resynchronize_motion()
        else:
            self._filter.reset()

    def apply_profile(self, loaded: ProfileLoadResult) -> None:
        if not isinstance(loaded, ProfileLoadResult) or loaded.status != "loaded" or loaded.profile is None:
            raise ValueError("Only a successfully loaded Phase 06 profile can be applied.")
        if self.mode == "context_aware":
            self._filter.apply_profile(loaded)
        else:
            self._personalized = loaded.profile.personalized_parameters
            self._filter = self._create_filter()

    def reset_personalization(self) -> None:
        if self.mode == "context_aware":
            self._filter.reset_personalization()
        else:
            self._personalized = None
            self._filter = self._create_filter()


def create_default_runtime(settings: AppSettings | None = None, *, raw_event_sink=None, ml_manager=None):
    """Create native runtime on demand; importing this module installs nothing."""
    from tremorshield_filter.windows_io.win32 import create_win32_runtime

    settings = settings or AppSettings()
    import os
    trace = None
    if trace_path := os.environ.get("TREMORSHIELD_MOTION_TRACE_PATH"):
        from tremorshield_filter.windows_io.motion_trace import MotionTrace
        trace = MotionTrace(trace_path)
    bridge = None
    if ml_manager is not None:
        from .services.live_context import LiveContextBridge, ContextRuntime
        bridge = LiveContextBridge(ml_manager)
    pipeline = DesktopFilterPipeline("context_aware", context_provider=bridge)
    # The application owns a separate always-on keyboard-only hook for global
    # shortcuts, so the runtime must not install a second keyboard hook.
    runtime = create_win32_runtime(
        pipeline,
        parameters_for_settings(settings),
        hotkey_enabled=False,
        raw_event_sink=bridge if bridge is not None else raw_event_sink,
        motion_trace=trace,
    )
    return ContextRuntime(runtime, bridge) if bridge is not None else runtime
