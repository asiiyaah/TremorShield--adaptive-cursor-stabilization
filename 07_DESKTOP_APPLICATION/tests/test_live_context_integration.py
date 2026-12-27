"""Exercise context integration with simulated capture and no cursor output."""
import os
from pathlib import Path
import sys
from threading import Event, Thread
from time import perf_counter, sleep
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from tremorshield_desktop.runtime_factory import DesktopFilterPipeline, DEFAULT_FILTER_PARAMETERS
from tremorshield_desktop.services.live_context import LiveContextBridge
from tremorshield_desktop.services.inactivity import InactivityContext
from tremorshield_filter.types import InteractionContext, MouseSample
from tremorshield_filter.windows_io.events import MouseIoEvent


def wait_for(predicate, timeout=3):
    end = perf_counter() + timeout
    while perf_counter() < end:
        if predicate():
            return True
        sleep(.01)
    return False


class FakeSession:
    def __init__(self, *args):
        self.context = None
        self.failure = None
        self.offered = []
        self.features = Mock()

    def start(self, **kwargs): pass
    def poll_capture(self, source): pass
    def offer(self, event): self.offered.append(event)
    def stop(self, **kwargs): return True
    def snapshot(self):
        return (SimpleNamespace(state=SimpleNamespace(value="ready"), error=self.failure,
                last_confidence=getattr(self.context, "confidence_score", None)), self.context, None)


