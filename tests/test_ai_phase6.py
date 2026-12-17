from datetime import UTC, datetime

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
    KnowledgeSource,
    Role,
    User,
    UserRole,
)


@pytest_asyncio.fixture
async def ai_client():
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
        return user


async def login(client: AsyncClient, email: str) -> str:
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "correct horse battery staple"},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


@pytest.mark.asyncio
async def test_staff_ai_prediction_and_customer_denial(ai_client) -> None:
    client, connection = ai_client
    staff = await create_user(connection, "staff@example.com", "administrator")
    customer = await create_user(connection, "customer@example.com", "customer")
    customer_token = await login(client, customer.email)
    customer_headers = {"Authorization": f"Bearer {customer_token}"}
    created = await client.post(
        "/api/v1/tickets",
        headers=customer_headers,
        json={
            "subject": "Cannot sign in",
            "description": "My account login is blocked.",
        },
    )
    assert created.status_code == 201
    ticket_id = created.json()["id"]

    staff_token = await login(client, staff.email)
    staff_headers = {"Authorization": f"Bearer {staff_token}"}
    classify = await client.post(
        f"/api/v1/tickets/{ticket_id}/ai/classify",
        headers=staff_headers,
    )
    assert classify.status_code == 200, classify.text
    assert classify.json()["prediction_id"]
    assert classify.json()["review_status"] == "pending"

    denied = await client.post(
        f"/api/v1/tickets/{ticket_id}/ai/sentiment",
        headers=customer_headers,
    )
    assert denied.status_code == 403


@pytest.mark.asyncio
async def test_knowledge_lifecycle_reindex_and_prompt_injection_abstention(
    ai_client,
) -> None:
    client, connection = ai_client
    admin = await create_user(connection, "admin@example.com", "administrator")
    token = await login(client, admin.email)
    headers = {"Authorization": f"Bearer {token}"}

    uploaded = await client.post(
        "/api/v1/knowledge/sources",
        headers=headers,
        files={
            "file": (
                "password.md",
                b"# Password reset\nUse the approved reset link.",
                "text/markdown",
            )
        },
    )
    assert uploaded.status_code == 201
    source = uploaded.json()
    assert source["status"] in {"pending", "indexed"}

    activate = await client.post(
        f"/api/v1/knowledge/sources/{source['id']}/activate",
        headers=headers,
    )
    assert activate.status_code == 200
    assert activate.json()["status"] == "active"

    reindex = await client.post(
        f"/api/v1/knowledge/sources/{source['id']}/reindex",
        headers=headers,
    )
    assert reindex.status_code == 200
    assert reindex.json()["version"] == "2"

    reactivate = await client.post(
        f"/api/v1/knowledge/sources/{source['id']}/activate",
        headers=headers,
    )
    assert reactivate.status_code == 200

    deactivate = await client.post(
        f"/api/v1/knowledge/sources/{source['id']}/deactivate",
        headers=headers,
    )
    assert deactivate.status_code == 200
    assert deactivate.json()["status"] == "inactive"

    ask = await client.post(
        "/api/v1/ai/knowledge/ask",
        headers=headers,
        json={"question": "How do I reset my password?"},
    )
    assert ask.status_code == 200
    assert ask.json()["evidence_status"] == "insufficient_evidence"
    assert ask.json()["citations"] == []


@pytest.mark.asyncio
async def test_malformed_pdf_and_knowledge_role_restricted(ai_client) -> None:
    client, connection = ai_client
    customer = await create_user(connection, "customer2@example.com", "customer")
    customer_token = await login(client, customer.email)
    denied = await client.post(
        "/api/v1/knowledge/sources",
        headers={"Authorization": f"Bearer {customer_token}"},
        files={"file": ("guide.txt", b"Synthetic guide", "text/plain")},
    )
    assert denied.status_code == 403

    admin = await create_user(connection, "admin2@example.com", "administrator")
    admin_token = await login(client, admin.email)
    malformed_pdf = await client.post(
        "/api/v1/knowledge/sources",
        headers={"Authorization": f"Bearer {admin_token}"},
        files={"file": ("broken.pdf", b"not-a-pdf", "application/pdf")},
    )
    assert malformed_pdf.status_code == 422


