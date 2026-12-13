from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
import sys
import tempfile
import unittest

DESKTOP_SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(DESKTOP_SRC))

from tremorshield_desktop.runtime_controller import RuntimeController  # noqa: E402
from tremorshield_desktop.runtime_controller import RuntimeStatus
from tremorshield_desktop.runtime_factory import ensure_phase06_importable
from tremorshield_desktop.services.calibration_capture import CalibrationCaptureService
from tremorshield_desktop.services.calibration_profiles import CalibrationProfileService

ensure_phase06_importable()

from tremorshield_filter.calibration import (  # noqa: E402
    CalibrationConfig,
    CalibrationSession,
    CalibrationTask,
)
from tremorshield_filter.profiles import ProfileStore  # noqa: E402
from tremorshield_filter.types import FilterParameters, MouseSample  # noqa: E402


class FakeInputSource:
    def __init__(self):
        self.callback = None
        self.sequence = 0
        self.stopped = 0

    def start(self, callback):
        self.callback = callback

    def stop(self):
        self.stopped += 1

    def emit(self, *, stationary=False):
        self.sequence += 1
        event_type = __import__("tremorshield_filter.windows_io.events", fromlist=["MouseIoEvent"]).MouseIoEvent
        event = event_type(
            timestamp_s=1 + self.sequence * 0.01,
            x_px=5 if stationary else self.sequence,
            y_px=5 if stationary else self.sequence,
            sequence=self.sequence,
            kind="move",
        )
        return self.callback(event)


def make_calibration_result(session_id: str = "test-calibration"):
    config = CalibrationConfig(
        minimum_samples=(2, 2, 2, 2),
        minimum_task_median_speed_px_s=0.0,
        minimum_precision_path_length_px=0.0,
        maximum_stationary_mean_speed_px_s=0.0,
    )
    session = CalibrationSession(config, session_id=session_id)
    session.start()
    sequence = 0
    for task in CalibrationTask:
        session.start_task(task)
        for index in range(2):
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


class FakePipeline:
    def __init__(self):
        self.applied = []
        self.reset_count = 0

    def apply_profile(self, loaded):
        self.applied.append(loaded)

    def reset_personalization(self):
        self.reset_count += 1


class FakeRuntime:
    def __init__(self):
        self.enabled = False
        self.pipeline = FakePipeline()

    def start(self):
        pass

    def enable(self, *, acknowledge_output_recovery=False):
        self.enabled = True

    def emergency_bypass(self, reason="emergency_bypass"):
        self.enabled = False

    def disable(self):
        self.enabled = False

    def stop(self, timeout_s=2.0):
        self.enabled = False
        return True


class CalibrationProfileServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store = ProfileStore(Path(self.temp.name) / "profiles")
        self.factory_calls = 0

        def factory():
            self.factory_calls += 1
            return FakeRuntime()

        self.controller = RuntimeController(factory)
        source = FakeInputSource()
        self.capture = CalibrationCaptureService(lambda: source)
        self.service = CalibrationProfileService(
            self.capture,
            self.store,
            self.controller,
            FilterParameters(600.0, 4.0, 0.3, 0.001, 0.2),
            max_profile_age_days=365.0,
        )

    def test_create_update_list_and_load_use_phase06_profile_format(self):
        self.service.calibration_result = make_calibration_result("first-session")
        created = self.service.save_calibration("asiya-laptop")
        self.assertEqual(created.profile_id, "asiya-laptop")
        self.assertTrue(self.store._path("asiya-laptop").exists())
        original_created_at = created.created_at_utc

        self.service.calibration_result = make_calibration_result("second-session")
        updated = self.service.save_calibration("asiya-laptop")
        self.assertEqual(updated.calibration_session_id, "second-session")
        self.assertEqual(updated.created_at_utc, original_created_at)

        entries = self.service.list_profiles()
        self.assertEqual([item.profile_id for item in entries], ["asiya-laptop"])
        self.assertEqual(entries[0].loaded.status, "loaded")
        self.assertEqual(self.service.load_profile("asiya-laptop").status, "loaded")

    def test_missing_invalid_expired_and_corrupt_profiles_are_reported(self):
        missing = self.service.load_profile("does-not-exist")
        self.assertEqual(missing.status, "missing")
        with self.assertRaises(ValueError):
            self.service.load_profile("invalid profile id")

        old = make_calibration_result("old-session")
        old = replace(
            old,
            started_at_utc="2020-01-01T00:00:00Z",
            completed_at_utc="2020-01-01T00:01:00Z",
        )
        from tremorshield_filter.profiles import create_profile

        self.store.save(create_profile(old, self.service.defaults, profile_id="expired"))
        expired = self.service.load_profile(
            "expired", now_utc=datetime(2026, 1, 1, tzinfo=timezone.utc)
        )
        self.assertEqual(expired.status, "expired")

        self.store.directory.mkdir(parents=True, exist_ok=True)
        self.store._path("corrupt").write_text("{not-json", encoding="utf-8")
        corrupt = self.service.load_profile("corrupt")
        self.assertEqual(corrupt.status, "corrupt")
        entries = {entry.profile_id: entry.loaded.status for entry in self.service.list_profiles()}
        self.assertEqual(entries["corrupt"], "corrupt")

    def test_apply_and_reset_are_explicit_and_never_construct_or_activate_runtime(self):
        self.service.calibration_result = make_calibration_result()
        self.service.save_calibration("apply-me")
        loaded = self.service.load_profile("apply-me")
        self.assertEqual(loaded.status, "loaded")
        self.service.apply_loaded_profile()
        self.assertIs(self.service.pending_profile, loaded)
        self.assertEqual(self.factory_calls, 0)
        self.assertEqual(self.controller.snapshot.status, RuntimeStatus.OFF)
        self.assertIsNone(self.controller.runtime)

        self.service.reset_personalization()
        self.assertIsNone(self.service.pending_profile)
        self.assertEqual(self.factory_calls, 0)
        self.assertIsNone(self.controller.runtime)

    def test_apply_rejects_non_loadable_profiles_and_active_runtime(self):
        from tremorshield_filter.profiles import ProfileLoadResult

        with self.assertRaisesRegex(ValueError, "cannot be applied"):
            self.service.apply_loaded_profile(ProfileLoadResult(None, "expired"))

        self.assertEqual(self.controller.activate().status, RuntimeStatus.ON)
        self.service.calibration_result = make_calibration_result()
        self.service.save_calibration("active-guard")
        loaded = self.service.load_profile("active-guard")
        with self.assertRaisesRegex(RuntimeError, "OFF or bypassed"):
            self.service.apply_loaded_profile(loaded)
        self.assertEqual(self.controller.snapshot.status, RuntimeStatus.ON)

    def test_apply_and_reset_use_existing_disabled_pipeline_without_activation(self):
        runtime = FakeRuntime()
        runtime.enabled = True
        # Move the controller through its actual lifecycle, then bypass while
        # retaining the disabled runtime for pipeline operations.
        self.controller.activate()
        self.assertEqual(self.controller.emergency_bypass().status, RuntimeStatus.BYPASS)
        runtime = self.controller.runtime
        self.assertIsNotNone(runtime)
        before_factory_calls = self.factory_calls

        self.service.calibration_result = make_calibration_result()
        self.service.save_calibration("existing-pipeline")
        loaded = self.service.load_profile("existing-pipeline")
        self.service.apply_loaded_profile(loaded)
        self.assertEqual(runtime.pipeline.applied, [loaded])
        self.service.reset_personalization()
        self.assertEqual(runtime.pipeline.reset_count, 1)
        self.assertEqual(self.factory_calls, before_factory_calls)
        self.assertFalse(runtime.enabled)


if __name__ == "__main__":
    unittest.main()
