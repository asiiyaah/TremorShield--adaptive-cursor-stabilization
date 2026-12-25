# TREMORSHIELD Developer Setup

This guide sets up one repository-wide Python environment for the data/ML tools, Phase 06 filter, desktop application, and their portable tests. It is based on the current repository files. The desktop ML backend and native cursor behavior are not yet verified; completing setup does not load a model or enable cursor filtering.

## A. Prerequisites

### Required

- **Windows 10 or 11, 64-bit** for building/running the tray application and any native Windows hook work. The Phase 06 Windows I/O documentation states a conservative Windows 10 version 1803+ target, pending a release decision. Native hook and cursor output have not been verified across Windows configurations. Portable tests do not use the native hook, although this checkout does not declare a formal non-Windows support matrix.
- **Python 3.12, 64-bit**, including the Windows `py` launcher. Repository setup uses `py -3.12`; the unified lock is labeled for Python 3.12, and ML metadata records scikit-learn 1.6.1 / NumPy 2.4.6. No `pyproject.toml`, `setup.py`, or `.python-version` defines another Python range.
- **Git for Windows**, with access to the repository remote.
- **PowerShell** for repository setup, launch, and build scripts. Windows PowerShell 5.1 or PowerShell 7 can run the checked-in `.ps1` scripts.

### Optional

- Visual Studio Code or another Python-capable IDE/editor.
- **Inno Setup 7** to build the Windows installer. The standalone executable build only requires the Python dependencies in the shared environment; the installer script can also find Inno Setup 6, though the documented setup targets 7. Set `INNO_SETUP_COMPILER` if `ISCC.exe` is not on `PATH` or in a recognized install directory.
- The `py` launcher can be replaced with an explicitly selected Python 3.12 executable when creating `.venv`, but the checked-in setup script expects `py` or a `python` command.

No C/C++ compiler or separate Windows API package is declared as a prerequisite. Phase 06 uses Python `ctypes` for Win32 calls; PySide6 and PyInstaller are installed as wheels from the shared lock.

## B. Clone and select a branch

The configured repository remote is `https://github.com/ryukkz/TremorShield.git`. Coordinate branch selection with the team before starting integration work; do not assume `main` is the work branch.

```powershell
git clone https://github.com/ryukkz/TremorShield.git
Set-Location TremorShield
git remote -v
git fetch --all --prune
git branch --all
```

The integration branch present in this checkout is `feature/adaptive-kalman-desktop`. Confirm with the team that it is still the assigned branch, then:

```powershell
git switch feature/adaptive-kalman-desktop
git pull --ff-only
git status --short --branch
```

If the team assigns another branch, use that name instead. Before any pull or branch change in an existing checkout, inspect `git status` and preserve local changes. Do not work directly on another teammate's branch or merge into `main` without agreement.

## C. Create and activate the shared virtual environment

All project phases use the repository-root `.venv`. Do not create phase-local environments.

From the repository root in PowerShell:

If `.venv` already exists, inspect its interpreter first and preserve it; do not recreate it as part of onboarding. The following creation command is for a clean checkout without `.venv`:

```powershell
py -3.12 -B -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python --version
python -c "import sys; print(sys.executable); print(sys.prefix)"
```

Install the resolved repository dependencies as described in section D. When finished:

```powershell
deactivate
```

Activation is optional. Commands can use `.\.venv\Scripts\python.exe` directly, which avoids PowerShell execution-policy issues and makes the interpreter explicit.

Command Prompt equivalents:

```bat
py -3.12 -B -m venv .venv
.venv\Scripts\activate.bat
python -m pip install --upgrade pip
python --version
python -c "import sys; print(sys.executable); print(sys.prefix)"
deactivate
```

The existing `scripts/setup.ps1` creates `.venv` if absent, installs `requirements-lock.txt`, and runs `pip check`:

```powershell
.\scripts\setup.ps1
```

