import argparse
import csv
import hashlib
import json
import os
import platform
import statistics
import time
from pathlib import Path

import numpy as np
import sklearn
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import RandomForestClassifier
from sklearn.frozen import FrozenEstimator
from sklearn.metrics import log_loss, precision_recall_fscore_support
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from sklearn.utils.class_weight import compute_sample_weight

from app.services.mudra_recognition import CONFIDENCE_THRESHOLD
from dataset.scripts.process_dataset import FOLDER_LABELS
from evaluate_recognition_robustness import (
    BACKEND_DIR,
    create_content_disjoint_split,
    audit_source_images,
    load_processed_rows,
    rank_class_scores,
)


DEFAULT_OUTPUT_DIR = (
    BACKEND_DIR
    / "dataset"
    / "evaluations"
    / "recognition_classifier_benchmark"
)
UNCERTAIN = "UNCERTAIN"
RANDOM_STATE = 2026
VALIDATION_ROLE_SEED = 2027
VALIDATION_PRECISION_TARGET = 0.95
MIN_VALIDATION_ACCEPTED = 20
CLASS_LABELS = sorted(set(FOLDER_LABELS.values()))
FEATURE_COLUMNS = [f"feature_{index}" for index in range(63)]

MODEL_GRIDS = {
    "random_forest": [
        {"n_estimators": 300, "max_features": "sqrt", "min_samples_leaf": 1},
        {"n_estimators": 300, "max_features": "sqrt", "min_samples_leaf": 2},
        {"n_estimators": 300, "max_features": 0.5, "min_samples_leaf": 1},
        {"n_estimators": 300, "max_features": 0.5, "min_samples_leaf": 2},
    ],
    "rbf_svm": [
        {"C": 1.0, "gamma": "scale"},
        {"C": 10.0, "gamma": "scale"},
        {"C": 100.0, "gamma": "scale"},
    ],
    "mlp": [
        {"hidden_layer_sizes": (64, 32), "alpha": 0.0001},
        {"hidden_layer_sizes": (64, 32), "alpha": 0.001},
        {"hidden_layer_sizes": (128, 64), "alpha": 0.0001},
        {"hidden_layer_sizes": (128, 64), "alpha": 0.001},
        {"hidden_layer_sizes": (128, 64, 32), "alpha": 0.0001},
        {"hidden_layer_sizes": (128, 64, 32), "alpha": 0.001},
    ],
}


def parse_args():
    parser = argparse.ArgumentParser(
        description=(
            "Compare offline classifiers on the existing content-disjoint "
            "mudra benchmark split."
        )
    )
    parser.add_argument(
        "--source-dir",
        type=Path,
        default=os.getenv("MUDRA_DATASET_DIR"),
        help="Original image dataset root (or MUDRA_DATASET_DIR).",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Separate directory for benchmark reports and artifacts.",
    )
    return parser.parse_args()


def make_validation_roles(validation_split):
    splitter = StratifiedGroupKFold(
        n_splits=3,
        shuffle=True,
        random_state=VALIDATION_ROLE_SEED,
    )
    roles = {}
    for role, (_, indexes) in zip(
        ("model_selection", "calibration", "threshold_tuning"),
        splitter.split(
            validation_split["x"],
            validation_split["y"],
            validation_split["groups"],
        ),
    ):
        roles[role] = indexes

    role_group_sets = {
        role: set(validation_split["groups"][indexes])
        for role, indexes in roles.items()
    }
    if any(
        role_group_sets[first] & role_group_sets[second]
        for first in role_group_sets
        for second in role_group_sets
        if first != second
    ):
        raise RuntimeError("Validation roles share content groups.")
    if any(
        set(validation_split["y"][indexes]) != set(CLASS_LABELS)
        for indexes in roles.values()
    ):
        raise ValueError("A validation role is missing one or more classes.")
    return roles


def make_classifier(family, params):
    if family == "random_forest":
        return RandomForestClassifier(
            **params,
            class_weight="balanced_subsample",
            random_state=RANDOM_STATE,
            n_jobs=-1,
        )
    if family == "rbf_svm":
        return SVC(
            **params,
            kernel="rbf",
            class_weight="balanced",
            decision_function_shape="ovr",
            random_state=RANDOM_STATE,
        )
    if family == "mlp":
        return MLPClassifier(
            **params,
            max_iter=500,
            early_stopping=True,
            validation_fraction=0.1,
            n_iter_no_change=25,
            random_state=RANDOM_STATE,
        )
    raise ValueError(f"Unknown classifier family: {family}")


def transform_features(model_record, features):
    scaler = model_record["scaler"]
    return scaler.transform(features) if scaler is not None else features


def get_model_scores(model, features):
    if hasattr(model, "predict_proba"):
        return model.predict_proba(features)
    scores = model.decision_function(features)
    return np.column_stack((-scores, scores)) if scores.ndim == 1 else scores


def top_three_accuracy(actual, classes, scores):
    ranked = np.argsort(-scores, axis=1)
    return float(np.mean([
        truth in classes[order[:3]]
        for truth, order in zip(actual, ranked)
    ]))


def classification_metrics(actual, predicted, labels=CLASS_LABELS):
    precision, recall, f1, support = precision_recall_fscore_support(
        actual,
        predicted,
        labels=labels,
        zero_division=0,
    )
    return {
        "accuracy": float(np.mean(actual == predicted)),
        "macro_precision": float(np.mean(precision)),
        "macro_recall": float(np.mean(recall)),
        "macro_f1": float(np.mean(f1)),
        "per_class": {
            label: {
                "precision": float(precision[index]),
                "recall": float(recall[index]),
                "f1": float(f1[index]),
                "support": int(support[index]),
            }
            for index, label in enumerate(labels)
        },
    }


def fit_model(family, params, train_x, train_y):
    fit_started = time.perf_counter()
    scaler = None
    fit_x = train_x
    if family in {"rbf_svm", "mlp"}:
        scaler = StandardScaler()
        fit_x = scaler.fit_transform(train_x)

    model = make_classifier(family, params)
    if family == "mlp":
        weights = compute_sample_weight("balanced", train_y)
        model.fit(fit_x, train_y, sample_weight=weights)
    else:
        model.fit(fit_x, train_y)
    fit_seconds = time.perf_counter() - fit_started
    return {
        "family": family,
        "params": params,
        "model": model,
        "scaler": scaler,
        "fit_seconds": fit_seconds,
    }


