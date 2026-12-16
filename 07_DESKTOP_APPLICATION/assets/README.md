# Desktop application assets

The directory contains the application brand assets tremorshield.svg and tremorshield.ico used by the desktop window and PyInstaller package. The PyInstaller spec bundles the SVG and uses the ICO for the Windows executable icon.

Resource resolution is implemented in src/tremorshield_desktop/resources.py. Source and packaged paths differ by design. Portable tests check source resource resolution; the packaged build and native Windows icon display have not been verified in this audit.
