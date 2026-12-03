
import csv
import numpy as np

from app.services.mudra_recognition import recognize_from_landmarks

# Load one real sample from the training dataset.
file_path = "dataset/splits/train.csv"

with open(file_path, "r", newline="", encoding="utf-8") as file:
    reader = csv.DictReader(file)
    sample = next(reader)

# Extract the 63 landmark features.
features = [
    float(sample[f"feature_{i}"])
    for i in range(63)
]

# Convert the vector back into 21 landmarks.
landmarks = np.array(features).reshape(21, 3).tolist()

print("Actual mudra:", sample["mudra"])

# Run the complete recognition pipeline.
result = recognize_from_landmarks(landmarks)

print("\n========== RECOGNITION RESULT ==========")
print("Status:", result["status"])
print("Predicted mudra:", result.get("predicted_mudra"))
print("Similarity:", result.get("similarity_score"))
print("Message:", result["message"])

print("\n========== TOP MATCHES ==========")

for match in result.get("matches", []):
    print(
        match["mudra_name"],
        "Similarity:",
        round(match["similarity_score"], 6)
    )
