
"""
Similarity matching service.

Connects normalized hand landmarks to the PostgreSQL
vector search implementation.
"""

from app.database.vector_store import search_similar_vectors


def find_nearest_mudra(normalized_vector, limit=3):
    """
    Find the nearest reference mudra samples.

    Args:
        normalized_vector: 63-dimensional normalized landmark vector.
        limit: Number of nearest reference samples to retrieve.

    Returns:
        List of matching mudra dictionaries.
    """

    if normalized_vector is None:
        raise ValueError("Normalized vector cannot be None.")

    results = search_similar_vectors(
        vector=normalized_vector,
        limit=limit
    )

    return results
