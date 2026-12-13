# 07_DESKTOP_APPLICATION

## Purpose
Provide the user-facing desktop application for TremorShield.

## Current status
**In progress; native Windows tray and cursor operation have not been verified.** The desktop package in `src/tremorshield_desktop/` includes validated persistent settings, a lazy Phase 06 runtime adapter, a PySide6 system-tray controller, compact controls, Overview/Calibration/Profiles/Settings tabs, Qt workers and a pass-through-only calibration capture service. Startup stays OFF. Windows sign-in launch is opt-in; calibration capture starts only after the user selects Start calibration; profile apply/reset never activates filtering. Diagnostics, About and executable packaging remain pending.

## Planned work
- Add diagnostics and About views connected to existing runtime data.
- Add remaining Qt workers around diagnostics operations.
- Integrate ML interaction predictions only after a live interface is published by the independent ML workstream.
- Add accessible controls and connect bounded settings to backend behavior.
- Prepare, but do not claim verified, PyInstaller packaging.

Run the service tests with:

```powershell
& '.\.venv\Scripts\python.exe' -B -m unittest discover -s '07_DESKTOP_APPLICATION\tests' -v
```

The current tests use fake runtimes/input sources, a mocked Windows registry and temporary files; they do not install native hooks or move the physical cursor. Application startup remains OFF by design. Settings persist per-user through an atomic JSON store; Windows sign-in launch is opt-in and registry behavior is mocked in portable tests. Calibration can only begin through an explicit user action and its callback always passes native events through. Profile loading and application are separate actions; profile application only targets a disabled pipeline or is held until a later explicit runtime start. See [Phase 06 development evidence](../06_ADAPTIVE_KALMAN_FILTER/DEVELOPMENT_PLAN.md) for the sub-step log.

Start the application from PowerShell with `scripts/run_desktop.ps1`. Opening the application, dashboard, calibration tab or profiles tab does not install a hook. Starting calibration explicitly installs the capture-only pass-through hook; enabling stabilization explicitly starts the output runtime. On non-Windows systems those native operations report an adapter error.

## Review note
08_WEBSITE/index.html is a static preview and explicitly indicates its controls do not connect to a running application.
