"""Motion gesture detection (swipes)."""

from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass
from typing import Deque, Optional, Tuple, TYPE_CHECKING

from .voter import MultiFrameVoter

if TYPE_CHECKING:
    from hand_model import Hand, Point


@dataclass
class MotionGestureConfig:
    """Configuration for motion gesture detection."""

    distance_threshold: int = 50
    history_size: int = 8
    vertical_only: bool = False
    horizontal_tolerance: float = 0.7


class MotionGestureDetector:
    """Detect swipe gestures from hand center trajectory."""

    def __init__(self, config: Optional[MotionGestureConfig] = None) -> None:
        self.config = config or MotionGestureConfig()
        self._history: Deque[Tuple[int, int]] = deque(maxlen=self.config.history_size)
        self._last_gesture: str = "none"
        self._last_distance: float = 0.0
        self._last_dx: int = 0
        self._last_dy: int = 0
        self._voter = MultiFrameVoter(window_size=15)

    def update(self, hand: Optional["Hand"]) -> Tuple[str, float]:
        """Update with current hand position and return (gesture, distance)."""
        if hand is None:
            self._reset()
            return self._last_gesture, self._last_distance

        center = hand.get_center_of_mass()
        if center is None:
            self._last_gesture = "none"
            self._last_distance = 0.0
            return self._last_gesture, self._last_distance

        self._history.append(center)

        if len(self._history) < 2:
            self._last_gesture = "none"
            self._last_distance = 0.0
            return self._last_gesture, self._last_distance

        x_start, y_start = self._history[0]
        x_end, y_end = self._history[-1]
        dx = x_end - x_start
        dy = y_end - y_start
        self._last_dx = dx
        self._last_dy = dy

        distance = math.sqrt(dx * dx + dy * dy)
        gesture = self._classify_gesture(dx, dy)

        voted = self._voter.update(gesture)
        self._last_gesture = voted
        self._last_distance = distance if voted in ("swipe_up", "swipe_down") else 0.0

        return voted, self._last_distance

    def _classify_gesture(self, dx: int, dy: int) -> str:
        """Classify the gesture based on displacement."""
        abs_dx, abs_dy = abs(dx), abs(dy)
        threshold = self.config.distance_threshold

        if self.config.vertical_only:
            if abs_dy > threshold:
                return "swipe_down" if dy > 0 else "swipe_up"
            return "none"

        tolerance = self.config.horizontal_tolerance

        if abs_dx > threshold:
            if abs_dy <= abs_dx * tolerance:
                return "swipe_right" if dx > 0 else "swipe_left"
            elif abs_dy > abs_dx:
                return "swipe_down" if dy > 0 else "swipe_up"
        elif abs_dy > threshold:
            return "swipe_down" if dy > 0 else "swipe_up"

        return "none"

    def _reset(self) -> None:
        """Reset detector state."""
        self._history.clear()
        self._last_gesture = "none"
        self._last_distance = 0.0
        self._last_dx = 0
        self._last_dy = 0

    @property
    def last_gesture(self) -> str:
        return self._last_gesture

    @property
    def last_distance(self) -> float:
        return self._last_distance

    @property
    def last_displacement(self) -> Tuple[int, int]:
        return self._last_dx, self._last_dy
