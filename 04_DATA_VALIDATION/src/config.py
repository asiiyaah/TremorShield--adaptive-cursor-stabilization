"""Expose shared generation settings to the validation package."""

from src._generation_bridge import EPS_DT, TRIAL_KEYS, TremorConfig

__all__ = ["EPS_DT", "TRIAL_KEYS", "TremorConfig"]
