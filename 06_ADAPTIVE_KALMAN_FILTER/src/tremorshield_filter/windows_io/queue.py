"""Bounded FIFO with move coalescing and transition-preserving overflow."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from threading import Condition
from time import perf_counter
from typing import Optional

from ..types import ValidationError
from .events import MouseIoEvent


@dataclass(frozen=True)
class QueueSnapshot:
    depth: int
    max_depth: int
    capacity: int
    overflow_count: int
    coalesced_move_count: int
    rejected_move_count: int
    rejected_transition_count: int


class BoundedMouseEventQueue:
    """Queue chronological events; adjacent moves may be replaced by latest.

    Button transitions are never silently discarded. If a queue containing no
    coalescible adjacent moves is full, ``put`` fails so the native hook can
    fail open and allow that event through to Windows. This is counted and the
    runtime enters bypass. Queue capacity is a hard event bound.
    """

    def __init__(self, capacity: int = 512) -> None:
        if isinstance(capacity, bool) or not isinstance(capacity, int) or capacity < 2:
            raise ValidationError("capacity must be an integer of at least 2.")
        self.capacity = capacity
        self._items: deque[tuple[MouseIoEvent, float]] = deque()
        self._condition = Condition()
        self._closed = False
        self._max_depth = 0
        self._overflow = 0
        self._coalesced = 0
        self._rejected_moves = 0
        self._rejected_transitions = 0

    def put(self, event: MouseIoEvent) -> bool:
        if not isinstance(event, MouseIoEvent):
            raise ValidationError("event must be MouseIoEvent.")
        now = perf_counter()
        with self._condition:
            if self._closed:
                return False
            if event.kind == "move" and self._items and self._items[-1][0].kind == "move":
                self._items[-1] = (event, now)
                self._coalesced += 1
                self._condition.notify()
                return True
            if len(self._items) >= self.capacity:
                self._compact_adjacent_moves()
            if len(self._items) >= self.capacity:
                self._overflow += 1
                if event.is_transition:
                    self._rejected_transitions += 1
                else:
                    self._rejected_moves += 1
                return False
            self._items.append((event, now))
            self._max_depth = max(self._max_depth, len(self._items))
            self._condition.notify()
            return True

    def _compact_adjacent_moves(self) -> None:
        if len(self._items) < 2:
            return
        compacted: deque[tuple[MouseIoEvent, float]] = deque()
        previous_was_move = False
        for item in self._items:
            is_move = item[0].kind == "move"
            if is_move and previous_was_move:
                compacted[-1] = item
                self._coalesced += 1
            else:
                compacted.append(item)
            previous_was_move = is_move
        self._items = compacted

    def get(self, timeout_s: Optional[float] = None) -> Optional[tuple[MouseIoEvent, float]]:
        with self._condition:
            if not self._items and not self._closed:
                self._condition.wait(timeout_s)
            if self._items:
                return self._items.popleft()
            return None

    def close(self) -> None:
        with self._condition:
            self._closed = True
            self._condition.notify_all()

    def snapshot(self) -> QueueSnapshot:
        with self._condition:
            return QueueSnapshot(
                len(self._items), self._max_depth, self.capacity,
                self._overflow, self._coalesced, self._rejected_moves, self._rejected_transitions,
            )
