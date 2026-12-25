"""Optional native Windows title-bar appearance."""
import sys


def use_dark_title_bar(window):
    if sys.platform != "win32":
        return False
    from PySide6.QtWidgets import QApplication
    if QApplication.platformName() != "windows":
        return False
    try:
        import ctypes
        from ctypes import wintypes
        dwm = ctypes.WinDLL("dwmapi")
        setter = dwm.DwmSetWindowAttribute
        setter.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
        setter.restype = ctypes.c_long
        enabled = wintypes.BOOL(True)
        hwnd = int(window.winId())
        for attribute in (20, 19):
            if setter(hwnd, attribute, ctypes.byref(enabled), ctypes.sizeof(enabled)) == 0:
                return True
    except (OSError, AttributeError, ValueError):
        pass
    return False
