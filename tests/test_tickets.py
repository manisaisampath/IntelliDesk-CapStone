import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event, select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import StaticPool

from backend.app.core.base import Base
from backend.app.core.database import get_db_session
from backend.app.core.security import hash_password
from backend.app.main import create_app
from backend.app.models import (
    CANONICAL_ROLE_SEEDS,
    Role,
    User,
    UserRole,
)


@pytest_asyncio.fixture
async def ticket_client():
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine.sync_engine, "connect")
    def enable_foreign_keys(dbapi_connection, _):
        cursor = dbapi_connection.cursor()
        try:
            cursor.execute("PRAGMA foreign_keys=ON")
        finally:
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


async def create_user(connection, email: str, role_id: int) -> User:
    async with AsyncSession(connection, expire_on_commit=False) as session:
        role = await session.scalar(select(Role).where(Role.id == role_id))
        user = User(
            email=email,
            password_hash=hash_password("correct horse battery staple"),
            display_name=email.split("@", maxsplit=1)[0],
        )
        user.role_assignments.append(UserRole(role=role))
        session.add(user)
        await session.commit()
        return user


async def login(client: AsyncClient, email: str) -> str:
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "correct horse battery staple"},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


@pytest.mark.asyncio
async def test_customer_ticket_ownership_and_pagination(ticket_client) -> None:
    client, _ = ticket_client
    customer = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "customer1@example.com",
            "password": "correct horse battery staple",
            "display_name": "Customer One",
        },
    )
    assert customer.status_code == 201
    token = await login(client, "customer1@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    first = await client.post(
        "/api/v1/tickets",
        headers=headers,
        json={"subject": "Cannot sign in", "description": "The sign-in form fails."},
    )
    second = await client.post(
        "/api/v1/tickets",
        headers=headers,
        json={
            "subject": "Billing question",
            "description": "Please explain this charge.",
        },
    )
    assert first.status_code == 201
    assert second.status_code == 201
    first_body = first.json()
    assert first_body["status"] == "open"
    assert first_body["priority"] == "medium"

    listing = await client.get("/api/v1/tickets?page=1&page_size=1", headers=headers)
    assert listing.status_code == 200
    assert listing.json()["total"] == 2
    assert len(listing.json()["items"]) == 1
    searched = await client.get("/api/v1/tickets?search=Billing", headers=headers)
    assert searched.status_code == 200
    assert searched.json()["total"] == 1

    detail = await client.get(f"/api/v1/tickets/{first_body['id']}", headers=headers)
    assert detail.status_code == 200
    assert detail.json()["ticket_number"] == first_body["ticket_number"]

    other = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "customer2@example.com",
            "password": "correct horse battery staple",
            "display_name": "Customer Two",
        },
    )
    assert other.status_code == 201
    other_token = await login(client, "customer2@example.com")
    denied = await client.get(
        f"/api/v1/tickets/{first_body['id']}",
        headers={"Authorization": f"Bearer {other_token}"},
    )
    assert denied.status_code == 404


@pytest.mark.asyncio
async def test_manager_assignment_and_agent_queue(ticket_client) -> None:
    client, connection = ticket_client
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "customer@example.com",
            "password": "correct horse battery staple",
            "display_name": "Customer",
        },
    )
    customer_token = await login(client, "customer@example.com")
    created = await client.post(
        "/api/v1/tickets",
        headers={"Authorization": f"Bearer {customer_token}"},
        json={"subject": "Assignment test", "description": "Needs an agent."},
    )
    ticket_id = created.json()["id"]
    agent = await create_user(connection, "agent@example.com", 2)
    await create_user(connection, "manager@example.com", 3)
    manager_token = await login(client, "manager@example.com")
    assigned = await client.post(
        f"/api/v1/tickets/{ticket_id}/assign",
        headers={"Authorization": f"Bearer {manager_token}"},
        json={"assignee_id": agent.id},
    )
    assert assigned.status_code == 200
    assert assigned.json()["assigned_agent_id"] == agent.id

    agent_token = await login(client, "agent@example.com")
    queue = await client.get(
        "/api/v1/tickets?assigned_to_me=true",
        headers={"Authorization": f"Bearer {agent_token}"},
    )
    assert queue.status_code == 200
    assert queue.json()["total"] == 1

    invalid = await client.post(
        f"/api/v1/tickets/{ticket_id}/assign",
        headers={"Authorization": f"Bearer {agent_token}"},
        json={"assignee_id": agent.id},
    )
    assert invalid.status_code == 403

    inactive_agent = await create_user(connection, "inactive-agent@example.com", 2)
    customer_user = await create_user(connection, "not-agent@example.com", 1)
    async with AsyncSession(connection) as session:
        stored_agent = await session.scalar(select(User).where(User.id == inactive_agent.id))
        assert stored_agent is not None
        stored_agent.is_active = False
        await session.commit()
    inactive_assignment = await client.post(
        f"/api/v1/tickets/{ticket_id}/assign",
        headers={"Authorization": f"Bearer {manager_token}"},
        json={"assignee_id": inactive_agent.id},
    )
    assert inactive_assignment.status_code == 422
    non_agent_assignment = await client.post(
        f"/api/v1/tickets/{ticket_id}/assign",
        headers={"Authorization": f"Bearer {manager_token}"},
        json={"assignee_id": customer_user.id},
    )
    assert non_agent_assignment.status_code == 422


