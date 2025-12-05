"""Demo application for mp_handy gesture-controlled media."""

import cv2
import mp_handy as handy


ACTION_DISPLAY = {
    "volume_up": ("VOL UP", (0, 255, 255)),
    "volume_down": ("VOL DOWN", (0, 255, 255)),
    "pause": ("PAUSE", (0, 0, 255)),
    "play": ("PLAY", (0, 255, 0)),
    "next_track": ("NEXT >>>", (255, 165, 0)),
    "previous_track": ("<<< PREV", (255, 165, 0)),
}


def draw_overlay(frame, fingers: int, volume: int, movement: str, 
                 distance: float, action: str, transition: str) -> None:
    """Draw gesture information overlay on the frame."""
    cv2.putText(frame, f"Fingers: {fingers}", (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 255, 255), 2, cv2.LINE_AA)
    
    vol_color = (0, 255, 255) if action != "none" else (0, 255, 0)
    cv2.putText(frame, f"Volume: {volume}%", (10, 70),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, vol_color, 2, cv2.LINE_AA)
    
    move_text = f"Move: {movement}"
    if movement != "none":
        move_text += f" ({distance:.0f}px)"
    cv2.putText(frame, move_text, (10, 110),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2, cv2.LINE_AA)
    
    if action in ACTION_DISPLAY:
        text, color = ACTION_DISPLAY[action]
        cv2.putText(frame, text, (10, 150),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.0, color, 2, cv2.LINE_AA)
    
    if transition != "none":
        cv2.putText(frame, transition, (10, 190),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 0), 2, cv2.LINE_AA)


def main() -> None:
    cap = cv2.VideoCapture(0)
    detector = handy.capture_hand_detector(source=0)
    motion_detector = handy.MotionGestureDetector()
    palm_fist_detector = handy.PalmFistGestureDetector()
    media_controller = handy.MediaController(volume_fingers=3, track_fingers=2)

    if media_controller.is_available:
        print("Media controller initialized:")
        print("  - 3 fingers + swipe up/down = volume control")
        print("  - 2 fingers + swipe right = next track")
        print("  - 2 fingers + swipe left = previous track")
        print("  - Palm to fist = pause")
        print("  - Fist to palm = play")
    else:
        print("Media controller not available (install pycaw: pip install pycaw)")

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame = cv2.flip(frame, 1)
        hand = handy.detect_hand(frame, detector)

        if hand is not None:
            display_frame = hand.outline

            for fingertip in hand.fingertips:
                cv2.circle(display_frame, fingertip, 5, (0, 0, 255), -1)

            com = hand.get_center_of_mass()
            if com:
                cv2.circle(display_frame, com, 10, (255, 0, 0), -1)

            fingers_up = handy.count_raised_fingers(hand)
            movement, swipe_distance = motion_detector.update(hand)
            _, palm_fist_transition = palm_fist_detector.update(hand)
            
            media_action, current_volume = media_controller.process_gesture(
                fingers_up, movement, swipe_distance, palm_fist_transition
            )

            draw_overlay(display_frame, fingers_up, current_volume, movement,
                         swipe_distance, media_action, palm_fist_transition)

            if media_action != "none":
                print(f"Gesture: {fingers_up} fingers, {movement}, action: {media_action}")
        else:
            motion_detector.update(None)
            palm_fist_detector.update(None)
            display_frame = frame

        cv2.imshow("mp-handy", display_frame)

        if cv2.waitKey(5) == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
