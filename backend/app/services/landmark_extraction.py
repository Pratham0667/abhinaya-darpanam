
from app.services.hand_detection import detect_hands


def extract_landmarks(image):
    """
    Extract 21 hand landmarks from an OpenCV BGR image.

    Returns:
        List of 21 [x, y, z] points.
        None if no hand is detected.
    """

    return detect_hands(image)
