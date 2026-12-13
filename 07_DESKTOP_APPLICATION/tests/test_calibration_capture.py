from __future__ import annotations

from pathlib import Path
import sys
import unittest

DESKTOP_SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(DESKTOP_SRC))

from tremorshield_desktop.services.calibration_capture import CalibrationCaptureService  # noqa: E402


class FakeInputSource:
    def __init__(self, *, start_error: Exception | None = None, stop_error: Exception | None = None):
        self.callback = None
        self.start_error = start_error
        self.stop_error = stop_error
        self.start_calls = 0
        self.stop_calls = 0

    def start(self, callback):
        self.start_calls += 1
        self.callback = callback
        if self.start_error is not None:
            raise self.start_error

    def stop(self):
        self.stop_calls += 1
        if self.stop_error is not None:
            raise self.stop_error

    def emit(self, event):
        assert self.callback is not None
        return self.callback(event)


class CalibrationCaptureTests(unittest.TestCase):
    def _make_service(self, source: FakeInputSource | None = None):
        from tremorshield_filter.calibration import CalibrationConfig

        source = source or FakeInputSource()
        created = []

        def factory():
            created.append(source)
            return source

        config = CalibrationConfig(
            minimum_samples=(2, 2, 2, 2),
            minimum_task_median_speed_px_s=0.0,
            minimum_precision_path_length_px=0.0,
            maximum_stationary_mean_speed_px_s=0.0,
        )
        return CalibrationCaptureService(factory, config=config), source, created

    def _event(self, sequence: int, *, stationary: bool = False, injected: bool = False):
        from tremorshield_filter.windows_io.events import MouseIoEvent

        return MouseIoEvent(
            timestamp_s=1.0 + sequence * 0.01,
            x_px=0 if stationary else sequence,
            y_px=10 if stationary else sequence,
            sequence=sequence,
            kind="move",
            injected=injected,
        )

    def test_source_is_lazy_and_every_event_is_passed_through(self):
        service, source, created = self._make_service()
        self.assertEqual(created, [])

        service.begin()
        self.assertEqual(created, [source])
        self.assertFalse(source.emit(self._event(1)))
        self.assertFalse(source.emit(self._event(2, injected=True)))
        service._queue.join()
        self.assertEqual(service.progress().active_sample_count, 1)
        service.cancel()
        self.assertEqual(source.stop_calls, 1)

    def test_task_capture_advances_and_finalizes_with_stage6_calibration(self):
        from tremorshield_filter.calibration import CalibrationState, CalibrationTask

        service, source, _ = self._make_service()
        initial = service.begin()
        self.assertEqual(initial.active_task, CalibrationTask.BASELINE)

        for task_index, task in enumerate(CalibrationTask):
            if task_index:
                self.assertEqual(service.progress().active_task, task)
            stationary = task == CalibrationTask.STATIONARY
            first_sequence = task_index * 2 + 1
            source.emit(self._event(first_sequence, stationary=stationary))
            source.emit(self._event(first_sequence + 1, stationary=stationary))
            metrics = service.end_task()
            self.assertEqual(metrics.task, task)

        self.assertEqual(service.progress().state, CalibrationState.READY)
        result = service.finalize()
        self.assertEqual(result.reliable_task_count, 4)
        self.assertEqual(source.stop_calls, 1)
        self.assertEqual(service.progress().state, CalibrationState.COMPLETED)

    def test_incomplete_task_can_resume_capture(self):
        from tremorshield_filter.calibration import CalibrationIncompleteError

        service, source, _ = self._make_service()
        service.begin()
        with self.assertRaisesRegex(CalibrationIncompleteError, "2 are required"):
            service.end_task()
        self.assertFalse(source.emit(self._event(1)))
        self.assertFalse(source.emit(self._event(2)))
        self.assertEqual(service.end_task().sample_count, 2)
        service.cancel()

    def test_start_failure_stops_partial_source_and_marks_session_failed(self):
        from tremorshield_filter.calibration import CalibrationState

        source = FakeInputSource(start_error=OSError("hook startup failed"))
        service, source, _ = self._make_service(source)
        with self.assertRaisesRegex(OSError, "hook startup failed"):
            service.begin()
        self.assertEqual(source.stop_calls, 1)
        self.assertEqual(service.progress().state, CalibrationState.FAILED)
        self.assertIn("hook startup failed", service.progress().error)

    def test_cancel_stops_source_and_is_idempotent_after_session_failure(self):
        from tremorshield_filter.calibration import CalibrationState

        service, source, _ = self._make_service()
        service.begin()
        service.cancel()
        self.assertEqual(source.stop_calls, 1)
        self.assertEqual(service.progress().state, CalibrationState.FAILED)
        self.assertIsNone(service.progress().error)
        service.cancel()
        self.assertEqual(source.stop_calls, 1)

    def test_cleanup_failure_is_observable_and_does_not_clear_source_reference(self):
        source = FakeInputSource(stop_error=OSError("hook still registered"))
        service, source, _ = self._make_service(source)
        service.begin()
        with self.assertRaisesRegex(RuntimeError, "cleanup failed"):
            service.cancel()
        self.assertIs(service._source, source)
        self.assertIn("hook still registered", service.progress().error)

    def test_queue_overflow_stops_acceptance_fails_session_and_passes_events_through(self):
        from tremorshield_filter.calibration import CalibrationState

        source = FakeInputSource()
        from tremorshield_filter.calibration import CalibrationConfig
        from tremorshield_desktop.services.calibration_capture import CalibrationCaptureService

        service = CalibrationCaptureService(
            lambda: source,
            config=CalibrationConfig(minimum_samples=(2, 2, 2, 2)),
            queue_capacity=2,
        )
        service.begin()
        service._lock.acquire()
        try:
            results = [source.emit(self._event(index)) for index in range(10)]
        finally:
            service._lock.release()
        service._queue.join()
        self.assertTrue(all(result is False for result in results))
        self.assertGreater(service.progress().dropped_events, 0)
        self.assertEqual(service.progress().state, CalibrationState.FAILED)
        self.assertIn("queue overflowed", service.progress().error)
        service.cancel()


if __name__ == "__main__":
    unittest.main()
