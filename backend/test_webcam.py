
import cv2
import mediapipe as mp
import time

from concurrent.futures import ThreadPoolExecutor

from app.services.hand_detection import (
    detect_hands,
    close_default_detector
)

from app.services.feedback_generator import generate_feedback


# ==========================================
# CONFIGURATION
# ==========================================

TARGET_MUDRA = "Katakamukha"

CAMERA_WIDTH = 640
CAMERA_HEIGHT = 480

FEEDBACK_INTERVAL = 1.0

cv2.setNumThreads(1)

# ==========================================
# BACKGROUND FEEDBACK WORKER
# ==========================================

executor = ThreadPoolExecutor(max_workers=1)

feedback_future = None
feedback = None

last_feedback_time = 0

def calculate_feedback(landmarks):
    return generate_feedback({
        "mudra_name": TARGET_MUDRA,
        "landmarks": landmarks
    })


# ==========================================
# CAMERA INITIALIZATION
# ==========================================

camera = cv2.VideoCapture(0)

camera.set(cv2.CAP_PROP_FRAME_WIDTH, CAMERA_WIDTH)
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA_HEIGHT)
camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)

if not camera.isOpened():
    executor.shutdown(wait=False)
    close_default_detector()
    raise RuntimeError("Could not access webcam.")

connections = mp.solutions.hands.HAND_CONNECTIONS

message = "Show your target mudra"

frame_count = 0
fps = 0
fps_start = time.monotonic()
fps_frames = 0

print("=" * 50)
print("ABHINAYA DARPANAM - LEARNING MODE")
print("Target:", TARGET_MUDRA)
print("Press Q to quit.")
print("=" * 50)


# ==========================================
# MAIN CAMERA LOOP
# ==========================================

try:

    while True:

        success, frame = camera.read()

        if not success:
            break

        frame_count += 1
        fps_frames += 1

        now = time.monotonic()

        # Update FPS once per second.
        elapsed = now - fps_start

        if elapsed >= 1.0:
            fps = fps_frames / elapsed
            fps_frames = 0
            fps_start = now

        # ==================================
        # HAND DETECTION
        # ==================================

        landmarks = detect_hands(frame)

        if landmarks:

            # ==================================
            # SUBMIT BACKGROUND FEEDBACK
            # ==================================

            if (
                feedback_future is None
                and now - last_feedback_time >= FEEDBACK_INTERVAL
            ):

                landmark_copy = [
                    point.copy() for point in landmarks
                ]

                feedback_future = executor.submit(
                    calculate_feedback,
                    landmark_copy
                )

                last_feedback_time = now

            # Check whether background feedback has finished.
            if (
                feedback_future is not None
                and feedback_future.done()
            ):

                try:
                    feedback = feedback_future.result()
                    message = feedback.get(
                        "message",
                        "Feedback calculated."
                    )

                    print("\n--- LEARNING FEEDBACK ---")
                    print("Target:", TARGET_MUDRA)

                    for finger, details in feedback.get(
                        "finger_feedback", {}
                    ).items():

                        print(
                            f"{finger.title()}: "
                            f"{details['status']} | "
                            f"Deviation: {details['deviation']} | "
                            f"Threshold: {details['threshold']}"
                        )

                    print(message)

                except Exception as error:
                    message = "Feedback calculation failed"
                    print("Feedback error:", error)

                finally:
                    feedback_future = None

        else:

            message = "No hand detected"
            feedback = None
            feedback_future = None

        # ==================================
        # MIRRORED DISPLAY
        # ==================================

        display = cv2.flip(frame, 1)

        if landmarks:

            height, width = display.shape[:2]

            points = [
                (int((1 - x) * width), int(y * height))
                for x, y, z in landmarks
            ]

            # Draw hand skeleton.
            for start, end in connections:

                cv2.line(
                    display,
                    points[start],
                    points[end],
                    (255, 200, 0),
                    2
                )

            # Draw landmarks.
            for point in points:

                cv2.circle(
                    display,
                    point,
                    5,
                    (0, 255, 0),
                    -1
                )

        # ==================================
        # DISPLAY INFORMATION
        # ==================================

        cv2.putText(
            display,
            f"Learning: {TARGET_MUDRA}",
            (15, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (255, 255, 255),
            2
        )

        cv2.putText(
            display,
            f"Camera FPS: {fps:.1f}",
            (15, 65),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 255, 255),
            2
        )

        cv2.putText(
            display,
            message[:65],
            (15, 100),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.45,
            (255, 255, 255),
            1
        )

        # ==================================
        # FINGER FEEDBACK
        # ==================================

        if feedback and feedback.get("finger_feedback"):

            for index, (finger, details) in enumerate(
                feedback["finger_feedback"].items()
            ):

                color = (
                    (0, 255, 0)
                    if details["status"] == "close"
                    else (0, 165, 255)
                )

                cv2.putText(
                    display,
                    f"{finger.title()}: {details['status']}",
                    (15, 140 + index * 28),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    color,
                    2
                )

        cv2.imshow(
            "Abhinaya Darpanam - Learning Mode",
            display
        )

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break


finally:

    camera.release()

    cv2.destroyAllWindows()

    executor.shutdown(wait=True)

    close_default_detector()

    print("\nLearning Mode stopped.")
