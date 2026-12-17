import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from intellidesk_ai.structured import Citation, RAGAnswer, ResponseDraft
from sqlalchemy import event, select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import StaticPool

from backend.app.core.base import Base
from backend.app.core.database import get_db_session
from backend.app.core.security import hash_password
from backend.app.main import create_app
from backend.app.models import (
    CANONICAL_ROLE_SEEDS,
    AssignmentApproval,
    Role,
    Ticket,
    User,
    UserRole,
)
from backend.app.services.mcp_tools import IntelliDeskMCPTools


@pytest_asyncio.fixture
async def phase7_client():
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine.sync_engine, "connect")
    def enable_foreign_keys(dbapi_connection, _):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    connection = await engine.connect()
    await connection.run_sync(Base.metadata.create_all)
    async with AsyncSession(connection) as session:
        session.add_all([Role(id=role_id, name=name) for role_id, name in CANONICAL_ROLE_SEEDS])
        await session.commit()

    async def override_session():
        async with AsyncSession(connection, expire_on_commit=False) as session:
            yield session

    application = create_app()
    application.dependency_overrides[get_db_session] = override_session
    async with AsyncClient(
        transport=ASGITransport(app=application),
        base_url="http://testserver",
    ) as client:
        yield client, connection

    await connection.run_sync(Base.metadata.drop_all)
    await connection.close()
    await engine.dispose()


async def create_user(connection, email: str, role_name: str) -> User:
    async with AsyncSession(connection, expire_on_commit=False) as session:
        role = await session.scalar(select(Role).where(Role.name == role_name))
        user = User(
            email=email,
            password_hash=hash_password("correct horse battery staple"),
            display_name=role_name,
        )
        user.role_assignments.append(UserRole(role=role))
        session.add(user)
        await session.commit()
        await session.refresh(user)
        return user


async def login(client: AsyncClient, email: str) -> str:
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "correct horse battery staple"},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


async def create_ticket(
    connection,
    customer: User,
    *,
    assigned_agent_id: str | None = None,
) -> Ticket:
    async with AsyncSession(connection, expire_on_commit=False) as session:
        ticket = Ticket(
            ticket_number=10001,
            customer_id=customer.id,
            assigned_agent_id=assigned_agent_id,
            subject="Synthetic login issue",
            description="Synthetic customer cannot sign in.",
        )
        session.add(ticket)
        await session.commit()
        await session.refresh(ticket)
        return ticket


@pytest.mark.asyncio
async def test_assignment_approval_lifecycle_and_duplicate_execution(phase7_client) -> None:
    client, connection = phase7_client
    agent = await create_user(connection, "agent1@example.com", "support_agent")
    manager = await create_user(connection, "manager@example.com", "support_manager")
    customer = await create_user(connection, "phase7customer@example.com", "customer")
    ticket = await create_ticket(connection, customer, assigned_agent_id=agent.id)

    agent_token = await login(client, agent.email)
    manager_token = await login(client, manager.email)
    proposed = await client.post(
        "/api/v1/approvals/assignment",
        headers={"Authorization": f"Bearer {agent_token}"},
        json={
            "ticket_id": ticket.id,
            "proposed_assignee_id": agent.id,
            "reason": "Synthetic agent has relevant access",
        },
    )
    assert proposed.status_code == 201
    approval = proposed.json()
    assert approval["status"] == "pending"

    async with AsyncSession(connection, expire_on_commit=False) as session:
        stored_ticket = await session.scalar(select(Ticket).where(Ticket.id == ticket.id))
        assert stored_ticket.assigned_agent_id == agent.id

    approve = await client.post(
        f"/api/v1/approvals/{approval['id']}/approve",
        headers={"Authorization": f"Bearer {manager_token}"},
        json={"comment": "Approved for synthetic testing"},
    )
    assert approve.status_code == 200
    assert approve.json()["status"] == "approved"

    repeat = await client.post(
        f"/api/v1/approvals/{approval['id']}/approve",
        headers={"Authorization": f"Bearer {manager_token}"},
        json={},
    )
    assert repeat.status_code == 200
    assert repeat.json()["status"] == "approved"

    async with AsyncSession(connection, expire_on_commit=False) as session:
        stored_ticket = await session.scalar(select(Ticket).where(Ticket.id == ticket.id))
        assert stored_ticket.assigned_agent_id == agent.id


