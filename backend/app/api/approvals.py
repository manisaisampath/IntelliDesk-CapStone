"""Assignment approval REST endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.database import get_db_session
from ..models import AssignmentApproval, Ticket, User
from ..schemas.approvals import (
    AssignmentApprovalCreateRequest,
    AssignmentApprovalResponse,
    AssignmentApprovalReviewRequest,
)
from ..services.approvals import (
    create_assignment_approval,
    get_assignment_approval,
    list_assignment_approvals,
    review_assignment_approval,
)
from .deps import get_current_user

router = APIRouter(prefix="/approvals", tags=["assignment approvals"])


async def _response(
    session: AsyncSession,
    approval: AssignmentApproval,
) -> AssignmentApprovalResponse:
    ticket = await session.scalar(select(Ticket).where(Ticket.id == approval.ticket_id))
    proposer = await session.scalar(select(User).where(User.id == approval.proposer_id))
    return AssignmentApprovalResponse(
        id=approval.id,
        ticket_id=approval.ticket_id,
        ticket_number=ticket.ticket_number if ticket else None,
        ticket_subject=ticket.subject if ticket else None,
        proposer_id=approval.proposer_id,
        proposer_name=proposer.display_name if proposer else None,
        current_assignee_id=approval.current_assignee_id,
        proposed_assignee_id=approval.proposed_assignee_id,
        reason=approval.reason,
        status=approval.status,
        reviewer_id=approval.reviewer_id,
        review_comment=approval.review_comment,
        execution_result=approval.execution_result,
        created_at=approval.created_at,
        reviewed_at=approval.reviewed_at,
    )


@router.post("/assignment", response_model=AssignmentApprovalResponse, status_code=201)
async def propose_assignment(
    request: AssignmentApprovalCreateRequest,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> AssignmentApprovalResponse:
    approval = await create_assignment_approval(
        session,
        user,
        ticket_id=request.ticket_id,
        proposed_assignee_id=request.proposed_assignee_id,
        reason=request.reason,
    )
    return await _response(session, approval)


@router.get("", response_model=list[AssignmentApprovalResponse])
async def list_approvals(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> list[AssignmentApprovalResponse]:
    approvals = await list_assignment_approvals(session, user)
    return [await _response(session, approval) for approval in approvals]


@router.get("/{approval_id}", response_model=AssignmentApprovalResponse)
async def get_approval(
    approval_id: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> AssignmentApprovalResponse:
    approval = await get_assignment_approval(session, user, approval_id)
    return await _response(session, approval)


@router.post("/{approval_id}/approve", response_model=AssignmentApprovalResponse)
async def approve_assignment(
    approval_id: str,
    request: AssignmentApprovalReviewRequest,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> AssignmentApprovalResponse:
    approval = await review_assignment_approval(
        session,
        user,
        approval_id,
        approved=True,
        comment=request.comment,
    )
    return await _response(session, approval)


@router.post("/{approval_id}/reject", response_model=AssignmentApprovalResponse)
async def reject_assignment(
    approval_id: str,
    request: AssignmentApprovalReviewRequest,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> AssignmentApprovalResponse:
    approval = await review_assignment_approval(
        session,
        user,
        approval_id,
        approved=False,
        comment=request.comment,
    )
    return await _response(session, approval)
