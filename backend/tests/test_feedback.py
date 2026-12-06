from unittest.mock import patch

import numpy as np
import pytest

from app.models.mudra_model import MUDRA_HAND_REQUIREMENTS
from app.services.feedback_generator import (
    FINGER_LANDMARKS,
    THRESHOLD_FILE,
    FeedbackThresholdConfigurationError,
    calculate_finger_deviation,
    clear_feedback_cache,
    generate_feedback,
    load_feedback_thresholds,
)


def test_feedback_threshold_csv_has_complete_catalogue_coverage(
    tmp_path,
    monkeypatch,
):
    monkeypatch.chdir(tmp_path)
    clear_feedback_cache()
    thresholds = load_feedback_thresholds()

    expected_mudras = {
        slug.title()
        for slug in MUDRA_HAND_REQUIREMENTS
    }

    assert {mudra for mudra, _ in thresholds} == expected_mudras
    assert len(thresholds) == len(expected_mudras) * len(FINGER_LANDMARKS)
    assert all(
        {(mudra, finger) for finger in FINGER_LANDMARKS}.issubset(thresholds)
        for mudra in expected_mudras
    )
    assert THRESHOLD_FILE.is_absolute()


def test_feedback_threshold_csv_reports_missing_columns(tmp_path, monkeypatch):
    threshold_file = tmp_path / "feedback_thresholds.csv"
    threshold_file.write_text(
        "mudra,finger,threshold\nPataka,thumb,0.2\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(
        "app.services.feedback_generator.THRESHOLD_FILE",
        threshold_file,
    )
    clear_feedback_cache()

    with pytest.raises(
        FeedbackThresholdConfigurationError,
        match="missing required columns: train_95th_percentile",
    ):
        load_feedback_thresholds()


def test_missing_feedback_threshold_file_has_clear_path(tmp_path, monkeypatch):
    threshold_file = tmp_path / "missing_thresholds.csv"
    monkeypatch.setattr(
        "app.services.feedback_generator.THRESHOLD_FILE",
        threshold_file,
    )
    clear_feedback_cache()

    with pytest.raises(FileNotFoundError) as error:
        load_feedback_thresholds()
    assert str(threshold_file) in str(error.value)


def test_calculate_finger_deviation():
    user = np.array([[0.0, 0.0, 0.0] for _ in range(21)])
    reference = np.array([[0.1, 0.0, 0.0] for _ in range(21)])

    deviation = calculate_finger_deviation(user, reference, [1, 2])

    assert deviation == 0.1


@patch("app.services.feedback_generator.normalize_landmarks")
@patch("app.services.feedback_generator._get_representative_reference")
@patch("app.services.feedback_generator._load_feedback_thresholds")
def test_generate_feedback_requires_complete_mudra_name(
    load_thresholds,
    get_reference,
    normalize,
):
    normalize.return_value = None

    with pytest.raises(ValueError):
        generate_feedback({"landmarks": []})


@patch("app.services.feedback_generator.normalize_landmarks")
@patch("app.services.feedback_generator._get_representative_reference")
@patch("app.services.feedback_generator._load_feedback_thresholds")
def test_feedback_reports_limited_reliability(
    load_thresholds,
    get_reference,
    normalize,
):
    normalize.return_value = np.zeros(63)
    get_reference.return_value = np.zeros((21, 3))
    load_thresholds.return_value = {
        ("Pataka", finger): 0.1
        for finger in ("thumb", "index", "middle", "ring", "little")
    }

    feedback = generate_feedback({
        "mudra_name": "Pataka",
        "landmarks": [[0.1, 0.2, 0.3]] * 21,
    })

    assert feedback["status"] == "success"
    assert feedback["reliability"] == "limited"
    assert "direction for correction" in feedback["reliability_message"]
    assert set(feedback["finger_feedback"]) == set(FINGER_LANDMARKS)
    assert all(
        details["status"] == "close"
        for details in feedback["finger_feedback"].values()
    )
