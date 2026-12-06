
import numpy as np
import pytest

from app.services.normalization import normalize_landmarks


def test_normalization_returns_63_values():
    landmarks = [
        [float(i), float(i + 1), float(i + 2)]
        for i in range(21)
    ]

    result = normalize_landmarks(landmarks)

    assert result.shape == (63,)
    assert np.isfinite(result).all()


def test_normalization_rejects_zero_scale():
    landmarks = [[0.0, 0.0, 0.0]] * 21

    with pytest.raises(ValueError):
        normalize_landmarks(landmarks)
