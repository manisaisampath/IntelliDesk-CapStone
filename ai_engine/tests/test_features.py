from intellidesk_ai.features import (
    answer_from_chunks,
    classify,
    detect_sentiment,
    predict_priority,
    response_draft,
    similar_tickets,
    summarize,
)


def test_prediction_features_are_deterministic_and_abstain_without_category_evidence() -> None:
    assert predict_priority("Everyone is blocked by an outage").label == "critical"
    assert detect_sentiment("Thanks, this was helpful").label == "positive"
    assert (
        classify("The invoice has an incorrect charge", ["billing", "technical_support"]).label
        == "billing"
    )
    unknown = classify("A completely unrelated request", ["billing"])
    assert unknown.abstained is True


def test_summary_marks_unsupported_information_as_unavailable() -> None:
    summary = summarize("Login issue", "Cannot sign in", status="open")
    assert summary.problem.startswith("Login issue")
    assert "Unavailable" in summary.impact
    assert summary.attempted_actions == []


def test_rag_citations_and_abstention() -> None:
    answer = answer_from_chunks(
        "reset password",
        [
            {
                "source_id": "s1",
                "title": "Help",
                "chunk_id": "c1",
                "text": "To reset a password, use the reset link.",
            }
        ],
    )
    assert answer.evidence_status == "supported"
    assert answer.citations[0].source_id == "s1"
    empty = answer_from_chunks(
        "refund policy",
        [
            {
                "source_id": "s1",
                "title": "Help",
                "chunk_id": "c1",
                "text": "Password reset instructions.",
            }
        ],
    )
    assert empty.evidence_status == "insufficient_evidence"
    assert empty.citations == []


def test_similar_tickets_returns_three_and_response_draft_is_editable() -> None:
    candidates = [
        {
            "ticket_id": str(index),
            "text": "login password access issue",
            "summary": f"Ticket {index}",
        }
        for index in range(5)
    ]
    results = similar_tickets("login access", candidates)
    assert len(results) == 3
    assert all(result.ticket_id != "current" for result in results)
    draft = response_draft("Login issue")
    assert draft.ai_generated is True
    assert "Login issue" in draft.draft
