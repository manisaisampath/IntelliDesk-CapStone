"""Controlled tool-routing agent for the IntelliDesk MCP boundary."""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class AgentAction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tool: Literal[
        "get_ticket",
        "search_knowledge",
        "find_similar_tickets",
        "draft_response",
        "propose_assignment_change",
        "none",
    ]
    arguments: dict[str, object] = Field(default_factory=dict)


ALLOWED_AGENT_TOOLS = frozenset(
    {
        "get_ticket",
        "search_knowledge",
        "find_similar_tickets",
        "draft_response",
        "propose_assignment_change",
    }
)


def route_agent_request(
    user_request: str,
    *,
    ticket_id: str | None = None,
    proposed_assignee_id: str | None = None,
) -> AgentAction:
    """Deterministic offline router used by tests and provider-failure fallback."""
    text = user_request.lower()
    if re.search(r"\b(assign|reassign)\b|propose assignment", text):
        if not ticket_id:
            return AgentAction(
                tool="none",
                arguments={
                    "reason": "A ticket ID is required for an assignment proposal",
                    "validation_error": True,
                },
            )
        normalized_assignee_id = (proposed_assignee_id or "").strip()
        if not normalized_assignee_id:
            return AgentAction(
                tool="none",
                arguments={
                    "reason": "A proposed support agent ID is required",
                    "validation_error": True,
                },
            )
        return AgentAction(
            tool="propose_assignment_change",
            arguments={
                "ticket_id": ticket_id,
                "proposed_assignee_id": normalized_assignee_id,
                "reason": "Requested through the controlled support agent",
            },
        )
    if any(word in text for word in ("draft", "reply", "respond")):
        if not ticket_id:
            return AgentAction(tool="none", arguments={"reason": "A ticket ID is required"})
        return AgentAction(
            tool="draft_response",
            arguments={"ticket_id": ticket_id},
        )
    if any(word in text for word in ("similar", "related")):
        if not ticket_id:
            return AgentAction(tool="none", arguments={"reason": "A ticket ID is required"})
        return AgentAction(
            tool="find_similar_tickets",
            arguments={"ticket_id": ticket_id, "top_k": 3},
        )
    if any(word in text for word in ("policy", "knowledge", "password", "refund")):
        return AgentAction(
            tool="search_knowledge",
            arguments={"query": user_request, "top_k": 3},
        )
    if ticket_id:
        return AgentAction(
            tool="get_ticket",
            arguments={"ticket_id": ticket_id},
        )
    return AgentAction(
        tool="none",
        arguments={"reason": "Please specify a ticket or approved knowledge question"},
    )
