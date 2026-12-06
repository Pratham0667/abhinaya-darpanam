import cv2
import requests
import os
import time
from app.services.hand_detection import detect_hands

API_URL = "http://127.0.0.1:5000/api/practice/sessions"
SESSION_ID = "96defca5-ecf5-4f84-9a3d-c9f605035ec8"

token = os.environ.get("ABHINAYA_TOKEN")
if not token:
    raise RuntimeError("Authentication token is missing.")

headers = {"Authorization": f"Bearer {token}"}

camera = cv2.VideoCapture(0)

if not camera.isOpened():
    raise RuntimeError("Could not open webcam. Check camera permissions.")

print("\nWEBCAM TEST")
print("Perform the Alapadmam mudra.")
print("Press SPACE to capture and submit one attempt.")
print("Press Q to quit.\n")

last_message = "Show your hand to the camera"
captured = False

try:
    while True:
        success, frame = camera.read()

        if not success:
            print("Could not read webcam frame.")
            break

        frame = cv2.flip(frame, 1)
        landmarks = detect_hands(frame)

        if landmarks:
            last_message = "Hand detected - Press SPACE to submit"
            color = (0, 200, 0)
        else:
            last_message = "No hand detected - Show your hand"
            color = (0, 0, 255)

        cv2.putText(
            frame, last_message, (15, 35),
            cv2.FONT_HERSHEY_SIMPLEX, 0.65, color, 2
        )

        cv2.putText(
            frame, "SPACE: Submit | Q: Quit", (15, 70),
            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2
        )

        cv2.imshow("Abhinaya Darpanam - Webcam Test", frame)

        key = cv2.waitKey(1) & 0xFF

        if key == ord("q"):
            break

        if key == 32:
            if not landmarks:
                print("No hand detected. Try again.")
                continue

            payload = {"landmarks": landmarks}

            try:
                response = requests.post(
                    f"{API_URL}/{SESSION_ID}/recognitions",
                    json=payload,
                    headers=headers,
                    timeout=30
                )

                print("\nHTTP Status:", response.status_code)
                print("Backend response:")
                print(response.text)

                if response.ok:
                    print("\nRecognition submitted successfully.")
                else:
                    print("\nRecognition request failed.")

            except requests.RequestException as error:
                print("API request error:", error)

            print("\nYou can perform another attempt or press Q to quit.")

finally:
    camera.release()
    cv2.destroyAllWindows()
