
"""
Similarity matching service.

Connects normalized hand landmarks to the PostgreSQL
vector search implementation.
"""

from app.database.vector_store import (
    search_similar_vectors,
    search_similar_vectors_batch,
)


def find_nearest_mudra(normalized_vector, limit=3, timings=None):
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
        limit=limit,
        timings=timings,
    )

    return results


def find_nearest_mudras_batch(normalized_vectors, limit=3, timings=None):
    """Find nearest distinct mudras for a batch of normalized landmarks."""
    if normalized_vectors is None:
        raise ValueError("Normalized vectors cannot be None.")

    return search_similar_vectors_batch(
        vectors=normalized_vectors,
        limit=limit,
        timings=timings,
    )
