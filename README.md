# JARVISWAVE 2.0

MediaPipe-based hand gesture recognition library with gesture-controlled media playback.

## Features

- **Hand Detection**: Real-time hand tracking using MediaPipe Hands
- **Gesture Recognition**: Finger counting, swipe detection, palm/fist transitions
- **Media Control**: Volume, play/pause, next/previous track via gestures
- **Windows Volume OSD**: Native volume overlay display

## Installation

```bash
pip install -r requirements.txt
```

## Quick Start

```bash
python demo.py
```

## Gesture Controls

| Gesture | Action |
|---------|--------|
| 3 fingers + swipe up | Volume up |
| 3 fingers + swipe down | Volume down |
| 2 fingers + swipe right | Next track |
| 2 fingers + swipe left | Previous track |
| Palm to fist | Pause |
| Fist to palm | Play |

## Architecture

```
JarvisWave-2.0/
├── mp_handy.py          # Library exports
├── demo.py              # Demo application
├── hand_model.py        # Hand dataclass
├── detector.py          # HandDetector and detection helpers
├── gestures/            # Gesture detection modules
│   ├── __init__.py      # Gesture exports
│   ├── voter.py         # Multi-frame gesture voting
│   ├── motion.py        # Swipe detection
│   └── palm_fist.py     # Palm/fist transitions
└── media/               # Media control modules
    └── __init__.py      # Volume and playback controllers
```

## Usage Example

```python
import cv2
import mp_handy as handy

cap = cv2.VideoCapture(0)
detector = handy.capture_hand_detector(source=0)
motion_detector = handy.MotionGestureDetector()
media_controller = handy.MediaController()

while True:
    ret, frame = cap.read()
    if not ret:
        break

    hand = handy.detect_hand(frame, detector)
    if hand:
        fingers = handy.count_raised_fingers(hand)
        movement, distance = motion_detector.update(hand)
        action, volume = media_controller.process_gesture(
            fingers, movement, distance, "none"
        )
        cv2.imshow("Demo", hand.outline)
    else:
        motion_detector.update(None)
        cv2.imshow("Demo", frame)

    if cv2.waitKey(5) == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()
```
