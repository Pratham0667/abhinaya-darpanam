
import csv
from collections import defaultdict
from statistics import mean

FILE_PATH = "dataset/analysis/final_test_predictions.csv"

correct_scores = []
incorrect_scores = []

with open(FILE_PATH, "r", newline="", encoding="utf-8") as file:
    reader = csv.DictReader(file)

    for row in reader:
        score = float(row["similarity_score"])
        is_correct = row["correct"].strip().lower() == "true"

        if is_correct:
            correct_scores.append(score)
        else:
            incorrect_scores.append(score)


def show_stats(name, scores):
    print(f"\n{name}")
    print("-" * 40)
    print("Count:", len(scores))
    print("Mean:", round(mean(scores), 6))
    print("Minimum:", round(min(scores), 6))
    print("Maximum:", round(max(scores), 6))


show_stats("CORRECT PREDICTIONS", correct_scores)
show_stats("INCORRECT PREDICTIONS", incorrect_scores)

print("\n========== SCORE OVERLAP ==========")

for threshold in [0.95, 0.96, 0.97, 0.98, 0.985, 0.99]:
    accepted_correct = sum(s >= threshold for s in correct_scores)
    accepted_incorrect = sum(s >= threshold for s in incorrect_scores)
    total_accepted = accepted_correct + accepted_incorrect

    accuracy = (
        accepted_correct / total_accepted * 100
        if total_accepted else 0
    )

    coverage = total_accepted / (
        len(correct_scores) + len(incorrect_scores)
    ) * 100

    print(
        f"Threshold: {threshold:.3f} | "
        f"Accepted: {total_accepted} | "
        f"Coverage: {coverage:.2f}% | "
        f"Accepted accuracy: {accuracy:.2f}% | "
        f"Wrong accepted: {accepted_incorrect}"
    )
