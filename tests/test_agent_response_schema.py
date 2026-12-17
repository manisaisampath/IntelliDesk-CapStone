from backend.app.schemas.agent import AgentRunResponse


def test_agent_response_accepts_similar_ticket_list_result() -> None:
    response = AgentRunResponse(
        response="Similar tickets found.",
        tool_activity=["find_similar_tickets"],
        result=[{"ticket_id": "ticket-1", "relevance": 0.9, "summary": "Login issue"}],
    )

    assert response.result == [
        {"ticket_id": "ticket-1", "relevance": 0.9, "summary": "Login issue"}
    ]
