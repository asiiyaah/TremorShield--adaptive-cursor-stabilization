"""Offscreen checks for the desktop shell. No native runtime is started."""
import os
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from PySide6.QtCore import Qt
from PySide6.QtGui import QFontDatabase
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication
from tremorshield_desktop.about_widget import AboutWidget
from tremorshield_desktop.model_widget import ModelWidget
from tremorshield_desktop.services.model_manager import ModelManager, ModelStatus
from tremorshield_desktop.settings import AppSettings
from tremorshield_desktop.settings_widget import SettingsWidget
from tremorshield_desktop.theme import apply_application_theme
from tremorshield_desktop.widgets import DashboardWindow


class DesktopRedesignTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        if not QFontDatabase.families() and sys.platform == "win32":
            font = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / "segoeui.ttf"
            if font.exists():
                QFontDatabase.addApplicationFont(str(font))
        apply_application_theme(cls.app)

    def setUp(self):
        self.window = DashboardWindow()
        self.settings = SettingsWidget(AppSettings(), windows_startup_available=True)
        self.window.set_strength_controls(self.settings)
        self.window.set_settings_widget(self.settings)
        self.model = ModelWidget(ModelManager(None))
        self.window.set_model_widget(self.model)
        self.window.set_about_widget(AboutWidget())
        self.window.show()
        self.app.processEvents()

    def tearDown(self):
        self.window.hide()
        self.window.deleteLater()
        self.app.processEvents()

    def test_navigation_keyboard_smoothing_and_bypass(self):
        nav = self.window.tabs
        self.assertEqual([nav.tabText(i) for i in range(nav.count())],
                         ["Overview", "Settings", "ML Assistance", "Help / About"])
        nav.buttons[1].setFocus()
        QTest.keyClick(nav.buttons[1], Qt.Key.Key_Space)
        self.assertIs(nav.currentWidget(), self.settings)
        nav.buttons[0].click()
        self.settings.filter_strength.setFocus()
        original = self.settings.filter_strength.value()
        QTest.keyClick(self.settings.filter_strength, Qt.Key.Key_Right)
        self.assertEqual(self.settings.filter_strength.value(), original + 1)
        self.assertIn("Unsaved", self.window.strength_feedback.text())
        saved = []
        self.window.strengthSaveRequested.connect(saved.append)
        self.window._strength_button.click()
        self.assertEqual(saved, [original + 1])
        bypass = []
        self.window.bypassRequested.connect(lambda: bypass.append(True))
        nav.buttons[2].click()
        self.window.bypass_button.click()
        self.assertEqual(bypass, [True])
        self.assertFalse(self.window.overview_scroll.isAncestorOf(self.window.bypass_button))

    def test_responsive_pages(self):
        for size in ((1024, 768), (1280, 720), (1366, 768), (1920, 1080), (683, 512)):
            with self.subTest(size=size):
                self.window.resize(*size)
                for index in range(4):
                    self.window.tabs.setCurrentIndex(index)
                    self.app.processEvents()
                    self.assertTrue(self.window.bypass_button.isVisible())
                    self.assertLessEqual(self.window.overview_scroll.horizontalScrollBar().maximum(), 0)
                    if index == 1:
                        self.assertEqual(self.settings.scroll_area.horizontalScrollBar().maximum(), 0)

    def test_model_actions_follow_status(self):
        manager = self.model.manager
        manager.deployment = object()
        for status, install in ((ModelStatus.NOT_AVAILABLE, True), (ModelStatus.DOWNLOADING, False),
                                (ModelStatus.VERIFYING, False), (ModelStatus.READY, False),
                                (ModelStatus.ERROR, True)):
            manager._snapshot = SimpleNamespace(status=status, error=None, bytes_total=None, bytes_received=0)
            self.model.refresh()
            self.assertEqual(self.model.install.isEnabled(), install)
            self.assertFalse(self.model.cancel.isEnabled())
        self.assertEqual(self.model.install.text(), "Retry")


if __name__ == "__main__":
    unittest.main()
