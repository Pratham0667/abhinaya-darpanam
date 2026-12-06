
import csv
import sys
from pathlib import Path

import cv2
import mediapipe as mp

# Make the backend folder importable
BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.services.normalization import normalize_landmarks


# Original dataset location
SOURCE_DIR = Path(
    r"C:\Users\LENONO\OneDrive\Desktop\seeingpics\Bharatanatyam-Mudra-Dataset"
)

# Processed output location
OUTPUT_DIR = BACKEND_DIR / "dataset" / "processed_landmarks"
OUTPUT_FILE = OUTPUT_DIR / "landmarks.csv"


# Map original folder names to canonical mudra classes
FOLDER_LABELS = {
    "Alapadmam(1)": "Alapadmam",
    "Aralam(1)": "Aralam",
    "Ardhachandran(1)": "Ardhachandran",
    "Ardhapathaka(1)": "Ardhapathaka",
    "Bramaram(1)": "Bramaram",
    "Chandrakala(1)": "Chandrakala",
    "Chaturam(1)": "Chaturam",
    "Hamsapaksha(1)": "Hamsapaksha",
    "Hamsasyam(1)": "Hamsasyam",
    "Kangulam(1)": "Kangulam",
    "Kapith(1)": "Kapith",
    "kapitha_2": "Katakamukha",
    "Katakamukha_1": "Katakamukha",
    "Katakamukha_2": "Katakamukha",
    "Katrimukha(1)": "Katrimukha",
    "Mayura(1)": "Mayura",
    "Mrigasirsha(1)": "Mrigasirsha",
    "Mukulam(1)": "Mukulam",
    "Mushti(1)": "Mushti",
    "Padmakosha(1)": "Padmakosha",
    "Pathaka(1)": "Pathaka",
    "Sarpasirsha(1)": "Sarpasirsha",
    "Shanka(1)": "Samdamsha",
    "Shukatundam(1)": "Shukatundam",
    "Sikharam(1)": "Sikharam",
    "Simhamukham(1)": "Simhamukham",
    "Suchi(1)": "Suchi",
    "Tamarachudam(1)": "Tamarachudam",
    "Tripathaka(1)": "Tripathaka",
    "Trishulam(1)": "Trishulam",
}


IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp"}


def main():

    if not SOURCE_DIR.exists():
        raise FileNotFoundError(
            f"Dataset folder not found: {SOURCE_DIR}"
        )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Ignore hidden folders such as .git
    folders = [
        folder
        for folder in SOURCE_DIR.iterdir()
        if folder.is_dir() and not folder.name.startswith(".")
    ]

    # Check folder mappings
    unknown_folders = [
        folder.name
        for folder in folders
        if folder.name not in FOLDER_LABELS
    ]

    if unknown_folders:
        raise ValueError(
            f"Unmapped dataset folders: {unknown_folders}"
        )

    # CSV columns: 3 metadata columns + 63 features
    feature_columns = [
        f"feature_{i}" for i in range(63)
    ]

    columns = [
        "mudra",
        "source_folder",
        "filename",
        *feature_columns,
    ]

    # Processing counters
    total_images = 0
    processed_images = 0

    unreadable_images = 0
    no_hand_detected = 0
    normalization_errors = 0
    invalid_vectors = 0

    class_counts = {}

    mp_hands = mp.solutions.hands

    print("Starting dataset processing...")
    print(f"Source: {SOURCE_DIR}")
    print(f"Output: {OUTPUT_FILE}")
    print("-" * 50)

    # Initialize MediaPipe once
    with mp_hands.Hands(
        static_image_mode=True,
        max_num_hands=1,
        min_detection_confidence=0.5
    ) as hands:

        with OUTPUT_FILE.open(
            "w",
            newline="",
            encoding="utf-8"
        ) as csv_file:

            writer = csv.DictWriter(
                csv_file,
                fieldnames=columns
            )

            writer.writeheader()

            for folder in sorted(folders):

                mudra_label = FOLDER_LABELS[folder.name]

                images = sorted(
                    file
                    for file in folder.rglob("*")
                    if file.is_file()
                    and file.suffix.lower() in IMAGE_EXTENSIONS
                )

                folder_processed = 0

                print(
                    f"\nProcessing {folder.name}: "
                    f"{len(images)} images"
                )

                for image_path in images:

                    total_images += 1

                    # Step 1: Read image
                    image = cv2.imread(str(image_path))

                    if image is None:
                        unreadable_images += 1
                        continue

                    # Step 2: Convert BGR to RGB
                    rgb_image = cv2.cvtColor(
                        image,
                        cv2.COLOR_BGR2RGB
                    )

                    # Step 3: Detect hand
                    results = hands.process(rgb_image)

                    if not results.multi_hand_landmarks:
                        no_hand_detected += 1
                        continue

                    hand = results.multi_hand_landmarks[0]

                    # Step 4: Extract 21 landmarks
                    landmarks = [
                        [point.x, point.y, point.z]
                        for point in hand.landmark
                    ]

                    # Step 5: Normalize landmarks
                    try:
                        vector = normalize_landmarks(landmarks)

                    except (ValueError, TypeError):
                        normalization_errors += 1
                        continue

                    # Step 6: Validate feature vector
                    if len(vector) != 63:
                        invalid_vectors += 1
                        continue

                    # Step 7: Prepare CSV row
                    row = {
                        "mudra": mudra_label,
                        "source_folder": folder.name,
                        "filename": image_path.name,
                    }

                    for index, value in enumerate(vector):
                        row[f"feature_{index}"] = float(value)

                    writer.writerow(row)

                    processed_images += 1
                    folder_processed += 1

                class_counts[mudra_label] = (
                    class_counts.get(mudra_label, 0)
                    + folder_processed
                )

                print(
                    f"Successfully processed: {folder_processed}"
                )

    # Final processing report
    total_skipped = (
        unreadable_images
        + no_hand_detected
        + normalization_errors
        + invalid_vectors
    )

    print("\n" + "=" * 50)
    print("DATASET PROCESSING COMPLETED")
    print("=" * 50)

    print(f"Total images checked: {total_images}")
    print(f"Successfully processed: {processed_images}")
    print(f"Total skipped images: {total_skipped}")

    print("\nSkip breakdown:")
    print(f"Unreadable images: {unreadable_images}")
    print(f"No hand detected: {no_hand_detected}")
    print(f"Normalization errors: {normalization_errors}")
    print(f"Invalid vectors: {invalid_vectors}")

    print(f"\nUnique mudra classes: {len(class_counts)}")
    print(f"Output file: {OUTPUT_FILE}")

    print("\nImages processed per class:")

    for label, count in sorted(class_counts.items()):
        print(f"{label}: {count}")

    # Check accounting
    if total_images != processed_images + total_skipped:
        print("\nWARNING: Image count mismatch!")

    else:
        print("\nImage accounting: VERIFIED")


if __name__ == "__main__":
    main()
