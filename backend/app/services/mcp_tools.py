"""Authorized MCP tool implementations backed by existing backend services."""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

from intellidesk_ai.features import response_draft
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import User
from .ai import (
    draft_with_provider,
    retrieve_knowledge,
    similar_resolved,
)
from .approvals import create_assignment_approval
from .auth import load_user_by_id


class MCPToolError(RuntimeError):
    pass


logger = logging.getLogger("intellidesk_mcp")


class IntelliDeskMCPTools:
    """Five-tool allowlist; no direct SQL or arbitrary execution is exposed."""

    def __init__(
        self,
        session_factory: Callable[..., Any],
        *,
        internal_token: str | None,
    ) -> None:
        if not internal_token:
            raise MCPToolError("MCP internal service token is not configured")
        self._session_factory = session_factory
        self._internal_token = internal_token

    def _authorize_internal(self, token: str) -> None:
        if token != self._internal_token:
            raise MCPToolError("Invalid MCP internal service token")

    def _record_tool(self, tool_name: str, actor_id: str, success: bool = True) -> None:
        logger.info(
            "mcp_tool_invocation",
            extra={
                "tool_name": tool_name,
                "actor_id": actor_id,
                "success": success,
            },
        )

    async def _load_user(
        self,
        session: AsyncSession,
        actor_id: str,
    ) -> User:
        user = await load_user_by_id(session, actor_id)
        if user is None or not user.is_active:
            raise MCPToolError("Actor is unavailable")
        return user

    async def get_ticket(
        self,
        *,
        internal_token: str,
        actor_id: str,
        ticket_id: str,
    ) -> dict[str, Any]:
        self._authorize_internal(internal_token)
        self._record_tool("get_ticket", actor_id)
        from .ai import load_authorized_ticket

        async with self._session_factory() as session:
            user = await self._load_user(session, actor_id)
            ticket = await load_authorized_ticket(session, user, ticket_id)
            return {
                "ticket_number": ticket.ticket_number,
                "subject": ticket.subject,
                "description": ticket.description,
                "status": ticket.status,
                "priority": ticket.priority,
                "category": ticket.category,
                "assigned_agent_id": ticket.assigned_agent_id,
                "created_at": ticket.created_at.isoformat(),
            }

    async def search_knowledge(
        self,
        *,
        internal_token: str,
        actor_id: str,
        query: str,
        top_k: int = 3,
    ) -> dict[str, Any]:
        self._authorize_internal(internal_token)
        self._record_tool("search_knowledge", actor_id)
        if not 1 <= top_k <= 10:
            raise MCPToolError("top_k must be between 1 and 10")
        async with self._session_factory() as session:
            user = await self._load_user(session, actor_id)
            if not user.roles:
                raise MCPToolError("Actor has no authorized roles")
            answer = await retrieve_knowledge(session, query)
            result = answer.model_dump()
            unique_citations = []
            seen_citations: set[tuple[str, str]] = set()
            for citation in result["citations"]:
                citation_key = (citation["source_id"], citation["chunk_id"])
                if citation_key in seen_citations:
                    continue
                seen_citations.add(citation_key)
                unique_citations.append(citation)
            result["citations"] = unique_citations
            return result

    async def find_similar_tickets(
        self,
        *,
        internal_token: str,
        actor_id: str,
        ticket_id: str,
        top_k: int = 3,
    ) -> list[dict[str, Any]]:
        self._authorize_internal(internal_token)
        self._record_tool("find_similar_tickets", actor_id)
        if not 1 <= top_k <= 3:
            raise MCPToolError("top_k must be between 1 and 3")
        from .ai import load_authorized_ticket

        async with self._session_factory() as session:
            user = await self._load_user(session, actor_id)
            ticket = await load_authorized_ticket(session, user, ticket_id)
            results = await similar_resolved(session, user, ticket)
            return [item.model_dump() for item in results[:top_k]]

    async def draft_response(
        self,
        *,
        internal_token: str,
        actor_id: str,
        ticket_id: str,
        additional_context: str | None = None,
    ) -> dict[str, Any]:
        self._authorize_internal(internal_token)
        self._record_tool("draft_response", actor_id)
        from .ai import load_authorized_ticket

        async with self._session_factory() as session:
            user = await self._load_user(session, actor_id)
            ticket = await load_authorized_ticket(session, user, ticket_id)
            result = await draft_with_provider(ticket)
            if result is None:
                result = response_draft(ticket.subject)
            if additional_context:
                result.draft = (
                    f"{result.draft}\n\nAdditional human context: {additional_context.strip()}"
                )
            return result.model_dump()

    async def propose_assignment_change(
        self,
        *,
        internal_token: str,
        actor_id: str,
        ticket_id: str,
        proposed_assignee_id: str,
        reason: str,
    ) -> dict[str, Any]:
        self._authorize_internal(internal_token)
        self._record_tool("propose_assignment_change", actor_id)
        async with self._session_factory() as session:
            user = await self._load_user(session, actor_id)
            approval = await create_assignment_approval(
                session,
                user,
                ticket_id=ticket_id,
                proposed_assignee_id=proposed_assignee_id,
                reason=reason,
            )
            return {
                "approval_id": approval.id,
                "ticket_id": approval.ticket_id,
                "current_assignee_id": approval.current_assignee_id,
                "proposed_assignee_id": approval.proposed_assignee_id,
                "reason": approval.reason,
                "status": approval.status,
            }
