# 07_DESKTOP_APPLICATION

## Purpose
Provide the user-facing desktop application for TremorShield.

## Current status
**In progress; native Windows tray and cursor operation have not been verified.** The desktop package in `src/tremorshield_desktop/` includes validated local settings, a lazy Phase 06 runtime adapter, a PySide6 system-tray controller, compact controls, an overview dashboard, Qt workers for runtime actions and a pass-through-only calibration capture service. Startup stays OFF and neither the input hook nor runtime is created until the user explicitly starts calibration or activates stabilization. Calibration/profile screens, settings UI, diagnostics and executable packaging remain pending.

## Planned work
- Add navigable calibration, profile, settings, diagnostics and about views connected to existing backend services.
- Add Qt workers around calibration, profile loading and diagnostics operations.
- Integrate ML interaction predictions only after a live interface is published by the independent ML workstream.
- Add accessible controls and connect bounded settings to backend behavior.
- Prepare, but do not claim verified, PyInstaller packaging.

Run the service tests with:

```powershell
& '.\.venv\Scripts\python.exe' -B -m unittest discover -s '07_DESKTOP_APPLICATION\tests' -v
```

The current tests use fake runtimes/input sources and temporary files; they do not install native hooks or move the physical cursor. Application startup remains OFF by design. Calibration can only begin through an explicit service call and its callback always passes native events through. See [Phase 06 development evidence](../06_ADAPTIVE_KALMAN_FILTER/DEVELOPMENT_PLAN.md) for the sub-step log.

Start the current application shell from PowerShell with `scripts/run_desktop.ps1`. It creates a tray icon and dashboard shell, but no native hook is installed until the user explicitly asks to turn stabilization ON. On non-Windows systems that explicit request will report an adapter error.

## Review note
08_WEBSITE/index.html is a static preview and explicitly indicates its controls do not connect to a running application.
