# Desktop application assets

The directory contains the approved cursor-on-shield application icon in `tremorshield.svg` and `tremorshield.ico`. The Qt window and tray use the SVG (the tray adds a small status-color badge); PyInstaller and Inno Setup use the multi-size ICO for Windows executable, installer, and shortcuts. The SVG is bundled for both source and frozen resource resolution.

Resource resolution is implemented in src/tremorshield_desktop/resources.py. Source and packaged paths differ by design. Portable tests check source resource resolution; the packaged build and native Windows icon display have not been verified in this audit.
