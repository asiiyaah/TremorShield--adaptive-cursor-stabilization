# 07_DESKTOP_APPLICATION

## Purpose
Provide the user-facing desktop application for TremorShield.

## Current status
**In progress; native Windows tray and cursor operation have not been verified.** The desktop package in `src/tremorshield_desktop/` includes validated persistent settings, a lazy Phase 06 runtime adapter, a PySide6 system-tray controller, compact controls, Overview/Calibration/Profiles/Settings/Diagnostics/About tabs, Qt workers and a pass-through-only calibration capture service. Startup stays OFF. Windows sign-in launch is opt-in; calibration capture starts only after the user selects Start calibration; profile apply/reset never activates filtering. Executable packaging remains pending.

## Planned work
- Prepare executable packaging and target-machine verification.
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

## Windows packaging

Build the standalone executable from the repository root with `scripts/build_desktop.ps1`; it uses the shared root `.venv` and writes `07_DESKTOP_APPLICATION/dist/TREMORSHIELD.exe`. Build the installer with `scripts/build_installer.ps1` after installing Inno Setup 7; set `INNO_SETUP_COMPILER` if `ISCC.exe` is not on `PATH` or in its default installation directory. The installer output is `07_DESKTOP_APPLICATION/packaging/output/TREMORSHIELD-Setup.exe`.

The installer is per-user and does not request administrator privileges. Start Menu shortcuts are installed; desktop shortcut and run-at-sign-in are optional unchecked tasks. The application starts with stabilization OFF, including when launched at sign-in. Closing the dashboard leaves the tray process running; the tray Exit command performs runtime shutdown. Settings, profiles and logs remain in the per-user `%APPDATA%\TREMORSHIELD` directory and are retained by uninstall. PyInstaller extraction paths are used only for bundled read-only resources. Packaging smoke tests only check safe OFF-state startup and exit; they do not install hooks or activate cursor output. Native hook and cursor output remain unverified.
