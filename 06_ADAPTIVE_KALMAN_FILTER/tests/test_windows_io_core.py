"""Portable tests for the mockable Windows I/O queue/controller boundary."""

from __future__ import annotations

from pathlib import Path
import sys
from threading import Event, Thread
from time import perf_counter, sleep
import unittest
from unittest import mock

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from tremorshield_filter import FilterParameters  # noqa: E402
from tremorshield_filter.windows_io import (  # noqa: E402
    BoundedMouseEventQueue,
    MouseIoEvent,
    MouseIoRuntime,
    VirtualDesktop,
    CoordinateOutOfBoundsError,
    screen_to_virtual_absolute,
)
from tremorshield_filter.windows_io.win32 import Win32CursorOutput  # noqa: E402
from tremorshield_filter.windows_io.runtime import INJECTION_TAG  # noqa: E402


PARAMS = FilterParameters(600.0, 4.0, 0.3, 0.001, 0.2)


def event(kind="move", sequence=0, *, x=10, y=20, buttons=frozenset(), age_s=0.0, injected=False, extra=0):
    return MouseIoEvent(
        perf_counter() - age_s, x, y, sequence, kind, buttons, injected, extra
    )


class MockInput:
    def start(self, callback):
        self.callback = callback
        self.stopped = False

    def stop(self):
        self.stopped = True


class MockOutput:
    def __init__(self):
        self.events = []
        self.ready = Event()

    def move_to(self, x, y):
        self.events.append(("move", x, y))
        self.ready.set()

    def button_event(self, kind):
        self.events.append(("button", kind))
        self.ready.set()


class MockPipeline:
    def __init__(self, *, delay_s=0.0, fail=False):
        self.delay_s, self.fail = delay_s, fail
        self.samples = []

    def update(self, sample, parameters):
        if self.delay_s:
            sleep(self.delay_s)
        if self.fail:
            raise RuntimeError("mock pipeline failure")
        self.samples.append(sample)
        return type("Position", (), {"x_px": sample.x_px + 2.0, "y_px": sample.y_px - 1.0})()


def wait_for(predicate, timeout=1.0):
    deadline = perf_counter() + timeout
    while perf_counter() < deadline:
        if predicate():
            return True
        sleep(0.005)
    return predicate()


