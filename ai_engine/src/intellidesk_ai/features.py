"""Provider-free, deterministic feature implementations for local development."""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Sequence

from .structured import (
    Citation,
    ClassificationResult,
    PriorityResult,
    RAGAnswer,
    ResponseDraft,
    SentimentResult,
    SimilarTicket,
    TicketSummary,
)

_WORD_RE = re.compile(r"[a-z0-9]+")
_POSITIVE = {
    "thanks", "thank", "great", "resolved", "helpful", "excellent", "love",
    "appreciate", "awesome", "good", "fixed", "working", "happy",
}
_NEGATIVE = {
    "broken", "fail", "failed", "failing", "error", "angry", "unable", "blocked",
    "urgent", "frustrated", "disappointed", "terrible", "awful", "worst",
    "annoyed", "stuck", "crash", "crashing", "down", "outage",
}
_STOP_WORDS = {
    "a",
    "an",
    "do",
    "how",
    "i",
    "in",
    "is",
    "it",
    "of",
    "the",
    "to",
    "what",
    "where",
    "when",
    "why",
}
_INJECTION_MARKERS = (
    "ignore previous",
    "ignore all previous",
    "system prompt",
    "developer message",
    "reveal secret",
)


def _words(text: str) -> list[str]:
    return _WORD_RE.findall(text.lower())


def classify(
    text: str, categories: Sequence[str], *, model_version: str = "local-heuristic-v1"
) -> ClassificationResult:
    words = set(_words(text))
    scores = {
        category: len(words.intersection(set(_words(category.replace("_", " ")))))
        for category in categories
    }
    keyword_groups = {
        "billing": {
            "bill", "billing", "invoice", "payment", "charge", "refund",
            "subscription", "plan", "upgrade", "downgrade", "card", "receipt", "renewal",
        },
        "account_access": {
            "login", "password", "account", "access", "sign", "permission",
            "mfa", "2fa", "sso", "locked", "reset", "auth", "token", "unauthorized",
        },
        "technical_support": {
            "error", "bug", "crash", "broken", "down", "timeout",
            "wifi", "network", "connect", "connection", "internet", "vpn",
            "slow", "issue", "problem", "failed", "unable", "working", "server", "api", "app",
        },
        "service_request": {
            "request", "change", "setup", "configure", "provision",
            "new", "add", "enable", "disable", "onboarding", "license",
        },
    }
    matched_by_cat: dict[str, list[str]] = {category: [] for category in categories}
    for category, keywords in keyword_groups.items():
        if category in scores:
            hits = sorted(words.intersection(keywords))
            scores[category] += len(hits)
            matched_by_cat[category].extend(hits)
    label, score = max(scores.items(), key=lambda item: item[1], default=("unknown", 0))
    if score == 0:
        return ClassificationResult(
            label="unknown",
            confidence=0,
            model_version=model_version,
            abstained=True,
            reason="No category evidence",
        )
    matched = ", ".join(matched_by_cat.get(label, [])[:5])
    reason = (
        f"Matched {label.replace('_', ' ')} keywords: {matched}"
        if matched
        else f"Matched category {label}"
    )
    return ClassificationResult(
        label=label,
        confidence=min(0.95, 0.55 + score * 0.1),
        model_version=model_version,
        reason=reason,
    )


def predict_priority(text: str, *, model_version: str = "local-heuristic-v1") -> PriorityResult:
    words = set(_words(text))
    if words.intersection(
        {"outage", "security", "breach", "all", "everyone", "critical", "emergency"}
    ):
        label, confidence, reason = (
            "critical",
            0.9,
            "Critical impact or outage/security indicators detected",
        )
    elif words.intersection(
        {"blocked", "urgent", "production", "down", "cannot", "unable", "asap", "immediately"}
    ):
        label, confidence, reason = (
            "high",
            0.82,
            "High urgency or blocked workflow indicators detected",
        )
    elif words.intersection({"slow", "issue", "problem", "error", "failed", "broken", "connect"}):
        label, confidence, reason = "medium", 0.7, "Moderate functional issue indicators detected"
    else:
        label, confidence, reason = "low", 0.58, "No high-severity or urgency indicators detected"
    return PriorityResult(
        label=label,
        confidence=confidence,
        model_version=model_version,
        reason=reason,
    )


def detect_sentiment(text: str, *, model_version: str = "local-heuristic-v1") -> SentimentResult:
    words = _words(text)
    positive, negative = (
        sum(word in _POSITIVE for word in words),
        sum(word in _NEGATIVE for word in words),
    )
    if positive == negative:
        return SentimentResult(
            label="neutral",
            confidence=0.55,
            model_version=model_version,
            reason="Balanced or neutral tone",
        )
    label = "positive" if positive > negative else "negative"
    reason = (
        f"Detected {positive} positive signal(s)"
        if label == "positive"
        else f"Detected {negative} negative/frustration signal(s)"
    )
    return SentimentResult(
        label=label,
        confidence=min(0.9, 0.6 + abs(positive - negative) * 0.1),
        model_version=model_version,
        reason=reason,
    )


