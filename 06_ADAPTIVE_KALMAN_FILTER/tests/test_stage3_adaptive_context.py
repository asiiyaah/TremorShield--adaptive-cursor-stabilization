"""Stage 3 RSA-KF, context-provider, policy and composition tests."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

import numpy as np

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from tremorshield_filter import (  # noqa: E402
    AdaptiveKalmanFilter,
    CANONICAL_INTERACTION_LABELS,
    ContextAwareAdaptiveFilter,
    DiscontinuityReason,
    FilterParameters,
    InteractionContext,
    MotionMetrics,
    MouseSample,
    ParameterPolicy,
    ParameterPolicyConfig,
    ReplayTrajectory,
    ScriptedContextProvider,
    ValidationError,
    normalize_interaction_label,
)
from tremorshield_filter.stage3_comparison import compare_stage3_trajectory  # noqa: E402
from tremorshield_filter.stage3_experiments import run_stage3_suite  # noqa: E402


PARAMS = FilterParameters(600.0, 4.0, 0.30, 0.001, 0.20)


def sample(t, x, y, seq, buttons=frozenset()):
    return MouseSample(float(t), float(x), float(y), seq, buttons)


def context(label, t=0.0, expiry=None, source="simulated"):
    return InteractionContext(label, source, t, expiry)


def ml_context(label, sequence, t, expiry):
    return InteractionContext(label, "ml", t, expiry, prediction_sequence=sequence)


class ContextProviderTests(unittest.TestCase):
    def test_canonical_labels_and_external_case_normalization(self):
        labels = CANONICAL_INTERACTION_LABELS
        self.assertEqual(tuple(normalize_interaction_label(label) for label in labels), labels)
        for label in labels:
            self.assertEqual(normalize_interaction_label(label.title()), label)
            self.assertEqual(normalize_interaction_label(label.upper()), label)
        with self.assertRaises(ValidationError):
            normalize_interaction_label("target_selection")
        with self.assertRaises(ValidationError):
            context("Navigation")  # internal records remain canonical only

    def test_ml_prediction_contract_requires_sequence_and_expiry(self):
        with self.assertRaises(ValidationError):
            InteractionContext("navigation", "ml", 1.0, 2.0)
        with self.assertRaises(ValidationError):
            InteractionContext("navigation", "ml", 1.0, prediction_sequence=1)
        with self.assertRaises(ValidationError):
            ml_context("navigation", -1, 1.0, 2.0)
        policy = ParameterPolicy(ParameterPolicyConfig(switch_confirmations=1))
        policy.choose(
            MotionMetrics(0.01, 0.0, 0.0, 0.0, 0.0),
            ml_context("navigation", 1, 1.0, 2.0),
            PARAMS,
        )
        self.assertEqual(policy.history[-1].context_status, "clock_unavailable")
        self.assertIsNone(policy.active_label)

    def test_all_labels_sources_expiry_missing_and_reset(self):
        transitions = [
            context("navigation", 0.0, 0.2),
            context("clicking", 0.25, 0.4, "manual"),
            context("dragging", 0.45, 0.6),
            context("idle", 0.65, None),
        ]
        provider = ScriptedContextProvider(transitions)
        self.assertEqual(provider.latest(0.1).label, "navigation")
        self.assertIsNone(provider.latest(0.2))  # old context expires exactly here
        self.assertEqual(provider.latest(0.3).label, "clicking")
        self.assertIsNone(provider.latest(0.4))
        self.assertEqual(provider.latest(0.5).label, "dragging")
        self.assertIsNone(provider.latest(0.6))
        self.assertEqual(provider.latest(0.7).label, "idle")
        self.assertEqual(provider.latest(0.8).source, "simulated")
        provider.reset()
        self.assertEqual(provider.latest(0.1).label, "navigation")

    def test_rejects_unknown_labels_order_and_ml_source(self):
        with self.assertRaises(ValidationError):
            context("target_selection")
        with self.assertRaises(ValidationError):
            ScriptedContextProvider((context("idle", source="ml"),))
        with self.assertRaises(ValidationError):
            ScriptedContextProvider((context("idle", 1.0), context("navigation", 1.0)))
        provider = ScriptedContextProvider((context("idle"),))
        provider.latest(1.0)
        with self.assertRaises(ValidationError):
            provider.latest(0.9)


class ParameterPolicyTests(unittest.TestCase):
    def setUp(self):
        self.metrics = MotionMetrics(0.01, 0.0, 0.0, 0.0, 0.0, sample_count=3)
        self.policy = ParameterPolicy()

    def test_every_label_selects_a_centralized_profile(self):
        values = {}
        for label in ("navigation", "clicking", "dragging", "idle"):
            policy = ParameterPolicy(ParameterPolicyConfig(switch_confirmations=1))
            selected = policy.choose(self.metrics, context(label), PARAMS, now_s=0.01)
            values[label] = (selected.process_noise, selected.measurement_noise_px2)
        self.assertNotEqual(values["idle"], values["dragging"])
        self.assertGreater(values["dragging"][0], values["navigation"][0])
        self.assertLess(values["dragging"][1], values["navigation"][1])

    def test_bounds_rate_limits_hysteresis_and_fallback(self):
        cfg = ParameterPolicyConfig(
            min_process_noise=100.0, max_process_noise=800.0,
            min_measurement_noise_px2=1.0, max_measurement_noise_px2=8.0,
            max_relative_change_per_update=0.10, switch_confirmations=3,
        )
        policy = ParameterPolicy(cfg)
        nav = context("navigation")
        initial = policy.choose(self.metrics, nav, PARAMS, now_s=0.01)
        self.assertIsNone(policy.active_label)  # needs confirmation
        policy.choose(self.metrics, nav, PARAMS, now_s=0.02)
        policy.choose(self.metrics, nav, PARAMS, now_s=0.03)
        self.assertEqual(policy.active_label, "navigation")
        previous = policy.history[-1].parameters.process_noise
        switched = policy.choose(self.metrics, context("idle", 0.04), PARAMS, now_s=0.04)
        self.assertLessEqual(abs(switched.process_noise - previous), previous * 0.10 + 1e-9)
        self.assertGreaterEqual(switched.process_noise, cfg.min_process_noise)
        self.assertLessEqual(switched.process_noise, cfg.max_process_noise)
        fallback = policy.choose(self.metrics, None, PARAMS, now_s=0.05)
        self.assertIsNone(policy.active_label)
        self.assertLessEqual(abs(fallback.process_noise - switched.process_noise), switched.process_noise * 0.10 + 1e-9)
        self.assertEqual(fallback.ema_alpha, PARAMS.ema_alpha)

    def test_expired_and_future_contexts_use_fallback(self):
        policy = ParameterPolicy(ParameterPolicyConfig(switch_confirmations=1))
        expired = policy.choose(self.metrics, context("idle", 0.0, 0.5), PARAMS, now_s=0.5)
        self.assertEqual(policy.history[-1].context_status, "expired")
        self.assertIsNone(policy.active_label)
        future = policy.choose(self.metrics, context("dragging", 1.0, 2.0), PARAMS, now_s=0.5)
        self.assertEqual(policy.history[-1].context_status, "not_yet_observed")
        self.assertIsNone(policy.active_label)
        self.assertEqual(expired.ema_alpha, future.ema_alpha)

    def test_rapid_label_flips_do_not_switch_until_confirmed(self):
        policy = ParameterPolicy(ParameterPolicyConfig(switch_confirmations=3))
        nav = context("navigation")
        for i in range(3):
            policy.choose(self.metrics, nav, PARAMS, now_s=i * 0.01)
        self.assertEqual(policy.active_label, "navigation")
        for i, label in enumerate(("dragging", "clicking", "idle", "dragging"), start=3):
            policy.choose(self.metrics, context(label), PARAMS, now_s=i * 0.01)
        self.assertEqual(policy.active_label, "navigation")

    def test_duplicate_ml_prediction_counts_once_across_mouse_updates(self):
        policy = ParameterPolicy(ParameterPolicyConfig(switch_confirmations=3))
        first = ml_context("navigation", 10, 0.01, 1.0)
        for i in range(5):
            policy.choose(self.metrics, first, PARAMS, now_s=0.02 + i * 0.01)
        self.assertIsNone(policy.active_label)
        self.assertEqual(policy.history[-1].context_status, "duplicate_prediction")
        for sequence, timestamp in ((11, 0.08), (12, 0.09)):
            policy.choose(
                self.metrics,
                ml_context("navigation", sequence, timestamp, 1.0),
                PARAMS,
                now_s=timestamp,
            )
        self.assertEqual(policy.active_label, "navigation")

    def test_stale_ml_prediction_falls_back_and_does_not_switch(self):
        policy = ParameterPolicy(ParameterPolicyConfig(switch_confirmations=1))
        policy.choose(self.metrics, ml_context("dragging", 1, 0.01, 0.10), PARAMS, now_s=0.02)
        stale = policy.choose(self.metrics, ml_context("dragging", 1, 0.01, 0.10), PARAMS, now_s=0.10)
        self.assertEqual(policy.history[-1].context_status, "expired")
        self.assertIsNone(policy.active_label)
        self.assertEqual(policy.history[-1].context_source, "fallback")
        self.assertLess(stale.process_noise, policy.history[-2].parameters.process_noise)
        self.assertGreater(stale.process_noise, PARAMS.process_noise)

    def test_out_of_order_ml_predictions_are_rejected_and_do_not_roll_back(self):
        policy = ParameterPolicy(ParameterPolicyConfig(switch_confirmations=1))
        policy.choose(self.metrics, ml_context("dragging", 5, 0.05, 1.0), PARAMS, now_s=0.06)
        result = policy.choose(self.metrics, ml_context("navigation", 4, 0.04, 1.0), PARAMS, now_s=0.07)
        self.assertEqual(policy.history[-1].context_status, "out_of_order_prediction")
        self.assertIsNone(policy.history[-1].context_label)
        self.assertIsNone(policy.active_label)
        self.assertNotEqual(result.process_noise, PARAMS.process_noise)  # bounded return toward fallback

    def test_prediction_identifier_conflict_falls_back(self):
        policy = ParameterPolicy(ParameterPolicyConfig(switch_confirmations=1))
        policy.choose(self.metrics, ml_context("navigation", 5, 0.05, 1.0), PARAMS, now_s=0.06)
        policy.choose(self.metrics, ml_context("dragging", 5, 0.05, 1.0), PARAMS, now_s=0.07)
        self.assertEqual(policy.history[-1].context_status, "conflicting_prediction")
        self.assertIsNone(policy.history[-1].context_label)
        self.assertIsNone(policy.active_label)

    def test_missing_prediction_uses_safe_fallback(self):
        policy = ParameterPolicy(ParameterPolicyConfig(switch_confirmations=1))
        policy.choose(self.metrics, ml_context("dragging", 1, 0.01, 1.0), PARAMS, now_s=0.02)
        policy.choose(self.metrics, None, PARAMS, now_s=0.03)
        self.assertIsNone(policy.active_label)
        self.assertEqual(policy.history[-1].context_status, "missing")

    def test_rapid_unique_ml_switches_still_obey_hysteresis(self):
        policy = ParameterPolicy(ParameterPolicyConfig(switch_confirmations=3))
        sequence = 0
        for i in range(3):
            t = 0.01 * (i + 1)
            policy.choose(self.metrics, ml_context("navigation", sequence, t, 1.0), PARAMS, now_s=t)
            sequence += 1
        self.assertEqual(policy.active_label, "navigation")
        for label in ("dragging", "clicking", "idle", "dragging"):
            t = 0.1 + sequence * 0.01
            policy.choose(self.metrics, ml_context(label, sequence, t, 1.0), PARAMS, now_s=t)
            sequence += 1
        self.assertEqual(policy.active_label, "navigation")

    def test_context_aware_filter_works_without_any_ml_provider(self):
        class NoModelProvider:
            def latest(self, now_s):
                return None

            def reset(self):
                pass

        combined = ContextAwareAdaptiveFilter(NoModelProvider(), ParameterPolicy())
        results = [combined.update(sample(i * 0.01, i, 2 * i, i), PARAMS) for i in range(8)]
        self.assertTrue(all(np.isfinite([item.x_px, item.y_px]).all() for item in results))
        self.assertTrue(all(item.interaction_label is None for item in results))
        self.assertTrue(all(item.interaction_source == "fallback" for item in results))


class RSAKalmanTests(unittest.TestCase):
    def test_initialization_prediction_and_covariance_diagnostics(self):
        filt = AdaptiveKalmanFilter()
        first = filt.update(sample(0.0, 0.0, 0.0, 0), PARAMS)
        self.assertEqual(first.x_px, 0.0)
        self.assertEqual(filt.state.shape, (4,))
        self.assertEqual(filt.covariance.shape, (4, 4))
        for i, x in enumerate((1, 2, 4, 8, 16, 16.5, 17.0), start=1):
            result = filt.update(sample(i * 0.016, x, 0, i), PARAMS)
        snapshot = filt.adaptation_snapshot
        self.assertTrue(np.isfinite([result.x_px, result.y_px]).all())
        self.assertAlmostEqual(float(np.trace(filt.measurement_covariance)), float(np.trace(filt.measurement_covariance.T)))
        self.assertGreaterEqual(snapshot.state_covariance_min_eigenvalue, -1e-7)
        self.assertGreaterEqual(snapshot.process_covariance_min_eigenvalue, -1e-7)
        self.assertGreaterEqual(snapshot.measurement_covariance_min_eigenvalue, -1e-7)
        self.assertGreaterEqual(snapshot.q_scale, filt.config.min_q_scale)
        self.assertLessEqual(snapshot.q_scale, filt.config.max_q_scale)

    def test_adaptive_factor_and_q_r_both_adapt(self):
        filt = AdaptiveKalmanFilter()
        filt.update(sample(0.0, 0, 0, 0), PARAMS)
        initial_r = filt.measurement_covariance.copy()
        for i, x in enumerate((0, 20, 42, 65, 89, 113, 137), start=1):
            filt.update(sample(i * 0.016, x, 0, i), PARAMS)
        snap = filt.adaptation_snapshot
        self.assertLess(snap.adaptive_factor, 1.0)
        self.assertNotAlmostEqual(snap.q_scale, 1.0)
        self.assertFalse(np.allclose(filt.measurement_covariance, initial_r))

    def test_reset_gap_and_determinism(self):
        samples = [sample(i * 0.016, 2 * i + (5 if i > 5 else 0), i, i) for i in range(12)]
        a, b = AdaptiveKalmanFilter(), AdaptiveKalmanFilter()
        out_a = [a.update(item, PARAMS) for item in samples]
        out_b = [b.update(item, PARAMS) for item in samples]
        self.assertEqual(out_a, out_b)
        gap = a.update(sample(2.0, 100, 20, 12), PARAMS)
        self.assertEqual(gap.reset_reason, DiscontinuityReason.TIMESTAMP_GAP)
        np.testing.assert_allclose(a.state, [100, 20, 0, 0])
        a.reset()
        reset = a.update(sample(0.0, 8, 9, 0), PARAMS)
        self.assertEqual(reset.reset_reason, DiscontinuityReason.MANUAL_RESET)


class ContextAwareCompositionTests(unittest.TestCase):
    def test_pipeline_exposes_duplicate_and_rejected_prediction_fallback(self):
        class PublishedContext:
            value = ml_context("navigation", 10, 0.0, 1.0)

            def latest(self, now_s):
                return self.value

            def reset(self):
                pass

        provider = PublishedContext()
        combined = ContextAwareAdaptiveFilter(
            provider, ParameterPolicy(ParameterPolicyConfig(switch_confirmations=3))
        )
        outputs = [combined.update(sample(i * 0.01, i, 0, i), PARAMS) for i in range(4)]
        self.assertEqual(combined.last_context_status, "duplicate_prediction")
        self.assertIsNone(combined.policy.active_label)
        provider.value = ml_context("navigation", 11, 0.04, 1.0)
        outputs.append(combined.update(sample(0.04, 4, 0, 4), PARAMS))
        provider.value = ml_context("navigation", 12, 0.05, 1.0)
        outputs.append(combined.update(sample(0.05, 5, 0, 5), PARAMS))
        self.assertEqual(combined.policy.active_label, "navigation")
        self.assertTrue(all(result.interaction_label == "navigation" for result in outputs))

        provider.value = ml_context("dragging", 9, 0.03, 1.0)
        rejected = combined.update(sample(0.06, 6, 0, 6), PARAMS)
        self.assertEqual(combined.last_context_status, "out_of_order_prediction")
        self.assertIsNone(rejected.interaction_label)
        self.assertEqual(rejected.interaction_source, "fallback")

    def test_motion_gap_does_not_count_the_same_prediction_again(self):
        class PublishedContext:
            value = ml_context("navigation", 20, 0.0, 5.0)

            def latest(self, now_s):
                return self.value

            def reset(self):
                pass

        combined = ContextAwareAdaptiveFilter(
            PublishedContext(), ParameterPolicy(ParameterPolicyConfig(switch_confirmations=2))
        )
        combined.update(sample(0.0, 0, 0, 0), PARAMS)
        gap_result = combined.update(sample(1.0, 1, 0, 1), PARAMS)
        self.assertEqual(gap_result.reset_reason, DiscontinuityReason.TIMESTAMP_GAP)
        self.assertEqual(combined.last_context_status, "duplicate_prediction")
        self.assertIsNone(combined.policy.active_label)

    def test_context_changes_policy_but_does_not_cause_position_jump(self):
        provider = ScriptedContextProvider((
            context("navigation", 0.0, 0.3),
            context("dragging", 0.3, 2.0),
        ))
        combined = ContextAwareAdaptiveFilter(provider, ParameterPolicy())
        outputs = [combined.update(sample(i * 0.01, 50.0, 70.0, i), PARAMS) for i in range(60)]
        self.assertTrue(all(abs(out.x_px - 50.0) < 1e-8 and abs(out.y_px - 70.0) < 1e-8 for out in outputs))
        self.assertEqual(outputs[-1].interaction_label, "dragging")
        self.assertNotEqual(combined.policy.history[0].parameters.process_noise,
                            combined.policy.history[-1].parameters.process_noise)
        self.assertIsNotNone(combined.adaptation_snapshot)

    def test_expired_and_invalid_provider_results_fall_back(self):
        provider = ScriptedContextProvider((context("idle", 0.0, 0.02),))
        combined = ContextAwareAdaptiveFilter(provider, ParameterPolicy())
        for i in range(4):
            result = combined.update(sample(i * 0.01, 10, 20, i), PARAMS)
        self.assertIsNone(result.interaction_label)
        self.assertEqual(result.interaction_source, "fallback")
        self.assertEqual(combined.last_context_status, "expired")

        class InvalidProvider:
            def latest(self, now_s):
                return object()
            def reset(self):
                pass

        invalid = ContextAwareAdaptiveFilter(InvalidProvider(), ParameterPolicy())
        fallback = invalid.update(sample(0.0, 1, 2, 0), PARAMS)
        self.assertIsNone(fallback.interaction_label)
        self.assertEqual(invalid.last_context_status, "invalid")
        self.assertTrue(np.isfinite([fallback.x_px, fallback.y_px]).all())

    def test_five_variant_comparison_records_adaptation_history(self):
        trajectory = ReplayTrajectory(tuple(sample(i * 0.016, i, 0, i) for i in range(40)))
        report = compare_stage3_trajectory(
            trajectory, PARAMS, contexts=(context("navigation", 0.0, 2.0),), scenario="linear"
        )
        self.assertEqual(set(report.methods), {
            "raw", "ema", "standard_kalman", "rsa_kalman", "context_aware_adaptive"
        })
        self.assertEqual(len(report.adaptation_history["rsa_kalman"]), 40)
        self.assertEqual(len(report.adaptation_history["context_aware_adaptive"]), 40)
        self.assertTrue(all(row["covariance_valid"] for row in report.adaptation_history["rsa_kalman"]))

    def test_reference_suite_contains_context_edge_cases(self):
        reports = run_stage3_suite(seed=17)
        self.assertTrue({
            "context_transitions", "missing_context", "expired_context",
            "incorrect_simulated_context", "rapid_context_changes",
        }.issubset(reports))
        for report in reports.values():
            self.assertEqual(len(report.methods), 5)


if __name__ == "__main__":
    unittest.main()
