"""Optional local MiniLM embedding adapter."""

from __future__ import annotations

from collections.abc import Sequence

from .embeddings import validate_embeddings
from .errors import AIError, ErrorCategory


class MiniLMEmbeddingProvider:
    provider_name = "sentence-transformers"
    dimension = 384

    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2") -> None:
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as error:
            raise AIError(
                ErrorCategory.PROVIDER,
                "sentence-transformers is not installed",
            ) from error
        self.model_name = model_name
        self._model = SentenceTransformer(model_name)

    async def embed(self, texts: Sequence[str], *, model: str) -> list[list[float]]:
        if not texts or any(not text.strip() for text in texts):
            raise AIError(ErrorCategory.INVALID_INPUT, "Embedding inputs must be non-empty")
        vectors = self._model.encode(list(texts), normalize_embeddings=True)
        return validate_embeddings(
            [list(map(float, vector)) for vector in vectors],
            expected_dimension=self.dimension,
        )
