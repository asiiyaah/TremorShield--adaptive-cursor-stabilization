from __future__ import annotations

import os
from pathlib import Path
import sys
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
DESKTOP_SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(DESKTOP_SRC))

from PySide6.QtWidgets import QApplication  # noqa: E402
from tremorshield_desktop import __version__  # noqa: E402
from tremorshield_desktop.about_widget import AboutWidget  # noqa: E402


class AboutWidgetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt_app = QApplication.instance() or QApplication(["tremorshield-about-tests"])

    def test_about_page_shows_version_brand_and_verification_status(self):
        widget = AboutWidget()
        self.addCleanup(widget.deleteLater)
        self.assertEqual(widget.windowTitle(), "")
        labels = [child.text() for child in widget.findChildren(__import__("PySide6.QtWidgets", fromlist=["QLabel"]).QLabel)]
        self.assertIn("TREMORSHIELD", labels)
        self.assertIn(f"Version {__version__}", labels)
        self.assertTrue(any("starts with stabilization OFF" in label for label in labels))
        icon = widget.findChild(__import__("PySide6.QtWidgets", fromlist=["QLabel"]).QLabel, "aboutIcon")
        self.assertIsNotNone(icon)
        self.assertFalse(icon.pixmap().isNull())


if __name__ == "__main__":
    unittest.main()
