"""RAG V2: Heading-aware chunking, hybrid (vector + BM25) RRF retrieval, reranking, and citation validation."""

from __future__ import annotations

import math
import re
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from functools import lru_cache

from .features import _STOP_WORDS, _clean_excerpt, _words
from .minilm import MiniLMEmbeddingProvider
from .structured import Citation, RAGAnswer
from .vector_store import ChromaVectorStore

RAG_V2_COLLECTION = "knowledge_v2"
_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+)$", re.MULTILINE)


@dataclass(frozen=True)
class RAGV2Chunk:
    source_id: str
    source_title: str
    chunk_id: str
    section_heading: str
    text: str


@lru_cache(maxsize=2)
def get_cached_embedding_provider(model_name: str) -> MiniLMEmbeddingProvider:
    """Reuse loaded MiniLM model instances across requests."""
    return MiniLMEmbeddingProvider(model_name)


@lru_cache(maxsize=2)
def get_cached_vector_store(persist_directory: str) -> ChromaVectorStore:
    """Reuse ChromaDB client instances across requests."""
    return ChromaVectorStore(persist_directory, embedding_function=None)


def chunk_markdown_with_headings(
    text: str,
    *,
    chunk_size: int = 1200,
    chunk_overlap: int = 150,
) -> list[tuple[str, str]]:
    """Split Markdown/text by headings, returning (section_heading, chunk_text) pairs."""
    lines = text.splitlines()
    sections: list[tuple[str, list[str]]] = []
    current_heading = "General"
    current_lines: list[str] = []

    for line in lines:
        match = _HEADING_RE.match(line.strip())
        if match:
            if current_lines and any(item.strip() for item in current_lines):
                sections.append((current_heading, current_lines))
            current_heading = match.group(2).strip()
            current_lines = [line]
        else:
            current_lines.append(line)

    if current_lines and any(item.strip() for item in current_lines):
        sections.append((current_heading, current_lines))

    if not sections and text.strip():
        sections = [("General", [text.strip()])]

    chunks: list[tuple[str, str]] = []
    step = max(200, chunk_size - chunk_overlap)
    for heading, sec_lines in sections:
        sec_text = "\n".join(sec_lines).strip()
        if not sec_text:
            continue
        if len(sec_text) <= chunk_size:
            chunks.append((heading, sec_text))
        else:
            start = 0
            while start < len(sec_text):
                part = sec_text[start : start + chunk_size].strip()
                if part:
                    chunks.append((heading, part))
                if start + chunk_size >= len(sec_text):
                    break
                start += step
    return chunks


def _bm25_scores(query: str, chunks: Sequence[RAGV2Chunk]) -> dict[str, float]:
    """Compute lightweight BM25 scores over chunk heading + text."""
    query_terms = [w for w in _words(query) if w not in _STOP_WORDS]
    if not query_terms or not chunks:
        return {}

    docs_tokens: list[list[str]] = []
    df: Counter[str] = Counter()
    for chunk in chunks:
        tokens = [
            w for w in _words(f"{chunk.section_heading} {chunk.text}") if w not in _STOP_WORDS
        ]
        docs_tokens.append(tokens)
        for term in set(tokens):
            df[term] += 1

    n_docs = len(chunks)
    avg_dl = sum(len(t) for t in docs_tokens) / max(1, n_docs)
    k1 = 1.5
    b = 0.75

    scores: dict[str, float] = {}
    for chunk, tokens in zip(chunks, docs_tokens, strict=True):
        tf = Counter(tokens)
        dl = len(tokens)
        score = 0.0
        for term in query_terms:
            if tf[term] == 0:
                continue
            idf = math.log(1.0 + (n_docs - df[term] + 0.5) / (df[term] + 0.5))
            denom = tf[term] + k1 * (1.0 - b + b * (dl / max(1.0, avg_dl)))
            score += idf * ((tf[term] * (k1 + 1.0)) / denom)
        if score > 0:
            scores[chunk.chunk_id] = score
    return scores