On a fresh machine, the direct `py -3.12` commands above make the required interpreter selection explicit. The setup script does not install Python itself. If the Python Launcher is unavailable, verify that `python --version` is 3.12 before running the setup script; its fallback to a `python` command does not independently enforce the version. Alternatively, invoke the installed Python 3.12 executable explicitly to create `.venv`.

## D. Dependencies and installation

The repository already has a shared dependency layout; no new dependency file is needed for onboarding.

| File | Purpose |
| --- | --- |
| `requirements-lock.txt` | Canonical, resolved, pinned environment for Python 3.12. This is the reproducible install source. |
| `requirements.txt` | Convenience entry point to `requirements/all.txt`. |
| `requirements/all.txt` | Includes shared base, ML, collector and desktop groups. |
| `requirements/base.txt` | NumPy, pandas and SciPy used by shared data/filter phases. |
| `requirements/ml.txt` | Base plus joblib, scikit-learn, plotting, and Hugging Face Hub dependencies. |
| `requirements/collector.txt` | Includes `01_DATA_COLLECTION/backend/requirements.txt`. |
| `requirements/desktop.txt` | PySide6 Essentials and PyInstaller. |
| `05_ML_MODELS/requirements*.txt`, `02_DATA_CLEANING/requirements.txt` | Compatibility entry points forwarding to root groups/lock; they do not define separate environments. |

For the complete developer setup, install the lock once in the root `.venv`:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe -m pip check
```

Or use `.\scripts\setup.ps1`, which performs the locked installation and consistency check. `requirements-lock.txt` is the reproducible choice; `requirements.txt` is a group-based convenience declaration and resolves transitive packages at install time.

For a smaller task-specific install, use the existing groups in the same `.venv`, for example `pip install -r requirements/base.txt -r requirements/desktop.txt`. The full lock is recommended for running all project tests. Do not install both legacy phase locks into a second venv.

There is no separate production ML inference requirements file yet. The current model manager uses the standard library HTTP client, and no real model backend has been supplied. ML development dependencies are present in the full lock, but that does not prove a future model's serialization/runtime dependencies are packaged correctly. `huggingface_hub` is included in the ML group for ML tools; current desktop downloading is implemented separately and does not require it.

## E. Verify the environment

Run these from the repository root after installation:

```powershell
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\python.exe -c "import sys; print(sys.executable); assert sys.version_info[:2] == (3, 12)"
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -c "import numpy, pandas, scipy, sklearn, PySide6; print('NumPy', numpy.__version__); print('pandas', pandas.__version__); print('SciPy', scipy.__version__); print('scikit-learn', sklearn.__version__); print('PySide6', PySide6.__version__)"
```

The expected interpreter path ends in `TremorShield\.venv\Scripts\python.exe`. On Windows, `ctypes.windll` is available from the standard library. The native adapter does not need `pywin32`; it imports Windows APIs only when native operations are explicitly created.

## F. Run the desktop application

From the repository root in PowerShell:

```powershell
.\scripts\run_desktop.ps1
```

The script sets `PYTHONPATH` for the desktop and Phase 06 source trees and runs `python -m tremorshield_desktop` through the shared `.venv`. The package also has a module entry point, but the script is the verified source-tree launch command.

The tray application starts with stabilization OFF. Closing the dashboard hides it; use the tray menu's **Exit** action to shut down and release application resources. Do not use real cursor output as a setup check.

On Windows, user data is stored under `%APPDATA%\TREMORSHIELD`:

- `settings.json` — persisted preferences.
- `profiles\` — saved profiles by default; the user can select another directory.
- `logs\tremorshield.log` — application log.
- `models\` — model cache location defined by `ModelManager` when a trusted deployment is configured.

The cache may not exist until a configured model is prepared. Source assets are read from the repository; packaged assets are bundled separately from persistent user data.

Phase 06 replay/experiments are available through Python modules and scripts under `06_ADAPTIVE_KALMAN_FILTER/experiments/` and the package source. See `06_ADAPTIVE_KALMAN_FILTER/README.md` and `DEVELOPMENT_PLAN.md` for supported replay commands; most experiment scripts write reports and are not needed to launch the desktop app.

The documented seeded Stage 4 run is:

```powershell
.\.venv\Scripts\python.exe -B 06_ADAPTIVE_KALMAN_FILTER\experiments\run_stage4_validation.py
```

It writes `06_ADAPTIVE_KALMAN_FILTER/experiments/results/stage4_validation.json`; inspect the script and existing output before rerunning if you need to preserve a prior report.

## G. Tests

Run from the repository root with the shared interpreter:

```powershell
# Root repository contract/artifact/collector tests
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v

