"""Authorized Phase 6 AI and knowledge-source endpoints."""

import hashlib

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

try:
    from intellidesk_ai.features import response_draft, summarize
except ModuleNotFoundError:  # Repository checkout fallback when the package is not installed.
    from ai_engine.src.intellidesk_ai.features import response_draft, summarize

from ..core.config import settings
from ..core.database import get_db_session
from ..models import AIPrediction, KnowledgeSource, User
from ..schemas.ai import (
    KnowledgeQuestionRequest,
    KnowledgeSourceListResponse,
    KnowledgeSourceResponse,
    ReviewPredictionRequest,
)
from ..services.ai import (
    _vector_index,
    chunks_for_source,
    draft_with_provider,
    extract_document_text,
    list_knowledge_sources,
    load_authorized_ticket,
    prediction_for,
    retrieve_knowledge,
    similar_resolved,
    summarize_with_provider,
)
from .deps import require_roles

router = APIRouter(prefix="/tickets", tags=["AI assistance"])
staff_user = require_roles("support_agent", "support_manager", "administrator")


@router.post("/{ticket_id}/ai/classify")
async def classify_ticket(
    ticket_id: str,
    user: User = Depends(staff_user),
    session: AsyncSession = Depends(get_db_session),
):
    ticket = await load_authorized_ticket(session, user, ticket_id)
    result, prediction = await prediction_for(session, user, ticket, "classification")
    return {
        **result.model_dump(),
        "prediction_id": prediction.id,
        "review_status": prediction.review_status,
    }


@router.post("/{ticket_id}/ai/priority")
async def predict_ticket_priority(
    ticket_id: str,
    user: User = Depends(staff_user),
    session: AsyncSession = Depends(get_db_session),
):
    ticket = await load_authorized_ticket(session, user, ticket_id)
    result, prediction = await prediction_for(session, user, ticket, "priority")
    return {
        **result.model_dump(),
        "prediction_id": prediction.id,
        "review_status": prediction.review_status,
    }


@router.post("/{ticket_id}/ai/sentiment")
async def sentiment_ticket(
    ticket_id: str,
    user: User = Depends(staff_user),
    session: AsyncSession = Depends(get_db_session),
):
    ticket = await load_authorized_ticket(session, user, ticket_id)
    result, prediction = await prediction_for(session, user, ticket, "sentiment")
    return {
        **result.model_dump(),
        "prediction_id": prediction.id,
        "review_status": prediction.review_status,
    }


@router.post("/{ticket_id}/ai/summary")
async def summarize_ticket(
    ticket_id: str,
    user: User = Depends(staff_user),
    session: AsyncSession = Depends(get_db_session),
):
    ticket = await load_authorized_ticket(session, user, ticket_id)
    result = await summarize_with_provider(ticket) or summarize(
        ticket.subject, ticket.description, status=ticket.status
    )
    return result.model_dump()


@router.post("/{ticket_id}/ai/draft")
async def draft_ticket_response(
    ticket_id: str,
    user: User = Depends(staff_user),
    session: AsyncSession = Depends(get_db_session),
):
    ticket = await load_authorized_ticket(session, user, ticket_id)
    result = await draft_with_provider(ticket) or response_draft(ticket.subject)
    return result.model_dump()


@router.get("/{ticket_id}/ai/similar")
async def similar_tickets(
    ticket_id: str,
    user: User = Depends(staff_user),
    session: AsyncSession = Depends(get_db_session),
):
    ticket = await load_authorized_ticket(session, user, ticket_id)
    return await similar_resolved(session, user, ticket)


@router.post("/{ticket_id}/ai/knowledge")
async def ask_knowledge(
    ticket_id: str,
    request: KnowledgeQuestionRequest,
    user: User = Depends(staff_user),
    session: AsyncSession = Depends(get_db_session),
):
    await load_authorized_ticket(session, user, ticket_id)
    return (await retrieve_knowledge(session, request.question)).model_dump()


@router.post("/{ticket_id}/ai/predictions/{prediction_id}/review")
async def review_prediction(
    ticket_id: str,
    prediction_id: str,
    request: ReviewPredictionRequest,
    user: User = Depends(staff_user),
    session: AsyncSession = Depends(get_db_session),
):
    await load_authorized_ticket(session, user, ticket_id)
    prediction = await session.scalar(
        select(AIPrediction).where(
            AIPrediction.id == prediction_id, AIPrediction.ticket_id == ticket_id
        )
    )
    if prediction is None:
        raise HTTPException(status_code=404, detail="Prediction not found")
    prediction.review_status = request.review_status
    prediction.reviewer_id = user.id
    if request.value is not None:
        prediction.predicted_value = request.value
    await session.commit()
    return {
        "prediction_id": prediction.id,
        "review_status": prediction.review_status,
        "value": prediction.predicted_value,
    }


knowledge_router = APIRouter(prefix="/knowledge", tags=["knowledge"])
knowledge_ai_router = APIRouter(prefix="/ai/knowledge", tags=["AI assistance"])