@pytest.mark.asyncio
async def test_self_rejection_customer_access_and_rejected_no_assignment(phase7_client) -> None:
    client, connection = phase7_client
    agent = await create_user(connection, "agent2@example.com", "support_agent")
    manager = await create_user(connection, "manager2@example.com", "support_manager")
    customer = await create_user(connection, "customer2@example.com", "customer")
    ticket = await create_ticket(connection, customer, assigned_agent_id=agent.id)

    agent_token = await login(client, agent.email)
    proposed = await client.post(
        "/api/v1/approvals/assignment",
        headers={"Authorization": f"Bearer {agent_token}"},
        json={
            "ticket_id": ticket.id,
            "proposed_assignee_id": agent.id,
            "reason": "Synthetic proposal",
        },
    )
    approval_id = proposed.json()["id"]

    self_review = await client.post(
        f"/api/v1/approvals/{approval_id}/approve",
        headers={"Authorization": f"Bearer {agent_token}"},
        json={},
    )
    assert self_review.status_code == 403

    customer_token = await login(client, customer.email)
    denied = await client.get(
        "/api/v1/approvals",
        headers={"Authorization": f"Bearer {customer_token}"},
    )
    assert denied.status_code == 403

    manager_token = await login(client, manager.email)
    rejected = await client.post(
        f"/api/v1/approvals/{approval_id}/reject",
        headers={"Authorization": f"Bearer {manager_token}"},
        json={"comment": "Synthetic rejection"},
    )
    assert rejected.status_code == 200
    assert rejected.json()["status"] == "rejected"

    async with AsyncSession(connection, expire_on_commit=False) as session:
        stored_ticket = await session.scalar(select(Ticket).where(Ticket.id == ticket.id))
        assert stored_ticket.assigned_agent_id == agent.id


@pytest.mark.asyncio
async def test_mcp_tool_proposal_does_not_change_assignment(phase7_client) -> None:
    client, connection = phase7_client
    agent = await create_user(connection, "agent3@example.com", "support_agent")
    customer = await create_user(connection, "customer3@example.com", "customer")
    ticket = await create_ticket(connection, customer, assigned_agent_id=agent.id)

    def session_factory():
        return AsyncSession(connection, expire_on_commit=False)

    tools = IntelliDeskMCPTools(session_factory, internal_token="synthetic-mcp-token")
    result = await tools.propose_assignment_change(
        internal_token="synthetic-mcp-token",
        actor_id=agent.id,
        ticket_id=ticket.id,
        proposed_assignee_id=agent.id,
        reason="Synthetic MCP proposal",
    )
    assert result["status"] == "pending"
    assert result["approval_id"]

    async with AsyncSession(connection, expire_on_commit=False) as session:
        stored_ticket = await session.scalar(select(Ticket).where(Ticket.id == ticket.id))
        assert stored_ticket.assigned_agent_id == agent.id


def configure_agent_endpoint(monkeypatch, connection) -> None:
    from backend.app.api import agent as agent_api

    monkeypatch.setattr(agent_api.settings, "mcp_internal_service_token", "synthetic-mcp-token")
    monkeypatch.setattr(
        agent_api,
        "async_session_factory",
        lambda: AsyncSession(connection, expire_on_commit=False),
    )