# Phase 06 portable filter and mocked Windows I/O tests
.\.venv\Scripts\python.exe -B -m unittest discover -s 06_ADAPTIVE_KALMAN_FILTER\tests -v

# Desktop tests, including fake ML integration tests
.\.venv\Scripts\python.exe -B -m unittest discover -s 07_DESKTOP_APPLICATION\tests -v

# Focused ML integration contract/manager/worker tests
.\.venv\Scripts\python.exe -B -m unittest discover -s 07_DESKTOP_APPLICATION\tests -p test_ml_integration.py -v
```

There is no repository-wide pytest configuration or one-command recursive test target. Run all three suites for a broad portable check. The root model-artifact tests use temporary fake bytes and mocks; they do not deserialize the repository's model artifacts. The desktop ML tests use fake downloaders/backends; they do not contact Hugging Face or load a real model.

Audit run on 2026-12-16: root suite completed 37/37 tests successfully using the shared root .venv. The previously recorded 21/22 failure describes an older checkout/run and is superseded by this result; rerun all documented suites after source changes. Root tests use fixtures/mocks and do not deserialize supplied model artifacts.

The opt-in native test at `06_ADAPTIVE_KALMAN_FILTER/tests_windows/test_win32_native.py` installs a passive native mouse hook and uninstalls it. It is skipped by default and is not part of setup verification. Do not run it as a routine environment check. It requires an interactive Windows session and explicit opt-in; it is not a cursor-output test. Portable mocks do not verify native hook behavior.

## H. ML integration prerequisites

Read [ML_INTEGRATION_CONTRACT.md](ML_INTEGRATION_CONTRACT.md) before changing the ML boundary. It documents:

- `services/ml_contract.py`: `FeatureVector`, deployment records, model and prediction contracts, and the current 46-feature ordering.
- `services/model_manager.py`: pinned artifact downloads, digest checks, per-user cache and offline reuse. It does not deserialize a model.
- `services/inference_service.py`: dedicated asynchronous worker with a bounded pending window queue.
- `services/prediction_adapter.py`: model/schema/label/sequence/time checks and conversion to Phase 06 `InteractionContext`.
- Feature schema: `05_ML_MODELS/models/feature_columns.json`.
- Training metadata: `05_ML_MODELS/models/training_metadata.json`.

The offline window configuration is in `05_ML_MODELS/common/windowing.py`; a production desktop feature-window builder and stable shared extractor API are not available. Browser `clientX/clientY` training coordinates and Windows physical desktop pixels have unresolved scale semantics. The ML teammate must provide an agreed shared extractor, coordinate/event/timestamp rules, versioned schema, and golden event-to-feature fixtures with an approved numeric tolerance before live features can be integrated. Do not create a second feature implementation or invent conversion rules.

`ML_TEAM_HANDOFF.md` is not present in this checkout. The handoff requirements are being maintained in `ML_INTEGRATION_CONTRACT.md` itself. The actual model backend is not integrated; onboarding must not download a model automatically.

## I. Model and Hugging Face status

Future deployment requires a repository ID, immutable revision, exact artifact layout, model/schema versions, pinned runtime, and a trusted digest for every downloaded file. `ModelManager` caches per-user under `%APPDATA%\TREMORSHIELD\models` and can reuse a verified compatible cache while offline. A download requires an explicitly supplied deployment configuration; no model is configured by default.

Hash checking does not establish artifact authenticity. Trusted hashes must arrive through an independently authenticated/signed release channel. Do not load arbitrary `.joblib`/pickle files or fetch a model during developer setup. Model artifacts present in `05_ML_MODELS/models/` are not proof of approved release provenance or desktop compatibility. Production backend, artifact trust configuration, feature parity, and actual inference remain pending.

## J. Git workflow

Use the branch assigned by the team. Before starting work:

```powershell
git status --short --branch
git fetch origin --prune
git branch --all
```

After coordinating the branch name:

```powershell
git switch <assigned-feature-branch>
git pull --ff-only
```

Preserve existing uncommitted work. Review `git diff` and `git diff --cached` before staging; stage only intended files. Commit verified logical changes with a clear message. Coordinate changes to ML/filter contracts with the owning teammate. Do not switch another developer's checkout, merge/rebase/reset/stash over their work, or merge to `main` without team agreement.

## K. Troubleshooting

| Problem | Safe next step |
| --- | --- |
| `py` or Python is not found | Install 64-bit Python 3.12 from the approved source with the Python Launcher option, reopen PowerShell, and verify `py -3.12 --version`. Do not silently build `.venv` with another version. |
| Wrong interpreter is active | Use `deactivate`, then run `py -3.12 -m venv .venv` only if `.venv` does not already exist, or explicitly invoke `.\.venv\Scripts\python.exe`. Do not delete an existing environment without inspecting it. |
| PowerShell blocks activation | Activation is optional. Use the root `.venv\Scripts\python.exe` directly; avoid changing the machine-wide execution policy. |
| Missing or conflicting package | From the repository root, run the locked install and `pip check` using `.venv`; report the exact error and Python version if it remains. Do not add ad hoc packages to the lock without review. |
| PySide6 import/window problem | Confirm `PySide6-Essentials` is installed from the root lock, run the desktop test suite, and launch through `scripts/run_desktop.ps1`. For Qt plugin errors, include the full diagnostic and Windows version when asking for help. |
| Desktop/Phase 06 import error | Run from the repository root and use `scripts/run_desktop.ps1`, which configures `PYTHONPATH`; run tests from their documented discovery roots. Do not copy source folders into site-packages. |
| Test discovery finds no tests | Check the exact `-s` directory and use the root `.venv` Python. Native tests use a separate `tests_windows` directory and are intentionally excluded from portable discovery. |
| Win32 permissions/hook issue | First separate portable mock failures from native failures. Do not elevate privileges or repeatedly install hooks as a workaround. Native behavior is not verified; coordinate a controlled Windows test with the maintainer. |
| Model artifact missing or rejected | Normal app setup and tests do not require a model. Ask the ML teammate for an approved immutable release and authenticated trust metadata. Never bypass hash checks or load an untrusted pickle artifact. |
| Hugging Face download fails | No download is part of onboarding. Verify that the release supplied the correct repository/revision, access method and trusted manifest; preserve the offline app path and ask the release owner if metadata is missing. |
| Installer cannot be built | The executable build and tests do not require Inno Setup. Install the approved Inno Setup version or set `INNO_SETUP_COMPILER` to its `ISCC.exe`, then rerun the installer script. |

## Build commands

These optional Windows packaging commands use the same root `.venv`:

```powershell
.\scripts\build_desktop.ps1
.\scripts\build_installer.ps1  # requires Inno Setup / ISCC.exe
```

The executable is written to `07_DESKTOP_APPLICATION/dist/TREMORSHIELD.exe`; the installer is `07_DESKTOP_APPLICATION/packaging/output/TREMORSHIELD-Setup.exe`. Packaging checks do not verify native hooks, cursor output, or real model inference.


### Developer diagnostics

Set `$env:TREMORSHIELD_DEV_DIAGNOSTICS = "1"` before launching the desktop
to show the technical Diagnostics tab and overview health indicators.
Remove the environment variable to restore the ordinary interface.
Diagnostics do not start stabilization. Existing profile files can still
be loaded and applied explicitly while the filter is off or bypassed.
