"""Embedding validation and bounded batching."""

import math
from collections.abc import Sequence

from .errors import AIError, ErrorCategory
from .providers import EmbeddingProvider, require_nonempty_texts


def validate_embeddings(
    vectors: Sequence[Sequence[float]], *, expected_dimension: int | None = None
) -> list[list[float]]:
    if not vectors:
        raise AIError(ErrorCategory.VALIDATION, "Provider returned no embeddings")
    dimension = len(vectors[0])
    if dimension == 0 or (expected_dimension is not None and dimension != expected_dimension):
        raise AIError(ErrorCategory.VALIDATION, "Embedding dimension is invalid")
    normalized: list[list[float]] = []
    for vector in vectors:
        if len(vector) != dimension or any(
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            for value in vector
        ):
            raise AIError(ErrorCategory.VALIDATION, "Embedding values are invalid")
        normalized.append([float(value) for value in vector])
    return normalized


async def embed_in_batches(
    provider: EmbeddingProvider,
    texts: Sequence[str],
    *,
    model: str,
    batch_size: int = 32,
    expected_dimension: int | None = None,
) -> list[list[float]]:
    if batch_size < 1:
        raise AIError(ErrorCategory.INVALID_INPUT, "Batch size must be positive")
    clean = await require_nonempty_texts(texts)
    vectors: list[list[float]] = []
    for start in range(0, len(clean), batch_size):
        result = await provider.embed(clean[start : start + batch_size], model=model)
        vectors.extend(validate_embeddings(result, expected_dimension=expected_dimension))
    if len(vectors) != len(clean):
        raise AIError(ErrorCategory.VALIDATION, "Provider returned an incorrect embedding count")
    return vectors