def hybrid_rerank(
    query: str,
    chunks: Sequence[RAGV2Chunk],
    vector_distances: dict[str, float],
    *,
    top_k: int = 3,
    min_vector_score: float = 0.35,
) -> list[RAGV2Chunk]:
    """Combine vector similarity and BM25 via Reciprocal Rank Fusion, then rerank."""
    if not chunks:
        return []

    query_terms = {w for w in _words(query) if w not in _STOP_WORDS}
    if not query_terms:
        return []

    bm25 = _bm25_scores(query, chunks)
    vec_sim = {
        cid: 1.0 / (1.0 + max(0.0, dist))
        for cid, dist in vector_distances.items()
    }

    vec_ranked = sorted(vec_sim.keys(), key=lambda cid: vec_sim[cid], reverse=True)
    bm25_ranked = sorted(bm25.keys(), key=lambda cid: bm25[cid], reverse=True)

    vec_rank_map = {cid: idx + 1 for idx, cid in enumerate(vec_ranked)}
    bm25_rank_map = {cid: idx + 1 for idx, cid in enumerate(bm25_ranked)}

    rrf_k = 60.0
    scored: list[tuple[float, RAGV2Chunk]] = []
    for chunk in chunks:
        cid = chunk.chunk_id
        v_score = vec_sim.get(cid, 0.0)
        b_score = bm25.get(cid, 0.0)

        # Require meaningful lexical or strong semantic match.
        chunk_terms = {
            w for w in _words(f"{chunk.section_heading} {chunk.text}") if w not in _STOP_WORDS
        }
        overlap = len(query_terms & chunk_terms)
        min_hits = 2 if len(query_terms) >= 2 else 1
        if overlap < min_hits and v_score < max(min_vector_score, 0.55):
            continue

        rrf = 0.0
        if cid in vec_rank_map:
            rrf += 1.0 / (rrf_k + vec_rank_map[cid])
        if cid in bm25_rank_map:
            rrf += 1.0 / (rrf_k + bm25_rank_map[cid])

        # Lightweight rerank boost for heading match and query-term coverage.
        heading_terms = {w for w in _words(chunk.section_heading) if w not in _STOP_WORDS}
        heading_hits = len(query_terms & heading_terms)
        coverage = overlap / max(1, len(query_terms))
        final_score = rrf + (0.02 * coverage) + (0.03 * heading_hits) + (0.01 * v_score)
        if b_score > 0 or v_score >= min_vector_score:
            scored.append((final_score, chunk))

    scored.sort(key=lambda item: item[0], reverse=True)
    return [chunk for _, chunk in scored[:top_k]]


def synthesize_fallback_answer(question: str, chunks: Sequence[RAGV2Chunk]) -> RAGAnswer:
    """Deterministic fallback answerer when Groq is unavailable."""
    if not chunks:
        return RAGAnswer(
            answer="I don't have enough approved knowledge evidence to answer that.",
            evidence_status="insufficient_evidence",
            citations=[],
        )

    answer_text = _clean_excerpt(chunks[0].text, 600)

    seen: set[tuple[str, str]] = set()
    citations: list[Citation] = []
    for chunk in chunks:
        key = (chunk.source_id, chunk.chunk_id)
        if key in seen:
            continue
        seen.add(key)
        citations.append(
            Citation(
                source_id=chunk.source_id,
                source_title=chunk.source_title,
                chunk_id=chunk.chunk_id,
                quote=_clean_excerpt(chunk.text, 280),
            )
        )

    return RAGAnswer(
        answer=f"Based on the approved knowledge sources: {answer_text}",
        evidence_status="supported",
        citations=citations,
    )


def validate_rag_citations(
    answer: RAGAnswer,
    allowed_chunks: Sequence[RAGV2Chunk],
) -> RAGAnswer:
    """Deduplicate and validate citations against retrieved chunks."""
    if answer.evidence_status != "supported":
        return RAGAnswer(
            answer=answer.answer,
            evidence_status=answer.evidence_status,
            citations=[],
        )

    allowed_map = {(c.source_id, c.chunk_id): c for c in allowed_chunks}
    valid_citations: list[Citation] = []
    seen: set[tuple[str, str]] = set()
    for citation in answer.citations:
        key = (citation.source_id, citation.chunk_id)
        if key in allowed_map and key not in seen:
            seen.add(key)
            chunk = allowed_map[key]
            valid_citations.append(
                Citation(
                    source_id=chunk.source_id,
                    source_title=chunk.source_title,
                    chunk_id=chunk.chunk_id,
                    quote=citation.quote or _clean_excerpt(chunk.text, 280),
                )
            )

    if not valid_citations:
        return RAGAnswer(
            answer="I don't have enough approved knowledge evidence to answer that.",
            evidence_status="insufficient_evidence",
            citations=[],
        )

    return RAGAnswer(
        answer=answer.answer,
        evidence_status="supported",
        citations=valid_citations,
    )