def select_model(family, train_split, validation_split, selection_indexes):
    validation_x = validation_split["x"][selection_indexes]
    validation_y = validation_split["y"][selection_indexes]
    candidate_records = []
    search_rows = []

    for params in MODEL_GRIDS[family]:
        record = fit_model(
            family,
            params,
            train_split["x"],
            train_split["y"],
        )
        transformed = transform_features(record, validation_x)
        predictions = record["model"].predict(transformed)
        scores = get_model_scores(record["model"], transformed)
        metrics = classification_metrics(validation_y, predictions)
        top3 = top_three_accuracy(
            validation_y,
            record["model"].classes_,
            scores,
        )
        metrics["top3_accuracy"] = top3
        candidate_records.append((record, metrics))
        search_rows.append({
            "model_family": family,
            "parameters": json.dumps(params, sort_keys=True),
            "validation_selection_accuracy": metrics["accuracy"],
            "validation_selection_macro_f1": metrics["macro_f1"],
            "validation_selection_top3_accuracy": top3,
            "training_seconds": record["fit_seconds"],
        })

    selected_record, selected_metrics = max(
        candidate_records,
        key=lambda item: (
            item[1]["macro_f1"],
            item[1]["accuracy"],
            -item[0]["fit_seconds"],
        ),
    )
    return selected_record, selected_metrics, search_rows


def select_confidence_threshold(
    actual,
    predicted,
    confidence,
    target_precision,
    min_accepted=MIN_VALIDATION_ACCEPTED,
):
    best = None
    for threshold in np.unique(confidence):
        accepted = confidence >= threshold
        accepted_count = int(np.sum(accepted))
        if accepted_count < min_accepted:
            continue
        precision = float(np.mean(predicted[accepted] == actual[accepted]))
        if precision < target_precision:
            continue
        coverage = float(np.mean(accepted))
        if best is None or coverage > best["coverage"]:
            best = {
                "threshold": float(threshold),
                "accepted_precision": precision,
                "coverage": coverage,
                "rejection_rate": 1.0 - coverage,
                "accepted_count": accepted_count,
            }
    return best


def expected_calibration_error(actual, probabilities, classes, bins=10):
    confidence = np.max(probabilities, axis=1)
    predicted = classes[np.argmax(probabilities, axis=1)]
    correct = (predicted == actual).astype(float)
    edges = np.linspace(0.0, 1.0, bins + 1)
    error = 0.0
    for index in range(bins):
        if index == bins - 1:
            in_bin = (confidence >= edges[index]) & (confidence <= edges[index + 1])
        else:
            in_bin = (confidence >= edges[index]) & (confidence < edges[index + 1])
        if np.any(in_bin):
            error += (
                np.mean(in_bin)
                * abs(np.mean(correct[in_bin]) - np.mean(confidence[in_bin]))
            )
    return float(error)


def probability_metrics(actual, probabilities, classes):
    if probabilities is None:
        return None
    one_hot = np.column_stack([
        (actual == label).astype(float) for label in classes
    ])
    predicted = classes[np.argmax(probabilities, axis=1)]
    return {
        "multiclass_brier": float(np.mean(np.sum(
            (probabilities - one_hot) ** 2,
            axis=1,
        ))),
        "log_loss": float(log_loss(actual, probabilities, labels=classes)),
        "top_label_ece_10_bins": expected_calibration_error(
            actual,
            probabilities,
            classes,
        ),
        "top_label_accuracy": float(np.mean(predicted == actual)),
    }


def time_inference(call, sample_count, repeats=7):
    call()
    durations = []
    for _ in range(repeats):
        started = time.perf_counter()
        call()
        durations.append(time.perf_counter() - started)
    return {
        "median_batch_seconds": float(statistics.median(durations)),
        "median_milliseconds_per_sample": float(
            statistics.median(durations) * 1000 / sample_count
        ),
        "repeats": repeats,
    }


def write_confusion(path, actual, predicted, labels, include_uncertain=False):
    columns = [*labels, *([UNCERTAIN] if include_uncertain else [])]
    with path.open("w", newline="", encoding="utf-8") as output_file:
        writer = csv.writer(output_file)
        writer.writerow(["Actual / Predicted", *columns])
        for actual_label in labels:
            writer.writerow([
                actual_label,
                *[
                    int(np.sum(
                        (actual == actual_label) & (predicted == predicted_label)
                    ))
                    for predicted_label in columns
                ],
            ])


def write_model_metrics(path, actual, raw_predictions, accepted_predictions):
    raw_metrics = classification_metrics(actual, raw_predictions)
    accepted_metrics = classification_metrics(actual, accepted_predictions)
    with path.open("w", newline="", encoding="utf-8") as output_file:
        fields = [
            "mudra",
            "support",
            "raw_precision",
            "raw_recall",
            "raw_f1",
            "accepted_precision",
            "accepted_recall",
            "accepted_f1",
            "rejection_rate",
        ]
        writer = csv.DictWriter(output_file, fieldnames=fields)
        writer.writeheader()
        for label in CLASS_LABELS:
            support = raw_metrics["per_class"][label]["support"]
            rejected_count = int(np.sum(
                (actual == label) & (accepted_predictions == UNCERTAIN)
            ))
            writer.writerow({
                "mudra": label,
                "support": support,
                "raw_precision": raw_metrics["per_class"][label]["precision"],
                "raw_recall": raw_metrics["per_class"][label]["recall"],
                "raw_f1": raw_metrics["per_class"][label]["f1"],
                "accepted_precision": accepted_metrics["per_class"][label]["precision"],
                "accepted_recall": accepted_metrics["per_class"][label]["recall"],
                "accepted_f1": accepted_metrics["per_class"][label]["f1"],
                "rejection_rate": rejected_count / support if support else 0.0,
            })


def write_predictions(path, split, raw_predictions, calibrated_predictions,
                      confidence, accepted_predictions, threshold):
    with path.open("w", newline="", encoding="utf-8") as output_file:
        fields = [
            "source_folder",
            "filename",
            "actual_mudra",
            "raw_prediction",
            "calibrated_prediction",
            "calibrated_confidence",
            "accepted_prediction",
            "confidence_threshold",
            "content_group",
        ]
        writer = csv.DictWriter(output_file, fieldnames=fields)
        writer.writeheader()
        for index, row in enumerate(split["rows"]):
            writer.writerow({
                "source_folder": row["source_folder"],
                "filename": row["filename"],
                "actual_mudra": split["y"][index],
                "raw_prediction": raw_predictions[index],
                "calibrated_prediction": calibrated_predictions[index],
                "calibrated_confidence": f"{confidence[index]:.8f}",
                "accepted_prediction": accepted_predictions[index],
                "confidence_threshold": (
                    f"{threshold:.8f}" if threshold is not None else ""
                ),
                "content_group": split["groups"][index],
            })


