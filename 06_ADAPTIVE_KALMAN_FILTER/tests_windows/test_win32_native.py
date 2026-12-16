"""Opt-in passive native Win32 lifecycle checks; never intercept movement."""

from __future__ import annotations

import os
import sys
from pathlib import Path
import unittest
import sys

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from tremorshield_filter.windows_io.win32 import Win32MouseInputSource  # noqa: E402


_OPTED_IN = os.name == "nt" and os.environ.get("TREMORSHIELD_RUN_WIN32_IO_TESTS") == "1"


def _run_passive_hook_check(source, observe) -> None:
    """Pair a successful start with stop while preserving a test failure."""
    started = False
    try:
        source.start(lambda _event: False)
        started = True
        observe()
    finally:
        if started:
            had_test_error = sys.exc_info()[0] is not None
            try:
                source.stop()
            except Exception:
                if not had_test_error:
                    raise


@unittest.skipUnless(
    _OPTED_IN,
    "requires an explicitly opted-in interactive Windows session; native hooks are not started by default",
)
class NativeWindowsLifecycleTests(unittest.TestCase):
    def test_passive_hook_install_and_unhook(self):
        source = Win32MouseInputSource(hotkey_enabled=False)
        def observe():
            self.assertIs(source.dpi_awareness_applied, True)
            self.assertIsNotNone(source._thread)
        _run_passive_hook_check(source, observe)
        self.assertIsNone(source._thread)


if __name__ == "__main__":
    unittest.main()
