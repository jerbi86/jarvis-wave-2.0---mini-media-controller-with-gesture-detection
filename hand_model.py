"""Hand data model."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Tuple, TYPE_CHECKING

if TYPE_CHECKING:
    import cv2

Point = Tuple[int, int]


@dataclass
class Hand:
    """Representation of a detected hand."""

    frame: "cv2.Mat"
    outline: "cv2.Mat"
    landmarks: List[Point]
    fingertips: List[Point]
    masked: Optional["cv2.Mat"] = None

    def get_center_of_mass(self) -> Optional[Point]:
        """Calculate the center of mass from landmarks."""
        if not self.landmarks:
            return None
        xs = [p[0] for p in self.landmarks]
        ys = [p[1] for p in self.landmarks]
        return int(sum(xs) / len(xs)), int(sum(ys) / len(ys))

