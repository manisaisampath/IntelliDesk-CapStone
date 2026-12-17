import pytest
import pytest_asyncio
from sqlalchemy import event, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import selectinload
from sqlalchemy.pool import StaticPool

from backend.app import bootstrap_admin, reset_admin_password
from backend.app.core.base import Base
from backend.app.core.security import hash_password, verify_password
from backend.app.models import CANONICAL_ROLE_SEEDS, Role, User, UserRole


@pytest_asyncio.fixture
async def bootstrap_session_factory():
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

    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with session_factory() as session:
        session.add_all(
            [Role(id=role_id, name=name) for role_id, name in CANONICAL_ROLE_SEEDS]
        )
        await session.commit()

    yield session_factory

    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest.mark.asyncio
async def test_bootstrap_creates_only_admin_with_existing_password_hash(
    bootstrap_session_factory,
) -> None:
    async with bootstrap_session_factory() as session:
        user = await bootstrap_admin.create_bootstrap_admin(
            session,
            " Admin@Example.com ",
            " Local Admin ",
            "correct horse battery staple",
        )

        loaded_user = await session.scalar(
            select(User).options(selectinload(User.roles)).where(User.id == user.id)
        )
        assignments = list((await session.scalars(select(UserRole))).all())

    assert loaded_user is not None
    assert loaded_user.email == "admin@example.com"
    assert loaded_user.display_name == "Local Admin"
    assert verify_password("correct horse battery staple", loaded_user.password_hash)
    assert [role.name for role in loaded_user.roles] == ["administrator"]
    assert len(assignments) == 1


@pytest.mark.asyncio
async def test_bootstrap_refuses_second_administrator_without_changing_users(
    bootstrap_session_factory,
) -> None:
    async with bootstrap_session_factory() as session:
        first_user = await bootstrap_admin.create_bootstrap_admin(
            session,
            "admin@example.com",
            "Admin",
            "correct horse battery staple",
        )
        first_user_id = first_user.id

        with pytest.raises(bootstrap_admin.BootstrapAdminError, match="already exists"):
            await bootstrap_admin.create_bootstrap_admin(
                session,
                "second@example.com",
                "Second Admin",
                "another correct horse battery",
            )

        users = list((await session.scalars(select(User))).all())

    assert len(users) == 1
    assert users[0].id == first_user_id


@pytest.mark.asyncio
async def test_bootstrap_refuses_existing_email_without_modifying_that_user(
    bootstrap_session_factory,
) -> None:
    original_hash = hash_password("existing user's password")
    async with bootstrap_session_factory() as session:
        customer_role = await session.scalar(
            select(Role).where(Role.name == "customer")
        )
        assert customer_role is not None
        existing_user = User(
            email="existing@example.com",
            display_name="Existing User",
            password_hash=original_hash,
        )
        existing_user.role_assignments.append(UserRole(role=customer_role))
        session.add(existing_user)
        await session.commit()
        existing_user_id = existing_user.id

        with pytest.raises(bootstrap_admin.BootstrapAdminError, match="already in use"):
            await bootstrap_admin.create_bootstrap_admin(
                session,
                "EXISTING@example.com",
                "Replacement",
                "replacement password",
            )

        unchanged_user = await session.scalar(
            select(User)
            .options(selectinload(User.roles))
            .where(User.id == existing_user_id)
        )

    assert unchanged_user is not None
    assert unchanged_user.display_name == "Existing User"
    assert unchanged_user.password_hash == original_hash
    assert [role.name for role in unchanged_user.roles] == ["customer"]


@pytest.mark.asyncio
async def test_interactive_bootstrap_uses_hidden_password_prompt_and_safe_output(
    bootstrap_session_factory,
    monkeypatch,
    capsys,
) -> None:
    prompts = iter(["admin@example.com", "Admin"])
    hidden_prompts: list[str] = []
    monkeypatch.setattr("builtins.input", lambda _: next(prompts))

    def fake_getpass(prompt: str) -> str:
        hidden_prompts.append(prompt)
        return "correct horse battery staple"

    monkeypatch.setattr(bootstrap_admin, "getpass", fake_getpass)
    monkeypatch.setattr(
        bootstrap_admin,
        "async_session_factory",
        bootstrap_session_factory,
    )

    exit_code = await bootstrap_admin.main()

    output = capsys.readouterr()
    assert exit_code == 0
    assert hidden_prompts == ["Password: ", "Confirm password: "]
    assert output.out == "Created administrator account for admin@example.com.\n"
    assert "correct horse battery staple" not in output.out + output.err


