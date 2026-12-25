# 07_DESKTOP_APPLICATION

## Purpose
Provide the user-facing Windows tray application.

## Current status
The dashboard provides Overview, Profiles, Settings and About. Technical
Diagnostics are available with `TREMORSHIELD_DEV_DIAGNOSTICS=1`. Startup is
OFF. Closing the dashboard hides the tray application by default. Explicit
Exit shuts down. Startup registration is opt-in.

The desktop no longer collects calibration data. Existing profiles remain
available for explicit loading, application while filtering is off or
bypassed, and reset. The default runtime uses its built-in parameters.
Profile files are preserved in their existing format and location.

On first launch, the welcome screen explains planned ML context detection and the current unavailable model state. Continuing records the acknowledgement and opens the dashboard. Later launches skip the welcome. The application never downloads a model automatically; the release deployment configuration is intentionally unset. Until an approved model and feature-window integration exist, interaction context uses the motion-feature fallback and ML is not active.

When enabled, stabilization always uses automatic context-aware adaptive filtering. Users do not select the internal Kalman or EMA implementations. The Smoothing preference adjusts bounded base process and measurement noise: lower settings favor responsiveness and higher settings favor smoothing. It is not a percentage of tremor reduction. Legacy saved `filter_mode` values are ignored; other settings remain loadable.

Portable desktop tests use offscreen Qt and fake native/model adapters. They do not verify Windows notification-area behavior, hooks, registry, cursor output, real model loading or physical input. Experimental feature extraction and observational inference remain available through the separate opt-in diagnostic entry point. No production model is configured.

## Run and test
From repository root, use the shared .venv:
- Launch: scripts/run_desktop.ps1
- Tests: .venv/Scripts/python.exe -B -m unittest discover -s 07_DESKTOP_APPLICATION/tests -v
- ML interface tests: .venv/Scripts/python.exe -B -m unittest discover -s 07_DESKTOP_APPLICATION/tests -p test_ml_integration.py -v

Opening the application does not install a mouse hook or activate stabilization. On Windows it registers the keyboard-only ON/OFF shortcut hook. Do not use cursor output as a setup check.

## Packaging
Packaging source is present at packaging/TREMORSHIELD.spec, packaging/TREMORSHIELD.iss, and repository scripts/build_desktop.ps1 and scripts/build_installer.ps1. The expected outputs are dist/TREMORSHIELD.exe and packaging/output/TREMORSHIELD-Setup.exe. Their build/install lifecycle was not verified in this audit. Inno Setup 7 is required for installer creation. Startup and desktop shortcut installer tasks are optional; stabilization remains OFF.

# Controlled native Windows validation plan

Portable tests and mocked Windows APIs do not verify real system-wide hook or cursor behavior. Before treating desktop-wide stabilization as verified, run this controlled check on the target Windows account with stabilization initially OFF and emergency bypass available:

Global keyboard controls are available while the dashboard is minimized or another ordinary desktop application is focused: **Ctrl+Alt+S** turns stabilization ON, and **Ctrl+Alt+D** turns it OFF. Stabilization remains OFF by default. The keyboard hook passes key events through to the focused application; if hook registration fails, the tray reports the failure and the application log records its details. Emergency bypass remains available through the application controls and existing safety mechanisms, with no emergency-bypass keyboard shortcut.

1. Turn stabilization ON from the dashboard, confirm Overview reports the global input hook and worker healthy, and inspect Diagnostics for filtering enabled and the current context fallback.
2. Move, click, select, and drag in Calculator, a browser, Microsoft Word, and File Explorer. Switch focus repeatedly while moving; confirm the same state remains active and keyboard input is unchanged.
3. Test ordinary movement, deliberate fast movement, and a short held drag. Then test cursor positions at each reachable desktop corner and edges. On multi-monitor systems, repeat on left/above monitors with negative virtual origins and across monitors with different scaling.
4. Watch Overview and Diagnostics for bypasses, queue pressure, coordinate fallback counts, worker/hook health, and output errors. Confirm a coordinate fallback preserves the raw cursor position for that sample and does not falsely report filtering as faulted.
5. If cursor output becomes unexpected, use Emergency bypass immediately. Confirm raw pass-through and only retry after checking mouse/button state and acknowledging any output recovery prompt.
6. Repeat after a display topology or scaling change only as a separate test, noting that native mixed-DPI, remote-desktop, secure-desktop, and elevated-app behavior is not guaranteed by mock tests.

Do not perform this test on unsaved or safety-critical work. Record Windows version, monitor layout/scales, application, visible runtime status, and whether the issue reproduces; do not record screen contents or mouse coordinates in the diagnostic log.
