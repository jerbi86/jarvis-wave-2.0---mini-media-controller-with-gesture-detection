"""Media control module for Windows."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional
import sys


VK_VOLUME_UP = 0xAF
VK_VOLUME_DOWN = 0xAE
VK_MEDIA_PLAY_PAUSE = 0xB3
VK_MEDIA_NEXT_TRACK = 0xB0
VK_MEDIA_PREV_TRACK = 0xB1
VK_MEDIA_STOP = 0xB2
KEYEVENTF_KEYUP = 0x0002


def _send_key(vk_code: int) -> None:
    """Send a key press and release."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        user32 = ctypes.windll.user32
        user32.keybd_event(vk_code, 0, 0, 0)
        user32.keybd_event(vk_code, 0, KEYEVENTF_KEYUP, 0)
    except Exception:
        pass


@dataclass
class VolumeControlConfig:
    """Configuration for volume control."""

    pixels_per_percent: float = 15.0
    min_volume: float = 0.0
    max_volume: float = 1.0


class VolumeController:
    """Windows volume controller using pycaw."""

    def __init__(self, config: Optional[VolumeControlConfig] = None) -> None:
        self.config = config or VolumeControlConfig()
        self._available = False
        self._volume_interface = None
        self._init_platform()

    def _init_platform(self) -> None:
        if sys.platform != "win32":
            return

        try:
            from pycaw.pycaw import AudioUtilities

            speakers = AudioUtilities.GetSpeakers()

            if hasattr(speakers, 'EndpointVolume'):
                self._volume_interface = speakers.EndpointVolume
                self._available = True
            else:
                from ctypes import cast, POINTER
                from comtypes import CLSCTX_ALL
                from pycaw.pycaw import IAudioEndpointVolume

                interface = speakers.Activate(
                    IAudioEndpointVolume._iid_, CLSCTX_ALL, None
                )
                self._volume_interface = cast(interface, POINTER(IAudioEndpointVolume))
                self._available = True

        except ImportError:
            self._available = False
        except Exception:
            self._available = False

    @property
    def is_available(self) -> bool:
        return self._available

    def get_volume(self) -> float:
        if not self._available or self._volume_interface is None:
            return 0.0
        try:
            return self._volume_interface.GetMasterVolumeLevelScalar()
        except Exception:
            return 0.0

    def get_volume_percent(self) -> int:
        return int(round(self.get_volume() * 100))

    def volume_step_up(self) -> float:
        _send_key(VK_VOLUME_UP)
        return self.get_volume()

    def volume_step_down(self) -> float:
        _send_key(VK_VOLUME_DOWN)
        return self.get_volume()

    def adjust_volume_by_pixels(self, pixel_distance: float, direction: str) -> float:
        if not self._available:
            return 0.0

        percent_change = pixel_distance / self.config.pixels_per_percent
        steps = int(percent_change / 2)

        if steps < 1:
            return self.get_volume()

        step_fn = self.volume_step_up if direction == "swipe_up" else self.volume_step_down
        for _ in range(steps):
            step_fn()

        return self.get_volume()


class PlaybackController:
    """Media playback controller using keyboard simulation."""

    def __init__(self) -> None:
        self._available = sys.platform == "win32"

    @property
    def is_available(self) -> bool:
        return self._available

    def play_pause(self) -> None:
        _send_key(VK_MEDIA_PLAY_PAUSE)

    def play(self) -> None:
        self.play_pause()

    def pause(self) -> None:
        self.play_pause()

    def next_track(self) -> None:
        _send_key(VK_MEDIA_NEXT_TRACK)

    def previous_track(self) -> None:
        _send_key(VK_MEDIA_PREV_TRACK)

    def stop(self) -> None:
        _send_key(VK_MEDIA_STOP)


class MediaController:
    """High-level gesture-to-media-action controller."""

    def __init__(
        self,
        volume_config: Optional[VolumeControlConfig] = None,
        volume_fingers: int = 3,
        track_fingers: int = 2,
    ) -> None:
        self.volume_controller = VolumeController(volume_config)
        self.playback_controller = PlaybackController()
        self.volume_fingers = volume_fingers
        self.track_fingers = track_fingers
        self._last_action: str = "none"
        self._last_volume: int = 0

    def process_gesture(
        self,
        fingers_up: int,
        gesture: str,
        distance: float,
        palm_fist_transition: str = "none",
    ) -> tuple[str, int]:
        """Process gesture and return (action, volume_percent)."""
        action = "none"
        volume = self.volume_controller.get_volume_percent()

        if palm_fist_transition == "palm_to_fist":
            self.playback_controller.pause()
            action = "pause"
        elif palm_fist_transition == "fist_to_palm":
            self.playback_controller.play()
            action = "play"
        elif fingers_up == self.track_fingers:
            if gesture == "swipe_right":
                self.playback_controller.next_track()
                action = "next_track"
            elif gesture == "swipe_left":
                self.playback_controller.previous_track()
                action = "previous_track"
        elif fingers_up == self.volume_fingers:
            if gesture in ("swipe_up", "swipe_down"):
                self.volume_controller.adjust_volume_by_pixels(distance, gesture)
                volume = self.volume_controller.get_volume_percent()
                action = "volume_up" if gesture == "swipe_up" else "volume_down"

        self._last_action = action
        self._last_volume = volume
        return action, volume

    @property
    def last_action(self) -> str:
        return self._last_action

    @property
    def last_volume(self) -> int:
        return self._last_volume

    @property
    def is_available(self) -> bool:
        return self.volume_controller.is_available
