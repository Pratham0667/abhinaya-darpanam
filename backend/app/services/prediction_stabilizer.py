import math
from collections import Counter


MIN_WINDOW_SIZE = 3
MAX_WINDOW_SIZE = 9


def get_stabilization_settings(config):
    window_size = config.get("RECOGNITION_STABILITY_WINDOW_SIZE", 5)
    minimum_valid_frames = config.get(
        "RECOGNITION_STABILITY_MIN_VALID_FRAMES",
        3,
    )
    minimum_agreement = config.get(
        "RECOGNITION_STABILITY_MIN_AGREEMENT",
        0.8,
    )
    if (
        isinstance(window_size, bool)
        or not isinstance(window_size, int)
        or not MIN_WINDOW_SIZE <= window_size <= MAX_WINDOW_SIZE
    ):
        raise ValueError(
            "Recognition stability window size must be an integer from "
            f"{MIN_WINDOW_SIZE} to {MAX_WINDOW_SIZE}."
        )
    if (
        isinstance(minimum_valid_frames, bool)
        or not isinstance(minimum_valid_frames, int)
        or not 3 <= minimum_valid_frames <= window_size
    ):
        raise ValueError(
            "Recognition stability minimum valid frames must be between "
            "three and the configured window size."
        )
    if (
        isinstance(minimum_agreement, bool)
        or not isinstance(minimum_agreement, (float, int))
        or not math.isfinite(minimum_agreement)
        or not 0.5 < minimum_agreement <= 1.0
    ):
        raise ValueError(
            "Recognition stability minimum agreement must be greater than "
            "0.5 and no more than 1.0."
        )
    return {
        "window_size": window_size,
        "minimum_valid_frames": minimum_valid_frames,
        "minimum_agreement": float(minimum_agreement),
    }


def stabilize_frame_predictions(
    frame_predictions,
    window_size,
    minimum_valid_frames,
    minimum_agreement,
):
    """Accept only a threshold-qualified class supported across the window."""
    if not isinstance(frame_predictions, (list, tuple)):
        raise ValueError("Frame predictions must be a list.")
    if len(frame_predictions) != window_size:
        raise ValueError(
            "Frame prediction count must match the configured window size."
        )

    hand_detected_count = sum(
        item.get("status") != "no_hand_detected"
        for item in frame_predictions
    )
    valid_predictions = [
        item
        for item in frame_predictions
        if item.get("status") not in (
            "no_hand_detected",
            "invalid_hand_count",
        )
    ]
    recognized_predictions = [
        item
        for item in valid_predictions
        if item.get("status") == "recognized"
        and item.get("mudra_id") is not None
        and item.get("predicted_mudra")
    ]
    counts = Counter(
        item["mudra_id"]
        for item in recognized_predictions
    )

    metadata = {
        "window_size": window_size,
        "minimum_valid_frames": minimum_valid_frames,
        "minimum_agreement": float(minimum_agreement),
        "sampled_frames": len(frame_predictions),
        "hand_detected_frame_count": hand_detected_count,
        "valid_prediction_count": len(valid_predictions),
        "confident_prediction_count": len(recognized_predictions),
        "required_agreement_count": 0,
        "agreement_count": 0,
        "agreement_ratio": 0.0,
        "accepted": False,
        "stabilized_mudra_id": None,
        "stabilized_mudra_name": None,
        "representative_frame_index": None,
        "frame_predictions": [
            {
                "frame_index": index,
                "status": item.get("status", "uncertain"),
                "predicted_mudra": item.get("predicted_mudra"),
                "mudra_id": item.get("mudra_id"),
                "similarity_score": item.get("similarity_score"),
                "matches": [
                    {
                        "mudra_id": match.get("mudra_id"),
                        "mudra_name": match.get("mudra_name"),
                        "similarity_score": match.get("similarity_score"),
                    }
                    for match in item.get("matches", [])
                ],
            }
            for index, item in enumerate(frame_predictions)
        ],
    }

    if hand_detected_count == 0:
        return {
            "status": "no_hand_detected",
            "message": "No hand was detected in the sampled frames.",
            "recognition": {
                "status": "no_hand_detected",
                "message": "No hand landmarks were obtained.",
                "matches": [],
            },
            "stabilization": metadata,
        }
    if not valid_predictions:
        return {
            "status": "uncertain",
            "message": "No valid single-hand predictions were available.",
            "recognition": {
                "status": "uncertain",
                "message": "No valid single-hand predictions were available.",
                "matches": [],
            },
            "stabilization": metadata,
        }

    valid_count = len(valid_predictions)
    required_count = math.ceil(minimum_agreement * valid_count)
    metadata["required_agreement_count"] = required_count
    if counts:
        max_votes = max(counts.values())
        winners = [
            mudra_id
            for mudra_id, votes in counts.items()
            if votes == max_votes
        ]
    else:
        max_votes = 0
        winners = []

    if len(winners) == 1:
        winner_id = winners[0]
        metadata["agreement_count"] = max_votes
        metadata["agreement_ratio"] = max_votes / valid_count
        winning_predictions = [
            item
            for item in recognized_predictions
            if item["mudra_id"] == winner_id
        ]
    else:
        winner_id = None
        winning_predictions = []

    accepted = (
        valid_count >= minimum_valid_frames
        and winner_id is not None
        and max_votes >= required_count
        and max_votes / valid_count >= minimum_agreement
    )
    if accepted:
        scores = sorted(
            item["similarity_score"]
            for item in winning_predictions
        )
        median_score = scores[len(scores) // 2]
        representative = min(
            winning_predictions,
            key=lambda item: abs(item["similarity_score"] - median_score),
        )
        representative_frame_index = next(
            index
            for index, item in enumerate(frame_predictions)
            if item is representative
        )
        metadata.update({
            "accepted": True,
            "stabilized_mudra_id": representative["mudra_id"],
            "stabilized_mudra_name": representative["predicted_mudra"],
            "representative_frame_index": representative_frame_index,
        })
        return {
            "status": "recognized",
            "message": "Mudra prediction was stable across the frame window.",
            "recognition": representative,
            "stabilization": metadata,
        }

    return {
        "status": "uncertain",
        "message": "Frame predictions were unstable or insufficient.",
        "recognition": {
            "status": "uncertain",
            "message": "Frame predictions were unstable or insufficient.",
            "matches": [],
        },
        "stabilization": metadata,
    }
