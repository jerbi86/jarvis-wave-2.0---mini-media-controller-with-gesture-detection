"""Multi-frame voting for gesture stabilization."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Deque


@dataclass
class MultiFrameVoter:
    """Generic multi-frame voting for discrete gesture labels.

    Maintains a short history of labels and returns the most frequent
    non-"none" label to stabilize noisy frame-by-frame predictions.
    """

    window_size: int = 9

    def __post_init__(self) -> None:
        self._history: Deque[str] = deque(maxlen=self.window_size)

    def update(self, label: str) -> str:
        """Add a new label and return the voted label."""
        self._history.append(label)
        if not self._history:
            return "none"

        counts = {}
        for lbl in self._history:
            if lbl == "none":
                continue
            counts[lbl] = counts.get(lbl, 0) + 1

        if not counts:
            return "none"

        return max(counts.items(), key=lambda kv: kv[1])[0]

    def clear(self) -> None:
        """Clear the voting history."""
        self._history.clear()
