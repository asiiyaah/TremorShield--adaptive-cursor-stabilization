from __future__ import annotations

import os
from pathlib import Path
import sys
import tempfile
import time
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
DESKTOP_SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(DESKTOP_SRC))

from PySide6.QtWidgets import QApplication  # noqa: E402
from tremorshield_desktop.calibration_widget import CalibrationWidget  # noqa: E402
from tremorshield_desktop.profiles_widget import ProfilesWidget  # noqa: E402
from tremorshield_desktop.runtime_controller import RuntimeController, RuntimeStatus  # noqa: E402
from tremorshield_desktop.runtime_factory import DEFAULT_FILTER_PARAMETERS, ensure_phase06_importable  # noqa: E402
from tremorshield_desktop.services.calibration_capture import CalibrationCaptureService  # noqa: E402
from tremorshield_desktop.services.calibration_profiles import CalibrationProfileService  # noqa: E402
from tremorshield_desktop.widgets import DashboardWindow  # noqa: E402

ensure_phase06_importable()
from tremorshield_filter.calibration import CalibrationConfig, CalibrationState, CalibrationTask  # noqa: E402
from tremorshield_filter.profiles import ProfileStore  # noqa: E402
from tremorshield_filter.windows_io.events import MouseIoEvent  # noqa: E402


class FakeInputSource:
    def __init__(self):
        self.callback = None
        self.sequence = 0
        self.stop_calls = 0

    def start(self, callback):
        self.callback = callback

    def stop(self):
        self.stop_calls += 1

    def emit(self, *, stationary=False):
        self.sequence += 1
        event = MouseIoEvent(
            timestamp_s=1.0 + self.sequence * 0.01,
            x_px=0 if stationary else self.sequence,
            y_px=4 if stationary else self.sequence,
            sequence=self.sequence,
            kind="move",
        )
        return self.callback(event)


class CalibrationProfileWidgetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt_app = QApplication.instance() or QApplication(["tremorshield-ui-tests"])
        cls.qt_app.setQuitOnLastWindowClosed(False)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.source = FakeInputSource()
        self.created_sources = []

        def source_factory():
            self.created_sources.append(self.source)
            return self.source

        config = CalibrationConfig(
            minimum_samples=(2, 2, 2, 2),
            minimum_task_median_speed_px_s=0.0,
            minimum_precision_path_length_px=0.0,
            maximum_stationary_mean_speed_px_s=0.0,
        )
        capture = CalibrationCaptureService(source_factory, config=config)
        self.factory_calls = []
        self.controller = RuntimeController(lambda: self.factory_calls.append("runtime"))
        self.service = CalibrationProfileService(
            capture,
            ProfileStore(Path(self.temp.name) / "profiles"),
            self.controller,
            DEFAULT_FILTER_PARAMETERS,
        )

    def _wait(self, predicate, timeout=2.0):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            self.qt_app.processEvents()
            if predicate():
                return True
            time.sleep(0.003)
        self.qt_app.processEvents()
        return predicate()

    def test_calibration_screen_is_lazy_guided_and_shows_real_progress_and_results(self):
        widget = CalibrationWidget(
            self.service,
            confirm_cancel=lambda _parent: True,
            confirm_update=lambda _parent, _profile_id: True,
        )
        self.addCleanup(widget.deleteLater)
        widget.show()
        self.assertEqual(self.created_sources, [])
        widget.start_button.click()
        self.assertTrue(self._wait(lambda: widget._worker is None and widget.pages.currentWidget() is widget.task_page))
        self.assertEqual(self.created_sources, [self.source])
        self.assertEqual(widget.task_title.text(), "Baseline movement")

        for index, task in enumerate(CalibrationTask):
            progress = self.service.calibration_progress()
            self.assertEqual(progress.active_task, task)
            stationary = task == CalibrationTask.STATIONARY
            self.source.emit(stationary=stationary)
            self.source.emit(stationary=stationary)
            self.service.capture._queue.join()
            widget.refresh_progress()
            self.assertEqual(widget.progress_bar.value(), 100)
            widget.end_task_button.click()
            expected_task = tuple(CalibrationTask)[index + 1] if index + 1 < len(CalibrationTask) else None
            self.assertTrue(self._wait(lambda: widget._worker is None))
            if expected_task is not None:
                self.assertEqual(self.service.calibration_progress().active_task, expected_task)

        self.assertEqual(self.service.calibration_progress().state, CalibrationState.READY)
        self.assertFalse(widget.finish_button.isHidden())
        widget.finish_button.click()
        self.assertTrue(
            self._wait(lambda: widget._worker is None and widget.pages.currentWidget() is widget.results_page),
            msg=f"task={widget.task_status.text()} intro={widget.intro_status.text()} state={self.service.calibration_progress()}",
        )
        self.assertIn("4 of 4", widget.results_status.text())
        self.assertIn("Stationary Observation", widget.quality_details.text())

        widget.set_profile_id("ui-calibration")
        widget.save_profile_button.click()
        self.assertTrue(self._wait(lambda: widget._worker is None and "saved" in widget.results_status.text()))
        self.assertEqual(self.service.load_profile("ui-calibration").status, "loaded")
        first_session = self.service.load_profile("ui-calibration").profile.calibration_session_id
        self.service.calibration_result = _make_result()
        widget.results_status.setText("Updating profile…")
        widget.save_profile_button.click()
        self.assertTrue(self._wait(lambda: self.service.saved_calibration_session_id == "widget-calibration"))
        updated = self.service.load_profile("ui-calibration").profile
        self.assertEqual(updated.calibration_session_id, "widget-calibration")
        self.assertNotEqual(updated.calibration_session_id, first_session)
        self.assertEqual(self.source.stop_calls, 1)
        self.assertEqual(self.controller.snapshot.status, RuntimeStatus.OFF)
        self.assertEqual(self.factory_calls, [])

    def test_cancel_requires_explicit_confirmation_and_cleans_fake_source(self):
        confirmations = []
        answers = iter((False, True))
        widget = CalibrationWidget(
            self.service,
            confirm_cancel=lambda _parent: confirmations.append(True) or next(answers),
        )
        self.addCleanup(widget.deleteLater)
        widget.show()
        widget.start_button.click()
        self.assertTrue(self._wait(lambda: widget._worker is None and widget.pages.currentWidget() is widget.task_page))
        widget.cancel_button.click()
        self.assertEqual(self.service.calibration_progress().state, CalibrationState.COLLECTING)
        self.assertEqual(self.source.stop_calls, 0)
        widget.cancel_button.click()
        self.assertTrue(self._wait(lambda: widget._worker is None and widget.pages.currentWidget() is widget.intro_page))
        self.assertEqual(confirmations, [True, True])
        self.assertEqual(self.source.stop_calls, 1)
        self.assertEqual(self.service.calibration_progress().state, CalibrationState.FAILED)

    def test_profile_screen_lists_loads_applies_and_resets_without_runtime_activation(self):
        # Use the same fully exercised UI calibration flow to create a valid
        # Phase 06 profile, then test the management view against it.
        self.service.calibration_result = _make_result()
        profile = self.service.save_calibration("profile-ui")
        widget = ProfilesWidget(self.service, confirm_reset=lambda _parent: True)
        self.addCleanup(widget.deleteLater)
        widget.show()
        widget.refresh()
        self.assertTrue(self._wait(lambda: widget._worker is None and widget.profile_list.count() == 1))
        self.assertIn(profile.last_calibrated_at_utc[:10], widget.profile_list.item(0).text())
        self.assertIn("Last calibrated", widget.detail.text())

        widget.load_button.click()
        self.assertTrue(
            self._wait(lambda: widget._worker is None and "loaded" in widget.status.text()),
            msg=f"status={widget.status.text()} detail={widget.detail.text()} worker={widget._worker}",
        )
        self.assertTrue(widget.apply_button.isEnabled())
        widget.apply_button.click()
        self.assertTrue(self._wait(lambda: widget._worker is None and "applied" in widget.status.text()))
        self.assertEqual(self.service.pending_profile.profile.profile_id, "profile-ui")
        self.assertEqual(self.controller.snapshot.status, RuntimeStatus.OFF)
        self.assertEqual(self.factory_calls, [])

        widget.reset_button.click()
        self.assertTrue(self._wait(lambda: widget._worker is None and "reset" in widget.status.text()))
        self.assertIsNone(self.service.pending_profile)
        self.assertEqual(self.factory_calls, [])

        requested = []
        widget.recalibrationRequested.connect(requested.append)
        widget.recalibrate_selected()
        self.assertEqual(requested, ["profile-ui"])

    def test_dashboard_tabs_provide_direct_calibration_and_profile_navigation(self):
        dashboard = DashboardWindow()
        self.addCleanup(dashboard.deleteLater)
        calibration = CalibrationWidget(self.service, confirm_cancel=lambda _parent: False)
        profiles = ProfilesWidget(self.service, confirm_reset=lambda _parent: False)
        dashboard.set_calibration_widget(calibration)
        dashboard.set_profiles_widget(profiles)
        self.assertEqual([dashboard.tabs.tabText(i) for i in range(dashboard.tabs.count())], ["Overview", "Calibration", "Profiles"])
        dashboard.open_calibration()
        self.assertEqual(dashboard.tabs.currentWidget(), calibration)
        dashboard.open_profiles()
        self.assertEqual(dashboard.tabs.currentWidget(), profiles)


def _make_result():
    from tremorshield_filter.calibration import CalibrationSession
    from tremorshield_filter.types import MouseSample

    config = CalibrationConfig(
        minimum_samples=(2, 2, 2, 2),
        minimum_task_median_speed_px_s=0.0,
        minimum_precision_path_length_px=0.0,
        maximum_stationary_mean_speed_px_s=0.0,
    )
    session = CalibrationSession(config, session_id="widget-calibration")
    session.start()
    sequence = 0
    for task in CalibrationTask:
        session.start_task(task)
        for _ in range(2):
            sequence += 1
            stationary = task == CalibrationTask.STATIONARY
            session.add_sample(MouseSample(
                timestamp_s=sequence * 0.01,
                x_px=0 if stationary else float(sequence),
                y_px=0 if stationary else float(sequence),
                sequence=sequence,
            ))
        session.end_task()
    return session.finalize()


if __name__ == "__main__":
    unittest.main()