@knowledge_ai_router.post("/ask")
async def ask_knowledge_without_ticket(
    request: KnowledgeQuestionRequest,
    user: User = Depends(staff_user),
    session: AsyncSession = Depends(get_db_session),
):
    """Ask the approved knowledge base without attaching the question to a ticket."""
    return (await retrieve_knowledge(session, request.question)).model_dump()


@knowledge_router.get("/sources", response_model=KnowledgeSourceListResponse)
async def list_sources(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: User = Depends(require_roles("administrator")),
    session: AsyncSession = Depends(get_db_session),
) -> KnowledgeSourceListResponse:
    sources, total = await list_knowledge_sources(session, page=page, page_size=page_size)
    return KnowledgeSourceListResponse(
        items=sources,
        total=total,
        page=page,
        page_size=page_size,
    )


@knowledge_router.post("/sources", response_model=KnowledgeSourceResponse, status_code=201)
async def upload_source(
    file: UploadFile = File(...),
    user: User = Depends(require_roles("administrator")),
    session: AsyncSession = Depends(get_db_session),
):
    filename = file.filename or ""
    extension = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if extension not in {"md", "markdown", "txt", "pdf"}:
        raise HTTPException(
            status_code=422, detail="Only Markdown, TXT, and PDF files are supported"
        )
    content = await file.read()
    if len(content) > settings.ai_upload_max_bytes:
        raise HTTPException(
            status_code=413, detail="Knowledge file exceeds the configured size limit"
        )
    if extension == "pdf":
        if not content.startswith(b"%PDF") or file.content_type not in {
            None,
            "application/pdf",
            "application/octet-stream",
        }:
            raise HTTPException(status_code=422, detail="Uploaded content is not a PDF")
    elif file.content_type not in {None, "text/plain", "text/markdown", "application/octet-stream"}:
        raise HTTPException(status_code=422, detail="Unsupported knowledge MIME type")
    text = extract_document_text(content, extension)
    source = KnowledgeSource(
        title=filename,
        format=extension,
        version="1",
        status="pending",
        uploaded_by=user.id,
        content_hash=hashlib.sha256(content).hexdigest(),
        content_text=text,
    )
    session.add(source)
    await session.flush()
    for chunk in chunks_for_source(
        source, text, chunk_size=settings.ai_chunk_size, overlap=settings.ai_chunk_overlap
    ):
        session.add(chunk)
    source.status = "indexed"
    await session.commit()
    await session.refresh(source)
    return source


@knowledge_router.post("/sources/{source_id}/activate", response_model=KnowledgeSourceResponse)
async def activate_source(
    source_id: str,
    user: User = Depends(require_roles("administrator")),
    session: AsyncSession = Depends(get_db_session),
):
    source = await session.scalar(
        select(KnowledgeSource)
        .options(selectinload(KnowledgeSource.chunks))
        .where(KnowledgeSource.id == source_id)
    )
    if source is None:
        raise HTTPException(status_code=404, detail="Knowledge source not found")
    if source.status not in {"indexed", "inactive"}:
        raise HTTPException(status_code=422, detail="Only indexed sources can be activated")
    source.status = "active"
    await _vector_index(source)
    await session.commit()
    await session.refresh(source)
    return source


@knowledge_router.post("/sources/{source_id}/deactivate", response_model=KnowledgeSourceResponse)
async def deactivate_source(
    source_id: str,
    user: User = Depends(require_roles("administrator")),
    session: AsyncSession = Depends(get_db_session),
):
    source = await session.scalar(
        select(KnowledgeSource)
        .options(selectinload(KnowledgeSource.chunks))
        .where(KnowledgeSource.id == source_id)
    )
    if source is None:
        raise HTTPException(status_code=404, detail="Knowledge source not found")
    source.status = "inactive"
    await session.commit()
    await session.refresh(source)
    return source


@knowledge_router.post("/sources/{source_id}/reindex", response_model=KnowledgeSourceResponse)
async def request_reindex(
    source_id: str,
    user: User = Depends(require_roles("administrator")),
    session: AsyncSession = Depends(get_db_session),
):
    """Rebuild chunks and the optional vector index from retained source text."""
    source = await session.scalar(
        select(KnowledgeSource)
        .options(selectinload(KnowledgeSource.chunks))
        .where(KnowledgeSource.id == source_id)
    )
    if source is None:
        raise HTTPException(status_code=404, detail="Knowledge source not found")
    if not source.content_text:
        raise HTTPException(status_code=422, detail="Source content is unavailable for reindexing")
    source.status = "pending"
    for chunk in list(source.chunks):
        await session.delete(chunk)
    await session.flush()
    source.version = str(int(source.version or "0") + 1)
    for chunk in chunks_for_source(
        source,
        source.content_text,
        chunk_size=settings.ai_chunk_size,
        overlap=settings.ai_chunk_overlap,
    ):
        session.add(chunk)
    source.status = "indexed"
    await session.commit()
    await session.refresh(source)
    return source