@pytest.mark.asyncio
async def test_agent_assignment_request_creates_pending_proposal_without_reassigning_ticket(
    phase7_client,
    monkeypatch,
) -> None:
    client, connection = phase7_client
    proposing_agent = await create_user(connection, "proposal-agent@example.com", "support_agent")
    proposed_agent = await create_user(connection, "proposed-agent@example.com", "support_agent")
    manager = await create_user(connection, "proposal-manager@example.com", "support_manager")
    customer = await create_user(connection, "proposal-customer@example.com", "customer")
    ticket = await create_ticket(connection, customer, assigned_agent_id=proposing_agent.id)
    configure_agent_endpoint(monkeypatch, connection)

    agent_token = await login(client, proposing_agent.email)
    proposal_response = await client.post(
        "/api/v1/agent/run",
        headers={"Authorization": f"Bearer {agent_token}"},
        json={
            "request": "Assign ticket 10001 to the proposed support agent",
            "ticket_id": ticket.id,
            "proposed_assignee_id": proposed_agent.id,
        },
    )

    assert proposal_response.status_code == 200, proposal_response.text
    payload = proposal_response.json()
    assert payload["tool_activity"] == ["propose_assignment_change"]
    assert payload["result"]["approval_id"]
    assert payload["result"]["status"] == "pending"
    assert payload["result"]["proposed_assignee_id"] == proposed_agent.id

    async with AsyncSession(connection, expire_on_commit=False) as session:
        stored_ticket = await session.scalar(select(Ticket).where(Ticket.id == ticket.id))
        approval = await session.scalar(
            select(AssignmentApproval).where(
                AssignmentApproval.id == payload["result"]["approval_id"]
            )
        )
    assert stored_ticket is not None
    assert stored_ticket.assigned_agent_id == proposing_agent.id
    assert approval is not None
    assert approval.status == "pending"

    manager_token = await login(client, manager.email)
    approved = await client.post(
        f"/api/v1/approvals/{approval.id}/approve",
        headers={"Authorization": f"Bearer {manager_token}"},
        json={},
    )
    assert approved.status_code == 200, approved.text
    assert approved.json()["status"] == "approved"

    async with AsyncSession(connection, expire_on_commit=False) as session:
        stored_ticket = await session.scalar(select(Ticket).where(Ticket.id == ticket.id))
    assert stored_ticket is not None
    assert stored_ticket.assigned_agent_id == proposed_agent.id


