import csv
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

from app.services.mudra_recognition import CONFIDENCE_THRESHOLD


BASE_DIR = Path(__file__).resolve().parent
SPLIT_DIR = BASE_DIR / "dataset" / "splits"
OUTPUT_DIR = BASE_DIR / "dataset" / "analysis"
FEATURE_COLUMNS = [f"feature_{index}" for index in range(63)]
UNCERTAIN_LABEL = "UNCERTAIN"


def load_split(path):
    labels = []
    vectors = []
    metadata = []

    with path.open("r", newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        required_columns = {
            "mudra",
            "source_folder",
            "filename",
            *FEATURE_COLUMNS,
        }
        if not required_columns.issubset(reader.fieldnames or []):
            raise ValueError(f"Unexpected columns in dataset split: {path}")

        for row in reader:
            vector = np.array(
                [float(row[column]) for column in FEATURE_COLUMNS],
                dtype=np.float64,
            )
            if not np.isfinite(vector).all():
                raise ValueError(f"Invalid feature vector in {path}")
            labels.append(row["mudra"])
            vectors.append(vector)
            metadata.append({
                "source_folder": row["source_folder"],
                "filename": row["filename"],
            })

    if not vectors:
        raise ValueError(f"Dataset split is empty: {path}")

    return labels, np.asarray(vectors), metadata


def classify_threshold(score, threshold=CONFIDENCE_THRESHOLD):
    return score >= threshold


def main():
    train_labels, train_vectors, _ = load_split(SPLIT_DIR / "train.csv")
    validation_labels, validation_vectors, metadata = load_split(
        SPLIT_DIR / "validation.csv"
    )
    train_classes = set(train_labels)
    validation_classes = set(validation_labels)
    if validation_classes - train_classes:
        missing = sorted(validation_classes - train_classes)
        raise ValueError(f"Validation classes have no training references: {missing}")

    class_reference_counts = Counter(train_labels)
    class_validation_counts = Counter(validation_labels)
    labels = sorted(validation_classes)
    class_reference_indexes = {
        label: np.flatnonzero(np.asarray(train_labels) == label)
        for label in labels
    }
    predictions = []
    top_three_correct = 0

    for start in range(0, len(validation_vectors), 128):
        query_vectors = validation_vectors[start:start + 128]
        similarities = cosine_similarity(query_vectors, train_vectors)
        class_similarities = np.column_stack([
            similarities[:, class_reference_indexes[label]].max(axis=1)
            for label in labels
        ])
        top_three_indexes = np.argsort(
            -class_similarities,
            axis=1,
        )[:, :3]

        for offset, top_class_indexes in enumerate(top_three_indexes):
            index = start + offset
            best_index = int(top_class_indexes[0])
            second_index = int(top_class_indexes[1])
            third_index = int(top_class_indexes[2])
            score = float(np.clip(
                class_similarities[offset, best_index],
                0,
                1,
            ))
            second_score = float(np.clip(
                class_similarities[offset, second_index],
                0,
                1,
            ))
            third_score = float(np.clip(
                class_similarities[offset, third_index],
                0,
                1,
            ))
            predicted = labels[best_index]
            accepted = classify_threshold(score)
            top_three_correct += (
                validation_labels[index]
                in {
                    labels[best_index],
                    labels[second_index],
                    labels[third_index],
                }
            )
            predictions.append({
                "actual": validation_labels[index],
                "predicted": predicted,
                "similarity_score": score,
                "second_mudra": labels[second_index],
                "second_similarity_score": second_score,
                "third_mudra": labels[third_index],
                "third_similarity_score": third_score,
                "class_margin": score - second_score,
                "accepted": accepted,
                "correct": predicted == validation_labels[index],
                **metadata[index],
            })

    accepted = [item for item in predictions if item["accepted"]]
    accepted_correct = sum(item["correct"] for item in accepted)
    total = len(predictions)
    confusion = Counter()
    for item in predictions:
        decision = item["predicted"] if item["accepted"] else UNCERTAIN_LABEL
        confusion[(item["actual"], decision)] += 1

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    prediction_path = OUTPUT_DIR / "validation_predictions.csv"
    with prediction_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=[
            "actual_mudra",
            "predicted_mudra",
            "similarity_score",
            "second_mudra",
            "second_similarity_score",
            "third_mudra",
            "third_similarity_score",
            "class_margin",
            "outcome",
            "correct",
            "source_folder",
            "filename",
        ])
        writer.writeheader()
        for item in predictions:
            writer.writerow({
                "actual_mudra": item["actual"],
                "predicted_mudra": item["predicted"],
                "similarity_score": f"{item['similarity_score']:.8f}",
                "second_mudra": item["second_mudra"],
                "second_similarity_score": (
                    f"{item['second_similarity_score']:.8f}"
                ),
                "third_mudra": item["third_mudra"],
                "third_similarity_score": (
                    f"{item['third_similarity_score']:.8f}"
                ),
                "class_margin": f"{item['class_margin']:.8f}",
                "outcome": (
                    "recognized" if item["accepted"] else "uncertain"
                ),
                "correct": item["correct"],
                "source_folder": item["source_folder"],
                "filename": item["filename"],
            })

    confusion_path = OUTPUT_DIR / "validation_confusion_matrix.csv"
    with confusion_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["Actual / Predicted", *labels, UNCERTAIN_LABEL])
        for actual in labels:
            writer.writerow([
                actual,
                *[confusion[(actual, predicted)] for predicted in labels],
                confusion[(actual, UNCERTAIN_LABEL)],
            ])

    raw_correct = sum(item["correct"] for item in predictions)
    print(f"Training references: {len(train_labels)} across {len(train_classes)} classes")
    print(
        "Training references per class: "
        f"{min(class_reference_counts.values())}-"
        f"{max(class_reference_counts.values())}"
    )
    print(f"Held-out validation samples: {total} across {len(validation_classes)} classes")
    print(f"Top-1 accuracy before rejection: {raw_correct / total:.4%}")
    print(f"Top-3 accuracy: {top_three_correct / total:.4%}")
    print(f"Acceptance threshold: {CONFIDENCE_THRESHOLD:.2f}")
    print(f"Accepted: {len(accepted)} / {total}")
    print(f"Coverage: {len(accepted) / total:.4%}")
    print(f"Rejection rate: {(total - len(accepted)) / total:.4%}")
    print(
        "Precision among accepted predictions: "
        f"{accepted_correct / len(accepted):.4%}" if accepted else
        "Precision among accepted predictions: unavailable"
    )
    margins = [item["class_margin"] for item in predictions]
    print(
        "Top-class margin (top-1 minus top-2 distinct mudra): "
        f"median={np.median(margins):.4%}, "
        f"p10={np.percentile(margins, 10):.4%}, "
        f"p90={np.percentile(margins, 90):.4%}"
    )

    print("\nThreshold trade-off on validation samples:")
    print("threshold,accepted,coverage,accepted_precision,rejection_rate")
    for threshold in (0.95, 0.96, 0.97, 0.98, 0.99):
        threshold_accepted = [
            item for item in predictions
            if item["similarity_score"] >= threshold
        ]
        threshold_correct = sum(item["correct"] for item in threshold_accepted)
        precision = (
            threshold_correct / len(threshold_accepted)
            if threshold_accepted
            else 0
        )
        print(
            f"{threshold:.2f},{len(threshold_accepted)},"
            f"{len(threshold_accepted) / total:.4%},{precision:.4%},"
            f"{(total - len(threshold_accepted)) / total:.4%}"
        )

    print("\nScore and class-margin trade-off on validation samples:")
    print("score_threshold,margin_threshold,accepted,coverage,precision")
    for score_threshold, margin_threshold in (
        (0.97, 0.01),
        (0.98, 0.005),
        (0.99, 0.005),
        (0.99, 0.01),
    ):
        margin_accepted = [
            item for item in predictions
            if (
                item["similarity_score"] >= score_threshold
                and item["class_margin"] >= margin_threshold
            )
        ]
        margin_correct = sum(
            item["correct"] for item in margin_accepted
        )
        margin_precision = (
            margin_correct / len(margin_accepted)
            if margin_accepted else 0
        )
        print(
            f"{score_threshold:.2f},{margin_threshold:.3f},"
            f"{len(margin_accepted)},{len(margin_accepted) / total:.4%},"
            f"{margin_precision:.4%}"
        )

    print("\nPer-mudra metrics at the acceptance threshold:")
    print("mudra,n,raw_accuracy,precision,recall,f1,rejection_rate")
    for label in labels:
        actual = [item for item in predictions if item["actual"] == label]
        true_positive = sum(
            item["actual"] == item["predicted"] and item["accepted"]
            for item in actual
        )
        predicted_for_class = sum(
            item["predicted"] == label and item["accepted"]
            for item in predictions
        )
        precision = (
            true_positive / predicted_for_class
            if predicted_for_class
            else 0
        )
        recall = true_positive / len(actual)
        f1 = (
            2 * precision * recall / (precision + recall)
            if precision + recall
            else 0
        )
        raw_accuracy = sum(item["correct"] for item in actual) / len(actual)
        rejection_rate = sum(not item["accepted"] for item in actual) / len(actual)
        print(
            f"{label},{class_validation_counts[label]},"
            f"{raw_accuracy:.4%},{precision:.4%},{recall:.4%},"
            f"{f1:.4%},{rejection_rate:.4%}"
        )

    wrong_pairs = Counter(
        (item["actual"], item["predicted"])
        for item in predictions
        if item["actual"] != item["predicted"] and item["accepted"]
    )
    print("\nMost frequent accepted confusions:")
    for (actual, predicted), count in wrong_pairs.most_common(15):
        print(f"{actual} -> {predicted}: {count}")
    print(f"\nPredictions: {prediction_path}")
    print(f"Confusion matrix: {confusion_path}")


if __name__ == "__main__":
    main()
