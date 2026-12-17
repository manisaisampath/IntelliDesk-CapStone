"""Separate IntelliDesk MCP server using the official Python MCP SDK."""

from __future__ import annotations

import os

from mcp.server.fastmcp import FastMCP
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import async_session_factory
from app.services.mcp_tools import IntelliDeskMCPTools

mcp = FastMCP(
    "IntelliDesk",
    instructions=(
        "Use only the five approved IntelliDesk tools; never bypass backend authorization."
    ),
)


def _tools() -> IntelliDeskMCPTools:
    token = os.getenv("MCP_INTERNAL_SERVICE_TOKEN")
    if not token:
        raise RuntimeError("MCP_INTERNAL_SERVICE_TOKEN is not configured")

    def session_factory() -> AsyncSession:
        return async_session_factory()

    return IntelliDeskMCPTools(session_factory, internal_token=token)


@mcp.tool()
async def get_ticket(
    internal_token: str,
    actor_id: str,
    ticket_id: str,
) -> dict:
    """Read an authorized ticket without internal notes or unrelated fields."""
    return await _tools().get_ticket(
        internal_token=internal_token,
        actor_id=actor_id,
        ticket_id=ticket_id,
    )


@mcp.tool()
async def search_knowledge(
    internal_token: str,
    actor_id: str,
    query: str,
    top_k: int = 3,
) -> dict:
    """Search only active approved knowledge sources for grounded citations."""
    return await _tools().search_knowledge(
        internal_token=internal_token,
        actor_id=actor_id,
        query=query,
        top_k=top_k,
    )


@mcp.tool()
async def find_similar_tickets(
    internal_token: str,
    actor_id: str,
    ticket_id: str,
    top_k: int = 3,
) -> list[dict]:
    """Find authorized similar resolved tickets."""
    return await _tools().find_similar_tickets(
        internal_token=internal_token,
        actor_id=actor_id,
        ticket_id=ticket_id,
        top_k=top_k,
    )


@mcp.tool()
async def draft_response(
    internal_token: str,
    actor_id: str,
    ticket_id: str,
    additional_context: str | None = None,
) -> dict:
    """Generate an editable draft; never send or persist a customer reply."""
    return await _tools().draft_response(
        internal_token=internal_token,
        actor_id=actor_id,
        ticket_id=ticket_id,
        additional_context=additional_context,
    )


@mcp.tool()
async def propose_assignment_change(
    internal_token: str,
    actor_id: str,
    ticket_id: str,
    proposed_assignee_id: str,
    reason: str,
) -> dict:
    """Create a human approval request without changing the assignment."""
    return await _tools().propose_assignment_change(
        internal_token=internal_token,
        actor_id=actor_id,
        ticket_id=ticket_id,
        proposed_assignee_id=proposed_assignee_id,
        reason=reason,
    )


if __name__ == "__main__":
    mcp.run(transport="stdio")
