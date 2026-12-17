"""Optional persistent ChromaDB adapter with isolated collections."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .errors import AIError, ErrorCategory


class ChromaVectorStore:
    def __init__(self, persist_directory: str, *, embedding_function: Any) -> None:
        try:
            import chromadb
        except ImportError as error:
            raise AIError(ErrorCategory.PROVIDER, "ChromaDB is not installed") from error
        Path(persist_directory).mkdir(parents=True, exist_ok=True)
        self._client = chromadb.PersistentClient(path=persist_directory)
        self._embedding_function = embedding_function

    def collection(self, name: str) -> Any:
        return self._client.get_or_create_collection(name=name, metadata={"hnsw:space": "cosine"})

    def upsert(
        self,
        collection_name: str,
        *,
        ids: list[str],
        documents: list[str],
        metadatas: list[dict[str, str]],
        embeddings: list[list[float]],
    ) -> None:
        if not ids:
            return
        self.collection(collection_name).upsert(
            ids=ids,
            documents=documents,
            metadatas=metadatas,
            embeddings=embeddings,
        )

    def query(
        self,
        collection_name: str,
        embedding: list[float],
        *,
        n_results: int = 3,
    ) -> dict[str, Any]:
        return self.collection(collection_name).query(
            query_embeddings=[embedding],
            n_results=n_results,
        )
