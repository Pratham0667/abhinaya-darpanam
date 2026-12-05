
import cv2
import mediapipe as mp


def extract_landmarks(image):
    """
    Extract 21 hand landmarks (x, y, z) from an image.

    Args:
        image: OpenCV image in BGR format.

    Returns:
        A list of 21 [x, y, z] points if a hand is detected.
        None if no hand is detected.
    """

    if image is None:
        raise ValueError("Input image is empty or invalid.")

    rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

    with mp.solutions.hands.Hands(
        static_image_mode=True,
        max_num_hands=1,
        min_detection_confidence=0.5
    ) as hands:

        results = hands.process(rgb_image)

    if not results.multi_hand_landmarks:
        return None

    hand_landmarks = results.multi_hand_landmarks[0]

    landmarks = [
        [point.x, point.y, point.z]
        for point in hand_landmarks.landmark
    ]

    return landmarks
