"""Hand detection using MediaPipe."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, TYPE_CHECKING

import cv2
import mediapipe as mp

from hand_model import Hand, Point

if TYPE_CHECKING:
    pass


@dataclass
class HandDetectorConfig:
    """Configuration for hand detection."""

    max_num_hands: int = 1
    min_detection_confidence: float = 0.5
    min_tracking_confidence: float = 0.5


class HandDetector:
    """MediaPipe-based hand detector."""

    FINGERTIP_INDICES = [4, 8, 12, 16, 20]

    def __init__(self, config: Optional[HandDetectorConfig] = None) -> None:
        self.config = config or HandDetectorConfig()
        self._mp_hands = mp.solutions.hands
        self._hands = self._mp_hands.Hands(
            max_num_hands=self.config.max_num_hands,
            min_detection_confidence=self.config.min_detection_confidence,
            min_tracking_confidence=self.config.min_tracking_confidence,
        )
        self._mp_drawing = mp.solutions.drawing_utils

    def process(self, frame_bgr: "cv2.Mat") -> Optional[Hand]:
        """Process a frame and return detected Hand or None."""
        image_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        image_rgb.flags.writeable = False
        result = self._hands.process(image_rgb)

        if not result.multi_hand_landmarks:
            return None

        h, w, _ = frame_bgr.shape
        mp_landmarks = result.multi_hand_landmarks[0]

        landmarks_px = self._convert_landmarks(mp_landmarks, w, h)
        outline = self._draw_outline(frame_bgr, mp_landmarks)
        fingertips = [landmarks_px[i] for i in self.FINGERTIP_INDICES]
        masked = self._create_mask(frame_bgr, landmarks_px)

        return Hand(
            frame=frame_bgr,
            outline=outline,
            landmarks=landmarks_px,
            fingertips=fingertips,
            masked=masked,
        )

    def _convert_landmarks(self, mp_landmarks, w: int, h: int) -> List[Point]:
        """Convert MediaPipe landmarks to pixel coordinates."""
        return [(int(lm.x * w), int(lm.y * h)) for lm in mp_landmarks.landmark]

    def _draw_outline(self, frame: "cv2.Mat", mp_landmarks) -> "cv2.Mat":
        """Draw hand landmarks on a copy of the frame."""
        outline = frame.copy()
        self._mp_drawing.draw_landmarks(
            outline,
            mp_landmarks,
            self._mp_hands.HAND_CONNECTIONS,
            self._mp_drawing.DrawingSpec(color=(0, 255, 0), thickness=2, circle_radius=2),
            self._mp_drawing.DrawingSpec(color=(255, 0, 0), thickness=2, circle_radius=2),
        )
        return outline

    @staticmethod
    def _create_mask(frame: "cv2.Mat", landmarks: List[Point]) -> "cv2.Mat":
        """Create a masked image showing only the hand region."""
        mask = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        mask[:] = 0
        xs = [p[0] for p in landmarks]
        ys = [p[1] for p in landmarks]
        cv2.rectangle(mask, (min(xs), min(ys)), (max(xs), max(ys)), 255, -1)
        return cv2.bitwise_and(frame, frame, mask=mask)


def count_raised_fingers(hand: Hand) -> int:
    """Count the number of raised fingers on a hand."""
    landmarks = hand.landmarks
    if len(landmarks) < 21:
        return 0

    def is_raised(tip_idx: int, pip_idx: int) -> bool:
        return landmarks[tip_idx][1] < landmarks[pip_idx][1]

    count = 0

    wrist_x = landmarks[0][0]
    thumb_tip_x = landmarks[4][0]
    thumb_ip_x = landmarks[3][0]
    if abs(thumb_tip_x - wrist_x) > abs(thumb_ip_x - wrist_x):
        count += 1

    if is_raised(8, 6):
        count += 1
    if is_raised(12, 10):
        count += 1
    if is_raised(16, 14):
        count += 1
    if is_raised(20, 18):
        count += 1

    return count


def detect_hand(frame: "cv2.Mat", detector: HandDetector) -> Optional[Hand]:
    """Convenience function to detect a hand in a frame."""
    return detector.process(frame)


def capture_hand_detector(source: int = 0) -> HandDetector:
    """Create and return a configured HandDetector."""
    _ = source
    return HandDetector()
