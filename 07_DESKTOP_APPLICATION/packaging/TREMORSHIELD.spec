# PyInstaller one-directory Windows package. Build using the root .venv.
import hashlib
from pathlib import Path
import sys

from PyInstaller.utils.hooks import collect_dynamic_libs, collect_submodules, copy_metadata


REPOSITORY_ROOT = Path(SPECPATH).resolve().parents[1]
DESKTOP_ROOT = REPOSITORY_ROOT / "07_DESKTOP_APPLICATION"
sys.path[:0] = [
    str(REPOSITORY_ROOT),
    str(DESKTOP_ROOT / "src"),
    str(REPOSITORY_ROOT / "06_ADAPTIVE_KALMAN_FILTER" / "src"),
]

model = REPOSITORY_ROOT / "05_ML_MODELS" / "models" / "random_forest" / "random_forest.joblib"
expected_hash = "072a70b25278044b60437ac13327b2f2c42679ba50f6ffe0b19ccdcd3d89fed8"
if not model.is_file() or model.stat().st_size != 221854034:
    raise RuntimeError("Approved Random Forest model is missing or has an unexpected size.")
with model.open("rb") as stream:
    if hashlib.file_digest(stream, "sha256").hexdigest() != expected_hash:
        raise RuntimeError("Approved Random Forest SHA-256 mismatch.")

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
    (str(DESKTOP_ROOT / "assets" / "tremorshield.ico"), "assets"),
    (str(model), "models"),
    (str(REPOSITORY_ROOT / "05_ML_MODELS" / "models" / "ml_schema.json"), "05_ML_MODELS/models"),
    (str(REPOSITORY_ROOT / "05_ML_MODELS" / "models" / "feature_columns.json"), "05_ML_MODELS/models"),
]
hiddenimports = collect_submodules("tremorshield_filter")
hiddenimports += [
    "05_ML_MODELS.common.feature_extraction",
    "05_ML_MODELS.common.windowing",
    "03_SYNTHETIC_TREMOR_GENERATION.src.features",
    "sklearn.pipeline", "sklearn.impute._base", "sklearn.ensemble._forest",
    "sklearn.tree._classes", "sklearn.tree._tree", "joblib",
]
for distribution in ("numpy", "scipy", "pandas", "scikit-learn", "joblib", "threadpoolctl"):
    datas += copy_metadata(distribution)

a = Analysis(
    [str(DESKTOP_ROOT / "packaging" / "entrypoint.py")],
    pathex=[str(REPOSITORY_ROOT), str(DESKTOP_ROOT / "src"), str(REPOSITORY_ROOT / "06_ADAPTIVE_KALMAN_FILTER" / "src")],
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
    [],
    exclude_binaries=True,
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
distribution = COLLECT(
    exe, a.binaries, a.datas,
    strip=False, upx=False, name="TREMORSHIELD",
)
