import argparse
import csv
import hashlib
import json
import os
from collections import Counter, defaultdict
from pathlib import Path

import cv2
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.svm import SVC

from app.services.mudra_recognition import (
    CONFIDENCE_THRESHOLD,
)
from dataset.scripts.process_dataset import FOLDER_LABELS


BACKEND_DIR = Path(__file__).resolve().parent
ANALYSIS_DIR = BACKEND_DIR / "dataset" / "analysis"
PROCESSED_FILE = (
    BACKEND_DIR / "dataset" / "processed_landmarks" / "landmarks.csv"
)
SPLIT_DIR = BACKEND_DIR / "dataset" / "splits"
FEATURE_COLUMNS = [f"feature_{index}" for index in range(63)]
UNCERTAIN_LABEL = "UNCERTAIN"
RANDOM_STATE = 2026


def parse_args():
    parser = argparse.ArgumentParser(
        description=(
            "Audit exact/near image duplicates and compare recognition "
            "methods on a duplicate-grouped split."
        )
    )
    parser.add_argument(
        "--source-dir",
        type=Path,
        default=os.getenv("MUDRA_DATASET_DIR"),
        help=(
            "Original image dataset directory. May also be set with "
            "MUDRA_DATASET_DIR."
        ),
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ANALYSIS_DIR,
        help="Directory for generated CSV/JSON evaluation artifacts.",
    )
    return parser.parse_args()


