import sys
from pathlib import Path
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from tremorshield_desktop.services.context_diagnostics import ContextDiagnostics, format_live_status
from tremorshield_desktop.services.live_context import LiveContextStatus
from tremorshield_filter.policy import ParameterPolicy


class ContextDiagnosticsTests(unittest.TestCase):
    def test_ready_without_prediction_is_not_missing_model(self):
        status = LiveContextStatus("unavailable", model_state="ready", reason="prediction_expired")
        text = format_live_status(status, None)
        self.assertIn("Model ready", text)
        self.assertIn("prediction expired", text)
        self.assertNotIn("Model unavailable", text)

    def test_raw_and_accepted_contexts_are_distinguished(self):
        status = LiveContextStatus("available", "ml", .8, model_state="ready", raw_label="dragging")
        self.assertIn("Awaiting confirmation", format_live_status(status, (None, None, None, None)))
        self.assertIn("Active ML context", format_live_status(status, ("dragging", "ml", .8, "dragging")))
        self.assertIn("Awaiting confirmation", format_live_status(status, ("dragging", "ml", .8, "clicking")))

    def test_bounded_samples_and_movement_estimates(self):
        diagnostic = ContextDiagnostics()
        context = SimpleNamespace(source="ml", label="navigation", observed_at_s=10, prediction_sequence=1)
        state = SimpleNamespace(last_latency_s=.01, replaced_requests=2, expired_windows=3)
        for i in range(1000):
            diagnostic.observe(10 + i*.01, reason="fresh_prediction", context=context,
                moving=True, decision=(None, "ml", None, "navigation", 600, 4),
                policy_resets=2, state=state, features=None, published_at=10)
        summary = diagnostic.summary()
        self.assertLessEqual(summary["samples"]["prediction_age_at_bridge_s"]["n"], 512)
        self.assertEqual(summary["queue_replacements"], 2)
        self.assertEqual(summary["confirmation_resets"], 2)
        self.assertGreater(summary["estimated_active_s"], 9)
        self.assertEqual(summary["estimated_fallback_s"], 0)

    def test_confirmation_resets_only_for_abandoned_candidates(self):
        policy = ParameterPolicy()
        policy._advance_hysteresis("clicking")
        policy._advance_hysteresis(None)
        policy._advance_hysteresis(None)
        self.assertEqual(policy.confirmation_resets, 1)
        policy._advance_hysteresis("clicking")
        policy._advance_hysteresis("dragging")
        self.assertEqual(policy.confirmation_resets, 2)

    def test_startup_and_steady_movement_are_reported_separately(self):
        diagnostic = ContextDiagnostics()
        loading = SimpleNamespace(state=SimpleNamespace(value="loading"))
        ready = SimpleNamespace(state=SimpleNamespace(value="ready"))
        context = SimpleNamespace(source="ml", label="navigation", observed_at_s=10,
                                  prediction_sequence=1)
        for t, state, prediction in ((10, loading, None), (10.1, ready, None),
                                     (10.2, ready, context), (10.3, ready, context)):
            diagnostic.observe(t, reason="test", context=prediction, moving=True,
                decision=(None, "ml", None, "navigation", 600, 4),
                policy_resets=0, state=state, features=None)
        summary = diagnostic.summary()
        self.assertAlmostEqual(summary["estimated_startup_s"], .1)
        self.assertAlmostEqual(summary["ready_movement_s"], .2)
        self.assertAlmostEqual(summary["steady_active_s"], .1)
