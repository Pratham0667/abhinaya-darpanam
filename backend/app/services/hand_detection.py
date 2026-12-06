
import atexit
from threading import Lock

import cv2
import mediapipe as mp


class HandDetector:
    """
    Persistent MediaPipe hand detector.

    Initializes MediaPipe once and reuses it for every frame.
    """

    def __init__(
        self,
        max_num_hands=2,
        min_detection_confidence=0.5,
        min_tracking_confidence=0.5
    ):
        self.hands = mp.solutions.hands.Hands(
            static_image_mode=True,
            max_num_hands=max_num_hands,
            model_complexity=1,
            min_detection_confidence=min_detection_confidence,
            min_tracking_confidence=min_tracking_confidence
        )
        self._lock = Lock()

    def detect(self, image):
        detected_hands = self.detect_multiple(image)
        return detected_hands[0]["landmarks"] if detected_hands else None

    def detect_multiple(self, image):
        if image is None:
            raise ValueError("Input image is empty.")

        if len(image.shape) != 3:
            raise ValueError("Invalid image format.")

        rgb_image = cv2.cvtColor(
            image,
            cv2.COLOR_BGR2RGB
        )

        rgb_image.flags.writeable = False

        with self._lock:
            results = self.hands.process(rgb_image)

        if not results.multi_hand_landmarks:
            return []

        detected_hands = []
        for index, hand in enumerate(results.multi_hand_landmarks):
            handedness = "unknown"
            if (
                results.multi_handedness
                and index < len(results.multi_handedness)
                and results.multi_handedness[index].classification
            ):
                handedness = results.multi_handedness[index].classification[0].label.lower()
            detected_hands.append({
                "handedness": handedness,
                "landmarks": [
                    [point.x, point.y, point.z]
                    for point in hand.landmark
                ],
            })

        return sorted(
            detected_hands,
            key=lambda hand: (hand["handedness"] != "left", hand["handedness"])
        )

    def close(self):
        self.hands.close()


# Create one persistent detector.
_default_detector = HandDetector()


def detect_hands(image):
    """
    Extract 21 landmarks using the persistent detector.
    """
    return _default_detector.detect(image)


def detect_multiple_hands(image):
    """Return up to two hands in stable handedness order."""
    return _default_detector.detect_multiple(image)


def close_default_detector():
    """
    Release the persistent MediaPipe detector.
    """
    _default_detector.close()


atexit.register(close_default_detector)
