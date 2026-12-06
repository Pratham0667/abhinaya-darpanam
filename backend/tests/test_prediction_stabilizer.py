import pytest

from app.services.prediction_stabilizer import (
    get_stabilization_settings,
    stabilize_frame_predictions,
)


def prediction(mudra_id, name, score, status="recognized"):
    return {
        "status": status,
        "mudra_id": mudra_id,
        "predicted_mudra": name,
        "similarity_score": score,
        "matches": [{
            "mudra_id": mudra_id,
            "mudra_name": name,
            "similarity_score": score,
        }],
    }


def no_hand():
    return {
        "status": "no_hand_detected",
        "predicted_mudra": None,
        "similarity_score": None,
        "matches": [],
    }


def test_aralam_wins_four_of_five_even_with_one_high_shukatundam_frame():
    frames = [
        prediction(22, "Shukatundam", 0.9907),
        prediction(2, "Aralam", 0.9910),
        prediction(2, "Aralam", 0.9905),
        prediction(2, "Aralam", 0.9912),
        prediction(2, "Aralam", 0.9908),
    ]

    result = stabilize_frame_predictions(frames, 5, 3, 0.8)

    assert result["status"] == "recognized"
    assert result["recognition"]["predicted_mudra"] == "Aralam"
    assert result["stabilization"]["agreement_count"] == 4
    assert result["stabilization"]["required_agreement_count"] == 4
    assert result["stabilization"]["valid_prediction_count"] == 5
    assert result["stabilization"]["representative_frame_index"] == 1
    assert len(result["stabilization"]["frame_predictions"]) == 5


def test_shukatundam_is_accepted_when_it_has_required_agreement():
    frames = [
        prediction(22, "Shukatundam", 0.9907),
        prediction(22, "Shukatundam", 0.9910),
        prediction(2, "Aralam", 0.9911),
        prediction(22, "Shukatundam", 0.9905),
        prediction(22, "Shukatundam", 0.9908),
    ]

    result = stabilize_frame_predictions(frames, 5, 3, 0.8)

    assert result["status"] == "recognized"
    assert result["recognition"]["predicted_mudra"] == "Shukatundam"
    assert result["stabilization"]["agreement_ratio"] == 0.8


def test_one_high_score_cannot_override_conflicting_frames():
    frames = [
        prediction(2, "Aralam", 0.998),
        prediction(22, "Shukatundam", 0.9907),
        prediction(22, "Shukatundam", 0.9910),
        prediction(2, "Aralam", 0.9892, status="uncertain"),
        prediction(22, "Shukatundam", 0.9905),
    ]

    result = stabilize_frame_predictions(frames, 5, 3, 0.8)

    assert result["status"] == "uncertain"
    assert result["stabilization"]["accepted"] is False
    assert result["stabilization"]["stabilized_mudra_name"] is None


def test_no_hand_frames_do_not_reduce_agreement():
    frames = [
        prediction(2, "Aralam", 0.991),
        no_hand(),
        prediction(2, "Aralam", 0.9908),
        no_hand(),
        prediction(2, "Aralam", 0.9911),
    ]

    result = stabilize_frame_predictions(frames, 5, 3, 0.8)

    assert result["status"] == "recognized"
    assert result["stabilization"]["valid_prediction_count"] == 3
    assert result["stabilization"]["hand_detected_frame_count"] == 3


def test_unstable_or_insufficient_windows_are_uncertain_but_empty_is_no_hand():
    uncertain = stabilize_frame_predictions(
        [prediction(2, "Aralam", 0.991), no_hand(), no_hand(), no_hand(), no_hand()],
        5,
        3,
        0.8,
    )
    empty = stabilize_frame_predictions([no_hand()] * 5, 5, 3, 0.8)

    assert uncertain["status"] == "uncertain"
    assert empty["status"] == "no_hand_detected"


def test_all_supported_labels_can_reach_stabilized_acceptance():
    from dataset.scripts.process_dataset import FOLDER_LABELS

    labels = sorted(set(FOLDER_LABELS.values()))
    for mudra_id, label in enumerate(labels, start=1):
        other_label = labels[(mudra_id) % len(labels)]
        frames = [
            prediction(mudra_id, label, 0.991),
            prediction(mudra_id, label, 0.9905),
            prediction(mudra_id, label, 0.9911),
            prediction(mudra_id, label, 0.9908),
            prediction(mudra_id + 100, other_label, 0.9907),
        ]

        result = stabilize_frame_predictions(frames, 5, 3, 0.8)

        assert result["status"] == "recognized", label
        assert result["recognition"]["predicted_mudra"] == label


def test_window_configuration_is_validated():
    settings = get_stabilization_settings({
        "RECOGNITION_STABILITY_WINDOW_SIZE": 5,
        "RECOGNITION_STABILITY_MIN_VALID_FRAMES": 3,
        "RECOGNITION_STABILITY_MIN_AGREEMENT": 0.8,
    })

    assert settings == {
        "window_size": 5,
        "minimum_valid_frames": 3,
        "minimum_agreement": 0.8,
    }
    with pytest.raises(ValueError):
        get_stabilization_settings({
            "RECOGNITION_STABILITY_WINDOW_SIZE": 2,
            "RECOGNITION_STABILITY_MIN_VALID_FRAMES": 2,
            "RECOGNITION_STABILITY_MIN_AGREEMENT": 0.8,
        })
