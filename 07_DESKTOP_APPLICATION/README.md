# 07_DESKTOP_APPLICATION

## Purpose
Provide the user-facing Windows tray application.

## Current status
The source contains dashboard navigation and Overview, Calibration, Profiles, Settings, Diagnostics and About views; persistent settings/profile services; a lazy runtime controller; model-management/inference interfaces; and packaging definitions. Startup is OFF. Calibration capture and runtime activation require explicit actions. Closing the dashboard hides the tray application; explicit Exit shuts down. Startup registration is opt-in.

When enabled, stabilization always uses automatic context-aware adaptive filtering. Users do not select the internal Kalman or EMA implementations. The Smoothing preference adjusts bounded base process and measurement noise: lower settings favor responsiveness and higher settings favor smoothing. It is not a percentage of tremor reduction. Legacy saved `filter_mode` values are ignored; other settings remain loadable.

Portable desktop tests use offscreen Qt and fake native/model adapters. They do not verify Windows notification-area behavior, hooks, registry, cursor output, real model loading or physical input. Production feature-window generation and live model wiring are absent. No production model is configured.

## Run and test
From repository root, use the shared .venv:
- Launch: scripts/run_desktop.ps1
- Tests: .venv/Scripts/python.exe -B -m unittest discover -s 07_DESKTOP_APPLICATION/tests -v
- ML interface tests: .venv/Scripts/python.exe -B -m unittest discover -s 07_DESKTOP_APPLICATION/tests -p test_ml_integration.py -v

Opening the application does not install a mouse hook. Calibration capture is explicit and passes physical movement through. Do not use cursor output as a setup check.

## Packaging
Packaging source is present at packaging/TREMORSHIELD.spec, packaging/TREMORSHIELD.iss, and repository scripts/build_desktop.ps1 and scripts/build_installer.ps1. The expected outputs are dist/TREMORSHIELD.exe and packaging/output/TREMORSHIELD-Setup.exe. Their build/install lifecycle was not verified in this audit. Inno Setup 7 is required for installer creation. Startup and desktop shortcut installer tasks are optional; stabilization remains OFF.
