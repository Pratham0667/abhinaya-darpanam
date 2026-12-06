import numpy as np

from evaluate_recognition_robustness import (
    build_perceptual_components,
    create_content_disjoint_split,
    pose_shape_features,
    similarity_margin_mask,
    select_validation_margin,
)


def test_perceptual_components_group_near_duplicates_only():
    comparison_image = np.zeros((64, 64), dtype=np.float32)
    distant_hash = sum(1 << bit for bit in range(13, 18))
    components, _, _ = build_perceptual_components(
        {"image-a": [], "image-b": [], "image-c": []},
        {
            "image-a": (0, comparison_image),
            "image-b": (1, comparison_image),
            "image-c": (distant_hash, comparison_image),
        },
    )

    assert sorted(sorted(component) for component in components.values()) == [
        ["image-a", "image-b"],
        ["image-c"],
    ]


def test_duplicate_group_split_has_no_group_leakage():
    labels = [f"class-{index}" for index in range(28)]
    processed_groups = {}
    components = {}
    for label in labels:
        for sample_index in range(20):
            image_hash = f"{label}-{sample_index}"
            processed_groups[image_hash] = [{
                "mudra": label,
                "source_folder": label,
                "filename": f"{sample_index}.jpg",
                "_vector": np.full(63, sample_index, dtype=np.float32),
            }]
            components[image_hash] = [image_hash]

    splits, conflicts = create_content_disjoint_split(
        processed_groups,
        components,
    )

    assert not conflicts
    assert all(set(split["y"]) == set(labels) for split in splits.values())
    group_sets = {
        name: set(split["groups"])
        for name, split in splits.items()
    }
    assert not group_sets["train"] & group_sets["validation"]
    assert not group_sets["train"] & group_sets["test"]
    assert not group_sets["validation"] & group_sets["test"]


def test_pose_shape_features_add_angles_and_relative_distances():
    vectors = np.zeros((2, 63), dtype=np.float32)

    features = pose_shape_features(vectors)

    assert features.shape == (2, 83)
    assert np.isfinite(features).all()


def test_similarity_margin_rejects_close_high_scoring_classes():
    ranked = {
        "top_scores": np.asarray([0.9910, 0.9987]),
        "scores": np.asarray([
            [0.9910, 0.9908],
            [0.9987, 0.9900],
        ]),
        "order": np.asarray([
            [0, 1],
            [0, 1],
        ]),
    }

    accepted = similarity_margin_mask(ranked, 0.99, 0.00486067)

    assert accepted.tolist() == [False, True]


def test_validation_margin_uses_precision_target_without_test_data():
    ranked = {
        "top_scores": np.asarray([0.995, 0.995, 0.994]),
        "scores": np.asarray([
            [0.995, 0.985],
            [0.995, 0.994],
            [0.994, 0.989],
        ]),
        "order": np.asarray([
            [0, 1],
            [0, 1],
            [0, 1],
        ]),
        "predicted": np.asarray(["Pathaka", "Aralam", "Pathaka"]),
    }

    calibration = select_validation_margin(
        ranked,
        np.asarray(["Pathaka", "Pathaka", "Pathaka"]),
        0.99,
        1.0,
    )

    assert calibration == {
        "minimum_similarity_margin": 0.0050000000000000044,
        "precision": 1.0,
        "coverage": 2 / 3,
    }
