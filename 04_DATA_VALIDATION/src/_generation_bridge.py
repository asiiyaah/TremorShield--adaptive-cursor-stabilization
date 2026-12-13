"""Load the shared generation-stage config and geometry helpers by path."""

import importlib.util
import sys
from pathlib import Path


_GENERATION_SRC = (
    Path(__file__).resolve().parents[2]
    / "03_SYNTHETIC_TREMOR_GENERATION"
    / "src"
)
_PACKAGE_NAME = "_tremorshield_generation"

if _PACKAGE_NAME not in sys.modules:
    _package_init = _GENERATION_SRC / "__init__.py"
    _spec = importlib.util.spec_from_file_location(
        _PACKAGE_NAME,
        _package_init,
        submodule_search_locations=[str(_GENERATION_SRC)],
    )
    if _spec is None or _spec.loader is None:
        raise ImportError(
            f"Cannot load generation package from {_GENERATION_SRC}"
        )
    _package = importlib.util.module_from_spec(_spec)
    sys.modules[_PACKAGE_NAME] = _package
    _spec.loader.exec_module(_package)

from _tremorshield_generation.config import EPS_DT, TRIAL_KEYS, TremorConfig
from _tremorshield_generation.tremor_model import _unit_normals

__all__ = ["EPS_DT", "TRIAL_KEYS", "TremorConfig", "_unit_normals"]