@pytest.mark.asyncio
async def test_agent_assignment_without_agent_id_returns_validation_error(
    phase7_client, monkeypatch
):
    client, connection = phase7_client
    agent = await create_user(connection, "missing-agent@example.com", "support_agent")
    customer = await create_user(connection, "missing-customer@example.com", "customer")
    ticket = await create_ticket(connection, customer, assigned_agent_id=agent.id)
    configure_agent_endpoint(monkeypatch, connection)

    token = await login(client, agent.email)
    response = await client.post(
        "/api/v1/agent/run",
        headers={"Authorization": f"Bearer {token}"},
        json={"request": "Assign ticket 10001", "ticket_id": ticket.id},
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "A proposed support agent ID is required"
    async with AsyncSession(connection, expire_on_commit=False) as session:
        stored_ticket = await session.scalar(select(Ticket).where(Ticket.id == ticket.id))
        approval_count = len(list((await session.scalars(select(AssignmentApproval))).all()))
    assert stored_ticket is not None
    assert stored_ticket.assigned_agent_id == agent.id
    assert approval_count == 0


@pytest.mark.asyncio
async def test_agent_assignment_rejects_ineligible_agent_without_side_effects(
    phase7_client,
    monkeypatch,
) -> None:
    client, connection = phase7_client
    agent = await create_user(connection, "invalid-agent-owner@example.com", "support_agent")
    customer = await create_user(connection, "invalid-agent-customer@example.com", "customer")
    ticket = await create_ticket(connection, customer, assigned_agent_id=agent.id)
    configure_agent_endpoint(monkeypatch, connection)

    token = await login(client, agent.email)
    response = await client.post(
        "/api/v1/agent/run",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "request": "Propose assignment for ticket 10001",
            "ticket_id": ticket.id,
            "proposed_assignee_id": customer.id,
        },
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "Invalid support agent"
    async with AsyncSession(connection, expire_on_commit=False) as session:
        stored_ticket = await session.scalar(select(Ticket).where(Ticket.id == ticket.id))
        approval_count = len(list((await session.scalars(select(AssignmentApproval))).all()))
    assert stored_ticket is not None
    assert stored_ticket.assigned_agent_id == agent.id
    assert approval_count == 0


@pytest.mark.asyncio
async def test_mcp_draft_response_uses_ticket_context_and_returns_editable_draft(
    phase7_client,
    monkeypatch,
) -> None:
    _, connection = phase7_client
    agent = await create_user(connection, "draft-agent@example.com", "support_agent")
    customer = await create_user(connection, "draft-customer@example.com", "customer")
    ticket = await create_ticket(connection, customer, assigned_agent_id=agent.id)
    observed_ticket: Ticket | None = None

    async def draft_from_ticket(ticket_context: Ticket) -> ResponseDraft:
        nonlocal observed_ticket
        observed_ticket = ticket_context
        return ResponseDraft(
            draft="We are reviewing your Wi-Fi connection issue.",
            ai_generated=True,
        )

    monkeypatch.setattr(
        "backend.app.services.mcp_tools.draft_with_provider",
        draft_from_ticket,
    )

    def session_factory():
        return AsyncSession(connection, expire_on_commit=False)

    tools = IntelliDeskMCPTools(session_factory, internal_token="synthetic-mcp-token")
    result = await tools.draft_response(
        internal_token="synthetic-mcp-token",
        actor_id=agent.id,
        ticket_id=ticket.id,
    )

    assert observed_ticket is not None
    assert observed_ticket.id == ticket.id
    assert observed_ticket.subject == "Synthetic login issue"
    assert observed_ticket.description == "Synthetic customer cannot sign in."
    assert result["draft"] == "We are reviewing your Wi-Fi connection issue."
    assert result["ai_generated"] is True


@pytest.mark.asyncio
async def test_mcp_knowledge_search_deduplicates_source_chunk_citations(
    phase7_client,
    monkeypatch,
) -> None:
    _, connection = phase7_client
    agent = await create_user(
        connection, "knowledge-agent@example.com", "support_agent"
    )

    async def knowledge_with_duplicate_citations(_session, question: str) -> RAGAnswer:
        assert question == "Wi-Fi troubleshooting"
        return RAGAnswer(
            answer="Restart the router.",
            evidence_status="supported",
            citations=[
                Citation(
                    source_id="source-1",
                    source_title="Wi-Fi guide",
                    chunk_id="chunk-1",
                    quote="First citation.",
                ),
                Citation(
                    source_id="source-1",
                    source_title="Wi-Fi guide",
                    chunk_id="chunk-1",
                    quote="Repeated citation.",
                ),
                Citation(
                    source_id="source-2",
                    source_title="Network guide",
                    chunk_id="chunk-1",
                    quote="Different source, same chunk ID.",
                ),
            ],
        )

    monkeypatch.setattr(
        "backend.app.services.mcp_tools.retrieve_knowledge",
        knowledge_with_duplicate_citations,
    )

    def session_factory():
        return AsyncSession(connection, expire_on_commit=False)

    tools = IntelliDeskMCPTools(session_factory, internal_token="synthetic-mcp-token")
    result = await tools.search_knowledge(
        internal_token="synthetic-mcp-token",
        actor_id=agent.id,
        query="Wi-Fi troubleshooting",
    )

    assert result["citations"] == [
        {
            "schema_version": "1",
            "source_id": "source-1",
            "source_title": "Wi-Fi guide",
            "chunk_id": "chunk-1",
            "quote": "First citation.",
        },
        {
            "schema_version": "1",
            "source_id": "source-2",
            "source_title": "Network guide",
            "chunk_id": "chunk-1",
            "quote": "Different source, same chunk ID.",
        },
    ]
