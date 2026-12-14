"""PyInstaller entry point that preserves the desktop package context."""

from tremorshield_desktop.application import main


if __name__ == "__main__":
    raise SystemExit(main())