class CoordinateTests(unittest.TestCase):
    def test_hook_geometry_uses_cached_monitor_bounds(self):
        from tremorshield_filter.windows_io.win32 import Win32MouseInputSource
        from tremorshield_filter.windows_io.display_geometry import DisplayMonitor, DisplayTopology
        source = Win32MouseInputSource.__new__(Win32MouseInputSource)
        topology = DisplayTopology(VirtualDesktop(-1920, -200, 4480, 1640), (
            DisplayMonitor("left", VirtualDesktop(-1920, -200, 1920, 1440), 144),
            DisplayMonitor("main", VirtualDesktop(0, 0, 2560, 1440), 96),
        ))
        source.display_cache = type("Cache", (), {"snapshot": topology})()
        self.assertTrue(source.position_in_desktop(-1920, -200))
        self.assertTrue(source.position_in_desktop(2559, 1439))
        self.assertFalse(source.position_in_desktop(2560, 1439))
        self.assertFalse(source.position_in_desktop(-1, 1439))  # gap inside virtual bounds

    def test_all_edges_and_one_pixel_outside(self):
        desktop = VirtualDesktop(-100, -50, 201, 101)
        for x, y in ((-100, -50), (100, 50), (-100, 50), (100, -50)):
            screen_to_virtual_absolute(x, y, desktop)
        for x, y in ((-101, 0), (101, 0), (0, -51), (0, 51)):
            with self.assertRaises(CoordinateOutOfBoundsError):
                screen_to_virtual_absolute(x, y, desktop)

    def test_rejected_position_reports_desktop_bounds(self):
        with self.assertRaises(CoordinateOutOfBoundsError) as caught:
            screen_to_virtual_absolute(-101, 20, VirtualDesktop(-100, 0, 201, 101))
        self.assertIn("position=(-101, 20)", str(caught.exception))
        self.assertIn("desktop=(-100, 0, 201, 101)", str(caught.exception))

    def test_verified_single_display_mapping_1366_by_768(self):
        desktop = VirtualDesktop(left=0, top=0, width=1366, height=768)

        self.assertEqual(screen_to_virtual_absolute(0, 0, desktop), (0, 0))
        self.assertEqual(screen_to_virtual_absolute(1365, 767, desktop), (65535, 65535))
        self.assertEqual(screen_to_virtual_absolute(683, 384, desktop), (32792, 32810))
        with self.assertRaises(ValueError):
            screen_to_virtual_absolute(-1, 0, desktop)
        with self.assertRaises(ValueError):
            screen_to_virtual_absolute(1366, 767, desktop)
        with self.assertRaises(ValueError):
            screen_to_virtual_absolute(1365, 768, desktop)

    def test_alternative_single_display_resolutions_use_dynamic_extents(self):
        for width, height in ((1920, 1080), (1280, 720)):
            desktop = VirtualDesktop(0, 0, width, height)
            with self.subTest(width=width, height=height):
                self.assertEqual(screen_to_virtual_absolute(0, 0, desktop), (0, 0))
                self.assertEqual(
                    screen_to_virtual_absolute(width - 1, height - 1, desktop),
                    (65535, 65535),
                )

    def test_virtual_desktop_mapping_includes_negative_monitor_origins(self):
        desktop = VirtualDesktop(-1920, -200, 4480, 1640)
        self.assertEqual(screen_to_virtual_absolute(-1920, -200, desktop), (0, 0))
        self.assertEqual(screen_to_virtual_absolute(2559, 1439, desktop), (65535, 65535))
        self.assertGreater(screen_to_virtual_absolute(-1000, 0, desktop)[0], 0)

    def test_coordinates_outside_virtual_desktop_are_not_clamped(self):
        desktop = VirtualDesktop(-100, 0, 200, 100)
        with self.assertRaises(ValueError):
            screen_to_virtual_absolute(-101, 5, desktop)
        with self.assertRaises(ValueError):
            screen_to_virtual_absolute(100, 5, desktop)

    def test_virtual_desktop_mapping_accepts_varied_mock_monitor_layout_bounds(self):
        # These are mocked virtual-screen bounding rectangles, not monitor
        # topologies queried from this host. Rectangles include left/above
        # primary, right-side and vertically stacked display arrangements.
        layouts = (
            VirtualDesktop(0, 0, 1920, 1080),
            VirtualDesktop(-1600, 0, 3520, 1200),
            VirtualDesktop(0, -1200, 2560, 2280),
            VirtualDesktop(-2560, -1440, 6400, 2520),
        )
        for desktop in layouts:
            with self.subTest(desktop=desktop):
                self.assertEqual(
                    screen_to_virtual_absolute(desktop.left, desktop.top, desktop),
                    (0, 0),
                )
                self.assertEqual(
                    screen_to_virtual_absolute(desktop.right, desktop.bottom, desktop),
                    (65535, 65535),
                )
                center_x = desktop.left + desktop.width // 2
                center_y = desktop.top + desktop.height // 2
                mapped = screen_to_virtual_absolute(center_x, center_y, desktop)
                self.assertTrue(all(0 <= coordinate <= 65535 for coordinate in mapped))

    def test_virtual_desktop_metrics_are_queried_again_after_mock_topology_change(self):
        class MockMetrics:
            current = {76: -1920, 77: 0, 78: 4480, 79: 1080}

            def GetSystemMetrics(self, index):
                return self.current[index]

        output = Win32CursorOutput.__new__(Win32CursorOutput)
        output._user32 = MockMetrics()
        before = output._virtual_desktop()
        output._user32.current = {76: 0, 77: -900, 78: 2560, 79: 2340}
        after = output._virtual_desktop()

        self.assertEqual((before.left, before.top, before.width, before.height), (-1920, 0, 4480, 1080))
        self.assertEqual((after.left, after.top, after.width, after.height), (0, -900, 2560, 2340))


class QueueTests(unittest.TestCase):
    def test_adjacent_moves_coalesce_and_button_transitions_remain_ordered(self):
        queue = BoundedMouseEventQueue(capacity=4)
        self.assertTrue(queue.put(event("move", 0, x=1)))
        self.assertTrue(queue.put(event("move", 1, x=2)))
        self.assertTrue(queue.put(event("left_down", 2, buttons=frozenset({"left"}))))
        self.assertTrue(queue.put(event("move", 3, x=3, buttons=frozenset({"left"}))))
        self.assertTrue(queue.put(event("move", 4, x=4, buttons=frozenset({"left"}))))
        self.assertTrue(queue.put(event("left_up", 5, buttons=frozenset())))
        result = []
        while (item := queue.get(0)) is not None:
            result.append(item[0])
        self.assertEqual([item.kind for item in result], ["move", "left_down", "move", "left_up"])
        self.assertEqual([item.sequence for item in result], [1, 2, 4, 5])
        self.assertGreaterEqual(queue.snapshot().coalesced_move_count, 2)

    def test_transition_at_full_capacity_is_reported_for_native_fail_open(self):
        queue = BoundedMouseEventQueue(capacity=2)
        queue.put(event("left_down", 0, buttons=frozenset({"left"})))
        queue.put(event("right_down", 1, buttons=frozenset({"left", "right"})))
        self.assertFalse(queue.put(event("left_up", 2, buttons=frozenset({"right"}))))
        snapshot = queue.snapshot()
        self.assertEqual(snapshot.depth, snapshot.capacity)
        self.assertEqual(snapshot.rejected_transition_count, 1)
        self.assertEqual(snapshot.overflow_count, 1)