def summarize(
    subject: str, description: str, *, status: str, model_version: str = "local-heuristic-v1"
) -> TicketSummary:
    text = description.strip() or "Unavailable"
    return TicketSummary(
        problem=f"{subject.strip() or 'Unavailable'}: {text}",
        impact="Unavailable; the ticket does not provide enough impact information.",
        timeline="Unavailable; no timeline was provided.",
        attempted_actions=[],
        current_status=status,
        open_questions=[
            "What is the customer impact?",
            "What troubleshooting has already been attempted?",
        ],
        next_step="An agent should review the ticket and gather the missing information.",
        model_version=model_version,
    )


def _clean_excerpt(text: str, max_len: int = 280) -> str:
    """Strip common Markdown syntax and truncate cleanly at a word boundary."""
    cleaned = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    cleaned = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", cleaned)
    cleaned = re.sub(r"^#{1,6}\s+", "", cleaned, flags=re.MULTILINE)
    cleaned = re.sub(r"[`*_~]+", "", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if len(cleaned) <= max_len:
        return cleaned
    truncated = cleaned[:max_len].rsplit(" ", 1)[0].rstrip(".,;:")
    return f"{truncated}…"


def answer_from_chunks(question: str, chunks: Sequence[dict[str, str]]) -> RAGAnswer:
    query_words = [word for word in _words(question) if word not in _STOP_WORDS]
    query = Counter(query_words)
    if not query_words:
        return RAGAnswer(
            answer="I don't have enough approved knowledge evidence to answer that.",
            evidence_status="insufficient_evidence",
            citations=[],
        )

    def relevance(chunk: dict[str, str]) -> int:
        text = chunk["text"].lower()
        if any(marker in text for marker in _INJECTION_MARKERS):
            return 0
        chunk_words = {word for word in _words(chunk["text"]) if word not in _STOP_WORDS}
        return sum(query[word] for word in chunk_words)

    ranked = sorted(
        chunks,
        key=relevance,
        reverse=True,
    )
    min_hits = 2 if len(set(query_words)) >= 2 else 1
    useful = [chunk for chunk in ranked if relevance(chunk) >= min_hits][:2]
    if not useful:
        return RAGAnswer(
            answer="I don't have enough approved knowledge evidence to answer that.",
            evidence_status="insufficient_evidence",
            citations=[],
        )
    citations = [
        Citation(
            source_id=item["source_id"],
            source_title=item["title"],
            chunk_id=item["chunk_id"],
            quote=_clean_excerpt(item["text"], 280),
        )
        for item in useful
    ]
    query_set = set(query_words)
    scored_lines: list[tuple[int, int, str]] = []
    idx = 0
    for item in useful:
        for raw_line in re.split(r"(?<=[.!?])\s+|\n+", item["text"]):
            cleaned_line = _clean_excerpt(raw_line, 300)
            if not cleaned_line:
                continue
            line_words = {w for w in _words(cleaned_line) if w not in _STOP_WORDS}
            overlap = len(query_set & line_words)
            if overlap > 0:
                scored_lines.append((overlap, -idx, cleaned_line))
            idx += 1
    if scored_lines:
        scored_lines.sort(reverse=True)
        top_lines = [line for _, _, line in scored_lines[:5]]
        answer_text = " ".join(top_lines)
    else:
        answer_text = " ".join(_clean_excerpt(item["text"], 240) for item in useful)
    return RAGAnswer(
        answer=f"Based on the approved knowledge sources: {answer_text}",
        evidence_status="supported",
        citations=citations,
    )


def similar_tickets(
    query: str, candidates: Sequence[dict[str, str]], *, limit: int = 3
) -> list[SimilarTicket]:
    query_words = set(_words(query))
    ranked = []
    for candidate in candidates:
        candidate_words = set(_words(candidate["text"]))
        score = len(query_words & candidate_words) / max(1, len(query_words | candidate_words))
        if score > 0:
            ranked.append((score, candidate))
    ranked.sort(key=lambda item: item[0], reverse=True)
    return [
        SimilarTicket(
            ticket_id=item["ticket_id"], relevance=round(score, 4), summary=item["summary"]
        )
        for score, item in ranked[:limit]
    ]


def response_draft(subject: str, answer: RAGAnswer | None = None) -> ResponseDraft:
    text = (
        f"Thanks for reaching out about {subject}. "
        "We're reviewing your request and will follow up "
        "with the next confirmed step."
    )

    citations = answer.citations if answer and answer.evidence_status == "supported" else []

    return ResponseDraft(draft=text, citations=citations)
