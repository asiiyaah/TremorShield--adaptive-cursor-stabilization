"""Small bounded statistics for opt-in inference diagnostics."""
from collections import Counter, deque
from contextlib import contextmanager
from threading import Lock
from time import perf_counter


class InferenceMetrics:
    def __init__(self):
        self.lock = Lock()
        self.counts = Counter()
        self.stages = {}
        self.active_stages = set()
        self.samples = {}
        self.started = perf_counter()
        self.activity = None

    def set_activity(self, start, duration):
        with self.lock:
            self.activity = (start, duration)

    def activity_at(self, timestamp):
        with self.lock:
            activity = self.activity
        if activity is None or not activity[0] <= timestamp < sum(activity):
            return "unguided"
        index = min(3, int(4 * (timestamp - activity[0]) / activity[1]))
        return ("navigation", "clicking", "dragging", "idle")[index]

    def count(self, name, amount=1):
        with self.lock:
            self.counts[name] += amount

    def peak(self, name, value):
        with self.lock:
            self.counts[name] = max(self.counts[name], value)

    def sample(self, name, value):
        with self.lock:
            self.samples.setdefault(name, deque(maxlen=4096)).append(value)

    @contextmanager
    def stage(self, name):
        start = perf_counter()
        with self.lock:
            self.active_stages.add(name)
        try:
            yield
        finally:
            with self.lock:
                self.stages[name] = (start - self.started, perf_counter() - start)
                self.active_stages.discard(name)

    def snapshot(self):
        with self.lock:
            samples = {k: tuple(v) for k, v in self.samples.items()}
            counts, stages = dict(self.counts), dict(self.stages)
            active = sorted(self.active_stages)
        stats = {}
        for key, values in samples.items():
            ordered = sorted(values)
            stats[key] = dict(n=len(values), mean=sum(values)/len(values),
                              p95=ordered[min(len(values)-1, int(len(values)*.95))], max=ordered[-1])
        pixels = {k: stats.pop(k) for k in tuple(stats) if k.endswith("_px")}
        return dict(counts=counts, stages=stages, active_stages=active, seconds=stats, pixels=pixels)
