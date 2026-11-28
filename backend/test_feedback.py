
import csv
import numpy as np

from app.services.feedback_generator import generate_feedback


# Load one actual Mrigasirsha sample from the training dataset.
dataset_path = "dataset/splits/validation.csv"

with open(dataset_path, "r", newline="", encoding="utf-8") as file:
    reader = csv.DictReader(file)

    sample = next(
        (row for row in reader if row["mudra"] == "Mrigasirsha"),
        None
    )

if sample is None:
    raise ValueError("Mrigasirsha sample not found in training dataset.")

# Extract the 63 landmark features.
features = [
    float(sample[f"feature_{i}"])
    for i in range(63)
]

landmarks = np.asarray(features).reshape(21, 3)

# Generate finger-wise feedback.
payload = {
    "mudra_name": "Mrigasirsha",
    "landmarks": landmarks.tolist()
}

result = generate_feedback(payload)

print("\n========== FINGER-WISE FEEDBACK TEST ==========")
print("Actual mudra:", sample["mudra"])
print("Feedback status:", result["status"])
print("Overall message:", result["message"])

if result["status"] == "success":
    print("\nFinger-wise results:")

    for finger, details in result["finger_feedback"].items():
        print(f"\n{finger.upper()}")
        print("Deviation:", details["deviation"])
        print("Status:", details["status"])
        print("Feedback:", details["message"])

print("\n===============================================")
