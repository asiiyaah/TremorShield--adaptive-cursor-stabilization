"""Opt-in raw-event feature pipeline. No model loading or cursor output.

A caller must supply a physical rectangle corresponding to a known browser-like
viewport. Global desktop geometry alone is not evidence of training parity.
"""
from __future__ import annotations

from collections import deque
from collections import Counter
from dataclasses import dataclass
from importlib import import_module
import math
from pathlib import Path
from queue import Empty, Full, Queue
import sys
from threading import Event, Lock, Thread

from .ml_contract import FEATURE_COLUMNS_V1, FeatureVector

# Source-tree integration. Frozen distribution needs an explicit packaging plan.
_root = Path(sys._MEIPASS) if getattr(sys, "frozen", False) else Path(__file__).resolve().parents[4]
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))
_features = import_module("05_ML_MODELS.common.feature_extraction")
_windows = import_module("05_ML_MODELS.common.windowing")
_kinematics = import_module("03_SYNTHETIC_TREMOR_GENERATION.src.features")
_schema = _features._canonical_schema()
if _schema.feature_schema_version != "1.0.0" or _schema.feature_columns != FEATURE_COLUMNS_V1:
    raise RuntimeError("Desktop and ML feature contracts do not match.")


@dataclass(frozen=True)
class ViewportFrame:
    """Physical screen rectangle mapped to one known CSS viewport.

    The provider must establish the rectangle and DPI mapping. A mixed-DPI
    virtual desktop cannot be assumed to be a single browser viewport.
    """
    left: int
    top: int
    width_px: int
    height_px: int
    width_css: float
    height_css: float

    def __post_init__(self):
        if any(isinstance(v, bool) or not isinstance(v, int)
               for v in (self.left, self.top, self.width_px, self.height_px)):
            raise ValueError("Physical bounds must be integer pixels.")
        if self.width_px < 2 or self.height_px < 2:
            raise ValueError("Viewport dimensions must be positive.")
        if any(isinstance(v, bool) or not isinstance(v, (int, float))
               or not math.isfinite(v) or v <= 0
               for v in (self.width_css, self.height_css)):
            raise ValueError("CSS dimensions must be finite and positive.")

    def normalize(self, x: int, y: int) -> tuple[float, float]:
        if not (self.left <= x < self.left + self.width_px
                and self.top <= y < self.top + self.height_px):
            raise ValueError("Point outside the supplied viewport.")
        return (x - self.left) / self.width_px, (y - self.top) / self.height_px


@dataclass(frozen=True)
class LiveWindow:
    vector: FeatureVector
    start_s: float
    end_s: float


