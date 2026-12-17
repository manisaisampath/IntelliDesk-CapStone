"""Deterministic bounded agent endpoint for existing approved MCP tools."""

from fastapi import APIRouter, Depends, HTTPException
from intellidesk_ai.agent import route_agent_request

from ..core.config import settings
from ..core.database import async_session_factory
from ..models import User
from ..schemas.agent import AgentRunRequest, AgentRunResponse
from ..services.mcp_tools import IntelliDeskMCPTools
from .deps import require_roles

router = APIRouter(prefix="/agent", tags=["controlled MCP agent"])
staff_user = require_roles("support_agent", "support_manager", "administrator")


@router.post("/run", response_model=AgentRunResponse)
async def run_agent(
    request: AgentRunRequest,
    user: User = Depends(staff_user),
) -> AgentRunResponse:
    if not settings.mcp_internal_service_token:
        raise HTTPException(status_code=503, detail="MCP internal service is not configured")

    action = route_agent_request(
        request.request,
        ticket_id=request.ticket_id,
        proposed_assignee_id=request.proposed_assignee_id,
    )
    tools = IntelliDeskMCPTools(
        async_session_factory,
        internal_token=settings.mcp_internal_service_token,
    )
    common = {
        "internal_token": settings.mcp_internal_service_token,
        "actor_id": user.id,
    }

    if action.tool == "none":
        if action.arguments.get("validation_error") is True:
            raise HTTPException(
                status_code=422,
                detail=str(action.arguments.get("reason", "Assignment request is invalid")),
            )
        return AgentRunResponse(
            response="I could not safely determine an approved action.",
            tool_activity=[],
            result=action.arguments,
        )

    try:
        if action.tool == "get_ticket":
            result = await tools.get_ticket(
                **common,
                ticket_id=str(action.arguments["ticket_id"]),
            )
        elif action.tool == "search_knowledge":
            result = await tools.search_knowledge(
                **common,
                query=str(action.arguments["query"]),
                top_k=int(action.arguments.get("top_k", 3)),
            )
        elif action.tool == "find_similar_tickets":
            result = await tools.find_similar_tickets(
                **common,
                ticket_id=str(action.arguments["ticket_id"]),
                top_k=int(action.arguments.get("top_k", 3)),
            )
        elif action.tool == "draft_response":
            result = await tools.draft_response(
                **common,
                ticket_id=str(action.arguments["ticket_id"]),
            )
        else:
            result = await tools.propose_assignment_change(
                **common,
                ticket_id=str(action.arguments["ticket_id"]),
                proposed_assignee_id=str(action.arguments["proposed_assignee_id"]),
                reason=str(action.arguments["reason"]),
            )
    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(
            status_code=503, detail="The MCP tool request could not be completed"
        ) from error

    return AgentRunResponse(
        response="I completed the approved tool action and returned a human-reviewable result.",
        tool_activity=[action.tool],
        result=result,
    )