class ContextIntegrationTests(unittest.TestCase):
    def setUp(self):
        rect = SimpleNamespace(left=0, top=0, width=1000, height=800)
        geometry = SimpleNamespace(topology=SimpleNamespace(monitors=[1], virtual=rect))
        self.session = FakeSession()
        self.bridge = LiveContextBridge(None, geometry_reader=lambda: geometry,
                                        session_factory=lambda *args: self.session)
        self.bridge.start(SimpleNamespace(input_alive=True))
        self.bridge.enable()
        self.assertTrue(wait_for(lambda: self.bridge.status.state == "unavailable"))
        self.pipeline = DesktopFilterPipeline("context_aware", context_provider=self.bridge)
        self.seq = 0
        self.last_sample_time = None

    def tearDown(self):
        self.assertTrue(self.bridge.stop(3))

    def publish(self, label, sequence, confidence=.8):
        now = perf_counter()
        self.session.context = InteractionContext(label, "ml", now, now + .5, sequence, confidence)
        self.assertTrue(wait_for(lambda: self.bridge.latest(perf_counter()) == self.session.context))

    def update(self):
        self.seq += 1
        now = perf_counter()
        if self.last_sample_time is not None:
            while now - self.last_sample_time < DEFAULT_FILTER_PARAMETERS.min_dt_s:
                sleep(DEFAULT_FILTER_PARAMETERS.min_dt_s)
                now = perf_counter()
        self.last_sample_time = now
        return self.pipeline.update(MouseSample(now, 10, 10, self.seq), DEFAULT_FILTER_PARAMETERS)

    def test_all_labels_reach_existing_policy_and_expire(self):
        sequence = 0
        for label in ("navigation", "clicking", "dragging", "idle"):
            for _ in range(3):
                sequence += 1
                self.publish(label, sequence)
                result = self.update()
            self.assertEqual(result.interaction_source, "ml")
            self.assertEqual(result.confidence_score, .8)
            self.assertEqual(self.pipeline.last_context_decision[3], label)
            self.assertEqual(self.pipeline.last_context_decision[0], label)
        self.session.context = None
        self.assertTrue(wait_for(lambda: self.bridge.status.source == "fallback"))
        result = self.update()
        self.assertEqual(result.interaction_source, "fallback")
        self.assertIsNone(self.pipeline.last_context_decision[3])

    def test_reset_clears_previous_display_decision_and_policy(self):
        for sequence in range(1, 4):
            self.publish("navigation", sequence)
            self.update()
        self.assertEqual(self.pipeline.last_context_decision[3], "navigation")
        self.pipeline.reset()
        self.assertIsNone(self.pipeline.last_context_decision)
        self.assertIsNone(self.pipeline._filter.policy.active_label)
        self.assertEqual(self.pipeline.last_context_source, "fallback")

    def test_display_boundary_passthrough_with_ml_context(self):
        from tremorshield_filter.windows_io import MouseIoRuntime

        class Source:
            def start(self, callback): self.callback = callback
            def stop(self): pass
            def position_in_desktop(self, x, y): return 0 <= x < 1366 and 0 <= y < 768

        class Output:
            def __init__(self): self.moves = []
            def move_to(self, x, y): self.moves.append((x, y))
            def move_filtered_to(self, x, y, raw_x, raw_y):
                self.assert_valid(raw_x, raw_y)
                self.moves.append((x, y))
            def assert_valid(self, x, y):
                if not (0 <= x < 1366 and 0 <= y < 768):
                    raise AssertionError("invalid raw position reached output")
            def button_event(self, kind): pass

        source, output = Source(), Output()
        runtime = MouseIoRuntime(source, output, self.pipeline, DEFAULT_FILTER_PARAMETERS)
        runtime.start()
        self.addCleanup(runtime.stop)
        runtime.enable()
        for seq in range(1, 4):
            self.publish("dragging", seq)
            self.assertTrue(source.callback(MouseIoEvent(perf_counter(), 400, 760, seq, "move")))
            self.assertTrue(wait_for(lambda: len(output.moves) >= seq))
        self.assertEqual(self.pipeline.last_context_decision[3], "dragging")
        self.assertFalse(source.callback(MouseIoEvent(perf_counter(), 412, 777, 4, "move")))
        self.assertTrue(runtime.enabled)
        self.assertEqual(runtime.diagnostics().invalid_raw_count, 1)

    def test_inactivity_resume_disable_and_injected_events(self):
        now = perf_counter()
        self.session.context = InactivityContext(now, now + .5)
        self.assertTrue(wait_for(lambda: self.bridge.status.source == "inactivity"))
        result = self.update()
        self.assertEqual(result.interaction_source, "inactivity")
        self.assertIsNone(result.confidence_score)
        injected = MouseIoEvent(perf_counter(), 1, 1, 1, "move", injected=True)
        self.bridge.offer(injected)
        self.assertFalse(self.session.offered)
        physical = MouseIoEvent(perf_counter(), 2, 2, 2, "move")
        self.bridge.offer(physical)
        self.assertIsNone(self.bridge.latest(perf_counter()))
        self.assertEqual(self.session.offered, [physical])
        self.bridge.disable()
        self.assertEqual(self.update().interaction_source, "fallback")

    def test_expiry_and_concurrent_reads(self):
        self.publish("clicking", 1)
        context = self.bridge.latest(perf_counter())
        self.assertIsNone(self.bridge.latest(context.valid_until_s))
        errors = []
        def read():
            try:
                for _ in range(500):
                    self.bridge.latest(perf_counter())
            except Exception as exc:
                errors.append(exc)
        threads = [Thread(target=read) for _ in range(3)]
        for thread in threads: thread.start()
        self.bridge.disable()
        for thread in threads: thread.join()
        self.assertFalse(errors)
        self.assertEqual(self.update().interaction_source, "fallback")

    def test_motion_resynchronization_preserves_live_context(self):
        self.publish("navigation", 1)
        self.update()
        context = self.bridge.latest(perf_counter())
        self.pipeline.resynchronize_motion()
        self.assertEqual(self.bridge.latest(perf_counter()), context)
        self.assertEqual(self.update().interaction_source, "ml")

    def test_inference_failure_falls_back_without_stopping_filter(self):
        self.publish("dragging", 1)
        self.session.failure = "simulated inference failure"
        self.assertTrue(wait_for(lambda: self.bridge.status.state == "failed"))
        self.assertEqual(self.update().interaction_source, "fallback")
        self.assertIn("simulated inference failure", self.bridge.status.error)

    def test_runtime_excludes_injected_events_and_bypass_stays_available(self):
        from tremorshield_filter.windows_io import MouseIoRuntime
        from tremorshield_desktop.services.live_context import ContextRuntime
        source, output = Mock(), Mock()
        runtime = MouseIoRuntime(source, output, self.pipeline, DEFAULT_FILTER_PARAMETERS,
                                 hotkey_enabled=False, raw_event_sink=self.bridge)
        owned = ContextRuntime(runtime, self.bridge)
        # The bridge is already running with a simulated capture source.
        runtime.start()
        try:
            runtime.enable()
            now = perf_counter()
            runtime.handle_native_event(MouseIoEvent(now, 10, 10, 1, "move", injected=True))
            physical = MouseIoEvent(now + .001, 11, 10, 2, "move")
            runtime.handle_native_event(physical)
            self.assertEqual(self.session.offered, [physical])
            owned.emergency_bypass()
            self.assertFalse(runtime.enabled)
            self.assertIsNone(self.bridge.latest(perf_counter()))
        finally:
            runtime.stop()

    def test_existing_profile_targets_and_rate_limit(self):
        from tremorshield_filter.policy import ParameterPolicy
        from tremorshield_filter.types import MotionMetrics
        metrics = MotionMetrics(.01, 0, 0, 0, 0)
        for label, expected in (("navigation", (600, 4)), ("clicking", (690, 3.6)),
                                ("dragging", (840, 3)), ("idle", (600, 4))):
            policy = ParameterPolicy()
            for sequence in range(3):
                context = InteractionContext(label, "ml", 10 + sequence * .01, 10.5, sequence, .8)
                selected = policy.choose(metrics, context, DEFAULT_FILTER_PARAMETERS, now_s=10.1)
            self.assertEqual(policy.active_label, label)
            for _ in range(30):
                selected = policy.choose(metrics, context, DEFAULT_FILTER_PARAMETERS, now_s=10.1)
            self.assertAlmostEqual(selected.process_noise, expected[0])
            self.assertAlmostEqual(selected.measurement_noise_px2, expected[1])
            policy.choose(metrics, context, DEFAULT_FILTER_PARAMETERS, now_s=10.5)
            self.assertIsNone(policy.active_label)

    @unittest.skipUnless(os.environ.get("TREMORSHIELD_TEST_LOCAL_RF") == "1", "requires authorized model")
    def test_actual_model_context_reaches_policy(self):
        import pandas as pd
        from tremorshield_desktop.services.local_model import LocalRFManager
        from tremorshield_desktop.services.sklearn_backend import SklearnPipelineBackend
        from tremorshield_desktop.services.ml_contract import FEATURE_COLUMNS_V1, FeatureVector
        from tremorshield_desktop.services.prediction_adapter import PredictionAdapter
        manager = LocalRFManager()
        backend = SklearnPipelineBackend(manager)
        backend.load(manager.bundle_for_verified_load(Event()))
        adapter = PredictionAdapter(model_version=manager.deployment.model_version, feature_schema_version="1.0.0")
        path = Path(__file__).resolve().parents[2] / "05_ML_MODELS/data/windows/actual_final_windows/test_ml_features.csv"
        row = pd.read_csv(path, nrows=1).loc[:, list(FEATURE_COLUMNS_V1)].iloc[0]
        try:
            from dataclasses import replace
            predictions = [backend.predict(FeatureVector("1.0.0", perf_counter(), tuple(map(float, row))))
                           for _ in range(3)]
            for prediction in predictions:
                # Replay real model outputs on a short, controlled timeline.
                now = perf_counter()
                prediction = replace(prediction, observed_at_s=now, valid_until_s=now + .5)
                self.assertTrue(adapter.publish(prediction, now_s=perf_counter()))
                self.session.context = adapter.latest(perf_counter())
                self.assertTrue(wait_for(lambda: self.bridge.latest(perf_counter()) == self.session.context))
                result = self.update()
            self.assertEqual(result.interaction_source, "ml")
            self.assertEqual(result.interaction_label, prediction.label)
            self.assertEqual(self.pipeline.last_context_decision[3], prediction.label)
        finally:
            backend.close()
