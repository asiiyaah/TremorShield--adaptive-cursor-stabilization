from pathlib import Path
import sys
import tempfile
import unittest
from dataclasses import replace
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "07_DESKTOP_APPLICATION/src"))
sys.path.insert(0, str(ROOT / "06_ADAPTIVE_KALMAN_FILTER/src"))
from tremorshield_desktop.runtime_controller import RuntimeController, RuntimeStatus
from tremorshield_desktop.services.profiles import ProfileService
from tremorshield_desktop.runtime_factory import DEFAULT_FILTER_PARAMETERS
from tremorshield_filter.calibration import CalibrationConfig, CalibrationSession, CalibrationTask
from tremorshield_filter.profiles import ProfileStore, ProfileLoadResult, create_profile
from tremorshield_filter.types import MouseSample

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

class ProfileServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store = ProfileStore(Path(self.temp.name) / "profiles")
        self.calls = []
        self.controller = RuntimeController(lambda: self.calls.append(True) or FakeRuntime())
        self.service = ProfileService(self.store, self.controller)

    def save_fixture(self, name="existing"):
        profile = create_profile(make_calibration_result(), DEFAULT_FILTER_PARAMETERS, profile_id=name)
        self.store.save(profile)
        return profile

    def test_existing_profile_load_apply_reset_without_starting(self):
        self.save_fixture()
        self.assertEqual([p.profile_id for p in self.service.list_profiles()], ["existing"])
        loaded = self.service.load_profile("existing")
        self.assertEqual(loaded.status, "loaded")
        self.service.apply_loaded_profile()
        self.assertIs(self.service.pending_profile, loaded)
        self.assertEqual(self.calls, [])
        self.service.reset_personalization()
        self.assertIsNone(self.service.pending_profile)

    def test_invalid_expired_and_corrupt_profiles(self):
        self.assertEqual(self.service.load_profile("missing").status, "missing")
        with self.assertRaises(ValueError):
            self.service.load_profile("invalid profile")
        old = replace(make_calibration_result(), started_at_utc="2020-01-01T00:00:00Z",
                      completed_at_utc="2020-01-01T00:01:00Z")
        self.store.save(create_profile(old, DEFAULT_FILTER_PARAMETERS, profile_id="expired"))
        self.assertEqual(self.service.load_profile("expired", now_utc=datetime(2026, 1, 1, tzinfo=timezone.utc)).status, "expired")
        self.store._path("corrupt").write_text("{bad", encoding="utf-8")
        self.assertEqual(self.service.load_profile("corrupt").status, "corrupt")
        with self.assertRaises(ValueError):
            self.service.apply_loaded_profile(ProfileLoadResult(None, "expired"))

    def test_active_runtime_guard_and_disabled_pipeline(self):
        self.save_fixture()
        loaded = self.service.load_profile("existing")
        self.controller.activate()
        with self.assertRaises(RuntimeError):
            self.service.apply_loaded_profile(loaded)
        self.controller.emergency_bypass()
        runtime = self.controller.runtime
        self.service.apply_loaded_profile(loaded)
        self.assertEqual(runtime.pipeline.applied, [loaded])
        self.service.reset_personalization()
        self.assertEqual(runtime.pipeline.reset_count, 1)
        self.assertFalse(runtime.enabled)

if __name__ == "__main__":
    unittest.main()