def sha256_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as source_file:
        for chunk in iter(lambda: source_file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def perceptual_descriptor(image):
    grayscale = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    dct_input = cv2.resize(
        grayscale,
        (32, 32),
        interpolation=cv2.INTER_AREA,
    ).astype(np.float32)
    low_frequency = cv2.dct(dct_input)[:8, :8]
    median = np.median(low_frequency.flatten()[1:])
    perceptual_hash = 0
    for value in low_frequency.flatten():
        perceptual_hash = (
            (perceptual_hash << 1) | int(value > median)
        )
    comparison_image = cv2.resize(
        grayscale,
        (64, 64),
        interpolation=cv2.INTER_AREA,
    ).astype(np.float32)
    return perceptual_hash, comparison_image


def build_perceptual_components(content_groups, descriptors):
    image_hashes = list(content_groups)
    parent = {image_hash: image_hash for image_hash in image_hashes}
    sizes = {image_hash: 1 for image_hash in image_hashes}

    def find(image_hash):
        while parent[image_hash] != image_hash:
            parent[image_hash] = parent[parent[image_hash]]
            image_hash = parent[image_hash]
        return image_hash

    def union(first_hash, second_hash):
        first_root = find(first_hash)
        second_root = find(second_hash)
        if first_root == second_root:
            return
        if sizes[first_root] < sizes[second_root]:
            first_root, second_root = second_root, first_root
        parent[second_root] = first_root
        sizes[first_root] += sizes[second_root]

    bands = ((0, 13), (13, 26), (26, 39), (39, 52), (52, 64))
    buckets = [defaultdict(set) for _ in bands]
    near_edges = []
    for image_hash in image_hashes:
        image_bits, comparison_image = descriptors[image_hash]
        candidates = set()
        for band_index, (start, end) in enumerate(bands):
            mask = (1 << (end - start)) - 1
            candidates.update(
                buckets[band_index][(image_bits >> start) & mask]
            )

        for candidate_hash in candidates:
            candidate_bits, candidate_image = descriptors[candidate_hash]
            hamming_distance = (image_bits ^ candidate_bits).bit_count()
            if hamming_distance > 4:
                continue
            similarity = structural_similarity(
                comparison_image,
                candidate_image,
            )
            if similarity < 0.985:
                continue
            near_edges.append((
                image_hash,
                candidate_hash,
                hamming_distance,
                similarity,
            ))
            union(image_hash, candidate_hash)

        for band_index, (start, end) in enumerate(bands):
            mask = (1 << (end - start)) - 1
            buckets[band_index][(image_bits >> start) & mask].add(image_hash)

    components_by_root = defaultdict(list)
    for image_hash in image_hashes:
        components_by_root[find(image_hash)].append(image_hash)
    components = {
        min(component): component
        for component in components_by_root.values()
    }

    edges_by_component = Counter()
    for first_hash, _, _, _ in near_edges:
        edges_by_component[min(components_by_root[find(first_hash)])] += 1

    return components, near_edges, edges_by_component


def structural_similarity(first, second):
    c1 = (0.01 * 255) ** 2
    c2 = (0.03 * 255) ** 2
    first_mean = float(first.mean())
    second_mean = float(second.mean())
    first_variance = float(((first - first_mean) ** 2).mean())
    second_variance = float(((second - second_mean) ** 2).mean())
    covariance = float(
        ((first - first_mean) * (second - second_mean)).mean()
    )
    numerator = (
        (2 * first_mean * second_mean + c1)
        * (2 * covariance + c2)
    )
    denominator = (
        (first_mean ** 2 + second_mean ** 2 + c1)
        * (first_variance + second_variance + c2)
    )
    return numerator / denominator


def load_processed_rows(source_dir):
    if not PROCESSED_FILE.is_file():
        raise FileNotFoundError(f"Processed landmark CSV not found: {PROCESSED_FILE}")

    rows = []
    with PROCESSED_FILE.open(
        "r",
        newline="",
        encoding="utf-8-sig",
    ) as source_file:
        reader = csv.DictReader(source_file)
        required = {
            "mudra",
            "source_folder",
            "filename",
            *FEATURE_COLUMNS,
        }
        if not required.issubset(reader.fieldnames or []):
            raise ValueError(f"Unexpected columns in {PROCESSED_FILE}")

        for row in reader:
            expected_label = FOLDER_LABELS.get(row["source_folder"])
            if expected_label is None:
                raise ValueError(
                    f"Unmapped source folder in processed data: "
                    f"{row['source_folder']}"
                )
            if row["mudra"] != expected_label:
                raise ValueError(
                    f"Label mismatch for {row['source_folder']}/"
                    f"{row['filename']}: expected {expected_label}, "
                    f"found {row['mudra']}"
                )

            image_path = source_dir / row["source_folder"] / row["filename"]
            if not image_path.is_file():
                raise FileNotFoundError(
                    f"Source image referenced by processed data is missing: "
                    f"{image_path}"
                )

            vector = np.array(
                [float(row[column]) for column in FEATURE_COLUMNS],
                dtype=np.float64,
            )
            if vector.shape != (63,) or not np.isfinite(vector).all():
                raise ValueError(
                    f"Invalid 63-value feature vector for "
                    f"{row['source_folder']}/{row['filename']}"
                )
            row["_image_hash"] = sha256_file(image_path)
            row["_vector"] = vector
            rows.append(row)

    if not rows:
        raise ValueError(f"No processed rows found in {PROCESSED_FILE}")
    return rows


def audit_source_images(source_dir, processed_rows):
    folders = sorted(
        path for path in source_dir.iterdir()
        if path.is_dir() and not path.name.startswith(".")
    )
    unknown_folders = [
        folder.name for folder in folders
        if folder.name not in FOLDER_LABELS
    ]
    missing_folders = sorted(set(FOLDER_LABELS) - {folder.name for folder in folders})
    if unknown_folders or missing_folders:
        raise ValueError(
            f"Dataset folder mapping mismatch. Unknown={unknown_folders}; "
            f"missing={missing_folders}"
        )

    split_by_source = {}
    for split_name in ("train.csv", "validation.csv", "test.csv"):
        split_path = SPLIT_DIR / split_name
        if not split_path.is_file():
            raise FileNotFoundError(f"Existing split is missing: {split_path}")
        with split_path.open(
            "r",
            newline="",
            encoding="utf-8-sig",
        ) as split_file:
            for row in csv.DictReader(split_file):
                split_by_source[
                    (row["source_folder"], row["filename"])
                ] = split_name

    content_groups = defaultdict(list)
    unreadable_images = []
    image_dimensions = Counter()
    source_folder_counts = Counter()
    source_image_count = 0
    descriptors = {}
    dimensions_by_hash = {}

    for folder in folders:
        label = FOLDER_LABELS[folder.name]
        for image_path in sorted(folder.rglob("*")):
            if (
                not image_path.is_file()
                or image_path.suffix.lower() not in {".jpg", ".jpeg", ".png", ".bmp"}
            ):
                continue
            source_image_count += 1
            source_key = (folder.name, image_path.name)
            image_hash = sha256_file(image_path)
            file_record = {
                "source_folder": folder.name,
                "filename": image_path.name,
                "label": label,
                "split": split_by_source.get(source_key),
            }
            if image_hash in content_groups:
                content_groups[image_hash].append(file_record)
                source_folder_counts[folder.name] += 1
                image_dimensions[dimensions_by_hash[image_hash]] += 1
                continue

            image = cv2.imread(str(image_path), cv2.IMREAD_COLOR)
            if image is None:
                unreadable_images.append(
                    f"{folder.name}/{image_path.relative_to(folder)}"
                )
                continue
            height, width = image.shape[:2]
            image_dimensions[f"{width}x{height}"] += 1
            source_folder_counts[folder.name] += 1
            dimensions_by_hash[image_hash] = f"{width}x{height}"
            content_groups[image_hash].append(file_record)
            descriptors[image_hash] = perceptual_descriptor(image)

    split_leak_groups = []
    conflict_groups = []
    for image_hash, files in content_groups.items():
        labels = sorted({item["label"] for item in files})
        splits = sorted({
            item["split"] for item in files if item["split"] is not None
        })
        if len(labels) > 1:
            conflict_groups.append((image_hash, files))
        if len(splits) > 1:
            split_leak_groups.append((image_hash, files))

    processed_groups = defaultdict(list)
    for row in processed_rows:
        processed_groups[row["_image_hash"]].append(row)
    processed_duplicate_groups = [
        (image_hash, rows)
        for image_hash, rows in processed_groups.items()
        if len(rows) > 1
    ]
    perceptual_components, near_edges, edges_by_component = (
        build_perceptual_components(content_groups, descriptors)
    )
    perceptual_cross_split_components = []
    perceptual_conflict_components = []
    for component_id, component_hashes in perceptual_components.items():
        component_files = [
            item
            for image_hash in component_hashes
            for item in content_groups[image_hash]
        ]
        component_splits = {
            item["split"] for item in component_files
            if item["split"] is not None
        }
        component_labels = {item["label"] for item in component_files}
        if len(component_splits) > 1:
            perceptual_cross_split_components.append(component_id)
        if len(component_labels) > 1:
            perceptual_conflict_components.append(component_id)

    summary = {
        "source_images": source_image_count,
        "source_folders": len(folders),
        "catalogue_classes": len(set(FOLDER_LABELS.values())),
        "unreadable_images": len(unreadable_images),
        "image_dimensions": dict(image_dimensions),
        "processed_feature_rows": len(processed_rows),
        "processed_unique_content_groups": len(processed_groups),
        "processed_duplicate_groups": len(processed_duplicate_groups),
        "processed_duplicate_extra_rows": sum(
            len(group) - 1 for _, group in processed_duplicate_groups
        ),
        "exact_duplicate_content_groups": sum(
            len(files) > 1 for files in content_groups.values()
        ),
        "exact_duplicate_extra_files": sum(
            len(files) - 1 for files in content_groups.values()
        ),
        "exact_duplicate_groups_crossing_existing_splits": len(split_leak_groups),
        "conflicting_label_content_groups": len(conflict_groups),
        "near_duplicate_edges_phash_hamming_at_most_4_ssim_at_least_0_985": len(near_edges),
        "near_duplicate_components": sum(
            len(component) > 1
            for component in perceptual_components.values()
        ),
        "near_duplicate_components_crossing_existing_splits": len(
            perceptual_cross_split_components
        ),
        "near_duplicate_components_with_conflicting_labels": len(
            perceptual_conflict_components
        ),
        "unprocessed_source_images": source_image_count - len(processed_rows),
        "source_folder_counts": dict(sorted(source_folder_counts.items())),
    }

    return (
        summary,
        content_groups,
        split_leak_groups,
        conflict_groups,
        processed_groups,
        perceptual_components,
        edges_by_component,
    )


def write_audit_artifacts(
    output_dir,
    audit,
    content_groups,
    split_leak_groups,
    conflict_groups,
    perceptual_components,
    edges_by_component,
):
    output_dir.mkdir(parents=True, exist_ok=True)
    with (output_dir / "recognition_dataset_audit.json").open(
        "w",
        encoding="utf-8",
    ) as output_file:
        json.dump(audit, output_file, indent=2)

    with (output_dir / "recognition_exact_duplicate_groups.csv").open(
        "w",
        newline="",
        encoding="utf-8",
    ) as output_file:
        writer = csv.writer(output_file)
        writer.writerow([
            "sha256",
            "labels",
            "splits",
            "source_files",
            "cross_split_leak",
            "label_conflict",
        ])
        for image_hash, files in sorted(content_groups.items()):
            if len(files) < 2:
                continue
            labels = sorted({item["label"] for item in files})
            splits = sorted({
                item["split"] for item in files if item["split"] is not None
            })
            writer.writerow([
                image_hash,
                "|".join(labels),
                "|".join(splits),
                "|".join(
                    f"{item['source_folder']}/{item['filename']}"
                    for item in files
                ),
                image_hash in {item[0] for item in split_leak_groups},
                image_hash in {item[0] for item in conflict_groups},
            ])

    split_leaks = {item[0] for item in split_leak_groups}
    conflict_hashes = {item[0] for item in conflict_groups}
    with (output_dir / "recognition_perceptual_duplicate_components.csv").open(
        "w",
        newline="",
        encoding="utf-8",
    ) as output_file:
        writer = csv.writer(output_file)
        writer.writerow([
            "component_id",
            "unique_exact_images",
            "near_duplicate_edges",
            "labels",
            "existing_splits",
            "cross_split_component",
            "label_conflict",
            "source_files",
        ])
        for component_id, component_hashes in sorted(
            perceptual_components.items()
        ):
            if len(component_hashes) < 2:
                continue
            files = [
                item
                for image_hash in component_hashes
                for item in content_groups[image_hash]
            ]
            labels = sorted({item["label"] for item in files})
            splits = sorted({
                item["split"] for item in files if item["split"] is not None
            })
            writer.writerow([
                component_id,
                len(component_hashes),
                edges_by_component[component_id],
                "|".join(labels),
                "|".join(splits),
                len(splits) > 1,
                len(labels) > 1,
                "|".join(
                    f"{item['source_folder']}/{item['filename']}"
                    for item in files
                ),
            ])


def create_content_disjoint_split(processed_groups, perceptual_components):
    examples = []
    label_conflicts = set()
    for component_hashes in perceptual_components.values():
        rows = [
            row
            for image_hash in component_hashes
            for row in processed_groups.get(image_hash, [])
        ]
        if not rows:
            continue
        if len({row["mudra"] for row in rows}) > 1:
            label_conflicts.add(min(component_hashes))
            continue
        representative = sorted(
            rows,
            key=lambda row: (row["source_folder"], row["filename"]),
        )[0]
        examples.append((
            min(component_hashes),
            representative,
        ))

    examples.sort(key=lambda item: item[0])
    groups = np.asarray([item[0] for item in examples])
    representatives = [item[1] for item in examples]

    labels = np.asarray([row["mudra"] for row in representatives])
    features = np.vstack([row["_vector"] for row in representatives])
    splitter = StratifiedGroupKFold(
        n_splits=20,
        shuffle=True,
        random_state=RANDOM_STATE,
    )
    folds = list(splitter.split(features, labels, groups))
    validation_indexes = np.concatenate([
        folds[index][1] for index in (0, 1, 2)
    ])
    test_indexes = np.concatenate([
        folds[index][1] for index in (3, 4, 5)
    ])
    train_indexes = np.concatenate([
        folds[index][1] for index in range(6, 20)
    ])

    split_indexes = {
        "train": train_indexes,
        "validation": validation_indexes,
        "test": test_indexes,
    }
    split_hashes = {
        name: set(groups[indexes])
        for name, indexes in split_indexes.items()
    }
    if (
        split_hashes["train"] & split_hashes["validation"]
        or split_hashes["train"] & split_hashes["test"]
        or split_hashes["validation"] & split_hashes["test"]
    ):
        raise RuntimeError("Content hash overlap detected in generated splits.")

    return {
        name: {
            "x": features[indexes],
            "y": labels[indexes],
            "groups": groups[indexes],
            "rows": [representatives[index] for index in indexes],
        }
        for name, indexes in split_indexes.items()
    }, label_conflicts


def rank_class_scores(query_vectors, reference_vectors, reference_labels, classes):
    similarities = cosine_similarity(query_vectors, reference_vectors)
    class_indexes = {
        label: np.flatnonzero(reference_labels == label)
        for label in classes
    }
    class_scores = np.column_stack([
        similarities[:, class_indexes[label]].max(axis=1)
        for label in classes
    ])
    order = np.argsort(-class_scores, axis=1)
    return {
        "classes": np.asarray(classes),
        "order": order,
        "scores": class_scores,
        "predicted": np.asarray(classes)[order[:, 0]],
        "top_scores": class_scores[
            np.arange(len(query_vectors)),
            order[:, 0],
        ],
    }


def rotate_palm_axis(vectors):
    points = vectors.reshape(-1, 21, 3).copy()
    middle_mcp = points[:, 9, :2]
    theta = np.arctan2(middle_mcp[:, 0], -middle_mcp[:, 1])
    cosine = np.cos(theta)
    sine = np.sin(theta)
    x_values = points[:, :, 0].copy()
    y_values = points[:, :, 1].copy()
    points[:, :, 0] = (
        x_values * cosine[:, None] - y_values * sine[:, None]
    )
    points[:, :, 1] = (
        x_values * sine[:, None] + y_values * cosine[:, None]
    )
    return points.reshape(-1, 63)


def mirror_x(vectors):
    points = vectors.reshape(-1, 21, 3).copy()
    points[:, :, 0] *= -1
    return points.reshape(-1, 63)


def pose_shape_features(vectors):
    points = vectors.reshape(-1, 21, 3)
    angles = []
    finger_chains = (
        (1, 2, 3, 4),
        (5, 6, 7, 8),
        (9, 10, 11, 12),
        (13, 14, 15, 16),
        (17, 18, 19, 20),
    )
    for chain in finger_chains:
        for position in range(1, len(chain) - 1):
            joint_index = chain[position]
            before = points[:, chain[position - 1], :] - points[:, joint_index, :]
            after = points[:, chain[position + 1], :] - points[:, joint_index, :]
            denominator = (
                np.linalg.norm(before, axis=1)
                * np.linalg.norm(after, axis=1)
            )
            cosine = np.divide(
                np.sum(before * after, axis=1),
                denominator,
                out=np.zeros_like(denominator),
                where=denominator > 1e-12,
            )
            angles.append(
                np.arccos(np.clip(cosine, -1.0, 1.0)) / np.pi
            )

    fingertip_indexes = (4, 8, 12, 16, 20)
    distances = []
    for first_index in range(len(fingertip_indexes)):
        for second_index in range(first_index + 1, len(fingertip_indexes)):
            delta = (
                points[:, fingertip_indexes[first_index], :]
                - points[:, fingertip_indexes[second_index], :]
            )
            distances.append(np.linalg.norm(delta, axis=1))
    return np.column_stack((
        vectors,
        np.column_stack(angles),
        np.column_stack(distances),
    ))


def classifier_summary(actual, predicted, top_three):
    per_class = []
    for label in sorted(set(actual)):
        actual_mask = actual == label
        predicted_mask = predicted == label
        true_positive = int(np.sum(actual_mask & predicted_mask))
        support = int(np.sum(actual_mask))
        predicted_count = int(np.sum(predicted_mask))
        precision = true_positive / predicted_count if predicted_count else 0.0
        recall = true_positive / support if support else 0.0
        f1 = (
            2 * precision * recall / (precision + recall)
            if precision + recall else 0.0
        )
        per_class.append((precision, recall, f1))
    return {
        "top1_accuracy": float(np.mean(actual == predicted)),
        "top3_accuracy": float(np.mean(top_three)),
        "macro_precision": float(np.mean([item[0] for item in per_class])),
        "macro_recall": float(np.mean([item[1] for item in per_class])),
        "macro_f1": float(np.mean([item[2] for item in per_class])),
    }


def evaluate_svc(train_split, validation_split, test_split):
    feature_specs = (
        (
            "standardized_rbf_svc_raw_C1",
            train_split["x"],
            validation_split["x"],
            test_split["x"],
            1,
            None,
        ),
        (
            "standardized_rbf_svc_raw_C10",
            train_split["x"],
            validation_split["x"],
            test_split["x"],
            10,
            None,
        ),
        (
            "standardized_rbf_svc_raw_balanced_C10",
            train_split["x"],
            validation_split["x"],
            test_split["x"],
            10,
            "balanced",
        ),
        (
            "standardized_rbf_svc_angles_distances_C10",
            pose_shape_features(train_split["x"]),
            pose_shape_features(validation_split["x"]),
            pose_shape_features(test_split["x"]),
            10,
            None,
        ),
    )
    candidates = []
    fitted_models = {}
    for name, train_x, validation_x, test_x, c_value, class_weight in feature_specs:
        classifier = make_pipeline(
            StandardScaler(),
            SVC(
                C=c_value,
                kernel="rbf",
                gamma="scale",
                class_weight=class_weight,
                decision_function_shape="ovr",
            ),
        )
        classifier.fit(train_x, train_split["y"])
        decision_scores = classifier.decision_function(validation_x)
        if decision_scores.ndim == 1:
            decision_scores = np.column_stack(
                (-decision_scores, decision_scores)
            )
        order = np.argsort(-decision_scores, axis=1)
        ranked_classes = classifier.classes_[order]
        summary = classifier_summary(
            validation_split["y"],
            ranked_classes[:, 0],
            np.asarray([
                truth in ranks[:3]
                for truth, ranks in zip(validation_split["y"], ranked_classes)
            ]),
        )
        candidates.append((summary, name))
        fitted_models[name] = (
            classifier,
            test_x,
        )

    selected_summary, selected_name = max(
        candidates,
        key=lambda item: (
            item[0]["top1_accuracy"],
            item[0]["macro_f1"],
        ),
    )
    model, test_x = fitted_models[selected_name]
    test_scores = model.decision_function(test_x)
    if test_scores.ndim == 1:
        test_scores = np.column_stack((-test_scores, test_scores))
    test_order = np.argsort(-test_scores, axis=1)
    test_ranked = model.classes_[test_order]
    test_summary = classifier_summary(
        test_split["y"],
        test_ranked[:, 0],
        np.asarray([
            truth in ranks[:3]
            for truth, ranks in zip(test_split["y"], test_ranked)
        ]),
    )
    return {
        "validation_candidates": candidates,
        "selected_name": selected_name,
        "validation_summary": selected_summary,
        "test_summary": test_summary,
        "test_ranked_classes": test_ranked,
        "test_order": test_order,
    }


def svc_spec(name):
    specs = {
        "standardized_rbf_svc_raw_C1": (1, None, False),
        "standardized_rbf_svc_raw_C10": (10, None, False),
        "standardized_rbf_svc_raw_balanced_C10": (10, "balanced", False),
        "standardized_rbf_svc_angles_distances_C10": (10, None, True),
    }
    return specs[name]


def svc_features(name, vectors):
    return pose_shape_features(vectors) if svc_spec(name)[2] else vectors


def new_svc(name):
    c_value, class_weight, _ = svc_spec(name)
    return make_pipeline(
        StandardScaler(),
        SVC(
            C=c_value,
            kernel="rbf",
            gamma="scale",
            class_weight=class_weight,
            decision_function_shape="ovr",
        ),
    )


def rank_calibrated_scores(classifier, calibrator, vectors):
    decision_scores = classifier.decision_function(vectors)
    if decision_scores.ndim == 1:
        decision_scores = np.column_stack(
            (-decision_scores, decision_scores)
        )
    probabilities = calibrator.predict_proba(decision_scores)
    order = np.argsort(-probabilities, axis=1)
    classes = calibrator.classes_
    return {
        "classes": classes,
        "order": order,
        "scores": probabilities,
        "predicted": classes[order[:, 0]],
        "top_scores": probabilities[
            np.arange(len(probabilities)),
            order[:, 0],
        ],
    }


def evaluate_calibrated_svc(train_split, validation_split, test_split):
    train_folds = list(StratifiedGroupKFold(
        n_splits=5,
        shuffle=True,
        random_state=RANDOM_STATE + 1,
    ).split(
        train_split["x"],
        train_split["y"],
        train_split["groups"],
    ))
    fit_indexes = train_folds[0][0]
    model_select_indexes = train_folds[0][1]

    candidates = []
    for name in (
        "standardized_rbf_svc_raw_C1",
        "standardized_rbf_svc_raw_C10",
        "standardized_rbf_svc_raw_balanced_C10",
        "standardized_rbf_svc_angles_distances_C10",
    ):
        model = new_svc(name)
        model.fit(
            svc_features(name, train_split["x"][fit_indexes]),
            train_split["y"][fit_indexes],
        )
        decisions = model.decision_function(
            svc_features(name, train_split["x"][model_select_indexes])
        )
        if decisions.ndim == 1:
            decisions = np.column_stack((-decisions, decisions))
        order = np.argsort(-decisions, axis=1)
        ranked_classes = model.classes_[order]
        summary = classifier_summary(
            train_split["y"][model_select_indexes],
            ranked_classes[:, 0],
            np.asarray([
                truth in ranks[:3]
                for truth, ranks in zip(
                    train_split["y"][model_select_indexes],
                    ranked_classes,
                )
            ]),
        )
        candidates.append((name, summary))
    selected_name, selected_summary = max(
        candidates,
        key=lambda item: (
            item[1]["top1_accuracy"],
            item[1]["macro_f1"],
        ),
    )

    validation_folds = list(StratifiedGroupKFold(
        n_splits=2,
        shuffle=True,
        random_state=RANDOM_STATE + 2,
    ).split(
        validation_split["x"],
        validation_split["y"],
        validation_split["groups"],
    ))
    calibration_indexes = validation_folds[0][1]
    threshold_indexes = validation_folds[1][1]
    classifier = new_svc(selected_name)
    classifier.fit(
        svc_features(selected_name, train_split["x"][fit_indexes]),
        train_split["y"][fit_indexes],
    )
    calibration_scores = classifier.decision_function(
        svc_features(
            selected_name,
            validation_split["x"][calibration_indexes],
        )
    )
    if calibration_scores.ndim == 1:
        calibration_scores = np.column_stack(
            (-calibration_scores, calibration_scores)
        )
    calibrator = LogisticRegression(max_iter=1000)
    calibrator.fit(
        calibration_scores,
        validation_split["y"][calibration_indexes],
    )
    threshold_ranked = rank_calibrated_scores(
        classifier,
        calibrator,
        svc_features(
            selected_name,
            validation_split["x"][threshold_indexes],
        ),
    )
    target_precision = 0.99
    calibration = choose_validation_threshold(
        threshold_ranked,
        validation_split["y"][threshold_indexes],
        target_precision,
    )
    if calibration is None:
        return {
            "selected_name": selected_name,
            "selection_summary": selected_summary,
            "threshold": None,
            "validation_summary": None,
            "test_summary": None,
            "calibration": None,
        }

    threshold = calibration["threshold"]
    test_ranked = rank_calibrated_scores(
        classifier,
        calibrator,
        svc_features(selected_name, test_split["x"]),
    )
    test_accepted = test_ranked["top_scores"] >= threshold
    test_precision = float(np.mean(
        test_ranked["predicted"][test_accepted]
        == test_split["y"][test_accepted]
    )) if np.any(test_accepted) else 0.0
    test_summary = classifier_summary(
        test_split["y"],
        test_ranked["predicted"],
        np.asarray([
            truth in test_ranked["classes"][order[:3]]
            for truth, order in zip(
                test_split["y"],
                test_ranked["order"],
            )
        ]),
    )
    test_summary.update({
        "coverage": float(np.mean(test_accepted)),
        "rejection_rate": float(np.mean(~test_accepted)),
        "accepted_precision": test_precision,
        "threshold": threshold,
    })
    return {
        "selected_name": selected_name,
        "selection_summary": selected_summary,
        "threshold": threshold,
        "validation_summary": {
            "coverage": calibration["coverage"],
            "accepted_precision": calibration["precision"],
            "threshold": threshold,
        },
        "test_summary": test_summary,
        "calibration": calibration,
    }


def similarity_margin_mask(ranked, threshold, minimum_margin):
    second_scores = ranked["scores"][
        np.arange(len(ranked["top_scores"])),
        ranked["order"][:, 1],
    ]
    margins = ranked["top_scores"] - second_scores
    return (
        (ranked["top_scores"] >= threshold)
        & (margins >= minimum_margin)
    )


def select_validation_margin(ranked, actual, threshold, target_precision):
    eligible = ranked["top_scores"] >= threshold
    second_scores = ranked["scores"][
        np.arange(len(ranked["top_scores"])),
        ranked["order"][:, 1],
    ]
    margins = ranked["top_scores"] - second_scores
    candidates = np.unique(margins[eligible])
    best = None
    for candidate in candidates:
        accepted = eligible & (margins >= candidate)
        precision = float(np.mean(
            ranked["predicted"][accepted] == actual[accepted]
        )) if np.any(accepted) else 0.0
        coverage = float(np.mean(accepted))
        if precision >= target_precision and (
            best is None or coverage > best["coverage"]
        ):
            best = {
                "minimum_similarity_margin": float(candidate),
                "precision": precision,
                "coverage": coverage,
            }
    if best is None:
        raise ValueError(
            "No validation similarity margin meets the precision target."
        )
    return best


def evaluate_baseline(train_split, evaluation_split, threshold):
    classes = sorted(set(train_split["y"]))
    ranked = rank_class_scores(
        evaluation_split["x"],
        train_split["x"],
        train_split["y"],
        classes,
    )
    class_names = ranked["classes"]
    top_three = np.asarray([
        truth in class_names[rank[:3]]
        for truth, rank in zip(
            evaluation_split["y"],
            ranked["order"],
        )
    ])
    accepted = ranked["top_scores"] >= threshold
    predictions = np.where(
        accepted,
        ranked["predicted"],
        UNCERTAIN_LABEL,
    )
    accepted_precision = (
        float(np.mean(
            ranked["predicted"][accepted]
            == evaluation_split["y"][accepted]
        ))
        if np.any(accepted) else 0.0
    )
    summary = classifier_summary(
        evaluation_split["y"],
        ranked["predicted"],
        top_three,
    )
    summary.update({
        "coverage": float(np.mean(accepted)),
        "rejection_rate": float(np.mean(~accepted)),
        "accepted_precision": accepted_precision,
        "threshold": threshold,
    })
    return ranked, predictions, summary


def evaluate_margin_experiment(
    ranked,
    evaluation_split,
    threshold,
    minimum_margin,
):
    classes = ranked["classes"]
    top_three = np.asarray([
        truth in classes[rank[:3]]
        for truth, rank in zip(
            evaluation_split["y"],
            ranked["order"],
        )
    ])
    accepted = similarity_margin_mask(
        ranked,
        threshold,
        minimum_margin,
    )
    predictions = np.where(
        accepted,
        ranked["predicted"],
        UNCERTAIN_LABEL,
    )
    accepted_precision = (
        float(np.mean(
            ranked["predicted"][accepted]
            == evaluation_split["y"][accepted]
        ))
        if np.any(accepted) else 0.0
    )
    summary = classifier_summary(
        evaluation_split["y"],
        ranked["predicted"],
        top_three,
    )
    summary.update({
        "coverage": float(np.mean(accepted)),
        "rejection_rate": float(np.mean(~accepted)),
        "accepted_precision": accepted_precision,
        "threshold": threshold,
        "minimum_similarity_margin": minimum_margin,
    })
    return ranked, predictions, accepted, summary


def write_confusion_matrix(path, actual, predicted, classes):
    with path.open("w", newline="", encoding="utf-8") as output_file:
        writer = csv.writer(output_file)
        writer.writerow(["Actual / Predicted", *classes, UNCERTAIN_LABEL])
        for actual_label in classes:
            writer.writerow([
                actual_label,
                *[
                    int(np.sum(
                        (actual == actual_label)
                        & (predicted == predicted_label)
                    ))
                    for predicted_label in classes
                ],
                int(np.sum(
                    (actual == actual_label)
                    & (predicted == UNCERTAIN_LABEL)
                )),
            ])


def write_raw_confusion_matrix(path, actual, predicted, classes):
    with path.open("w", newline="", encoding="utf-8") as output_file:
        writer = csv.writer(output_file)
        writer.writerow(["Actual / Predicted", *classes])
        for actual_label in classes:
            writer.writerow([
                actual_label,
                *[
                    int(np.sum(
                        (actual == actual_label)
                        & (predicted == predicted_label)
                    ))
                    for predicted_label in classes
                ],
            ])


def write_per_class_metrics(path, actual, ranked, accepted, classes):
    with path.open("w", newline="", encoding="utf-8") as output_file:
        fields = [
            "mudra",
            "support",
            "raw_top1_accuracy",
            "precision",
            "recall",
            "f1",
            "rejection_rate",
        ]
        writer = csv.DictWriter(output_file, fieldnames=fields)
        writer.writeheader()
        for label in classes:
            actual_mask = actual == label
            predicted_mask = (
                (ranked["predicted"] == label) & accepted
            )
            true_positive = int(np.sum(
                actual_mask & predicted_mask
            ))
            support = int(np.sum(actual_mask))
            predicted_count = int(np.sum(
                (ranked["predicted"] == label) & accepted
            ))
            precision = true_positive / predicted_count if predicted_count else 0.0
            recall = true_positive / support if support else 0.0
            f1 = (
                2 * precision * recall / (precision + recall)
                if precision + recall else 0.0
            )
            writer.writerow({
                "mudra": label,
                "support": support,
                "raw_top1_accuracy": float(np.mean(
                    ranked["predicted"][actual_mask] == label
                )),
                "precision": precision,
                "recall": recall,
                "f1": f1,
                "rejection_rate": float(np.mean(
                    ~accepted[actual_mask]
                )),
            })


def write_predictions(path, split, ranked, decisions):
    classes = ranked["classes"]
    with path.open("w", newline="", encoding="utf-8") as output_file:
        fields = [
            "source_folder",
            "filename",
            "actual_mudra",
            "predicted_mudra",
            "similarity",
            "second_mudra",
            "second_similarity",
            "third_mudra",
            "third_similarity",
            "outcome",
        ]
        writer = csv.DictWriter(output_file, fieldnames=fields)
        writer.writeheader()
        for index, row in enumerate(split["rows"]):
            order = ranked["order"][index]
            scores = ranked["scores"][index]
            writer.writerow({
                "source_folder": row["source_folder"],
                "filename": row["filename"],
                "actual_mudra": split["y"][index],
                "predicted_mudra": ranked["predicted"][index],
                "similarity": f"{ranked['top_scores'][index]:.8f}",
                "second_mudra": classes[order[1]],
                "second_similarity": f"{scores[order[1]]:.8f}",
                "third_mudra": classes[order[2]],
                "third_similarity": f"{scores[order[2]]:.8f}",
                "outcome": decisions[index],
            })


def write_class_counts(path, processed_rows, splits):
    classes = sorted(set(FOLDER_LABELS.values()))
    with path.open("w", newline="", encoding="utf-8") as output_file:
        fields = [
            "mudra",
            "valid_processed_rows",
            "grouped_train_samples",
            "grouped_validation_samples",
            "grouped_test_samples",
        ]
        writer = csv.DictWriter(output_file, fieldnames=fields)
        writer.writeheader()
        for label in classes:
            writer.writerow({
                "mudra": label,
                "valid_processed_rows": sum(
                    row["mudra"] == label for row in processed_rows
                ),
                "grouped_train_samples": int(np.sum(
                    splits["train"]["y"] == label
                )),
                "grouped_validation_samples": int(np.sum(
                    splits["validation"]["y"] == label
                )),
                "grouped_test_samples": int(np.sum(
                    splits["test"]["y"] == label
                )),
            })


def choose_validation_threshold(ranked, actual, target_precision):
    best = None
    for threshold in np.unique(ranked["top_scores"]):
        accepted = ranked["top_scores"] >= threshold
        if not np.any(accepted):
            continue
        precision = float(np.mean(
            ranked["predicted"][accepted] == actual[accepted]
        ))
        if precision < target_precision:
            continue
        coverage = float(np.mean(accepted))
        if best is None or coverage > best["coverage"]:
            best = {
                "threshold": float(threshold),
                "coverage": coverage,
                "precision": precision,
            }
    return best


def main():
    args = parse_args()
    if args.source_dir is None:
        raise ValueError(
            "Pass --source-dir or set MUDRA_DATASET_DIR to the original "
            "Bharatanatyam dataset folder."
        )
    source_dir = Path(args.source_dir).resolve()
    if not source_dir.is_dir():
        raise FileNotFoundError(f"Source dataset directory not found: {source_dir}")

    rows = load_processed_rows(source_dir)
    (
        audit,
        content_groups,
        split_leak_groups,
        conflict_groups,
        processed_groups,
        perceptual_components,
        edges_by_component,
    ) = audit_source_images(source_dir, rows)
    splits, conflicts = create_content_disjoint_split(
        processed_groups,
        perceptual_components,
    )
    if not all(
        len(set(splits[name]["y"])) == len(set(FOLDER_LABELS.values()))
        for name in splits
    ):
        raise ValueError("A generated content-disjoint split is missing a class.")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    write_class_counts(
        args.output_dir / "recognition_grouped_class_counts.csv",
        rows,
        splits,
    )
    write_audit_artifacts(
        args.output_dir,
        audit,
        content_groups,
        split_leak_groups,
        conflict_groups,
        perceptual_components,
        edges_by_component,
    )

    class_counts = Counter(splits["train"]["y"])
    classes = sorted(class_counts)
    validation_ranked, validation_decisions, validation_summary = evaluate_baseline(
        splits["train"],
        splits["validation"],
        CONFIDENCE_THRESHOLD,
    )
    test_ranked, test_decisions, test_summary = evaluate_baseline(
        splits["train"],
        splits["test"],
        CONFIDENCE_THRESHOLD,
    )
    margin_calibration = select_validation_margin(
        validation_ranked,
        splits["validation"]["y"],
        CONFIDENCE_THRESHOLD,
        0.99,
    )
    margin_threshold = margin_calibration["minimum_similarity_margin"]
    (
        validation_margin_ranked,
        validation_margin_decisions,
        validation_margin_accepted,
        validation_margin_summary,
    ) = evaluate_margin_experiment(
        validation_ranked,
        splits["validation"],
        CONFIDENCE_THRESHOLD,
        margin_threshold,
    )
    (
        test_margin_ranked,
        test_margin_decisions,
        test_margin_accepted,
        test_margin_summary,
    ) = evaluate_margin_experiment(
        test_ranked,
        splits["test"],
        CONFIDENCE_THRESHOLD,
        margin_threshold,
    )
    write_confusion_matrix(
        args.output_dir / "recognition_validation_confusion_matrix.csv",
        splits["validation"]["y"],
        validation_decisions,
        classes,
    )
    write_confusion_matrix(
        args.output_dir / "recognition_test_confusion_matrix.csv",
        splits["test"]["y"],
        test_decisions,
        classes,
    )
    write_per_class_metrics(
        args.output_dir / "recognition_validation_per_class_metrics.csv",
        splits["validation"]["y"],
        validation_ranked,
        validation_ranked["top_scores"] >= CONFIDENCE_THRESHOLD,
        classes,
    )
    write_per_class_metrics(
        args.output_dir / "recognition_test_per_class_metrics.csv",
        splits["test"]["y"],
        test_ranked,
        test_ranked["top_scores"] >= CONFIDENCE_THRESHOLD,
        classes,
    )
    write_predictions(
        args.output_dir / "recognition_validation_predictions.csv",
        splits["validation"],
        validation_ranked,
        validation_decisions,
    )
    write_predictions(
        args.output_dir / "recognition_test_predictions.csv",
        splits["test"],
        test_ranked,
        test_decisions,
    )
    for split_name, split, ranked, decisions, accepted in (
        (
            "validation",
            splits["validation"],
            validation_margin_ranked,
            validation_margin_decisions,
            validation_margin_accepted,
        ),
        (
            "test",
            splits["test"],
            test_margin_ranked,
            test_margin_decisions,
            test_margin_accepted,
        ),
    ):
        write_confusion_matrix(
            args.output_dir
            / f"recognition_margin_{split_name}_confusion_matrix.csv",
            split["y"],
            decisions,
            classes,
        )
        write_per_class_metrics(
            args.output_dir
            / f"recognition_margin_{split_name}_per_class_metrics.csv",
            split["y"],
            ranked,
            accepted,
            classes,
        )
        write_predictions(
            args.output_dir
            / f"recognition_margin_{split_name}_predictions.csv",
            split,
            ranked,
            decisions,
        )

    comparison = []

    def add_comparison(name, split_name, summary, policy):
        comparison.append({
            "model": name,
            "split": split_name,
            **summary,
            "decision_policy": policy,
        })

    add_comparison(
        "cosine_nearest_reference",
        "validation",
        validation_summary,
        f"similarity >= {CONFIDENCE_THRESHOLD:.2f}",
    )
    add_comparison(
        "cosine_nearest_reference",
        "test",
        test_summary,
        f"similarity >= {CONFIDENCE_THRESHOLD:.2f}",
    )
    add_comparison(
        "cosine_nearest_reference_margin_experiment",
        "validation",
        validation_margin_summary,
        (
            f"similarity >= {CONFIDENCE_THRESHOLD:.2f} and "
            f"top-two margin >= {margin_threshold:.8f}; "
            "offline experiment only"
        ),
    )
    add_comparison(
        "cosine_nearest_reference_margin_experiment",
        "test",
        test_margin_summary,
        (
            f"similarity >= {CONFIDENCE_THRESHOLD:.2f} and "
            f"top-two margin >= {margin_threshold:.8f}; "
            "offline experiment only"
        ),
    )

    threshold_calibration = []
    for target_precision in (0.99, 0.995):
        calibrated = choose_validation_threshold(
            validation_ranked,
            splits["validation"]["y"],
            target_precision,
        )
        if calibrated is None:
            threshold_calibration.append({
                "target_validation_precision": target_precision,
                "threshold": "",
                "validation_precision": "",
                "validation_coverage": 0.0,
                "test_precision": "",
                "test_coverage": 0.0,
                "test_rejection_rate": 1.0,
            })
            continue

        threshold = calibrated["threshold"]
        test_accepted = test_ranked["top_scores"] >= threshold
        test_precision = float(np.mean(
            test_ranked["predicted"][test_accepted]
            == splits["test"]["y"][test_accepted]
        )) if np.any(test_accepted) else 0.0
        threshold_calibration.append({
            "target_validation_precision": target_precision,
            "threshold": threshold,
            "validation_precision": calibrated["precision"],
            "validation_coverage": calibrated["coverage"],
            "test_precision": test_precision,
            "test_coverage": float(np.mean(test_accepted)),
            "test_rejection_rate": float(np.mean(~test_accepted)),
        })
        for split_name, ranked, labels in (
            ("validation", validation_ranked, splits["validation"]["y"]),
            ("test", test_ranked, splits["test"]["y"]),
        ):
            accepted = ranked["top_scores"] >= threshold
            accepted_precision = (
                float(np.mean(
                    ranked["predicted"][accepted] == labels[accepted]
                ))
                if np.any(accepted) else 0.0
            )
            summary = classifier_summary(
                labels,
                ranked["predicted"],
                np.asarray([
                    truth in ranked["classes"][order[:3]]
                    for truth, order in zip(labels, ranked["order"])
                ]),
            )
            summary.update({
                "coverage": float(np.mean(accepted)),
                "rejection_rate": float(np.mean(~accepted)),
                "accepted_precision": accepted_precision,
                "threshold": threshold,
            })
            add_comparison(
                f"cosine_threshold_{target_precision:.3f}_validation_calibrated",
                split_name,
                summary,
                f"validation precision >= {target_precision:.3f}",
            )
    with (
        args.output_dir / "recognition_threshold_validation_calibration.csv"
    ).open("w", newline="", encoding="utf-8") as output_file:
        fields = [
            "target_validation_precision",
            "threshold",
            "validation_precision",
            "validation_coverage",
            "test_precision",
            "test_coverage",
            "test_rejection_rate",
        ]
        writer = csv.DictWriter(output_file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(threshold_calibration)

    for name, train_x, val_x in (
        (
            "palm_axis_rotation_cosine",
            rotate_palm_axis(splits["train"]["x"]),
            rotate_palm_axis(splits["validation"]["x"]),
        ),
        (
            "mirror_augmented_cosine",
            splits["train"]["x"],
            splits["validation"]["x"],
        ),
    ):
        train_y = splits["train"]["y"]
        if name == "mirror_augmented_cosine":
            augmented = mirror_x(train_x)
            train_x = np.concatenate([train_x, augmented])
            train_y = np.concatenate([train_y, train_y])
        candidate = rank_class_scores(
            val_x,
            train_x,
            train_y,
            classes,
        )
        top_three = np.asarray([
            truth in candidate["classes"][rank[:3]]
            for truth, rank in zip(
                splits["validation"]["y"],
                candidate["order"],
            )
        ])
        summary = classifier_summary(
            splits["validation"]["y"],
            candidate["predicted"],
            top_three,
        )
        add_comparison(name, "validation", summary, "raw Top-1")

    neighbor = KNeighborsClassifier(
        n_neighbors=5,
        weights="distance",
        metric="cosine",
        n_jobs=-1,
    )
    neighbor.fit(splits["train"]["x"], splits["train"]["y"])
    neighbor_predictions = neighbor.predict(splits["validation"]["x"])
    neighbor_summary = classifier_summary(
        splits["validation"]["y"],
        neighbor_predictions,
        np.zeros(len(neighbor_predictions), dtype=bool),
    )
    neighbor_summary.pop("top3_accuracy")
    add_comparison("5nn_cosine", "validation", neighbor_summary, "raw Top-1")

    svc_result = evaluate_svc(
        splits["train"],
        splits["validation"],
        splits["test"],
    )
    svc_test_predictions = svc_result["test_ranked_classes"][:, 0]
    write_raw_confusion_matrix(
        args.output_dir / "recognition_svc_test_confusion_matrix.csv",
        splits["test"]["y"],
        svc_test_predictions,
        classes,
    )
    write_per_class_metrics(
        args.output_dir / "recognition_svc_test_per_class_metrics.csv",
        splits["test"]["y"],
        {
            "classes": np.asarray(classes),
            "predicted": svc_test_predictions,
            "order": svc_result["test_order"],
            "top_scores": np.ones(len(svc_test_predictions)),
        },
        np.ones(len(svc_test_predictions), dtype=bool),
        classes,
    )
    for candidate_summary, candidate_name in svc_result["validation_candidates"]:
        add_comparison(
            candidate_name,
            "validation",
            candidate_summary,
            "uncalibrated raw Top-1",
        )
    add_comparison(
        svc_result["selected_name"],
        "test",
        svc_result["test_summary"],
        "uncalibrated raw Top-1",
    )

    calibrated_svc_result = evaluate_calibrated_svc(
        splits["train"],
        splits["validation"],
        splits["test"],
    )
    if calibrated_svc_result["test_summary"] is not None:
        add_comparison(
            f"{calibrated_svc_result['selected_name']}_calibrated",
            "test",
            calibrated_svc_result["test_summary"],
            (
                "held-out logistic confidence calibration; threshold "
                "selected on separate validation groups"
            ),
        )
    calibrated_fields = [
        "selected_model",
        "model_selection_top1",
        "model_selection_macro_f1",
        "confidence_threshold",
        "validation_precision",
        "validation_coverage",
        "test_precision",
        "test_coverage",
        "test_rejection_rate",
    ]
    calibration = calibrated_svc_result["calibration"] or {}
    calibrated_test = calibrated_svc_result["test_summary"] or {}
    with (
        args.output_dir / "recognition_calibrated_svc.csv"
    ).open("w", newline="", encoding="utf-8") as output_file:
        writer = csv.DictWriter(output_file, fieldnames=calibrated_fields)
        writer.writeheader()
        writer.writerow({
            "selected_model": calibrated_svc_result["selected_name"],
            "model_selection_top1": (
                calibrated_svc_result["selection_summary"]["top1_accuracy"]
            ),
            "model_selection_macro_f1": (
                calibrated_svc_result["selection_summary"]["macro_f1"]
            ),
            "confidence_threshold": calibrated_svc_result["threshold"],
            "validation_precision": (
                calibrated_svc_result["validation_summary"]["accepted_precision"]
                if calibrated_svc_result["validation_summary"] else ""
            ),
            "validation_coverage": (
                calibrated_svc_result["validation_summary"]["coverage"]
                if calibrated_svc_result["validation_summary"] else 0.0
            ),
            "test_precision": calibrated_test.get("accepted_precision", ""),
            "test_coverage": calibrated_test.get("coverage", 0.0),
            "test_rejection_rate": calibrated_test.get("rejection_rate", 1.0),
        })

    comparison_fields = [
        "model",
        "split",
        "top1_accuracy",
        "top3_accuracy",
        "macro_precision",
        "macro_recall",
        "macro_f1",
        "coverage",
        "rejection_rate",
        "accepted_precision",
        "threshold",
        "decision_policy",
    ]
    with (args.output_dir / "recognition_model_comparison.csv").open(
        "w",
        newline="",
        encoding="utf-8",
    ) as output_file:
        writer = csv.DictWriter(
            output_file,
            fieldnames=comparison_fields,
            extrasaction="ignore",
        )
        writer.writeheader()
        writer.writerows(comparison)

    audit["content_disjoint_split_rows"] = {
        name: len(split["y"]) for name, split in splits.items()
    }
    audit["content_conflict_groups_excluded_from_evaluation"] = len(conflicts)
    audit["split_seed"] = RANDOM_STATE
    audit["split_scheme"] = (
        "20-fold stratified group folds; 70/15/15 by exact/perceptual content "
        "component"
    )
    with (args.output_dir / "recognition_dataset_audit.json").open(
        "w",
        encoding="utf-8",
    ) as output_file:
        json.dump(audit, output_file, indent=2)

    print(json.dumps({
        "audit": audit,
        "content_disjoint_split": {
            name: len(split["y"]) for name, split in splits.items()
        },
        "baseline_validation": validation_summary,
        "baseline_test": test_summary,
        "margin_experiment_validation_calibration": margin_calibration,
        "margin_experiment_validation": validation_margin_summary,
        "margin_experiment_test": test_margin_summary,
        "threshold_calibration": threshold_calibration,
        "svc_selected_by_validation": {
            "model": svc_result["selected_name"],
            "validation": svc_result["validation_summary"],
            "test": svc_result["test_summary"],
        },
        "calibrated_svc": calibrated_svc_result,
        "outputs": str(args.output_dir.resolve()),
    }, indent=2))


if __name__ == "__main__":
    main()