class LiveFeatureBuffer:
    """Single-worker causal buffer. Emits only closed, full-width windows.

    The browser adds a double_click record only during its double_click task.
    Its heuristic can be explicitly enabled for experiments. This is not an
    approved task-independent replacement for the training event vocabulary.
    """
    def __init__(self, frame: ViewportFrame, *, browser_double_click: bool,
                 max_events: int = 8192, metrics=None):
        if not isinstance(frame, ViewportFrame) or not isinstance(browser_double_click, bool):
            raise TypeError("Explicit viewport and double-click policy required.")
        if max_events < 16:
            raise ValueError("max_events must be at least 16.")
        self.frame = frame
        self.browser_double_click = browser_double_click
        self.max_events = max_events
        self.rejected_windows = 0
        self.rejection_reasons = Counter()
        self.last_rejection_reason = None
        self.metrics = metrics
        self.reset()

    def reject(self, reason, amount=1):
        self.rejected_windows += amount
        self.rejection_reasons[reason] += amount
        self.last_rejection_reason = reason
        if self.metrics: self.metrics.count("window_rejected_" + reason, amount)

    def discard_event(self, reason):
        if self.metrics: self.metrics.count("event_discarded_" + reason)

    def reset(self):
        self.epoch = getattr(self, "epoch", 0) + 1
        self.rows = deque()
        self.predecessors = deque(maxlen=2)
        self.old_buttons = {}
        self.origin = None
        self.last_time = None
        self.last_sequence = None
        self.last_press = None
        self.window_index = 0
        self.row_id = 0

    def _trim(self, now):
        # Preserve the two previous positions for velocity/acceleration and
        # direction, plus the most recent press and release for button history.
        cutoff = now - 1.0
        while self.rows and self.rows[0]["elapsed_sec"] < cutoff:
            row = self.rows.popleft()
            self.predecessors.append(row)
            if row["event"] in ("press", "release"):
                self.old_buttons[row["event"]] = row

    def push(self, event) -> tuple[LiveWindow, ...]:
        if event.injected:
            self.discard_event("injected")
            return ()
        t = event.timestamp_s
        if (self.last_time is not None and t <= self.last_time) or (
                self.last_sequence is not None and event.sequence <= self.last_sequence):
            self.reset()
            self.discard_event("invalid_timing_or_sequence")
            return ()
        if len(event.buttons) > 1:
            self.reset()
            self.discard_event("multiple_buttons")
            return ()  # The training schema has only one generic held bit.
        try:
            x, y = self.frame.normalize(event.x_px, event.y_px)
        except ValueError:
            self.reset()
            self.discard_event("outside_viewport")
            if self.metrics:
                f = self.frame
                dx = max(f.left - event.x_px, 0, event.x_px - (f.left + f.width_px - 1))
                dy = max(f.top - event.y_px, 0, event.y_px - (f.top + f.height_px - 1))
                edge = ("left" if event.x_px < f.left else "right" if event.x_px >= f.left + f.width_px
                        else "top" if event.y_px < f.top else "bottom")
                self.metrics.count("outside_edge_" + edge)
                self.metrics.sample("outside_distance_px", max(dx, dy))
            return ()
        if event.kind not in ("move", "left_down", "left_up", "right_down",
                              "right_up", "middle_down", "middle_up"):
            self.reset()
            self.discard_event("unsupported_kind")
            return ()
        if self.origin is None and event.buttons and not event.kind.endswith("_down"):
            self.discard_event("missing_press_history")
            return ()  # Cannot reconstruct a press that preceded capture.
        if self.origin is None:
            self.origin = t
        self.last_time, self.last_sequence = t, event.sequence
        elapsed = t - self.origin
        self._trim(elapsed)
        if len(self.rows) >= self.max_events:
            # Never silently coalesce events used by count and derivative features.
            self.reset()
            self.discard_event("buffer_capacity")
            return ()
        kind = ("move" if event.kind == "move" else
                "press" if event.kind.endswith("_down") else "release")
        self._append(elapsed, x, y, kind)
        if kind == "press":
            if self.browser_double_click and self.last_press is not None:
                pt, px, py = self.last_press
                distance_css = math.hypot((x - px) * self.frame.width_css,
                                          (y - py) * self.frame.height_css)
                if t - pt < 0.4 and distance_css < 15:
                    self._append(elapsed, x, y, "double_click")
            self.last_press = (t, x, y)
        return self._closed_windows(elapsed)

    def _append(self, elapsed, x, y, kind):
        self.row_id += 1
        self.rows.append(dict(elapsed_sec=elapsed, observed_x=x, observed_y=y,
                              event=kind, row_id=self.row_id))

    def _closed_windows(self, elapsed):
        import numpy as np
        import pandas as pd

        width, stride = _windows.WINDOW_SIZE_SEC, _windows.STRIDE_SEC
        # Advance on actual events only. A quiet pointer creates no fake samples.
        if self.window_index * stride + width > elapsed:
            return ()
        seeds = {r["row_id"]: r for r in self.old_buttons.values()}
        seeds.update({r["row_id"]: r for r in self.predecessors})
        seeds.update({r["row_id"]: r for r in self.rows})
        frame = pd.DataFrame([seeds[k] for k in sorted(seeds)])
        frame["dt"] = frame["elapsed_sec"].diff()
        # Use the same kinematic derivation as the synthetic training pipeline.
        frame = _kinematics.recalculate_features(frame)
        frame = _windows.add_button_state_features(frame)
        times = frame["elapsed_sec"].to_numpy(dtype=float)
        arrays = _windows._prepare_feature_arrays(frame)
        result = []
        # Skip obsolete windows after a long idle gap without unbounded work.
        earliest = self.rows[0]["elapsed_sec"]
        next_index = max(self.window_index, int(max(0, (earliest - width) / stride)))
        if next_index > self.window_index:
            self.reject("incomplete_history", next_index - self.window_index)
        self.window_index = next_index
        while self.window_index * stride + width <= elapsed:
            start = self.window_index * stride
            end = start + width
            self.window_index += 1
            lo, hi = np.searchsorted(times, [start, end], side="left")
            if hi - lo < _windows.MIN_EVENTS:
                self.reject("insufficient_events")
                continue
            if times[hi - 1] - times[lo] < _windows.MIN_WINDOW_DURATION_SEC:
                self.reject("insufficient_duration")
                continue
            try:
                window = _features.extract_prepared_feature_window(
                    arrays, int(lo), int(hi), window_start_sec=start,
                    window_end_sec=end, coordinate_unit="viewport_fraction")
                vector = FeatureVector(window.feature_schema_version, self.origin + end,
                                       tuple(float(v) for v in window.values))
            except (ValueError, ArithmeticError):
                self.reject("invalid_features")
                continue
            if not any(math.isfinite(v) for v in vector.values):
                self.reject("all_features_missing")
                continue
            result.append(LiveWindow(vector, self.origin + start, self.origin + end))
        return tuple(result)


