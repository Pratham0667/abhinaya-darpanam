
import csv
from pathlib import Path

from app.database.vector_store import search_similar_vectors


csv_path = Path("dataset/splits/train.csv")

# Read one real training sample
with csv_path.open("r", newline="", encoding="utf-8") as file:
    reader = csv.DictReader(file)
    sample = next(reader)

    expected_mudra = sample["mudra"]

    vector = [
        float(sample[f"feature_{i}"])
        for i in range(63)
    ]

print("Input mudra:", expected_mudra)
print("\nSearching Supabase reference vectors...\n")

results = search_similar_vectors(vector, limit=3)

if not results:
    print("No matching reference vectors found.")
else:
    for index, result in enumerate(results, start=1):
        print(f"Match {index}:")
        print("Mudra:", result["mudra_name"])
        print("Similarity:", round(result["similarity_score"], 4))
        print("Dataset split:", result["split"])
        print("-" * 30)