@pytest.mark.asyncio
async def test_knowledge_source_listing_is_admin_only_and_paginated(ai_client) -> None:
    client, connection = ai_client
    admin = await create_user(connection, "source-admin@example.com", "administrator")
    customer = await create_user(connection, "source-customer@example.com", "customer")
    async with AsyncSession(connection, expire_on_commit=False) as session:
        sources = [
            KnowledgeSource(
                title=f"guide-{day}.md",
                format="md",
                version=str(day),
                status="active" if day == 3 else "indexed",
                uploaded_by=admin.id,
                content_hash=f"{day:064x}",
                failure_reason=None,
                created_at=datetime(2026, 1, day, tzinfo=UTC),
                updated_at=datetime(2026, 1, day, tzinfo=UTC),
            )
            for day in (1, 2, 3)
        ]
        session.add_all(sources)
        await session.commit()

    admin_token = await login(client, admin.email)
    response = await client.get(
        "/api/v1/knowledge/sources?page=1&page_size=2",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["total"] == 3
    assert payload["page"] == 1
    assert payload["page_size"] == 2
    assert [item["title"] for item in payload["items"]] == ["guide-3.md", "guide-2.md"]
    assert payload["items"][0]["status"] == "active"
    assert payload["items"][0]["version"] == "3"
    assert payload["items"][0]["uploaded_by"] == admin.id
    assert payload["items"][0]["created_at"]
    assert payload["items"][0]["updated_at"]
    assert "content_text" not in payload["items"][0]
    assert "content_hash" not in payload["items"][0]

    second_page = await client.get(
        "/api/v1/knowledge/sources?page=2&page_size=2",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert second_page.status_code == 200
    assert [item["title"] for item in second_page.json()["items"]] == ["guide-1.md"]

    customer_token = await login(client, customer.email)
    denied = await client.get(
        "/api/v1/knowledge/sources",
        headers={"Authorization": f"Bearer {customer_token}"},
    )
    assert denied.status_code == 403


def test_vpn_rag_relevance_for_four_vpn_questions() -> None:
    from intellidesk_ai.features import answer_from_chunks

    vpn_chunks = [
        {
            "source_id": "src-vpn",
            "title": "vpn-guide.md",
            "chunk_id": "chunk-auth",
            "text": (
                "VPN Authentication: Verify SSO credentials, reset MFA token, "
                "and confirm directory group membership."
            ),
        },
        {
            "source_id": "src-vpn",
            "title": "vpn-guide.md",
            "chunk_id": "chunk-perf",
            "text": (
                "VPN Performance Troubleshooting: Switch to the nearest gateway, "
                "disable split-tunneling conflicts, and check packet loss."
            ),
        },
        {
            "source_id": "src-vpn",
            "title": "vpn-guide.md",
            "chunk_id": "chunk-esc",
            "text": (
                "VPN Escalation: Collect client logs, OS version, and timestamp "
                "before escalating to network engineering."
            ),
        },
    ]

    auth_ans = answer_from_chunks("How do I fix VPN authentication errors?", vpn_chunks)
    assert auth_ans.evidence_status == "supported"
    assert "MFA" in auth_ans.answer or "SSO" in auth_ans.answer
    assert "escalating" not in auth_ans.answer.lower()

    perf_ans = answer_from_chunks("What are the VPN performance troubleshooting steps?", vpn_chunks)
    assert perf_ans.evidence_status == "supported"
    assert "gateway" in perf_ans.answer.lower() or "packet loss" in perf_ans.answer.lower()

    esc_ans = answer_from_chunks("What should I collect before VPN escalation?", vpn_chunks)
    assert esc_ans.evidence_status == "supported"
    assert "client logs" in esc_ans.answer.lower()

    missing_ans = answer_from_chunks("What is the VPN international refund policy?", vpn_chunks)
    assert missing_ans.evidence_status == "insufficient_evidence"
    assert missing_ans.citations == []
