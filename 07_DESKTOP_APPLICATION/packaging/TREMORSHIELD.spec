# PyInstaller one-file Windows package. Build using the repository root .venv.
from pathlib import Path
import sys

from PyInstaller.utils.hooks import collect_dynamic_libs, collect_submodules


REPOSITORY_ROOT = Path(SPECPATH).resolve().parents[1]
DESKTOP_ROOT = REPOSITORY_ROOT / "07_DESKTOP_APPLICATION"
sys.path[:0] = [
    str(DESKTOP_ROOT / "src"),
    str(REPOSITORY_ROOT / "06_ADAPTIVE_KALMAN_FILTER" / "src"),
]

binaries = collect_dynamic_libs("PySide6", search_patterns=[
    "Qt6Core.dll",
    "Qt6Gui.dll",
    "Qt6Widgets.dll",
    "Qt6Svg.dll",
    "qwindows.dll",
    "qsvg.dll",
    "qwindowsvistastyle.dll",
])
datas = [
    (str(DESKTOP_ROOT / "assets" / "tremorshield.svg"), "assets"),
]
hiddenimports = collect_submodules("tremorshield_filter")

a = Analysis(
    [str(DESKTOP_ROOT / "packaging" / "entrypoint.py")],
    pathex=[str(DESKTOP_ROOT / "src"), str(REPOSITORY_ROOT / "06_ADAPTIVE_KALMAN_FILTER" / "src")],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={"PySide6": {"plugins": ["platforms", "imageformats", "styles"]}},
    runtime_hooks=[],
    excludes=["PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.QtPdf"],
    noarchive=False,
    optimize=1,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="TREMORSHIELD",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(DESKTOP_ROOT / "assets" / "tremorshield.ico"),
)
