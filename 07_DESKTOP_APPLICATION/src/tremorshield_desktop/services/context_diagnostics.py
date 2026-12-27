"""Bounded summaries sampled by the context bridge, outside the input hook."""
from collections import Counter, deque


def format_live_status(status, decision):
    if status.state == "disabled":
        return "ML assistance stopped. Restart stabilization to apply."
    if status.state == "failed":
        return f"Fallback stabilization · {status.error or status.reason}"
    if status.model_state in {"loading", "verifying", "downloading"}:
        return "Model loading · Fallback stabilization"
    if status.model_state != "ready":
        return f"Model unavailable · Fallback stabilization · {status.reason}"
    if status.source == "inactivity":
        return "Model ready · Idle (runtime inactivity) · No model confidence"
    if status.source == "ml":
        score = f"{status.confidence:.1%}" if status.confidence is not None else "unavailable"
        active = decision[3] if decision and decision[1] == "ml" else None
        raw = status.raw_label or "unknown"
        policy = (f"Active ML context · {active}" if active == raw else
                  f"Awaiting confirmation · Active context · {active}" if active else
                  "Awaiting confirmation · Fallback stabilization")
        return f"Model ready · Raw prediction · {raw} · {score} · {policy}"
    return f"Model ready · Waiting for fresh predictions · Fallback stabilization · {status.reason.replace('_', ' ')}"


class ContextDiagnostics:
    def __init__(self):
        self.samples = {}
        self.reasons = Counter()
        self.policy_reasons = Counter()
        self.reset_reasons = {}
        self.windows_rejected = Counter()
        self.previous_time = None
        self.previous_active = False
        self.previous_moving = False
        self.previous_prediction = None
        self.first_time = None
        self.previous_ready = False
        self.has_prediction = self.previous_steady = False
        self.startup_seconds = self.ready_seconds = 0.0
        self.ready_movement_seconds = self.ready_active_seconds = self.ready_fallback_seconds = 0.0
        self.steady_movement_seconds = self.steady_active_seconds = self.steady_fallback_seconds = 0.0
        self.movement_seconds = self.active_seconds = self.fallback_seconds = 0.0
        self.generated = self.replaced = self.expired = self.resets = 0

    def sample(self, name, value):
        self.samples.setdefault(name, deque(maxlen=512)).append(max(0.0, value))

    def observe(self, now, *, reason, context, moving, decision, policy_resets,
                state, features, published_at=None):
        active = bool(context and context.source == "ml" and decision and decision[1] == "ml" and decision[3])
        ready = getattr(getattr(state, "state", None), "value", None) == "ready"
        if self.first_time is None:
            self.first_time = now
        if self.previous_time is not None:
            self.sample("bridge_poll_interval_s", now - self.previous_time)
        if self.previous_time is not None:
            elapsed = min(0.2, max(0, now - self.previous_time))
            if self.previous_ready:
                self.ready_seconds += elapsed
            else:
                self.startup_seconds += elapsed
            if self.previous_moving:
                self.movement_seconds += elapsed
                if self.previous_active:
                    self.active_seconds += elapsed
                else:
                    self.fallback_seconds += elapsed
                if self.previous_ready:
                    self.ready_movement_seconds += elapsed
                    if self.previous_active:
                        self.ready_active_seconds += elapsed
                    else:
                        self.ready_fallback_seconds += elapsed
                if self.previous_steady:
                    self.steady_movement_seconds += elapsed
                    if self.previous_active:
                        self.steady_active_seconds += elapsed
                    else:
                        self.steady_fallback_seconds += elapsed
        self.previous_time, self.previous_active, self.previous_moving = now, active, moving
        self.previous_ready = ready
        if context and context.source == "ml":
            self.has_prediction = True
        self.previous_steady = ready and self.has_prediction
        self.reasons[reason] += 1
        if not decision:
            policy_reason = "no_policy_decision"
        elif context and context.source == "ml" and decision[1] == "ml":
            policy_reason = ("accepted" if decision[3] == context.label
                             else "awaiting_confirmation")
        elif context and context.source == "ml":
            policy_reason = "awaiting_policy_delivery"
        else:
            policy_reason = reason
        self.policy_reasons[policy_reason] += 1
        if isinstance(policy_resets, tuple):
            self.resets, self.reset_reasons = policy_resets
        else:
            self.resets = policy_resets
        if state is not None:
            self.replaced = getattr(state, "replaced_requests", 0)
            self.expired = getattr(state, "expired_windows", 0)
        if features is not None:
            self.generated = features.generated_windows
            self.windows_rejected = features.buffer.rejection_reasons.copy()
        if context and context.source == "ml":
            self.sample("prediction_age_at_bridge_s", now - context.observed_at_s)
            if context.prediction_sequence != self.previous_prediction:
                self.previous_prediction = context.prediction_sequence
                self.sample("first_bridge_delivery_age_s", now - context.observed_at_s)
                if published_at is not None:
                    self.sample("publication_to_bridge_s", now - published_at)
                latency = getattr(state, "last_latency_s", None)
                if latency is not None:
                    self.sample("inference_latency_s", latency)
                queue_wait = getattr(state, "last_queue_wait_s", None)
                if queue_wait is not None:
                    self.sample("inference_queue_wait_s", queue_wait)
        if decision:
            self.sample("selected_q", decision[4])
            self.sample("selected_r", decision[5])

    def summary(self):
        stats = {}
        for name, values in self.samples.items():
            ordered = sorted(values)
            stats[name] = dict(n=len(ordered), p95=ordered[min(len(ordered)-1, int(.95*len(ordered)))],
                               max=ordered[-1])
        return dict(sampled_reasons=dict(self.reasons), sampled_policy_reasons=dict(self.policy_reasons),
                    windows_generated=self.generated,
                    windows_rejected=dict(self.windows_rejected), queue_replacements=self.replaced,
                    expired_windows=self.expired, confirmation_resets=self.resets,
                    confirmation_reset_reasons=dict(self.reset_reasons),
                    estimated_movement_s=self.movement_seconds, estimated_active_s=self.active_seconds,
                    estimated_fallback_s=self.fallback_seconds,
                    observed_span_s=0 if self.first_time is None else self.previous_time - self.first_time,
                    estimated_startup_s=self.startup_seconds, estimated_model_ready_s=self.ready_seconds,
                    ready_movement_s=self.ready_movement_seconds, ready_active_s=self.ready_active_seconds,
                    ready_fallback_s=self.ready_fallback_seconds,
                    steady_movement_s=self.steady_movement_seconds, steady_active_s=self.steady_active_seconds,
                    steady_fallback_s=self.steady_fallback_seconds, samples=stats)
