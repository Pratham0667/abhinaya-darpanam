import csv
from collections import Counter
from pathlib import Path

split_dir = Path("dataset/splits")

for split_name in ["train", "validation", "test"]:
    file_path = split_dir / f"{split_name}.csv"

    with open(file_path, newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))

    filenames = [row["filename"] for row in rows]
    counts = Counter(filenames)

    duplicates = {
        filename: count
        for filename, count in counts.items()
        if count > 1
    }

    print(f"\n{split_name.upper()}")
    print("Total records:", len(rows))
    print("Duplicate filenames:", len(duplicates))

    if duplicates:
        print("Examples:", list(duplicates.items())[:5])