@pytest.mark.asyncio
async def test_status_priority_and_reopen_audits(ticket_client) -> None:
    client, connection = ticket_client
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "customer@example.com",
            "password": "correct horse battery staple",
            "display_name": "Customer",
        },
    )
    customer_token = await login(client, "customer@example.com")
    customer_headers = {"Authorization": f"Bearer {customer_token}"}
    created = await client.post(
        "/api/v1/tickets",
        headers=customer_headers,
        json={"subject": "Lifecycle", "description": "Lifecycle test."},
    )
    ticket_id = created.json()["id"]
    invalid = await client.post(
        f"/api/v1/tickets/{ticket_id}/status",
        headers=customer_headers,
        json={"status": "resolved"},
    )
    assert invalid.status_code == 422

    manager = await create_user(connection, "manager@example.com", 3)
    manager_token = await login(client, manager.email)
    manager_headers = {"Authorization": f"Bearer {manager_token}"}
    priority = await client.patch(
        f"/api/v1/tickets/{ticket_id}",
        headers=manager_headers,
        json={"priority": "high"},
    )
    assert priority.status_code == 200
    for next_status in ("in_progress", "resolved", "closed"):
        response = await client.post(
            f"/api/v1/tickets/{ticket_id}/status",
            headers=manager_headers,
            json={"status": next_status, "reason": "Workflow test"},
        )
        assert response.status_code == 200
    closed = priority.json()
    assert closed["priority"] == "high"

    reopened = await client.post(
        f"/api/v1/tickets/{ticket_id}/status",
        headers=customer_headers,
        json={"status": "open", "reason": "Still unresolved"},
    )
    assert reopened.status_code == 200
    assert reopened.json()["resolved_at"] is None
    assert reopened.json()["closed_at"] is None

    audit = await client.get(f"/api/v1/tickets/{ticket_id}/audit", headers=manager_headers)
    assert audit.status_code == 200
    event_types = {event["event_type"] for event in audit.json()}
    assert {"ticket_created", "ticket_updated", "ticket_status_changed"} <= event_types


@pytest.mark.asyncio
async def test_internal_notes_are_hidden_from_customers(ticket_client) -> None:
    client, connection = ticket_client
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "customer@example.com",
            "password": "correct horse battery staple",
            "display_name": "Customer",
        },
    )
    customer_token = await login(client, "customer@example.com")
    customer_headers = {"Authorization": f"Bearer {customer_token}"}
    created = await client.post(
        "/api/v1/tickets",
        headers=customer_headers,
        json={"subject": "Conversation", "description": "Message test."},
    )
    ticket_id = created.json()["id"]
    forbidden_note = await client.post(
        f"/api/v1/tickets/{ticket_id}/messages",
        headers=customer_headers,
        json={"body": "Secret note", "visibility": "internal"},
    )
    assert forbidden_note.status_code == 403
    visible = await client.post(
        f"/api/v1/tickets/{ticket_id}/messages",
        headers=customer_headers,
        json={"body": "More information", "visibility": "customer_visible"},
    )
    assert visible.status_code == 201

    agent = await create_user(connection, "agent@example.com", 2)
    manager = await create_user(connection, "manager@example.com", 3)
    manager_token = await login(client, manager.email)
    assigned = await client.post(
        f"/api/v1/tickets/{ticket_id}/assign",
        headers={"Authorization": f"Bearer {manager_token}"},
        json={"assignee_id": agent.id},
    )
    assert assigned.status_code == 200
    agent_token = await login(client, agent.email)
    note = await client.post(
        f"/api/v1/tickets/{ticket_id}/messages",
        headers={"Authorization": f"Bearer {agent_token}"},
        json={"body": "Internal investigation", "visibility": "internal"},
    )
    assert note.status_code == 201
    customer_messages = await client.get(
        f"/api/v1/tickets/{ticket_id}/messages", headers=customer_headers
    )
    assert customer_messages.status_code == 200
    assert all(item["visibility"] == "customer_visible" for item in customer_messages.json())
    agent_messages = await client.get(
        f"/api/v1/tickets/{ticket_id}/messages",
        headers={"Authorization": f"Bearer {agent_token}"},
    )
    assert {item["visibility"] for item in agent_messages.json()} == {
        "customer_visible",
        "internal",
    }
