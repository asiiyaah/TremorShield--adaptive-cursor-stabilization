"""Regression tests for cursor state synchronization without native output."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from threading import Event
from time import perf_counter, sleep
import json
import gc
import unittest
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from tremorshield_filter import FilterParameters
from tremorshield_filter.filters.adaptive_kalman import AdaptiveKalmanFilter
from tremorshield_filter.filters.adaptive_kalman import _as_tuple
from tremorshield_filter.windows_io import MouseIoRuntime, MouseIoEvent, CoordinateOutOfBoundsError
from tremorshield_filter.windows_io.motion_trace import MotionTrace
from tremorshield_filter.pipeline import ContextAwareAdaptiveFilter
from tremorshield_filter.context import ScriptedContextProvider
from tremorshield_filter.policy import ParameterPolicy
from tremorshield_filter.types import MouseSample
from tremorshield_filter.windows_io.latency_probe import LatencyProbe

PARAMS = FilterParameters(600., 4., .3, .001, .2)

class Source:
    def start(self, callback): self.callback = callback
    def stop(self): pass

class Output:
    def __init__(self): self.moves = []; self.buttons = []
    def move_to(self, x, y): self.moves.append((x, y))
    def button_event(self, kind): self.buttons.append(kind)

class Pipeline:
    def __init__(self): self.filter = AdaptiveKalmanFilter(); self.resets = 0
    def update(self, sample, params): return self.filter.update(sample, params)
    def reset(self): self.resets += 1; self.filter.reset()
    def motion_debug_state(self):
        return None if self.filter.state is None else tuple(map(float, self.filter.state))

def wait_for(predicate):
    deadline = perf_counter()+2
    while perf_counter()<deadline:
        if predicate(): return True
        sleep(.001)
    return False

class MotionTraceTests(unittest.TestCase):
    def test_untraced_runtime_uses_plain_update(self):
        class PlainPipeline(Pipeline):
            def update_timed(self, *args):
                raise AssertionError("Detailed timing must remain opt-in")

        source, output = Source(), Output()
        runtime = MouseIoRuntime(source, output, PlainPipeline(), PARAMS, max_sample_age_s=2)
        runtime.start()
        try:
            runtime.enable()
            source.callback(MouseIoEvent(perf_counter(), 500, 300, 1, "move"))
            self.assertTrue(wait_for(lambda: bool(output.moves)))
            self.assertTrue(runtime.enabled)
        finally:
            runtime.stop()

    def test_snapshot_conversion_preserves_float_values(self):
        import numpy as np
        matrix = np.array([[0.0, -0.0], [1.25, -1e-200]], dtype=np.float64)
        expected = tuple(tuple(float(value) for value in row) for row in matrix)
        self.assertEqual(_as_tuple(matrix), expected)
        self.assertTrue(all(type(value) is float for row in _as_tuple(matrix) for value in row))
        self.assertTrue(np.signbit(_as_tuple(matrix)[0][1]))
        self.assertEqual(_as_tuple(matrix.astype(np.int64))[1], (1.0, 0.0))

    def test_latency_probe_unregisters_and_records_gc(self):
        probe = LatencyProbe()
        probe.start()
        try:
            before = perf_counter()
            gc.collect(0)
            after = perf_counter()
            self.assertGreater(probe.overlap(int(before * 1e9), int(after * 1e9)), 0)
            self.assertTrue(probe.cycles() is None or probe.cycles() >= 0)
        finally:
            probe.stop()
        self.assertFalse(probe._registered)

    def test_processing_bypass_preserves_incident_after_later_hook_events(self):
        class SlowPipeline(Pipeline):
            def update(self, sample, params):
                sleep(.04)
                return super().update(sample, params)

        with TemporaryDirectory() as directory:
            trace = MotionTrace(Path(directory) / "incident.jsonl", capacity=8)
            source, output = Source(), Output()
            runtime = MouseIoRuntime(source, output, SlowPipeline(), PARAMS, motion_trace=trace,
                                     max_sample_age_s=2, max_processing_s=.025)
            runtime.start()
            try:
                runtime.enable()
                now = perf_counter()
                source.callback(MouseIoEvent(now, 500, 300, 1, "move"))
                self.assertTrue(wait_for(lambda: trace.freeze_reason is not None))
                for seq in range(2, 30):
                    source.callback(MouseIoEvent(now + seq * .001, 500, 300, seq, "move"))
            finally:
                runtime.stop()
            rows = [json.loads(line) for line in trace.path.read_text().splitlines()]
            self.assertEqual(rows[0]["freeze_reason"], "processing_delay_bypass")
            self.assertEqual(rows[0]["freeze_sequence"], 1)
            self.assertTrue(any(r.get("stage") == "worker" and r.get("sequence") == 1 for r in rows))
            self.assertEqual(runtime.diagnostics().processing_delay_count, 1)

    def test_timed_pipeline_preserves_results(self):
        plain = ContextAwareAdaptiveFilter(ScriptedContextProvider(), ParameterPolicy())
        timed = ContextAwareAdaptiveFilter(ScriptedContextProvider(), ParameterPolicy())
        detailed = ContextAwareAdaptiveFilter(ScriptedContextProvider(), ParameterPolicy())
        for seq in range(20):
            sample = MouseSample(100 + seq * .008, 500 + seq * 3, 300, seq)
            timings = {}
            expected = plain.update(sample, PARAMS)
            self.assertEqual(expected, timed.update_timed(sample, PARAMS, timings))
            details = {}
            self.assertEqual(expected, detailed.update_detailed(sample, PARAMS, {}, details))
            self.assertEqual(timed.filter.adaptation_snapshot, detailed.filter.adaptation_snapshot)
            if seq:
                self.assertEqual(set(details), {"prediction_and_covariance_ms", "innovation_ms",
                    "measurement_covariance_ms", "gain_solve_ms", "state_correction_and_validation_ms",
                    "measurement_metadata_ms", "process_adaptation_and_snapshot_ms"})
            self.assertEqual(set(timings), {"motion_analysis_ms", "context_and_reset_ms",
                                            "parameter_policy_ms", "kalman_update_ms"})
            self.assertTrue(all(value >= 0 for value in timings.values()))

    def test_native_gap_extrapolation_rejoins_raw_and_resynchronizes(self):
        class OvershootPipeline:
            def __init__(self): self.resets = 0
            def reset(self): self.resets += 1
            def update(self, sample, params):
                x = 1208 if sample.sequence == 5 else sample.x_px
                return SimpleNamespace(x_px=x, y_px=312)
        source, output, pipeline = Source(), Output(), OvershootPipeline()
        runtime = MouseIoRuntime(source, output, pipeline, PARAMS,
                                 max_sample_age_s=10, max_processing_s=3)
        runtime.start()
        self.addCleanup(runtime.stop)
        runtime.enable()
        start = perf_counter()+.01
        for seq, (dt, x) in enumerate(((0, 800), (.008, 810), (.016, 820),
                                        (.024, 840), (.1724, 839), (.1804, 838)), 1):
            source.callback(MouseIoEvent(start+dt, x, 312, seq, "move"))
            self.assertTrue(wait_for(lambda: len(output.moves) >= seq))
        self.assertEqual(output.moves[4], (839, 312))
        self.assertEqual(runtime.diagnostics().direction_guard_count, 1)
        self.assertGreaterEqual(pipeline.resets, 2)
        self.assertTrue(runtime.enabled)

    def test_subminimum_moves_hold_without_raw_jumps(self):
        with TemporaryDirectory() as directory:
            trace = MotionTrace(Path(directory)/"trace.jsonl", capacity=16)
            source, output, pipeline = Source(), Output(), Pipeline()
            runtime = MouseIoRuntime(source, output, pipeline, PARAMS, motion_trace=trace,
                                     max_sample_age_s=10, max_processing_s=1)
            runtime.start()
            runtime.enable()
            start = perf_counter()+.01
            for seq in range(1, 7):
                source.callback(MouseIoEvent(start+seq*.0001, 500+seq*10, 350, seq, "move"))
                self.assertTrue(wait_for(lambda: trace.total >= seq * 2))
            self.assertTrue(runtime.enabled)
            self.assertEqual(output.moves, [(510, 350)])
            runtime.stop()
            rows = [json.loads(line) for line in trace.path.read_text().splitlines()]
            self.assertEqual(rows[0]["retained"], 12)
            self.assertEqual(rows[-1]["decision"], "subminimum_hold")
            self.assertIsNone(rows[-1]["final_injected"])
            self.assertEqual(rows[-1]["raw_delta"], [10, 0])

    def test_fallback_uses_sample_position_and_resets_state(self):
        class BlockingPipeline(Pipeline):
            def __init__(self):
                super().__init__(); self.entered = Event(); self.release = Event()
            def update(self, sample, params):
                if not self.entered.is_set():
                    self.entered.set()
                    self.release.wait(2)
                return super().update(sample, params)
        class RejectFirst(Output):
            def __init__(self): super().__init__(); self.first = True
            def move_filtered_to(self, x, y, raw_x, raw_y):
                if self.first:
                    self.first = False
                    raise CoordinateOutOfBoundsError("filtered outside")
                self.move_to(x, y)
        source, output, pipeline = Source(), RejectFirst(), BlockingPipeline()
        runtime = MouseIoRuntime(source, output, pipeline, PARAMS,
                                 max_sample_age_s=10, max_processing_s=3)
        runtime.start()
        self.addCleanup(runtime.stop)
        runtime.enable()
        start = perf_counter()+.01
        source.callback(MouseIoEvent(start, 100, 100, 1, "move"))
        self.assertTrue(pipeline.entered.wait(2))
        source.callback(MouseIoEvent(start+.01, 120, 100, 2, "left_down", frozenset({"left"})))
        pipeline.release.set()
        self.assertTrue(wait_for(lambda: len(output.moves) >= 2))
        self.assertEqual(output.moves[0], (100, 100))
        self.assertGreaterEqual(pipeline.resets, 2)
        self.assertTrue(runtime.enabled)

    def test_ring_is_bounded(self):
        with TemporaryDirectory() as directory:
            trace = MotionTrace(Path(directory)/"trace.jsonl", capacity=2)
            for i in range(5): trace.record(sequence=i)
            trace.dump()
            rows = [json.loads(line) for line in trace.path.read_text().splitlines()]
            self.assertEqual(rows[0]["total"], 5)
            self.assertGreaterEqual(rows[0]["record_wall_ns"], rows[0]["record_lock_wait_ns"])
            self.assertEqual([r["sequence"] for r in rows[1:]], [3, 4])

if __name__ == "__main__": unittest.main()
