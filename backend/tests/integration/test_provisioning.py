"""First-login provisioning and the identity schema, against the real local Postgres.

Runs as lex_app (the API's runtime role) in the shared dev database, so every test uses random
`sub`s and deletes only the rows it created. Skipped when Postgres isn't reachable or the schema
hasn't been migrated (`uv run alembic upgrade head`).
"""

import asyncio
import uuid
from collections.abc import AsyncIterator, Callable

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select, text, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool

from app.core.config import get_settings
from app.core.security import get_token_validator
from app.integrations.keycloak.token_validator import TokenClaims
from app.main import app
from app.modules.identity import service
from app.modules.identity.models import User, Workspace, WorkspaceMembership
from app.modules.identity.service import get_or_provision_user
from tests.integration.conftest import db_unready_reason

pytestmark = pytest.mark.integration


_skip_reason = db_unready_reason()
if _skip_reason:
    pytest.skip(_skip_reason, allow_module_level=True)


@pytest.fixture
async def engine() -> AsyncIterator[AsyncEngine]:
    engine = create_async_engine(get_settings().app_database_url, poolclass=NullPool)
    yield engine
    await engine.dispose()


@pytest.fixture
def sessions(engine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(engine, expire_on_commit=False)


@pytest.fixture
async def new_sub(sessions) -> AsyncIterator[Callable[[], str]]:
    """Hands out unique Keycloak subjects and deletes everything created for them afterwards."""
    created: list[str] = []

    def make() -> str:
        sub = f"test-{uuid.uuid4()}"
        created.append(sub)
        return sub

    yield make

    async with sessions() as s, s.begin():
        users = select(User.id).where(User.keycloak_user_id.in_(created)).scalar_subquery()
        workspaces = select(Workspace.id).where(Workspace.owner_user_id.in_(users))
        await s.execute(
            WorkspaceMembership.__table__.delete().where(
                WorkspaceMembership.user_id.in_(users)
                | WorkspaceMembership.workspace_id.in_(workspaces.scalar_subquery())
            )
        )
        await s.execute(Workspace.__table__.delete().where(Workspace.owner_user_id.in_(users)))
        await s.execute(User.__table__.delete().where(User.keycloak_user_id.in_(created)))


async def counts(sessions, sub: str) -> tuple[int, int, int]:
    async with sessions() as s:
        user_ids = select(User.id).where(User.keycloak_user_id == sub).scalar_subquery()
        n_users = await s.scalar(select(func.count()).where(User.keycloak_user_id == sub))
        n_ws = await s.scalar(
            select(func.count()).select_from(Workspace).where(Workspace.owner_user_id.in_(user_ids))
        )
        n_members = await s.scalar(
            select(func.count())
            .select_from(WorkspaceMembership)
            .where(WorkspaceMembership.user_id.in_(user_ids))
        )
        return n_users, n_ws, n_members


async def test_first_login_creates_user_personal_workspace_and_owner_membership(
    sessions, new_sub
) -> None:
    sub = new_sub()
    claims = TokenClaims(sub=sub, email="riya@example.com", name="Riya Sharma")
    async with sessions() as s:
        user = await get_or_provision_user(s, claims)

    async with sessions() as s:
        ws = await s.scalar(select(Workspace).where(Workspace.owner_user_id == user.id))
        member = await s.scalar(
            select(WorkspaceMembership).where(WorkspaceMembership.user_id == user.id)
        )
    assert (user.email, user.full_name) == ("riya@example.com", "Riya Sharma")
    assert user.status == "ACTIVE"
    assert user.last_synced_at is not None
    assert (ws.workspace_type, ws.name, ws.status, ws.timezone) == (
        "PERSONAL",
        "Personal",
        "ACTIVE",
        "Asia/Kolkata",
    )
    assert ws.slug.startswith("riya-sharma-")
    assert ws.keycloak_org_id is None
    assert (member.workspace_id, member.status) == (ws.id, "ACTIVE")
    assert member.joined_at is not None

    # Second login: same rows, nothing new.
    async with sessions() as s:
        again = await get_or_provision_user(s, claims)
    assert again.id == user.id
    assert await counts(sessions, sub) == (1, 1, 1)


async def test_concurrent_first_requests_provision_exactly_once(
    sessions, new_sub, monkeypatch
) -> None:
    sub = new_sub()
    claims = TokenClaims(sub=sub, email="race@example.com", name="Race Condition")

    # Count lookups: a request that loses the insert race looks the user up a second time. Without
    # that, the requests merely ran one after another and the test would prove nothing.
    lookups = 0
    real_get_by_sub = service._get_by_sub

    async def counting_get_by_sub(session, s):
        nonlocal lookups
        lookups += 1
        return await real_get_by_sub(session, s)

    monkeypatch.setattr(service, "_get_by_sub", counting_get_by_sub)

    async def one_request() -> uuid.UUID:
        async with sessions() as s:  # separate session and connection per request
            return (await get_or_provision_user(s, claims)).id

    ids = await asyncio.gather(*(one_request() for _ in range(10)))
    assert lookups > 10, "no request hit the ON CONFLICT path; the race wasn't exercised"
    assert len(set(ids)) == 1
    assert await counts(sessions, sub) == (1, 1, 1)


async def test_profile_snapshot_follows_token_but_absent_claims_dont_erase(
    sessions, new_sub
) -> None:
    sub = new_sub()
    async with sessions() as s:
        user = await get_or_provision_user(s, TokenClaims(sub=sub, email="a@example.com", name="A"))
    first_sync = user.last_synced_at

    # Unchanged claims: no write at all.
    async with sessions() as s:
        same = await get_or_provision_user(s, TokenClaims(sub=sub, email="a@example.com", name="A"))
    assert same.last_synced_at == first_sync
    assert same.updated_at == user.updated_at

    # Name and email changed in Keycloak.
    async with sessions() as s:
        await get_or_provision_user(s, TokenClaims(sub=sub, email="b@example.com", name="B"))
    # A token without the email/profile scopes carries neither claim.
    async with sessions() as s:
        await get_or_provision_user(s, TokenClaims(sub=sub))

    async with sessions() as s:
        stored = await s.scalar(select(User).where(User.keycloak_user_id == sub))
    assert (stored.email, stored.full_name) == ("b@example.com", "B")
    assert stored.last_synced_at > first_sync
    assert stored.updated_at > user.updated_at  # set_updated_at trigger


async def test_same_email_with_new_keycloak_subject_still_provisions(sessions, new_sub) -> None:
    # A user deleted in Keycloak who registers again: new sub, same email.
    async with sessions() as s:
        old = await get_or_provision_user(s, TokenClaims(sub=new_sub(), email="re@example.com"))
    async with sessions() as s:
        new = await get_or_provision_user(s, TokenClaims(sub=new_sub(), email="re@example.com"))
    assert new.id != old.id


async def test_slug_collision_is_retried(sessions, new_sub, monkeypatch) -> None:
    async with sessions() as s:
        first = await get_or_provision_user(s, TokenClaims(sub=new_sub(), name="Same Name"))
        taken = await s.scalar(select(Workspace.slug).where(Workspace.owner_user_id == first.id))

    slugs = iter([taken, taken, f"same-name-{uuid.uuid4().hex[:6]}"])
    monkeypatch.setattr(service, "personal_workspace_slug", lambda user: next(slugs))
    sub = new_sub()
    async with sessions() as s:
        second = await get_or_provision_user(s, TokenClaims(sub=sub, name="Same Name"))
        slug = await s.scalar(select(Workspace.slug).where(Workspace.owner_user_id == second.id))
    assert slug != taken
    assert await counts(sessions, sub) == (1, 1, 1)


@pytest.mark.parametrize(
    ("sql", "constraint"),
    [
        (
            "INSERT INTO workspaces (name, slug, workspace_type, owner_user_id) "
            "VALUES ('Second', :slug, 'PERSONAL', :uid)",
            "uq_workspaces_one_personal_per_owner",
        ),
        (
            "INSERT INTO workspaces (name, slug, workspace_type, owner_user_id, keycloak_org_id) "
            "VALUES ('P', :slug, 'PERSONAL', :uid, 'kc-org')",
            "ck_workspaces_org_link",
        ),
        (
            "INSERT INTO workspaces (name, slug, workspace_type, owner_user_id) "
            "VALUES ('Firm', :slug, 'ORGANIZATION', :uid)",
            "ck_workspaces_org_link",
        ),
        (
            "INSERT INTO workspaces (name, slug, workspace_type, owner_user_id, keycloak_org_id) "
            "VALUES ('Firm', 'Not A Slug', 'ORGANIZATION', :uid, :slug)",
            "ck_workspaces_slug_format",
        ),
        (
            "INSERT INTO workspace_memberships (workspace_id, user_id, status, joined_at) "
            "SELECT id, :uid, 'ACTIVE', now() FROM workspaces "
            "WHERE owner_user_id = :uid AND :slug <> ''",
            "uq_workspace_memberships_workspace_id_user_id",
        ),
        (
            "UPDATE workspace_memberships SET joined_at = NULL WHERE user_id = :uid "
            "AND :slug <> ''",
            "ck_workspace_memberships_active_has_joined_at",
        ),
        (
            "UPDATE users SET status = 'BANNED' WHERE id = :uid AND :slug <> ''",
            "ck_users_status",
        ),
    ],
)
async def test_schema_rejects_invalid_rows(sessions, new_sub, sql, constraint) -> None:
    async with sessions() as s:
        user = await get_or_provision_user(s, TokenClaims(sub=new_sub(), name="Constraint"))
    async with sessions() as s:
        with pytest.raises(IntegrityError) as exc:
            await s.execute(text(sql), {"uid": user.id, "slug": f"x-{uuid.uuid4().hex[:8]}"})
        assert constraint in str(exc.value.orig)


# --- /me through the app (token validation stubbed; Postgres real) --------------------------


class StubValidator:
    def __init__(self, claims: TokenClaims) -> None:
        self.claims = claims

    async def validate(self, token: str) -> TokenClaims:
        return self.claims


@pytest.fixture
async def client_as() -> AsyncIterator[Callable[[TokenClaims], AsyncClient]]:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:

        def as_user(claims: TokenClaims) -> AsyncClient:
            app.dependency_overrides[get_token_validator] = lambda: StubValidator(claims)
            return c

        yield as_user
    app.dependency_overrides.clear()


async def test_me_returns_profile_and_personal_workspace(client_as, new_sub) -> None:
    sub = new_sub()
    claims = TokenClaims(sub=sub, email="me@example.com", name="Meera Rao", email_verified=True)
    response = await client_as(claims).get("/api/v1/me", headers={"Authorization": "Bearer t"})
    assert response.status_code == 200
    body = response.json()
    assert body["keycloak_user_id"] == sub
    assert (body["email"], body["name"], body["email_verified"], body["status"]) == (
        "me@example.com",
        "Meera Rao",
        True,
        "ACTIVE",
    )
    [ws] = body["workspaces"]
    assert (ws["name"], ws["workspace_type"], ws["status"], ws["is_owner"]) == (
        "Personal",
        "PERSONAL",
        "ACTIVE",
        True,
    )
    assert uuid.UUID(body["id"]) and uuid.UUID(ws["id"])


async def test_me_hides_archived_workspaces_and_inactive_memberships(
    client_as, sessions, new_sub
) -> None:
    claims = TokenClaims(sub=new_sub(), name="Arch")
    c = client_as(claims)
    me = (await c.get("/api/v1/me", headers={"Authorization": "Bearer t"})).json()
    assert len(me["workspaces"]) == 1

    async with sessions() as s, s.begin():
        await s.execute(
            update(Workspace).where(Workspace.owner_user_id == me["id"]).values(status="ARCHIVED")
        )
    me = (await c.get("/api/v1/me", headers={"Authorization": "Bearer t"})).json()
    assert me["workspaces"] == []

    async with sessions() as s, s.begin():
        await s.execute(
            update(Workspace).where(Workspace.owner_user_id == me["id"]).values(status="ACTIVE")
        )
        await s.execute(
            update(WorkspaceMembership)
            .where(WorkspaceMembership.user_id == me["id"])
            .values(status="SUSPENDED")
        )
    me = (await c.get("/api/v1/me", headers={"Authorization": "Bearer t"})).json()
    assert me["workspaces"] == []


async def test_suspended_user_gets_403(client_as, sessions, new_sub) -> None:
    sub = new_sub()
    c = client_as(TokenClaims(sub=sub))
    assert (await c.get("/api/v1/me", headers={"Authorization": "Bearer t"})).status_code == 200

    async with sessions() as s, s.begin():
        await s.execute(update(User).where(User.keycloak_user_id == sub).values(status="SUSPENDED"))
    response = await c.get("/api/v1/me", headers={"Authorization": "Bearer t"})
    assert response.status_code == 403
    assert response.json() == {"detail": "Account is not active"}
