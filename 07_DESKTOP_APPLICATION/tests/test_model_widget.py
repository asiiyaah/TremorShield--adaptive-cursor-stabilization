import os
from pathlib import Path
import sys
import tempfile
from time import monotonic, sleep
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_ml_integration import make_deployment, FakeDownloader
from PySide6.QtWidgets import QApplication
from tremorshield_desktop.model_widget import ModelWidget
from tremorshield_desktop.services.model_manager import ModelManager


class ModelWidgetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt = QApplication.instance() or QApplication(["model-widget-tests"])

    def wait_for(self, predicate):
        end = monotonic() + 4
        while monotonic() < end:
            self.qt.processEvents()
            if predicate():
                return True
            sleep(.005)
        return False

    def test_unconfigured_is_informational(self):
        widget = ModelWidget(ModelManager(None))
        self.assertFalse(widget.install.isEnabled())
        self.assertFalse(widget.cancel.isEnabled())
        widget.start_install()
        self.assertIsNone(widget.worker)
        self.assertIn("No approved", widget.status.text())
        widget.deleteLater()

    def test_explicit_install_failure_retry_and_verified_cache(self):
        config, contents = make_deployment()
        with tempfile.TemporaryDirectory() as folder:
            manager = ModelManager(config, model_directory=folder,
                downloader=FakeDownloader(contents, failure=ConnectionError("offline")))
            widget = ModelWidget(manager)
            self.assertTrue(widget.install.isEnabled())
            widget.start_install()
            self.assertTrue(self.wait_for(lambda: widget.worker is None))
            self.assertIn("failed", widget.status.text().lower())
            manager.downloader = FakeDownloader(contents)
            widget.start_install()
            self.assertTrue(self.wait_for(lambda: widget.worker is None))
            self.assertIn("verified", widget.status.text())
            self.assertFalse(widget.install.isEnabled())
            widget.deleteLater()

    def test_cancel_does_not_publish_partial_cache(self):
        config, contents = make_deployment()
        class CancelDownloader:
            def download_file(self, *args, cancel_event=None, **kwargs):
                if not cancel_event.wait(3):
                    raise TimeoutError("test timeout")
                raise InterruptedError("cancelled")
        with tempfile.TemporaryDirectory() as folder:
            manager = ModelManager(config, model_directory=folder, downloader=CancelDownloader())
            widget = ModelWidget(manager)
            widget.start_install()
            widget.cancel_install()
            self.assertTrue(self.wait_for(lambda: widget.worker is None))
            self.assertIn("canceled", widget.detail.text())
            self.assertFalse(manager.cache_directory.exists())
            self.assertTrue(widget.install.isEnabled())
            widget.deleteLater()


if __name__ == "__main__":
    unittest.main()