def save_split_manifest(output_dir, splits, validation_roles):
    role_by_group = {}
    validation = splits["validation"]
    for role, indexes in validation_roles.items():
        for index in indexes:
            role_by_group[validation["groups"][index]] = role

    manifest_path = output_dir / "grouped_split_manifest.csv"
    with manifest_path.open("w", newline="", encoding="utf-8") as output_file:
        fields = [
            "partition",
            "validation_role",
            "source_folder",
            "filename",
            "mudra",
            "content_group",
        ]
        writer = csv.DictWriter(output_file, fieldnames=fields)
        writer.writeheader()
        for partition, split in splits.items():
            for index, row in enumerate(split["rows"]):
                group = split["groups"][index]
                writer.writerow({
                    "partition": partition,
                    "validation_role": role_by_group.get(group, ""),
                    "source_folder": row["source_folder"],
                    "filename": row["filename"],
                    "mudra": split["y"][index],
                    "content_group": group,
                })
    return manifest_path


def write_search_results(path, rows):
    fields = [
        "model_family",
        "parameters",
        "validation_selection_accuracy",
        "validation_selection_macro_f1",
        "validation_selection_top3_accuracy",
        "training_seconds",
    ]
    with path.open("w", newline="", encoding="utf-8") as output_file:
        writer = csv.DictWriter(output_file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def write_rows_csv(path, rows):
    if not rows:
        raise ValueError(f"No rows to write to {path}")
    with path.open("w", newline="", encoding="utf-8") as output_file:
        writer = csv.DictWriter(output_file, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def write_baseline_predictions(path, split, ranked, accepted):
    with path.open("w", newline="", encoding="utf-8") as output_file:
        fields = [
            "source_folder",
            "filename",
            "actual_mudra",
            "predicted_mudra",
            "similarity",
            "runner_up_mudra",
            "runner_up_similarity",
            "accepted_prediction",
            "content_group",
        ]
        writer = csv.DictWriter(output_file, fieldnames=fields)
        writer.writeheader()
        for index, row in enumerate(split["rows"]):
            order = ranked["order"][index]
            writer.writerow({
                "source_folder": row["source_folder"],
                "filename": row["filename"],
                "actual_mudra": split["y"][index],
                "predicted_mudra": ranked["predicted"][index],
                "similarity": f"{ranked['top_scores'][index]:.8f}",
                "runner_up_mudra": ranked["classes"][order[1]],
                "runner_up_similarity": f"{ranked['scores'][index, order[1]]:.8f}",
                "accepted_prediction": accepted[index],
                "content_group": split["groups"][index],
            })


def write_report(path, data):
    summary = data["summary"]
    report_lines = [
        "# Offline Mudra Classifier Benchmark",
        "",
        "## Protocol",
        "",
        "- All models use the same normalized 63-value MediaPipe landmark representation and the same 28 canonical labels.",
        "- Partitions are the deterministic content-disjoint grouped split from `evaluate_recognition_robustness.py` (seed 2026): "
        f"{data['split_counts']['train']} train, {data['split_counts']['validation']} validation, "
        f"{data['split_counts']['test']} test examples. Exact/perceptual content groups do not cross partitions.",
        "- Existing `dataset/splits/*.csv` were inspected and are random image-level splits from `split_dataset.py`; the audit found duplicate leakage across image splits, so those files were not used.",
        "- Validation is split into three group-disjoint roles (seed 2027): hyperparameter selection, probability calibration, and rejection-threshold selection. The test partition is used only for final reported metrics and inference timing.",
        "- Training-data-only preprocessing: StandardScaler is fit only on training examples for RBF-SVM and MLP. Random Forest receives the same 63 inputs without scaling. Class weighting is balanced for SVM, balanced-subsample for Random Forest, and balanced training sample weights for MLP.",
        "- Class selection uses validation macro-F1, then accuracy, then shorter fit time. The rejection policy chooses the greatest coverage meeting at least 95% validation accepted precision with at least 20 accepted validation examples.",
        "- Model scores and calibrated probabilities are not guaranteed correctness. The baseline's cosine similarity is not a probability.",
        "",
        "## Final test comparison",
        "",
        "| Model | Selected settings | Accuracy | Macro-F1 | Top-3 | Test accepted precision | Test rejection | Inference ms/sample | Fit seconds |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for model_name, result in summary.items():
        threshold_result = result.get("threshold_metrics")
        accepted_precision = (
            f"{threshold_result['test_accepted_precision']:.2%}"
            if threshold_result else "No 95% policy"
        )
        rejection = (
            f"{threshold_result['test_rejection_rate']:.2%}"
            if threshold_result else "—"
        )
        report_lines.append(
            f"| {model_name} | `{json.dumps(result['parameters'], sort_keys=True)}` "
            f"| {result['test_metrics']['accuracy']:.2%} "
            f"| {result['test_metrics']['macro_f1']:.2%} "
            f"| {result['test_metrics']['top3_accuracy']:.2%} "
            f"| {accepted_precision} | {rejection} "
            f"| {result['inference']['median_milliseconds_per_sample']:.4f} "
            f"| {result['training_seconds']:.2f} |"
        )

    report_lines.extend([
        "",
        "Accuracy and macro-F1 are for raw top-1 model predictions before rejection. Rejection metrics use calibrated confidence with a threshold selected on the separate validation threshold-tuning fold. The baseline uses the existing 0.99 cosine similarity cutoff.",
        "",
        "## Per-class test recall",
        "",
        "| Mudra | " + " | ".join(summary.keys()) + " |",
        "|---|" + "---:|" * len(summary),
    ])
    per_class = data["per_class"]
    for label in CLASS_LABELS:
        recall_values = [
            f"{per_class[model_name][label]['recall']:.2%}"
            for model_name in summary
        ]
        report_lines.append(f"| {label} | " + " | ".join(recall_values) + " |")

    report_lines.extend([
        "",
        "## Pathaka and Aralam",
        "",
        "| Model | Pathaka test recall | Pathaka → Aralam | Aralam test recall | Aralam → Pathaka |",
        "|---|---:|---:|---:|---:|",
    ])
    for model_name, result in summary.items():
        pair = result["pathaka_aralam"]
        report_lines.append(
            f"| {model_name} | {pair['Pathaka']['recall']:.2%} "
            f"| {pair['Pathaka_to_Aralam']} "
            f"| {pair['Aralam']['recall']:.2%} "
            f"| {pair['Aralam_to_Pathaka']} |"
        )
    report_lines.extend([
        "",
        "The row-level file `pathaka_aralam_test_predictions.csv` lists the actual, raw prediction, calibrated prediction, confidence, and rejection outcome for every Pathaka and Aralam test sample.",
        "",
        "## Difficult classes and common confusions",
        "",
    ])
    for model_name, result in summary.items():
        report_lines.append(
            f"- **{model_name}**, lowest raw test recall: "
            + ", ".join(
                f"{label} ({recall:.1%})"
                for label, recall in result["lowest_recall_classes"]
            )
            + "."
        )
        pairs = result["frequent_confusions"]
        if pairs:
            report_lines.append(
                "  Most frequent directed confusions: "
                + ", ".join(
                    f"{pair['actual']} → {pair['predicted']} ({pair['count']})"
                    for pair in pairs[:5]
                )
                + "."
            )

    report_lines.extend([
        "",
        "## Probability calibration",
        "",
        "Sigmoid calibration is fitted using only the dedicated validation calibration fold. The rejection threshold is selected on a separate validation fold. Test calibration metrics below are reported only after both choices are frozen.",
        "",
        "| Model | Confidence source | Calibration threshold | Test Brier (multiclass) | Test log loss | Test top-label ECE (10 bins) |",
        "|---|---|---:|---:|---:|---:|",
    ])
    for model_name, result in summary.items():
        calibration = result.get("calibration_metrics")
        threshold_result = result.get("threshold_metrics")
        if calibration:
            threshold_text = (
                f"{threshold_result['threshold']:.6f}"
                if threshold_result else "—"
            )
            report_lines.append(
                f"| {model_name} | {result['confidence_source']} "
                f"| {threshold_text} "
                f"| {calibration['multiclass_brier']:.5f} "
                f"| {calibration['log_loss']:.5f} "
                f"| {calibration['top_label_ece_10_bins']:.5f} |"
            )
        else:
            report_lines.append(
                f"| {model_name} | {result['confidence_source']} "
                "| — | — | — | — |"
            )

    report_lines.extend([
        "",
        "## Confusion matrices and artifacts",
        "",
        "Each model has a raw 28×28 confusion matrix and a rejection-aware matrix with an additional `UNCERTAIN` prediction column. Per-class metrics, predictions, validation search results, calibration measurements, model settings and the exact grouped split membership are saved beside this report.",
        "",
        "- `model_comparison.csv`",
        "- `per_class_metrics.csv` and `<model>_per_class.csv`",
        "- `confusion_matrices/<model>_raw.csv` and `confusion_matrices/<model>_accepted.csv`",
        "- `<model>_test_predictions.csv`",
        "- `pathaka_aralam_summary.csv` and `pathaka_aralam_test_predictions.csv`",
        "- `frequent_confusions.csv`, `calibration_metrics.csv`, `validation_model_search.csv`",
        "- `grouped_split_manifest.csv` and `benchmark_summary.json`",
        "",
        "## Recommendation",
        "",
        data["recommendation"],
        "",
        "## Limitations",
        "",
        "- The source dataset has no performer identifiers. Content-disjoint groups prevent exact/near-duplicate leakage, but do not establish performer-independent generalization.",
        "- The 28-class test set is a static-image sample, not a live webcam or multi-condition evaluation. Lighting, camera angle, distance, hand size and performer diversity are not represented as verified strata.",
        "- 4,176 source images have no processed landmark row; per-image extraction skip reasons were not saved.",
        "- One 18-file exact-duplicate component contains Aralam/Shukatundam conflicting labels and was excluded by the existing grouped split procedure rather than relabeled.",
        "- Timings are local CPU batch measurements from this machine and are not API or end-to-end webcam latency.",
        "- No model is integrated into production. Database records, stored vectors, API behavior, recognition thresholds and frontend files are unchanged.",
        "",
        "## Reproduction",
        "",
        "From `backend` in PowerShell:",
        "",
        "```powershell",
        "$env:MUDRA_DATASET_DIR = '<path-to-Bharatanatyam-Mudra-Dataset>'",
        ".\\venv\\Scripts\\python.exe benchmark_recognition_models.py",
        "```",
        "",
        "Optional output override:",
        "",
        "```powershell",
        ".\\venv\\Scripts\\python.exe benchmark_recognition_models.py --source-dir '<dataset-root>' --output-dir 'dataset\\evaluations\\recognition_classifier_benchmark'",
        "```",
        "",
        "The benchmark uses Python "
        + platform.python_version()
        + ", scikit-learn "
        + sklearn.__version__
        + ", and NumPy "
        + np.__version__
        + ". No new package was installed.",
        "",
    ])
    path.write_text("\n".join(report_lines), encoding="utf-8")


def json_safe(value):
    if isinstance(value, dict):
        return {key: json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_safe(item) for item in value]
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        return float(value)
    return value


def sha256_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as input_file:
        for chunk in iter(lambda: input_file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main():
    args = parse_args()
    if args.source_dir is None:
        raise ValueError(
            "Pass --source-dir or set MUDRA_DATASET_DIR to the original "
            "Bharatanatyam dataset folder."
        )
    source_dir = args.source_dir.resolve()
    if not source_dir.is_dir():
        raise FileNotFoundError(f"Dataset directory not found: {source_dir}")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    confusion_dir = args.output_dir / "confusion_matrices"
    confusion_dir.mkdir(parents=True, exist_ok=True)

    processed_rows = load_processed_rows(source_dir)
    audit, _, _, _, processed_groups, components, _ = audit_source_images(
        source_dir,
        processed_rows,
    )
    splits, conflicts = create_content_disjoint_split(
        processed_groups,
        components,
    )
    if conflicts:
        expected_conflicts = audit["conflicting_label_content_groups"]
        if len(conflicts) != expected_conflicts:
            raise RuntimeError("Grouped split conflict count changed.")
    if any(set(split["y"]) != set(CLASS_LABELS) for split in splits.values()):
        raise ValueError("A grouped partition is missing a mudra label.")

    validation_roles = make_validation_roles(splits["validation"])
    manifest_path = save_split_manifest(args.output_dir, splits, validation_roles)
    selection_indexes = validation_roles["model_selection"]
    calibration_indexes = validation_roles["calibration"]
    threshold_indexes = validation_roles["threshold_tuning"]

    test_x = splits["test"]["x"]
    test_y = splits["test"]["y"]
    model_records = {}
    search_rows = []
    for family in MODEL_GRIDS:
        selected, validation_metrics, family_search = select_model(
            family,
            splits["train"],
            splits["validation"],
            selection_indexes,
        )
        model_records[family] = {
            **selected,
            "validation_selection_metrics": validation_metrics,
        }
        search_rows.extend(family_search)

    search_rows_path = args.output_dir / "validation_model_search.csv"
    write_search_results(search_rows_path, search_rows)

    classes = np.asarray(CLASS_LABELS)
    summary = {}
    per_class_results = {}
    frequent_confusion_rows = []
    calibration_rows = []
    pathaka_rows = []

    baseline_ranked = rank_class_scores(
        test_x,
        splits["train"]["x"],
        splits["train"]["y"],
        classes,
    )
    baseline_raw_predictions = baseline_ranked["predicted"]
    baseline_accepted = np.where(
        baseline_ranked["top_scores"] >= CONFIDENCE_THRESHOLD,
        baseline_raw_predictions,
        UNCERTAIN,
    )
    baseline_raw_metrics = classification_metrics(test_y, baseline_raw_predictions)
    baseline_accepted_metrics = classification_metrics(test_y, baseline_accepted)
    baseline_timing = time_inference(
        lambda: rank_class_scores(
            test_x,
            splits["train"]["x"],
            splits["train"]["y"],
            classes,
        ),
        len(test_y),
    )
    baseline_summary = {
        "parameters": {"method": "maximum cosine similarity per class"},
        "training_seconds": 0.0,
        "inference": baseline_timing,
        "test_metrics": {
            **{
                key: value
                for key, value in baseline_raw_metrics.items()
                if key != "per_class"
            },
            "top3_accuracy": top_three_accuracy(
                test_y,
                baseline_ranked["classes"],
                baseline_ranked["scores"],
            ),
        },
        "threshold_metrics": {
            "threshold": CONFIDENCE_THRESHOLD,
            "validation_accepted_precision": None,
            "validation_coverage": None,
            "test_accepted_precision": float(np.mean(
                baseline_raw_predictions[
                    baseline_ranked["top_scores"] >= CONFIDENCE_THRESHOLD
                ]
                == test_y[
                    baseline_ranked["top_scores"] >= CONFIDENCE_THRESHOLD
                ]
            )),
            "test_coverage": float(np.mean(
                baseline_ranked["top_scores"] >= CONFIDENCE_THRESHOLD
            )),
            "test_rejection_rate": float(np.mean(
                baseline_ranked["top_scores"] < CONFIDENCE_THRESHOLD
            )),
        },
        "calibration_metrics": None,
        "confidence_source": "raw cosine similarity (not calibrated)",
        "pathaka_aralam": {
            "Pathaka": {
                "recall": baseline_raw_metrics["per_class"]["Pathaka"]["recall"],
                "support": int(np.sum(test_y == "Pathaka")),
            },
            "Aralam": {
                "recall": baseline_raw_metrics["per_class"]["Aralam"]["recall"],
                "support": int(np.sum(test_y == "Aralam")),
            },
            "Pathaka_to_Aralam": int(np.sum(
                (test_y == "Pathaka") & (baseline_raw_predictions == "Aralam")
            )),
            "Aralam_to_Pathaka": int(np.sum(
                (test_y == "Aralam") & (baseline_raw_predictions == "Pathaka")
            )),
        },
        "lowest_recall_classes": sorted(
            [
                (label, baseline_raw_metrics["per_class"][label]["recall"])
                for label in CLASS_LABELS
            ],
            key=lambda item: (item[1], item[0]),
        )[:5],
        "frequent_confusions": [],
    }
    summary["nearest_reference_baseline"] = baseline_summary
    per_class_results["nearest_reference_baseline"] = {
        label: {
            **baseline_raw_metrics["per_class"][label],
            "accepted_precision": baseline_accepted_metrics["per_class"][label]["precision"],
            "accepted_recall": baseline_accepted_metrics["per_class"][label]["recall"],
            "accepted_f1": baseline_accepted_metrics["per_class"][label]["f1"],
            "rejection_rate": float(np.mean(
                (test_y == label) & (baseline_accepted == UNCERTAIN)
            ) / max(1, np.sum(test_y == label))),
        }
        for label in CLASS_LABELS
    }
    write_confusion(
        confusion_dir / "nearest_reference_baseline_raw.csv",
        test_y,
        baseline_raw_predictions,
        CLASS_LABELS,
    )
    write_confusion(
        confusion_dir / "nearest_reference_baseline_accepted.csv",
        test_y,
        baseline_accepted,
        CLASS_LABELS,
        include_uncertain=True,
    )
    write_model_metrics(
        args.output_dir / "nearest_reference_baseline_per_class.csv",
        test_y,
        baseline_raw_predictions,
        baseline_accepted,
    )
    write_baseline_predictions(
        args.output_dir / "nearest_reference_baseline_test_predictions.csv",
        splits["test"],
        baseline_ranked,
        baseline_accepted,
    )

    baseline_rows = []
    for index, row in enumerate(splits["test"]["rows"]):
        if test_y[index] in {"Pathaka", "Aralam"}:
            baseline_rows.append({
                "model": "nearest_reference_baseline",
                "source_folder": row["source_folder"],
                "filename": row["filename"],
                "actual_mudra": test_y[index],
                "raw_prediction": baseline_raw_predictions[index],
                "cosine_similarity": baseline_ranked["top_scores"][index],
                "accepted_prediction": baseline_accepted[index],
                "runner_up_mudra": classes[baseline_ranked["order"][index, 1]],
                "runner_up_similarity": baseline_ranked["scores"][
                    index,
                    baseline_ranked["order"][index, 1],
                ],
            })
    baseline_confusions = []
    for actual_label in CLASS_LABELS:
        for predicted_label in CLASS_LABELS:
            count = int(np.sum(
                (test_y == actual_label)
                & (baseline_raw_predictions == predicted_label)
            ))
            if actual_label != predicted_label and count:
                baseline_confusions.append({
                    "model": "nearest_reference_baseline",
                    "actual": actual_label,
                    "predicted": predicted_label,
                    "count": count,
                })
    baseline_confusions.sort(
        key=lambda item: (-item["count"], item["actual"], item["predicted"])
    )
    baseline_summary["frequent_confusions"] = baseline_confusions[:10]
    frequent_confusion_rows.extend(baseline_confusions[:10])
    pathaka_rows.append({
        "model": "nearest_reference_baseline",
        "pathaka_support": int(np.sum(test_y == "Pathaka")),
        "pathaka_correct": int(np.sum(
            (test_y == "Pathaka") & (baseline_raw_predictions == "Pathaka")
        )),
        "pathaka_to_aralam": int(np.sum(
            (test_y == "Pathaka") & (baseline_raw_predictions == "Aralam")
        )),
        "pathaka_recall": baseline_raw_metrics["per_class"]["Pathaka"]["recall"],
        "aralam_support": int(np.sum(test_y == "Aralam")),
        "aralam_correct": int(np.sum(
            (test_y == "Aralam") & (baseline_raw_predictions == "Aralam")
        )),
        "aralam_to_pathaka": int(np.sum(
            (test_y == "Aralam") & (baseline_raw_predictions == "Pathaka")
        )),
        "aralam_recall": baseline_raw_metrics["per_class"]["Aralam"]["recall"],
        "calibrated_pathaka_probability_mean": "",
        "calibrated_aralam_probability_mean": "",
    })

    for family, record in model_records.items():
        model = record["model"]
        validation_calibration_x = transform_features(
            record,
            splits["validation"]["x"][calibration_indexes],
        )
        validation_calibration_y = splits["validation"]["y"][calibration_indexes]
        validation_threshold_x = transform_features(
            record,
            splits["validation"]["x"][threshold_indexes],
        )
        validation_threshold_y = splits["validation"]["y"][threshold_indexes]
        transformed_test_x = transform_features(record, test_x)

        calibration_started = time.perf_counter()
        calibrator = CalibratedClassifierCV(
            FrozenEstimator(model),
            method="sigmoid",
            cv=3,
        )
        calibrator.fit(validation_calibration_x, validation_calibration_y)
        calibration_seconds = time.perf_counter() - calibration_started

        validation_probabilities = calibrator.predict_proba(validation_threshold_x)
        validation_calibrated_predictions = calibrator.classes_[
            np.argmax(validation_probabilities, axis=1)
        ]
        validation_confidence = np.max(validation_probabilities, axis=1)
        threshold_metrics = select_confidence_threshold(
            validation_threshold_y,
            validation_calibrated_predictions,
            validation_confidence,
            VALIDATION_PRECISION_TARGET,
        )

        raw_test_predictions = model.predict(transformed_test_x)
        raw_test_scores = get_model_scores(model, transformed_test_x)
        calibrated_probabilities = calibrator.predict_proba(transformed_test_x)
        calibrated_predictions = calibrator.classes_[
            np.argmax(calibrated_probabilities, axis=1)
        ]
        calibrated_confidence = np.max(calibrated_probabilities, axis=1)
        accepted_test_predictions = (
            np.where(
                calibrated_confidence >= threshold_metrics["threshold"],
                calibrated_predictions,
                UNCERTAIN,
            )
            if threshold_metrics else np.full(len(test_y), UNCERTAIN, dtype=object)
        )
        raw_metrics = classification_metrics(test_y, raw_test_predictions)
        accepted_metrics = classification_metrics(test_y, accepted_test_predictions)
        if threshold_metrics:
            test_accepted_mask = calibrated_confidence >= threshold_metrics["threshold"]
            threshold_metrics.update({
                "validation_accepted_precision": threshold_metrics[
                    "accepted_precision"
                ],
                "validation_coverage": threshold_metrics["coverage"],
                "test_accepted_precision": (
                    float(np.mean(
                        calibrated_predictions[test_accepted_mask]
                        == test_y[test_accepted_mask]
                    ))
                    if np.any(test_accepted_mask) else 0.0
                ),
                "test_coverage": float(np.mean(test_accepted_mask)),
                "test_rejection_rate": float(np.mean(~test_accepted_mask)),
            })
        raw_top3 = top_three_accuracy(
            test_y,
            model.classes_,
            raw_test_scores,
        )
        calibrated_metrics = probability_metrics(
            test_y,
            calibrated_probabilities,
            calibrator.classes_,
        )
        raw_probabilities = (
            model.predict_proba(transformed_test_x)
            if hasattr(model, "predict_proba")
            else None
        )
        raw_probability_metrics = probability_metrics(
            test_y,
            raw_probabilities,
            model.classes_,
        )

        def inference_call():
            transformed = transform_features(record, test_x)
            calibrator.predict_proba(transformed)

        inference = time_inference(inference_call, len(test_y))
        model_name = family
        summary[model_name] = {
            "parameters": record["params"],
            "training_seconds": record["fit_seconds"],
            "calibration_seconds": calibration_seconds,
            "inference": inference,
            "test_metrics": {
                **{
                    key: value
                    for key, value in raw_metrics.items()
                    if key != "per_class"
                },
                "top3_accuracy": raw_top3,
            },
            "threshold_metrics": threshold_metrics,
            "calibration_metrics": calibrated_metrics,
            "raw_probability_metrics": raw_probability_metrics,
            "confidence_source": (
                "validation-fitted sigmoid-calibrated class probabilities"
            ),
            "validation_selection_metrics": {
                key: value
                for key, value in record["validation_selection_metrics"].items()
                if key != "per_class"
            },
        }
        per_class_results[model_name] = {
            label: {
                **raw_metrics["per_class"][label],
                "accepted_precision": accepted_metrics["per_class"][label]["precision"],
                "accepted_recall": accepted_metrics["per_class"][label]["recall"],
                "accepted_f1": accepted_metrics["per_class"][label]["f1"],
                "rejection_rate": float(np.sum(
                    (test_y == label)
                    & (accepted_test_predictions == UNCERTAIN)
                ) / max(1, np.sum(test_y == label))),
            }
            for label in CLASS_LABELS
        }

        raw_confusion_path = confusion_dir / f"{family}_raw.csv"
        accepted_confusion_path = confusion_dir / f"{family}_accepted.csv"
        write_confusion(
            raw_confusion_path,
            test_y,
            raw_test_predictions,
            CLASS_LABELS,
        )
        write_confusion(
            accepted_confusion_path,
            test_y,
            accepted_test_predictions,
            CLASS_LABELS,
            include_uncertain=True,
        )
        write_model_metrics(
            args.output_dir / f"{family}_per_class.csv",
            test_y,
            raw_test_predictions,
            accepted_test_predictions,
        )
        write_predictions(
            args.output_dir / f"{family}_test_predictions.csv",
            splits["test"],
            raw_test_predictions,
            calibrated_predictions,
            calibrated_confidence,
            accepted_test_predictions,
            threshold_metrics["threshold"] if threshold_metrics else None,
        )

        p_index = list(model.classes_).index("Pathaka")
        a_index = list(model.classes_).index("Aralam")
        pathaka_mask = test_y == "Pathaka"
        aralam_mask = test_y == "Aralam"
        pathaka_rows.append({
            "model": family,
            "pathaka_support": int(np.sum(pathaka_mask)),
            "pathaka_correct": int(np.sum(
                pathaka_mask & (raw_test_predictions == "Pathaka")
            )),
            "pathaka_to_aralam": int(np.sum(
                pathaka_mask & (raw_test_predictions == "Aralam")
            )),
            "pathaka_recall": raw_metrics["per_class"]["Pathaka"]["recall"],
            "aralam_support": int(np.sum(aralam_mask)),
            "aralam_correct": int(np.sum(
                aralam_mask & (raw_test_predictions == "Aralam")
            )),
            "aralam_to_pathaka": int(np.sum(
                aralam_mask & (raw_test_predictions == "Pathaka")
            )),
            "aralam_recall": raw_metrics["per_class"]["Aralam"]["recall"],
            "calibrated_pathaka_probability_mean": float(
                np.mean(calibrated_probabilities[pathaka_mask, p_index])
            ),
            "calibrated_aralam_probability_mean": float(
                np.mean(calibrated_probabilities[aralam_mask, a_index])
            ),
        })
        for index, row in enumerate(splits["test"]["rows"]):
            if test_y[index] in {"Pathaka", "Aralam"}:
                baseline_rows.append({
                    "model": family,
                    "source_folder": row["source_folder"],
                    "filename": row["filename"],
                    "actual_mudra": test_y[index],
                    "raw_prediction": raw_test_predictions[index],
                    "cosine_similarity": "",
                    "accepted_prediction": accepted_test_predictions[index],
                    "runner_up_mudra": classes[
                        np.argsort(-raw_test_scores[index])[1]
                    ],
                    "runner_up_similarity": raw_test_scores[
                        index,
                        np.argsort(-raw_test_scores[index])[1],
                    ],
                    "calibrated_prediction": calibrated_predictions[index],
                    "calibrated_confidence": calibrated_confidence[index],
                })

        calibration_rows.extend([
            {
                "model": family,
                "score_type": "raw predict_proba",
                **(raw_probability_metrics or {}),
            },
            {
                "model": family,
                "score_type": "validation-fitted sigmoid probabilities",
                **(calibrated_metrics or {}),
            },
        ])

        test_predictions_path = args.output_dir / f"{family}_test_predictions.csv"
        if not test_predictions_path.is_file():
            raise RuntimeError(f"Prediction output was not written: {test_predictions_path}")

        result_pairs = []
        for actual_label in CLASS_LABELS:
            for predicted_label in CLASS_LABELS:
                count = int(np.sum(
                    (test_y == actual_label)
                    & (raw_test_predictions == predicted_label)
                ))
                if actual_label != predicted_label and count:
                    result_pairs.append({
                        "model": family,
                        "actual": actual_label,
                        "predicted": predicted_label,
                        "count": count,
                    })
        result_pairs.sort(key=lambda item: (-item["count"], item["actual"], item["predicted"]))
        summary[model_name]["frequent_confusions"] = result_pairs[:10]
        frequent_confusion_rows.extend(result_pairs[:10])
        summary[model_name]["lowest_recall_classes"] = sorted(
            [
                (label, raw_metrics["per_class"][label]["recall"])
                for label in CLASS_LABELS
            ],
            key=lambda item: (item[1], item[0]),
        )[:5]
        summary[model_name]["pathaka_aralam"] = {
            "Pathaka": {
                "recall": raw_metrics["per_class"]["Pathaka"]["recall"],
                "support": int(np.sum(pathaka_mask)),
            },
            "Aralam": {
                "recall": raw_metrics["per_class"]["Aralam"]["recall"],
                "support": int(np.sum(aralam_mask)),
            },
            "Pathaka_to_Aralam": int(np.sum(
                pathaka_mask & (raw_test_predictions == "Aralam")
            )),
            "Aralam_to_Pathaka": int(np.sum(
                aralam_mask & (raw_test_predictions == "Pathaka")
            )),
        }

    pathaka_aralam_path = args.output_dir / "pathaka_aralam_test_predictions.csv"
    with pathaka_aralam_path.open("w", newline="", encoding="utf-8") as output_file:
        fields = [
            "model",
            "source_folder",
            "filename",
            "actual_mudra",
            "raw_prediction",
            "cosine_similarity",
            "accepted_prediction",
            "runner_up_mudra",
            "runner_up_similarity",
            "calibrated_prediction",
            "calibrated_confidence",
        ]
        writer = csv.DictWriter(output_file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(baseline_rows)

    write_rows_csv(args.output_dir / "calibration_metrics.csv", calibration_rows)
    with (args.output_dir / "pathaka_aralam_summary.csv").open(
        "w",
        newline="",
        encoding="utf-8",
    ) as output_file:
        fields = list(pathaka_rows[0].keys())
        writer = csv.DictWriter(output_file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(pathaka_rows)

    with (args.output_dir / "model_comparison.csv").open(
        "w",
        newline="",
        encoding="utf-8",
    ) as output_file:
        fields = [
            "model",
            "parameters",
            "test_accuracy",
            "test_macro_f1",
            "test_macro_recall",
            "test_top3_accuracy",
            "acceptance_threshold",
            "threshold_basis",
            "validation_accepted_precision",
            "validation_coverage",
            "test_accepted_precision",
            "test_coverage",
            "test_rejection_rate",
            "inference_median_ms_per_sample",
            "training_seconds",
            "calibration_seconds",
        ]
        writer = csv.DictWriter(output_file, fieldnames=fields)
        writer.writeheader()
        for model_name, result in summary.items():
            threshold_result = result["threshold_metrics"]
            writer.writerow({
                "model": model_name,
                "parameters": json.dumps(result["parameters"], sort_keys=True),
                "test_accuracy": result["test_metrics"]["accuracy"],
                "test_macro_f1": result["test_metrics"]["macro_f1"],
                "test_macro_recall": result["test_metrics"]["macro_recall"],
                "test_top3_accuracy": result["test_metrics"]["top3_accuracy"],
                "acceptance_threshold": (
                    threshold_result["threshold"] if threshold_result else ""
                ),
                "threshold_basis": (
                    "existing cosine similarity >=0.99"
                    if model_name == "nearest_reference_baseline"
                    else "95% validation accepted-precision target"
                ),
                "test_accepted_precision": (
                    threshold_result["test_accepted_precision"] if threshold_result else ""
                ),
                "test_coverage": (
                    threshold_result["test_coverage"] if threshold_result else ""
                ),
                "test_rejection_rate": (
                    threshold_result["test_rejection_rate"] if threshold_result else ""
                ),
                "validation_accepted_precision": (
                    threshold_result["validation_accepted_precision"]
                    if threshold_result else ""
                ),
                "validation_coverage": (
                    threshold_result["validation_coverage"]
                    if threshold_result else ""
                ),
                "inference_median_ms_per_sample": (
                    result["inference"]["median_milliseconds_per_sample"]
                ),
                "training_seconds": result["training_seconds"],
                "calibration_seconds": result.get("calibration_seconds", 0.0),
            })

    with (args.output_dir / "per_class_metrics.csv").open(
        "w",
        newline="",
        encoding="utf-8",
    ) as output_file:
        fields = [
            "model",
            "mudra",
            "support",
            "raw_precision",
            "raw_recall",
            "raw_f1",
            "accepted_precision",
            "accepted_recall",
            "accepted_f1",
            "rejection_rate",
        ]
        writer = csv.DictWriter(output_file, fieldnames=fields)
        writer.writeheader()
        for model_name, model_metrics in per_class_results.items():
            for label in CLASS_LABELS:
                metrics = model_metrics[label]
                writer.writerow({
                    "model": model_name,
                    "mudra": label,
                    "support": metrics["support"],
                    "raw_precision": metrics["precision"],
                    "raw_recall": metrics["recall"],
                    "raw_f1": metrics["f1"],
                    "accepted_precision": metrics["accepted_precision"],
                    "accepted_recall": metrics["accepted_recall"],
                    "accepted_f1": metrics["accepted_f1"],
                    "rejection_rate": metrics["rejection_rate"],
                })
    with (args.output_dir / "frequent_confusions.csv").open(
        "w",
        newline="",
        encoding="utf-8",
    ) as output_file:
        fields = ["model", "actual", "predicted", "count"]
        writer = csv.DictWriter(output_file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(frequent_confusion_rows)

    summary_path = args.output_dir / "benchmark_summary.json"
    metadata = {
        "created_by": Path(__file__).name,
        "python_version": platform.python_version(),
        "scikit_learn_version": sklearn.__version__,
        "numpy_version": np.__version__,
        "random_state": RANDOM_STATE,
        "validation_role_seed": VALIDATION_ROLE_SEED,
        "validation_precision_target": VALIDATION_PRECISION_TARGET,
        "minimum_validation_accepted": MIN_VALIDATION_ACCEPTED,
        "confidence_calibration": (
            "sigmoid fitted on validation calibration fold only"
        ),
        "split_counts": {
            name: int(len(split["y"])) for name, split in splits.items()
        },
        "class_labels": CLASS_LABELS,
        "source_image_audit": audit,
        "conflicting_label_groups_excluded": len(conflicts),
        "processed_landmarks_sha256": sha256_file(
            BACKEND_DIR
            / "dataset"
            / "processed_landmarks"
            / "landmarks.csv"
        ),
        "grouped_split_manifest": str(manifest_path.name),
        "summary": summary,
        "per_class": per_class_results,
        "recommendation": "",
    }
    ranked_models = sorted(
        (
            (name, value)
            for name, value in summary.items()
            if name != "nearest_reference_baseline"
        ),
        key=lambda item: (
            item[1]["validation_selection_metrics"]["macro_f1"],
            item[1]["validation_selection_metrics"]["accuracy"],
        ),
        reverse=True,
    )
    best_name, best_result = ranked_models[0]
    baseline_test = summary["nearest_reference_baseline"]["test_metrics"]
    candidate_test = best_result["test_metrics"]
    if (
        candidate_test["macro_f1"] > baseline_test["macro_f1"]
        and candidate_test["accuracy"] >= baseline_test["accuracy"]
    ):
        metadata["recommendation"] = (
            f"{best_name} is the strongest candidate selected by validation "
            "macro-F1 and also exceeds the nearest-reference baseline on "
            "both test macro-F1 and accuracy. This supports a future shadow "
            "evaluation only; it is not production approval."
        )
    else:
        metadata["recommendation"] = (
            "No candidate selected by validation demonstrates simultaneous "
            "test macro-F1 and accuracy gains over the nearest-reference "
            "baseline. Keep the existing classifier; collect more "
            "performer-diverse data before another model decision."
        )
    summary_path.write_text(
        json.dumps(json_safe(metadata), indent=2),
        encoding="utf-8",
    )
    report_path = args.output_dir / "BENCHMARK_REPORT.md"
    write_report(report_path, metadata)

    print(json.dumps({
        "report": str(report_path.resolve()),
        "summary": str(summary_path.resolve()),
        "output_directory": str(args.output_dir.resolve()),
        "models": {
            name: {
                "test_accuracy": result["test_metrics"]["accuracy"],
                "test_macro_f1": result["test_metrics"]["macro_f1"],
                "test_rejection_rate": (
                    result["threshold_metrics"]["test_rejection_rate"]
                    if result["threshold_metrics"] else None
                ),
            }
            for name, result in summary.items()
        },
        "recommendation": metadata["recommendation"],
    }, indent=2))


if __name__ == "__main__":
    main()
