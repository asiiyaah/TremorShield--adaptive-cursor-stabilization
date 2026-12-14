"""Opt-in, per-user Windows sign-in launch registration."""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
from typing import Any


RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_VALUE_NAME = "TREMORSHIELD"


def startup_command(repository_root: str | Path | None = None) -> str:
    """Build the current app's Windows Run command without shell interpolation."""
    if getattr(sys, "frozen", False):
        return subprocess.list2cmdline([sys.executable])
    root = Path(repository_root) if repository_root is not None else Path(__file__).resolve().parents[3]
    script = root / "scripts" / "run_desktop.ps1"
    powershell = os.environ.get("WINDIR", r"C:\Windows") + r"\System32\WindowsPowerShell\v1.0\powershell.exe"
    return subprocess.list2cmdline([
        powershell,
        "-NoProfile",
        "-WindowStyle",
        "Hidden",
        "-File",
        str(script),
    ])


def is_startup_registered(*, platform_name: str | None = None, winreg_module: Any = None) -> bool:
    """Report whether this user's Windows Run key contains TREMORSHIELD."""
    platform = sys.platform if platform_name is None else platform_name
    if platform != "win32":
        return False
    if winreg_module is None:
        import winreg as winreg_module

    try:
        key = winreg_module.OpenKey(winreg_module.HKEY_CURRENT_USER, RUN_KEY, 0, winreg_module.KEY_QUERY_VALUE)
    except FileNotFoundError:
        return False
    try:
        value, _value_type = winreg_module.QueryValueEx(key, RUN_VALUE_NAME)
        return bool(value)
    except FileNotFoundError:
        return False
    finally:
        winreg_module.CloseKey(key)


def set_startup_registration(
    enabled: bool,
    *,
    platform_name: str | None = None,
    winreg_module: Any = None,
    command: str | None = None,
) -> None:
    """Set or remove the per-user Run value; no elevation is needed."""
    if not isinstance(enabled, bool):
        raise TypeError("enabled must be bool.")
    platform = sys.platform if platform_name is None else platform_name
    if platform != "win32":
        raise OSError("Run at Windows sign-in is only available on Windows.")
    if winreg_module is None:
        import winreg as winreg_module

    key = winreg_module.CreateKeyEx(
        winreg_module.HKEY_CURRENT_USER,
        RUN_KEY,
        0,
        winreg_module.KEY_SET_VALUE,
    )
    try:
        if enabled:
            winreg_module.SetValueEx(
                key,
                RUN_VALUE_NAME,
                0,
                winreg_module.REG_SZ,
                command or startup_command(),
            )
        else:
            try:
                winreg_module.DeleteValue(key, RUN_VALUE_NAME)
            except FileNotFoundError:
                pass
    finally:
        winreg_module.CloseKey(key)