class LiveFeatureWorker:
    """Bounded nonblocking raw-event sink with separate extraction thread.

    Start and stop explicitly. Queue overflow marks a discontinuity so no
    window spans lost events. Consumers drain the latest-vector queue.
    """
    def __init__(self, buffer: LiveFeatureBuffer, *, capacity=1024):
        if capacity < 1:
            raise ValueError("capacity must be positive")
        self.buffer = buffer
        self._input = Queue(maxsize=capacity)
        self._output = Queue(maxsize=1)
        self._stop = Event()
        self._thread = None
        self._generation = 0
        self._generation_lock = Lock()
        self.dropped_events = 0
        self.generated_windows = 0
        self.metrics = buffer.metrics
        self.error = None
        self.dropped_events = 0
        self.last_window_end_s = None

    def start(self):
        if self._thread is not None and self._thread.is_alive():
            raise RuntimeError("Worker already running.")
        self.buffer.reset()
        self._stop.clear()
        self.error = None
        self.generated_windows = 0
        self.last_window_end_s = None
        self.dropped_events = 0
        self._input = Queue(maxsize=self._input.maxsize)
        self._output = Queue(maxsize=1)
        self.discontinuity()
        self._thread = Thread(target=self._run, name="TremorShieldFeatures", daemon=True)
        self._thread.start()

    @property
    def alive(self):
        return self._thread is not None and self._thread.is_alive()

    def discontinuity(self):
        with self._generation_lock:
            self._generation += 1

    def _current_generation(self):
        with self._generation_lock:
            return self._generation

    def offer(self, event):
        if event.injected or self._stop.is_set() or self._thread is None:
            return
        with self._generation_lock:
            try:
                self._input.put_nowait((self._generation, event))
                if self.metrics: self.metrics.peak("raw_queue_peak", self._input.qsize())
            except Full:
                self.dropped_events += 1
                if self.metrics: self.metrics.count("raw_events_dropped")
                self._generation += 1

    def latest(self):
        if self._stop.is_set():
            return None
        try:
            generation, window = self._output.get_nowait()
            return window if generation == self._current_generation() else None
        except Empty:
            return None

    def stop(self, timeout_s=2.0):
        self._stop.set()
        self.discontinuity()
        if self._thread is not None:
            self._thread.join(timeout_s)
            if self._thread.is_alive():
                return False
        self.buffer.reset()
        return True

    def _run(self):
        generation = None
        try:
            while not self._stop.is_set():
                try:
                    current, event = self._input.get(timeout=0.05)
                except Empty:
                    continue
                if current != generation:
                    self.buffer.reset()
                    generation = current
                    try:
                        self._output.get_nowait()
                    except Empty:
                        pass
                epoch = self.buffer.epoch
                windows = self.buffer.push(event)
                if self.buffer.epoch != epoch:
                    try:
                        self._output.get_nowait()
                    except Empty:
                        pass
                for window in windows:
                    if current != self._current_generation():
                        break
                    self.generated_windows += 1
                    self.last_window_end_s = window.end_s
                    if self.metrics: self.metrics.count("feature_windows_generated")
                    try:
                        self._output.put_nowait((current, window))
                    except Full:
                        if self.metrics: self.metrics.count("feature_windows_replaced")
                        try:
                            self._output.get_nowait()
                        except Empty:
                            pass
                        self._output.put_nowait((current, window))
        except Exception as exc:
            self.error = f"{type(exc).__name__}: {exc}"
            self._stop.set()
        finally:
            self.buffer.reset()
