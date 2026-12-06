import pytest

from unittest.mock import patch

from app.database.vector_store import (
    cosine_distance_to_similarity,
    search_similar_vectors,
    search_similar_vectors_batch,
)


class FakeCursor:
    def __init__(self):
        self.query = None
        self.parameters = None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def execute(self, query, parameters):
        self.query = query
        self.parameters = parameters

    def fetchall(self):
        return [
            (8, "Hamsasyam", "hamsasyam", 0.0204),
            (18, "Padmakosha", "padmakosha", 0.031),
            (9, "Hamsapaksha", "hamsapaksha", 0.044),
        ]


class FakeConnection:
    def __init__(self):
        self.cursor_instance = FakeCursor()
        self.closed = False
        self.commit_count = 0

    def cursor(self):
        return self.cursor_instance

    @property
    def connection(self):
        return self

    def commit(self):
        self.commit_count += 1

    def close(self):
        self.closed = True


def test_cosine_distance_zero_is_perfect_similarity():
    assert cosine_distance_to_similarity(0.0) == 1.0


def test_cosine_distance_one_is_zero_similarity():
    assert cosine_distance_to_similarity(1.0) == 0.0


def test_cosine_distance_two_is_clamped_to_zero():
    assert cosine_distance_to_similarity(2.0) == 0.0


@pytest.mark.parametrize("distance", [-0.1, 2.1, float("nan"), float("inf")])
def test_cosine_distance_rejects_invalid_values(distance):
    with pytest.raises(ValueError):
        cosine_distance_to_similarity(distance)


def test_search_returns_top_distinct_mudras_and_scores():
    connection = FakeConnection()
    vector = [0.0] * 63
    with (
        patch("app.database.vector_store.get_connection", return_value=connection),
        patch("app.database.vector_store.register_vector") as register,
    ):
        matches = search_similar_vectors(vector, limit=3)
        search_similar_vectors(vector, limit=3)

    assert [match["mudra_name"] for match in matches] == [
        "Hamsasyam",
        "Padmakosha",
        "Hamsapaksha",
    ]
    assert [match["similarity_score"] for match in matches] == [
        0.9796,
        0.969,
        0.956,
    ]
    assert "MIN(rs.embedding <=> %s)" in connection.cursor_instance.query
    assert "GROUP BY m.id, m.name, m.slug" in connection.cursor_instance.query
    assert register.call_count == 1
    assert connection.commit_count == 2
    assert connection.closed


def test_batch_search_returns_ranked_matches_for_each_frame_in_one_query():
    connection = FakeConnection()
    connection.cursor_instance.fetchall = lambda: [
        (0, 2, "Aralam", "aralam", 0.0093),
        (1, 22, "Shukatundam", "shukatundam", 0.0091),
    ]
    vectors = [[0.0] * 63, [0.1] * 63]
    with (
        patch("app.database.vector_store.get_connection", return_value=connection),
        patch("app.database.vector_store.register_vector"),
    ):
        results = search_similar_vectors_batch(vectors, limit=1)

    assert len(results) == 2
    assert results[0][0]["mudra_name"] == "Aralam"
    assert results[1][0]["mudra_name"] == "Shukatundam"
    assert connection.cursor_instance.query.count("%s::vector") == 2
    assert connection.cursor_instance.parameters[-1] == 1
    assert connection.commit_count == 1
    assert connection.closed
