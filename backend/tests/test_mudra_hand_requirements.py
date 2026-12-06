from app.models.mudra_model import MUDRA_HAND_REQUIREMENTS


def test_catalogue_defines_one_hand_for_every_supported_mudra():
    assert len(MUDRA_HAND_REQUIREMENTS) == 28
    assert set(MUDRA_HAND_REQUIREMENTS.values()) == {1}
    assert MUDRA_HAND_REQUIREMENTS["samdamsha"] == 1
