"""Opt-in bounded motion diagnostics. No file I/O occurs on the mouse hook."""
from collections import deque
import json
from pathlib import Path
from threading import Lock
from time import perf_counter_ns


class MotionTrace:
    def __init__(self, path, capacity=16384):
        self.path = Path(path)
        self._records = deque(maxlen=capacity)
        self._lock = Lock()
        self.total = 0
        self.record_wall_ns = 0
        self.record_lock_wait_ns = 0
        self.freeze_reason = None
        self.freeze_sequence = None

    def record(self, **fields):
        started = perf_counter_ns()
        with self._lock:
            if self.freeze_reason is not None:
                return
            acquired = perf_counter_ns()
            self._records.append(fields)
            self.total += 1
            self.record_lock_wait_ns += acquired - started
            self.record_wall_ns += perf_counter_ns() - started

    def freeze(self, reason, sequence):
        """Keep the incident and its preceding records until shutdown."""
        with self._lock:
            if self.freeze_reason is None:
                self.freeze_reason = reason
                self.freeze_sequence = sequence

    def dump(self):
        with self._lock:
            records, total = tuple(self._records), self.total
        with self.path.open("x", encoding="utf-8") as stream:
            stream.write(json.dumps({"type": "metadata", "total": total,
                                     "retained": len(records), "record_wall_ns": self.record_wall_ns,
                                     "record_lock_wait_ns": self.record_lock_wait_ns,
                                     "freeze_reason": self.freeze_reason,
                                     "freeze_sequence": self.freeze_sequence}) + "\n")
            for record in records:
                stream.write(json.dumps(record, allow_nan=False) + "\n")