class RuntimeTests(unittest.TestCase):
    def test_reported_boundary_case_keeps_held_gesture_native_until_release(self):
        class BoundedInput(MockInput):
            def position_in_desktop(self, x, y):
                return 0 <= x < 1366 and 0 <= y < 768

        class BeyondEdge(MockPipeline):
            def update(self, sample, parameters):
                return type("Position", (), {"x_px": 408, "y_px": 768})()

        source, output = BoundedInput(), MockOutput()
        runtime = MouseIoRuntime(source, output, BeyondEdge(), PARAMS)
        runtime.start()
        self.addCleanup(runtime.stop)
        runtime.enable()
        self.assertFalse(source.callback(event("left_down", 1, x=412, y=777,
                                               buttons=frozenset({"left"}))))
        self.assertFalse(source.callback(event("move", 2, x=412, y=767,
                                               buttons=frozenset({"left"}))))
        self.assertFalse(source.callback(event("left_up", 3, x=412, y=767)))
        self.assertEqual(output.events, [])
        self.assertTrue(source.callback(event("move", 4, x=412, y=767)))
        self.assertTrue(wait_for(lambda: bool(output.events)))
        self.assertTrue(runtime.enabled)

    def test_invalid_raw_is_native_passthrough_and_worker_resumes(self):
        class BoundedInput(MockInput):
            def position_in_desktop(self, x, y):
                return 0 <= x < 1366 and 0 <= y < 768

        source, output, pipeline = BoundedInput(), MockOutput(), MockPipeline()
        runtime = MouseIoRuntime(source, output, pipeline, PARAMS)
        runtime.start()
        self.addCleanup(runtime.stop)
        runtime.enable()
        self.assertFalse(source.callback(event(sequence=1, x=412, y=777)))
        self.assertEqual(runtime.diagnostics().invalid_raw_count, 1)
        self.assertTrue(source.callback(event(sequence=2, x=412, y=767)))
        self.assertTrue(wait_for(lambda: bool(output.events)))
        self.assertTrue(runtime.enabled)
        self.assertTrue(all(e[2] != 777 for e in output.events if e[0] == "move"))
        runtime.emergency_bypass()
        self.assertFalse(runtime.enabled)

    def test_subminimum_double_click_with_real_filter(self):
        from tremorshield_filter.filters.adaptive_kalman import AdaptiveKalmanFilter
        source, output = MockInput(), MockOutput()
        runtime = MouseIoRuntime(source, output, AdaptiveKalmanFilter(), PARAMS)
        runtime.start()
        self.addCleanup(runtime.stop)
        runtime.enable()
        start = perf_counter()
        for seq, kind in enumerate(("left_down", "left_up", "left_down", "left_up"), 1):
            sample = MouseIoEvent(start + seq * .0001, 50, 50, seq, kind,
                                  frozenset({"left"}) if kind == "left_down" else frozenset())
            self.assertTrue(source.callback(sample))
        self.assertTrue(wait_for(lambda: len([e for e in output.events if e[0] == "button"]) == 4))
        self.assertTrue(runtime.enabled)
        self.assertEqual(runtime.diagnostics().bypass_reason, None)

    def test_rapid_direction_changes_and_edges_with_real_filter(self):
        from tremorshield_filter.filters.adaptive_kalman import AdaptiveKalmanFilter

        class BoundedInput(MockInput):
            def position_in_desktop(self, x, y):
                return -100 <= x <= 100 and -50 <= y <= 50

        class BoundedOutput(MockOutput):
            def move_to(self, x, y):
                screen_to_virtual_absolute(x, y, VirtualDesktop(-100, -50, 201, 101))
                super().move_to(x, y)

        source, output = BoundedInput(), BoundedOutput()
        runtime = MouseIoRuntime(source, output, AdaptiveKalmanFilter(), PARAMS)
        runtime.start()
        self.addCleanup(runtime.stop)
        runtime.enable()
        for seq, (x, y) in enumerate(((-100, 0), (100, 0), (0, -50), (0, 50), (0, 0)), 1):
            source.callback(event(sequence=seq, x=x, y=y))
            sleep(.003)
        self.assertTrue(wait_for(lambda: bool(output.events)))
        self.assertTrue(runtime.enabled)
        self.assertEqual(runtime.diagnostics().output_failure_count, 0)

    def setUp(self):
        self.input = MockInput()
        self.output = MockOutput()
        self.pipeline = MockPipeline()
        self.runtime = MouseIoRuntime(self.input, self.output, self.pipeline, PARAMS)
        self.runtime.start()

    def tearDown(self):
        if self.runtime.diagnostics().started:
            self.runtime.stop()

    def test_starts_disabled_and_explicit_enable_filters_then_bypass_restores_raw(self):
        self.assertFalse(self.runtime.enabled)
        self.assertFalse(self.input.callback(event(sequence=0)))
        self.assertEqual(self.output.events, [])
        self.runtime.enable()
        self.assertTrue(self.input.callback(event(sequence=1)))
        self.assertTrue(wait_for(lambda: bool(self.output.events)))
        self.assertEqual(self.output.events[-1], ("move", 12, 19))
        self.runtime.emergency_bypass()
        self.assertFalse(self.runtime.enabled)
        self.assertFalse(self.input.callback(event(sequence=2)))
        diag = self.runtime.diagnostics()
        self.assertEqual(diag.bypass_reason, "emergency_bypass")

    def test_out_of_bounds_filter_prediction_falls_back_to_valid_raw_and_keeps_click(self):
        class BoundedOutput(MockOutput):
            def move_to(self, x, y):
                if not (-100 <= x <= 100 and 0 <= y <= 100):
                    raise CoordinateOutOfBoundsError("outside mock desktop")
                super().move_to(x, y)

        class PredictPastEdge(MockPipeline):
            def update(self, sample, parameters):
                self.samples.append(sample)
                return type("Position", (), {"x_px": 101.0, "y_px": 50.0})()

        runtime = MouseIoRuntime(
            self.input,
            BoundedOutput(),
            PredictPastEdge(),
            PARAMS,
        )
        runtime.start()
        self.addCleanup(lambda: runtime.stop() if runtime.diagnostics().started else None)
        runtime.enable()
        self.assertTrue(self.input.callback(event("left_down", 1, x=100, y=50, buttons=frozenset({"left"}))))
        self.assertTrue(wait_for(lambda: len(runtime.output.events) >= 2))
        self.assertEqual(runtime.output.events[:2], [("move", 100, 50), ("button", "left_down")])
        diagnostics = runtime.diagnostics()
        self.assertEqual(diagnostics.coordinate_fallback_count, 1)
        self.assertEqual(diagnostics.output_failure_count, 0)
        self.assertFalse(diagnostics.output_faulted)
        self.assertTrue(runtime.enabled)

    def test_reenable_resets_stateful_pipeline(self):
        class ResettablePipeline(MockPipeline):
            def __init__(self):
                super().__init__()
                self.reset_count = 0
            def reset(self):
                self.reset_count += 1

        runtime = MouseIoRuntime(MockInput(), MockOutput(), ResettablePipeline(), PARAMS)
        runtime.start()
        runtime.enable()
        runtime.disable()
        runtime.enable()
        self.assertEqual(runtime.pipeline.reset_count, 2)
        runtime.stop()

    def test_button_transitions_are_replayed_in_fifo_order(self):
        self.runtime.enable()
        self.assertTrue(self.input.callback(event("left_down", 0, buttons=frozenset({"left"}))))
        sleep(.002)
        self.assertTrue(self.input.callback(event("move", 1, x=30, buttons=frozenset({"left"}))))
        sleep(.002)
        self.assertTrue(self.input.callback(event("left_up", 2, x=30)))
        self.assertTrue(wait_for(lambda: len(self.output.events) >= 5))
        kinds = [item[0] if item[0] == "move" else item[1] for item in self.output.events]
        self.assertEqual(kinds, ["move", "left_down", "move", "move", "left_up"])
        self.assertEqual([s.buttons for s in self.pipeline.samples], [
            frozenset({"left"}), frozenset({"left"}), frozenset(),
        ])

    def test_injected_tag_and_flag_are_not_reprocessed(self):
        self.runtime.enable()
        self.assertFalse(self.input.callback(event(sequence=0, injected=True)))
        self.assertFalse(self.input.callback(event(sequence=1, extra=INJECTION_TAG)))
        self.assertTrue(wait_for(lambda: self.runtime.diagnostics().injected_event_count == 2))
        self.assertEqual(self.pipeline.samples, [])

    def test_stale_input_and_slow_processing_trigger_fail_open(self):
        self.runtime.max_sample_age_s = 0.01
        self.runtime.enable()
        self.assertTrue(self.input.callback(event(sequence=0, age_s=0.05)))
        self.assertTrue(wait_for(lambda: self.runtime.diagnostics().stale_sample_count == 1))
        self.assertEqual(self.output.events[-1], ("move", 10, 20))
        self.assertEqual(self.runtime.diagnostics().bypass_reason, "stale_sample_bypass")
        self.runtime.stop()

        slow = MouseIoRuntime(MockInput(), MockOutput(), MockPipeline(delay_s=0.02), PARAMS,
                              max_processing_s=0.005)
        slow.start()
        slow.enable()
        self.assertTrue(slow.input_source.callback(event(sequence=0)))
        self.assertTrue(wait_for(lambda: slow.diagnostics().processing_delay_count == 1))
        self.assertFalse(slow.enabled)
        self.assertEqual(slow.output.events[-1], ("move", 10, 20))
        slow.stop()

    def test_queue_overflow_disables_filter_and_fails_open(self):
        self.runtime.enable()
        with mock.patch.object(self.runtime.queue, "put", return_value=False):
            self.assertFalse(self.input.callback(event(sequence=0)))
        diagnostics = self.runtime.diagnostics()
        self.assertFalse(diagnostics.enabled)
        self.assertEqual(diagnostics.bypass_reason, "queue_overflow_fail_open")

    def test_overflow_reconciles_queued_buttons_to_latest_native_state(self):
        entered = Event()
        release = Event()

        class BlockingPipeline(MockPipeline):
            def update(self, sample, parameters):
                if sample.sequence == 0:
                    entered.set()
                    release.wait(1.0)
                return super().update(sample, parameters)

        source, output = MockInput(), MockOutput()
        runtime = MouseIoRuntime(source, output, BlockingPipeline(), PARAMS, queue_capacity=2)
        runtime.start()
        runtime.enable()
        self.assertTrue(source.callback(event(sequence=0)))
        self.assertTrue(entered.wait(0.5))
        self.assertTrue(source.callback(event("left_down", 1, x=11, buttons=frozenset({"left"}))))
        self.assertTrue(source.callback(event("right_down", 2, x=12, buttons=frozenset({"left", "right"}))))
        # This transition fails open into Windows; stale queued transitions
        # must not later leave the synthetic button state stuck down.
        self.assertFalse(source.callback(event("left_up", 3, x=13, buttons=frozenset({"right"}))))
        release.set()
        self.assertTrue(wait_for(lambda: (
            runtime.diagnostics().cancelled_transition_count == 2
            and any(item == ("button", "right_down") for item in output.events)
        )))
        button_outputs = [item[1] for item in output.events if item[0] == "button"]
        self.assertNotIn("left_down", button_outputs)
        self.assertIn("right_down", button_outputs)
        self.assertTrue(all(item[1] == 13 for item in output.events if item[0] == "move"))
        self.assertEqual(runtime.diagnostics().rejected_transition_count, 1)
        self.assertTrue(runtime.stop())

    def test_pipeline_failure_restores_raw_and_bypasses(self):
        failed = MouseIoRuntime(MockInput(), MockOutput(), MockPipeline(fail=True), PARAMS)
        failed.start()
        failed.enable()
        self.assertTrue(failed.input_source.callback(event(sequence=0)))
        self.assertTrue(wait_for(lambda: failed.diagnostics().bypass_reason == "pipeline_failure"))
        self.assertEqual(failed.output.events[-1], ("move", 10, 20))
        self.assertTrue(failed.stop())

    def test_output_failure_bypasses_and_attempts_raw_restoration(self):
        class FailFirstOutput(MockOutput):
            def __init__(self):
                super().__init__()
                self.calls = 0

            def move_to(self, x, y):
                self.calls += 1
                if self.calls == 1:
                    raise OSError("mock output failure")
                super().move_to(x, y)

        source, output = MockInput(), FailFirstOutput()
        runtime = MouseIoRuntime(source, output, MockPipeline(), PARAMS)
        runtime.start()
        runtime.enable()
        self.assertTrue(source.callback(event(sequence=0)))
        self.assertTrue(wait_for(lambda: bool(output.events)))
        self.assertEqual(output.events, [("move", 10, 20)])
        self.assertEqual(runtime.diagnostics().bypass_reason, "output_failure")
        self.assertEqual(runtime.diagnostics().output_failure_count, 1)
        self.assertFalse(source.callback(event(sequence=1)))
        self.assertTrue(runtime.stop())

    def test_partial_output_failure_is_observable_and_requires_explicit_reactivation(self):
        class PartialOutput(MockOutput):
            def __init__(self):
                super().__init__()
                self.calls = 0

            def move_to(self, x, y):
                self.calls += 1
                if self.calls == 1:
                    self.events.append(("partial", x, y))
                    raise OSError("mock SendInput rejection after partial delivery")
                super().move_to(x, y)

        source, output = MockInput(), PartialOutput()
        runtime = MouseIoRuntime(source, output, MockPipeline(), PARAMS)
        runtime.start()
        runtime.enable()
        self.assertTrue(source.callback(event(sequence=0)))
        self.assertTrue(wait_for(lambda: (
            runtime.diagnostics().output_faulted and not runtime._worker_busy
        )))
        diagnostics = runtime.diagnostics()
        self.assertEqual(output.events, [("partial", 12, 19), ("move", 10, 20)])
        self.assertTrue(diagnostics.output_faulted)
        self.assertIn("mock SendInput rejection", diagnostics.last_output_error)
        self.assertEqual(diagnostics.raw_restoration_success_count, 1)
        self.assertEqual(diagnostics.raw_restoration_failure_count, 0)
        self.assertFalse(runtime.enabled)
        with self.assertRaisesRegex(RuntimeError, "acknowledge output recovery"):
            runtime.enable()
        # Future native movement passes through without another synthetic
        # output while the fault latch remains set.
        self.assertFalse(source.callback(event(sequence=1, x=44)))
        self.assertEqual(output.events, [("partial", 12, 19), ("move", 10, 20)])

        # A caller explicitly acknowledges that the mock output was repaired.
        runtime.enable(acknowledge_output_recovery=True)
        self.assertFalse(runtime.diagnostics().output_faulted)
        self.assertTrue(source.callback(event(sequence=2, x=44)))
        self.assertTrue(wait_for(lambda: len(output.events) >= 3))
        self.assertEqual(output.events[-1], ("move", 46, 19))
        self.assertTrue(runtime.stop())

    def test_uncertain_button_release_blocks_output_reactivation(self):
        class AmbiguousButtonOutput(MockOutput):
            def button_event(self, kind):
                self.events.append(("button-attempt", kind))
                raise OSError("mock button output rejected")

        source, output = MockInput(), AmbiguousButtonOutput()
        runtime = MouseIoRuntime(source, output, MockPipeline(), PARAMS)
        runtime.start()
        runtime.enable()
        self.assertTrue(source.callback(event("left_down", 0, buttons=frozenset({"left"}))))
        self.assertTrue(wait_for(lambda: (
            runtime.diagnostics().output_faulted and not runtime._worker_busy
        )))
        diagnostics = runtime.diagnostics()
        self.assertTrue(diagnostics.uncertain_button_state)
        self.assertEqual(diagnostics.cancelled_transition_count, 1)
        with self.assertRaisesRegex(RuntimeError, "button state is uncertain"):
            runtime.enable(acknowledge_output_recovery=True)
        self.assertTrue(runtime.stop())

    def test_rejected_raw_restoration_discards_backlog_and_counts_transition_loss(self):
        entered, release = Event(), Event()

        class BlockingPipeline(MockPipeline):
            def update(self, sample, parameters):
                if sample.sequence == 0:
                    entered.set()
                    release.wait(1.0)
                return super().update(sample, parameters)

        class RejectOutput(MockOutput):
            def __init__(self):
                super().__init__()
                self.move_calls = []

            def move_to(self, x, y):
                self.move_calls.append((x, y))
                raise OSError("native output rejected")

        source, output = MockInput(), RejectOutput()
        runtime = MouseIoRuntime(source, output, BlockingPipeline(), PARAMS, queue_capacity=8)
        runtime.start()
        runtime.enable()
        self.assertTrue(source.callback(event(sequence=0)))
        self.assertTrue(entered.wait(0.5))
        self.assertTrue(source.callback(event(sequence=1, x=21)))
        self.assertTrue(source.callback(event("left_down", 2, x=22, buttons=frozenset({"left"}))))
        self.assertTrue(source.callback(event("left_up", 3, x=23)))
        release.set()
        self.assertTrue(wait_for(lambda: runtime.diagnostics().dropped_after_output_fault_count == 3))
        diagnostics = runtime.diagnostics()
        self.assertEqual(output.move_calls, [(12, 19), (23, 20)])
        self.assertEqual(diagnostics.raw_restoration_success_count, 0)
        self.assertEqual(diagnostics.raw_restoration_failure_count, 1)
        self.assertIn("raw restoration failed", diagnostics.last_output_error)
        self.assertEqual(diagnostics.cancelled_transition_count, 2)
        self.assertFalse(runtime.enabled)
        self.assertFalse(source.callback(event(sequence=4, x=24)))
        self.assertTrue(runtime.stop())

    def test_out_of_order_sequence_bypasses_and_never_restores_older_position(self):
        entered, release = Event(), Event()

        class BlockingPipeline(MockPipeline):
            def update(self, sample, parameters):
                entered.set()
                release.wait(1.0)
                return super().update(sample, parameters)

        source, output = MockInput(), MockOutput()
        runtime = MouseIoRuntime(source, output, BlockingPipeline(), PARAMS)
        runtime.start()
        runtime.enable()
        self.assertTrue(source.callback(event(sequence=10, x=10)))
        self.assertTrue(entered.wait(0.5))
        # A stale movement is consumed instead of being allowed to rewind the
        # cursor; the in-flight worker must retain the last ordered position.
        self.assertTrue(source.callback(event(sequence=9, x=900)))
        release.set()
        self.assertTrue(wait_for(lambda: bool(output.events)))
        self.assertTrue(all(item[1:] == (10, 20) for item in output.events if item[0] == "move"))
        diagnostics = runtime.diagnostics()
        self.assertEqual(diagnostics.input_order_error_count, 1)
        self.assertEqual(diagnostics.bypass_reason, "input_order_error")
        self.assertTrue(runtime.stop())

    def test_out_of_order_button_transition_passes_through_without_replacing_position(self):
        source, output = MockInput(), MockOutput()
        runtime = MouseIoRuntime(source, output, MockPipeline(), PARAMS)
        runtime.start()
        runtime.enable()
        self.assertTrue(source.callback(event(sequence=10, x=10)))
        self.assertTrue(wait_for(lambda: bool(output.events)))

        # The stale transition is fail-open so the OS sees the button edge;
        # its stale coordinates must not become a later worker restore target.
        self.assertFalse(source.callback(event(
            "left_down", 9, x=900, buttons=frozenset({"left"}),
        )))
        self.assertEqual(runtime._latest_position, (10, 20))
        self.assertEqual(runtime._latest_buttons, {"left"})
        self.assertTrue(runtime.stop())

    def test_emergency_bypass_during_filter_backlog_emits_only_latest_raw_position(self):
        entered, release = Event(), Event()

        class BlockingPipeline(MockPipeline):
            def update(self, sample, parameters):
                if sample.sequence == 0:
                    entered.set()
                    release.wait(1.0)
                return super().update(sample, parameters)

        source, output = MockInput(), MockOutput()
        runtime = MouseIoRuntime(source, output, BlockingPipeline(), PARAMS)
        runtime.start()
        runtime.enable()
        self.assertTrue(source.callback(event(sequence=0, x=10)))
        self.assertTrue(entered.wait(0.5))
        self.assertTrue(source.callback(event(sequence=1, x=20)))
        self.assertTrue(source.callback(event("left_down", 2, x=30, buttons=frozenset({"left"}))))

        # The filter worker is held; bypass must return without waiting for it.
        runtime.emergency_bypass("test_emergency_bypass")
        self.assertFalse(runtime.enabled)
        self.assertFalse(source.callback(event("move", 3, x=99, buttons=frozenset({"left"}))))
        release.set()
        self.assertTrue(wait_for(lambda: any(item == ("button", "left_down") for item in output.events)))
        moves = [item for item in output.events if item[0] == "move"]
        self.assertTrue(moves)
        self.assertTrue(all(item[1:] == (99, 20) for item in moves))
        self.assertNotIn(("move", 12, 19), output.events)
        self.assertTrue(runtime.stop())

    def test_sample_that_ages_in_worker_drops_old_positions_and_reconciles_buttons(self):
        entered, release = Event(), Event()

        class BlockingPipeline(MockPipeline):
            def update(self, sample, parameters):
                if sample.sequence == 0:
                    entered.set()
                    release.wait(1.0)
                return super().update(sample, parameters)

        source, output = MockInput(), MockOutput()
        runtime = MouseIoRuntime(
            source, output, BlockingPipeline(), PARAMS,
            max_sample_age_s=0.015, max_processing_s=1.0,
        )
        runtime.start()
        runtime.enable()
        self.assertTrue(source.callback(event(sequence=0, x=10)))
        self.assertTrue(entered.wait(0.5))
        self.assertTrue(source.callback(event(sequence=1, x=20)))
        self.assertTrue(source.callback(event("left_down", 2, x=30, buttons=frozenset({"left"}))))
        self.assertTrue(source.callback(event(sequence=3, x=40, buttons=frozenset({"left"}))))
        release.wait(0.025)  # age the in-flight and queued entries past the bound
        release.set()
        self.assertTrue(wait_for(lambda: runtime.diagnostics().stale_sample_count >= 1))
        self.assertTrue(wait_for(lambda: any(item == ("button", "left_down") for item in output.events)))
        moves = [item for item in output.events if item[0] == "move"]
        self.assertTrue(moves)
        self.assertTrue(all(item[1:] == (40, 20) for item in moves))
        self.assertNotIn(("move", 10, 20), output.events)
        self.assertNotIn(("move", 20, 20), output.events)
        self.assertTrue(runtime.stop())

    def test_shutdown_during_output_failure_recovery_joins_worker(self):
        recovery_entered, release_recovery = Event(), Event()

        class RecoveryBlockingOutput(MockOutput):
            def __init__(self):
                super().__init__()
                self.calls = 0

            def move_to(self, x, y):
                self.calls += 1
                if self.calls == 1:
                    raise OSError("primary output failure")
                if self.calls == 2:
                    recovery_entered.set()
                    release_recovery.wait(1.0)
                super().move_to(x, y)

        source, output = MockInput(), RecoveryBlockingOutput()
        runtime = MouseIoRuntime(source, output, MockPipeline(), PARAMS)
        runtime.start()
        runtime.enable()
        self.assertTrue(source.callback(event(sequence=0)))
        self.assertTrue(recovery_entered.wait(0.5))
        stop_started = Event()
        stop_results = []

        def stop_runtime():
            stop_started.set()
            stop_results.append(runtime.stop())

        stopper = Thread(target=stop_runtime)
        stopper.start()
        self.assertTrue(stop_started.wait(0.5))
        release_recovery.set()
        stopper.join(1.0)
        self.assertFalse(stopper.is_alive())
        self.assertEqual(stop_results, [True])
        self.assertTrue(source.stopped)
        self.assertFalse(runtime.diagnostics().worker_alive)

    def test_input_start_failure_stops_worker_and_source(self):
        class FailingInput(MockInput):
            def start(self, callback):
                raise OSError("no hook")
        source = FailingInput()
        runtime = MouseIoRuntime(source, MockOutput(), MockPipeline(), PARAMS)
        with self.assertRaises(OSError):
            runtime.start()
        self.assertFalse(runtime.diagnostics().worker_alive)
        self.assertFalse(runtime.diagnostics().started)

    def test_runtime_reports_input_shutdown_failure(self):
        class FailingStopInput(MockInput):
            def stop(self):
                self.stopped = True
                raise OSError("mock hook removal failure")

        source = FailingStopInput()
        runtime = MouseIoRuntime(source, MockOutput(), MockPipeline(), PARAMS)
        runtime.start()
        with self.assertRaisesRegex(RuntimeError, "mock hook removal failure"):
            runtime.stop()
        diagnostics = runtime.diagnostics()
        self.assertFalse(diagnostics.shutdown_clean)
        self.assertIn("mock hook removal failure", diagnostics.shutdown_error)
        self.assertFalse(diagnostics.worker_alive)

    def test_runtime_reports_partial_start_cleanup_failure(self):
        class PartialStartInput(MockInput):
            def start(self, callback):
                self.callback = callback
                raise OSError("mock hook installation failure")

            def stop(self):
                raise OSError("mock partial hook cleanup failure")

        runtime = MouseIoRuntime(PartialStartInput(), MockOutput(), MockPipeline(), PARAMS)
        with self.assertRaisesRegex(OSError, "mock hook installation failure"):
            runtime.start()
        diagnostics = runtime.diagnostics()
        self.assertFalse(diagnostics.shutdown_clean)
        self.assertIn("mock partial hook cleanup failure", diagnostics.shutdown_error)
        self.assertFalse(diagnostics.worker_alive)

    def test_shutdown_stops_input_and_drains_worker(self):
        self.runtime.enable()
        self.input.callback(event(sequence=0))
        self.assertTrue(self.runtime.stop())
        self.assertTrue(self.input.stopped)
        self.assertFalse(self.runtime.diagnostics().worker_alive)
        self.assertTrue(self.runtime.diagnostics().shutdown_clean)


if __name__ == "__main__":
    unittest.main()
