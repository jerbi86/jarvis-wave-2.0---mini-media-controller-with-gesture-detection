"""Palm-to-fist and fist-to-palm gesture detection."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Deque, Optional, Tuple, TYPE_CHECKING

if TYPE_CHECKING:
    from hand_model import Hand


@dataclass
class PalmFistConfig:
    """Configuration for palm/fist transition detection."""

    window_size: int = 12
    min_endpoint_frames: int = 3
    max_middle_frames: int = 4
    cooldown_frames: int = 15


class PalmFistGestureDetector:
    """Detect quick palm-to-fist and fist-to-palm transitions."""

    def __init__(self, config: Optional[PalmFistConfig] = None) -> None:
        self.config = config or PalmFistConfig()
        self._history: Deque[int] = deque(maxlen=self.config.window_size)
        self._cooldown: int = 0

    def update(self, hand: Optional["Hand"]) -> Tuple[str, str]:
        """Update and return (current_state, transition)."""
        if hand is None or not hand.landmarks:
            self._history.clear()
            self._cooldown = 0
            return "none", "none"

        from detector import count_raised_fingers
        fingers_up = count_raised_fingers(hand)
        self._history.append(fingers_up)

        if self._cooldown > 0:
            self._cooldown -= 1

        current_state = self._get_current_state()
        transition = "none"

        if self._cooldown == 0 and len(self._history) >= self.config.window_size:
            transition = self._detect_transition()
            if transition != "none":
                self._cooldown = self.config.cooldown_frames

        return current_state, transition

    def _get_current_state(self) -> str:
        """Determine current state from recent frames."""
        if len(self._history) < 2:
            return "none"

        recent = list(self._history)[-3:]
        palm_count = sum(1 for f in recent if f == 5)
        fist_count = sum(1 for f in recent if f == 0)

        if palm_count >= 2:
            return "palm"
        elif fist_count >= 2:
            return "fist"
        return "none"

    def _detect_transition(self) -> str:
        """Detect a quick 5↔0 transition pattern."""
        history = list(self._history)
        cfg = self.config

        leading_5 = self._count_leading(history, 5)
        leading_0 = self._count_leading(history, 0)
        trailing_5 = self._count_leading(list(reversed(history)), 5)
        trailing_0 = self._count_leading(list(reversed(history)), 0)
        middle_count = sum(1 for f in history if 1 <= f <= 4)

        if (leading_5 >= cfg.min_endpoint_frames and
            trailing_0 >= cfg.min_endpoint_frames and
            middle_count <= cfg.max_middle_frames):
            return "palm_to_fist"

        if (leading_0 >= cfg.min_endpoint_frames and
            trailing_5 >= cfg.min_endpoint_frames and
            middle_count <= cfg.max_middle_frames):
            return "fist_to_palm"

        return "none"

    @staticmethod
    def _count_leading(history: list, target: int) -> int:
        """Count leading frames matching target value."""
        count = 0
        for f in history:
            if f == target:
                count += 1
            elif f == (0 if target == 5 else 5):
                break
            elif count == 0:
                continue
            else:
                break
        return count

    @property
    def last_state(self) -> str:
        return self._get_current_state()