@pytest.mark.asyncio
async def test_interactive_password_reset_selects_existing_admin_and_updates_only_password(
    bootstrap_session_factory,
    monkeypatch,
    capsys,
) -> None:
    async with bootstrap_session_factory() as session:
        administrator_role = await session.scalar(
            select(Role).where(Role.name == "administrator")
        )
        assert administrator_role is not None
        first_admin = User(
            email="first-admin@example.com",
            display_name="First Admin",
            password_hash=hash_password("first original password"),
        )
        first_admin.role_assignments.append(UserRole(role=administrator_role))
        selected_admin = User(
            email="selected-admin@example.com",
            display_name="Selected Admin",
            password_hash=hash_password("selected original password"),
        )
        selected_admin.role_assignments.append(UserRole(role=administrator_role))
        session.add_all([first_admin, selected_admin])
        await session.commit()
        first_admin_id = first_admin.id
        selected_admin_id = selected_admin.id
        first_admin_updated_at = first_admin.updated_at
        selected_admin_updated_at = selected_admin.updated_at

    input_prompts: list[str] = []
    hidden_prompts: list[str] = []
    monkeypatch.setattr(
        "builtins.input",
        lambda prompt: input_prompts.append(prompt) or "selected-admin@example.com",
    )
    hidden_passwords = iter(["new selected password", "new selected password"])

    def fake_getpass(prompt: str) -> str:
        hidden_prompts.append(prompt)
        return next(hidden_passwords)

    monkeypatch.setattr(reset_admin_password, "getpass", fake_getpass)
    monkeypatch.setattr(
        reset_admin_password,
        "async_session_factory",
        bootstrap_session_factory,
    )

    exit_code = await reset_admin_password.main()
    output = capsys.readouterr()

    async with bootstrap_session_factory() as session:
        first_admin_after = await session.get(User, first_admin_id)
        selected_admin_after = await session.get(User, selected_admin_id)
        assignments = list((await session.scalars(select(UserRole))).all())

    assert exit_code == 0
    assert input_prompts == ["Administrator email to reset: "]
    assert hidden_prompts == ["New password: ", "Confirm new password: "]
    assert "first-admin@example.com" in output.out
    assert "selected-admin@example.com" in output.out
    assert "new selected password" not in output.out + output.err
    assert first_admin_after is not None
    assert selected_admin_after is not None
    assert verify_password("first original password", first_admin_after.password_hash)
    assert verify_password("new selected password", selected_admin_after.password_hash)
    assert first_admin_after.updated_at == first_admin_updated_at
    assert selected_admin_after.updated_at == selected_admin_updated_at
    assert len(assignments) == 2


@pytest.mark.asyncio
async def test_interactive_password_reset_refuses_when_no_administrator_exists(
    bootstrap_session_factory,
    monkeypatch,
    capsys,
) -> None:
    monkeypatch.setattr(
        reset_admin_password,
        "async_session_factory",
        bootstrap_session_factory,
    )
    monkeypatch.setattr(
        reset_admin_password,
        "getpass",
        lambda _: pytest.fail(
            "Password prompt should not run when no administrator exists"
        ),
    )

    exit_code = await reset_admin_password.main()
    output = capsys.readouterr()

    assert exit_code == 1
    assert "No administrator account exists" in output.err
    assert "password" not in output.out.lower()


@pytest.mark.asyncio
async def test_password_reset_refuses_non_administrator_without_changing_user(
    bootstrap_session_factory,
) -> None:
    async with bootstrap_session_factory() as session:
        customer_role = await session.scalar(
            select(Role).where(Role.name == "customer")
        )
        assert customer_role is not None
        customer = User(
            email="customer@example.com",
            display_name="Customer",
            password_hash=hash_password("customer original password"),
        )
        customer.role_assignments.append(UserRole(role=customer_role))
        session.add(customer)
        await session.commit()
        customer_id = customer.id
        original_hash = customer.password_hash

        with pytest.raises(
            reset_admin_password.AdminPasswordResetError, match="No administrator"
        ):
            await reset_admin_password.reset_admin_password(
                session,
                customer.email,
                "replacement password",
            )

        unchanged_customer = await session.get(User, customer_id)

    assert unchanged_customer is not None
    assert unchanged_customer.password_hash == original_hash
