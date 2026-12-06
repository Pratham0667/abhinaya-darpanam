from unittest.mock import patch

from app.services.recognition_result_service import (
    save_practice_recognition_window,
)


LANDMARKS = [[0.1, 0.2, 0.3]] * 21
SETTINGS = {
    "window_size": 5,
    "minimum_valid_frames": 3,
    "minimum_agreement": 0.8,
}


def recognized(mudra_id, mudra_name, score):
    return {
        "status": "recognized",
        "message": "Mudra recognized successfully.",
        "mudra_id": mudra_id,
        "predicted_mudra": mudra_name,
        "similarity_score": score,
        "matches": [{
            "mudra_id": mudra_id,
            "mudra_name": mudra_name,
            "similarity_score": score,
        }],
    }


def saved_result(**kwargs):
    return {
        "outcome": (
            "correct"
            if kwargs["recognition_override"]["status"] == "recognized"
            else "uncertain"
        ),
        "performance": {"phases_ms": {}},
    }


def test_window_extracts_valid_frames_and_persists_one_consensus_attempt():
    images = [object() for _ in range(6)]
    hands = [{"landmarks": LANDMARKS}]
    frame_results = [
        recognized(2, "Aralam", 0.991),
        recognized(22, "Shukatundam", 0.9907),
        recognized(2, "Aralam", 0.9905),
        recognized(2, "Aralam", 0.9911),
        recognized(2, "Aralam", 0.9908),
    ]
    with patch(
        "app.services.recognition_result_service.detect_multiple_hands",
        side_effect=[
            [hands[0]],
            [],
            [hands[0]],
            [hands[0]],
            [hands[0]],
            [hands[0]],
        ],
    ), patch(
        "app.services.recognition_result_service.recognize_landmark_window",
        return_value=frame_results,
    ) as recognize_window, patch(
        "app.services.recognition_result_service.save_practice_recognition",
        side_effect=saved_result,
    ) as save_result:
        result = save_practice_recognition_window(
            "session-id",
            "user-id",
            images,
            {
                **SETTINGS,
                "window_size": 6,
            },
        )

    recognize_window.assert_called_once_with(
        [LANDMARKS] * 5,
        timings={},
    )
    save_result.assert_called_once()
    assert save_result.call_args.kwargs["recognition_override"]["predicted_mudra"] == "Aralam"
    assert save_result.call_args.kwargs["stabilization"]["valid_prediction_count"] == 5
    assert (
        save_result.call_args.kwargs["stabilization"][
            "representative_frame_index"
        ]
        == 0
    )
    raw_frames = save_result.call_args.kwargs["stabilization"]["frame_predictions"]
    assert raw_frames[1]["status"] == "no_hand_detected"
    assert len(raw_frames) == 6
    assert result["performance"]["phases_ms"]["window_recognition_ms"] >= 0


def test_no_hand_window_is_saved_once_without_running_classifier():
    with patch(
        "app.services.recognition_result_service.detect_multiple_hands",
        return_value=[],
    ), patch(
        "app.services.recognition_result_service.recognize_landmark_window",
    ) as recognize_window, patch(
        "app.services.recognition_result_service.save_practice_recognition",
        side_effect=saved_result,
    ) as save_result:
        save_practice_recognition_window(
            "session-id",
            "user-id",
            [object() for _ in range(5)],
            SETTINGS,
        )

    recognize_window.assert_not_called()
    save_result.assert_called_once()
    assert save_result.call_args.kwargs["detected_hand_count"] == 0
    assert (
        save_result.call_args.kwargs["recognition_override"]["status"]
        == "no_hand_detected"
    )
