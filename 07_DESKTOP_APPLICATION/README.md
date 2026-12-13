# 07_DESKTOP_APPLICATION

## Purpose
Provide the user-facing desktop application for TremorShield.

## Current status
**In progress; no GUI or native cursor operation has been verified.** The desktop service foundation now lives in `src/tremorshield_desktop/`. It includes validated local settings and an injected runtime lifecycle controller over the Phase 06 backend. The controller starts OFF and does not construct native Windows adapters until explicit activation. PySide6 tray/dashboard views, worker orchestration and executable packaging remain pending.

## Planned work
- Add the PySide6 entry point, tray controller and dashboard while keeping UI code separate from Phase 06 filtering.
- Add Qt workers around runtime, calibration, profile and diagnostics operations.
- Integrate ML interaction predictions only after a live interface is published by the independent ML workstream.
- Add accessible controls and connect bounded settings to backend behavior.
- Prepare, but do not claim verified, PyInstaller packaging.

Run the service tests with:

```powershell
& '.\05_ML_MODELS\.venv\Scripts\python.exe' -B -m unittest discover -s '07_DESKTOP_APPLICATION\tests' -v
```

The current service tests use fake runtimes and temporary files; they do not install hooks or move the physical cursor. Application startup remains OFF by design. See [Phase 06 development evidence](../06_ADAPTIVE_KALMAN_FILTER/DEVELOPMENT_PLAN.md) for the sub-step log.

## Review note
08_WEBSITE/index.html is a static preview and explicitly indicates its controls do not connect to a running application.
