import numpy as np

from benchmark_recognition_models import (
    make_validation_roles,
    select_confidence_threshold,
)


def test_validation_threshold_requires_minimum_support_and_target_precision():
    actual = np.asarray(["Pathaka", "Pathaka", "Aralam", "Aralam"])
    predicted = np.asarray(["Pathaka", "Aralam", "Aralam", "Pathaka"])
    confidence = np.asarray([0.99, 0.60, 0.98, 0.50])

    selected = select_confidence_threshold(
        actual,
        predicted,
        confidence,
        target_precision=1.0,
        min_accepted=3,
    )

    assert selected is None


def test_validation_roles_are_group_disjoint_and_cover_all_examples():
    labels = np.repeat(
        np.asarray([
            "Alapadmam", "Aralam", "Ardhachandran", "Ardhapathaka",
            "Bramaram", "Chandrakala", "Chaturam", "Hamsapaksha",
            "Hamsasyam", "Kangulam", "Kapith", "Katakamukha",
            "Katrimukha", "Mayura", "Mrigasirsha", "Mukulam", "Mushti",
            "Padmakosha", "Pathaka", "Samdamsha", "Sarpasirsha",
            "Shukatundam", "Sikharam", "Simhamukham", "Suchi",
            "Tamarachudam", "Tripathaka", "Trishulam",
        ]),
        6,
    )
    groups = np.asarray([f"content-{index}" for index in range(len(labels))])
    split = {
        "x": np.zeros((len(labels), 63)),
        "y": labels,
        "groups": groups,
    }

    roles = make_validation_roles(split)

    all_indexes = np.concatenate(list(roles.values()))
    assert sorted(all_indexes.tolist()) == list(range(len(labels)))
    role_groups = [set(groups[indexes]) for indexes in roles.values()]
    assert not role_groups[0] & role_groups[1]
    assert not role_groups[0] & role_groups[2]
    assert not role_groups[1] & role_groups[2]
