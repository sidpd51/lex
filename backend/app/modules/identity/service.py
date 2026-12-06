"""Maps a validated Keycloak identity to the application user, creating it on first login.

First login creates, in one transaction: the user row, a PERSONAL workspace and an ACTIVE owner
membership. The SPA fires several API calls at once right after sign-in, so provisioning must be
safe under concurrency:

- The user insert uses ON CONFLICT (keycloak_user_id) DO NOTHING. Under READ COMMITTED a
  concurrent insert of the same `sub` waits for the other transaction to finish, then skips; the
  loser re-reads the row the winner committed (with its workspace, since both are one commit).
- The partial unique index `uq_workspaces_one_personal_per_owner` backs this up in the database.
- A random slug collision is retried inside a savepoint, so it can never leave a user without a
  personal workspace.
"""

import re
import secrets
import unicodedata
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import case, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.integrations.keycloak.token_validator import TokenClaims
from app.modules.identity.models import (
    MembershipStatus,
    User,
    UserStatus,
    Workspace,
    WorkspaceMembership,
    WorkspaceStatus,
    WorkspaceType,
)

SLUG_ATTEMPTS = 5
_SLUG_BASE_MAX = 40


class ProvisioningError(RuntimeError):
    pass


def slugify(value: str) -> str:
    ascii_text = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")
    return slug[:_SLUG_BASE_MAX].rstrip("-")


def personal_workspace_slug(user: User) -> str:
    base = slugify(user.full_name or "") or slugify((user.email or "").split("@")[0]) or "personal"
    return f"{base}-{secrets.token_hex(3)}"


def _now() -> datetime:
    return datetime.now(UTC)


async def get_or_provision_user(session: AsyncSession, claims: TokenClaims) -> User:
    """Return the user for `claims.sub`, creating it (with its personal workspace) if needed.
    Commits any change before returning."""
    user = await _get_by_sub(session, claims.sub)
    if user is None:
        user = await _provision(session, claims)
    elif _sync_profile(user, claims):
        await session.commit()
    return user


async def _get_by_sub(session: AsyncSession, sub: str) -> User | None:
    return await session.scalar(select(User).where(User.keycloak_user_id == sub))


def _sync_profile(user: User, claims: TokenClaims) -> bool:
    """Refresh the profile snapshot from the token. Only claims that are present overwrite, so a
    token without the `email` scope doesn't erase the stored email. Returns True if changed."""
    changed = False
    for attr, value in (("email", claims.email), ("full_name", claims.name)):
        if value is not None and getattr(user, attr) != value:
            setattr(user, attr, value)
            changed = True
    if changed:
        user.last_synced_at = _now()
    return changed


async def _provision(session: AsyncSession, claims: TokenClaims) -> User:
    now = _now()
    user_id = await session.scalar(
        insert(User)
        .values(
            keycloak_user_id=claims.sub,
            email=claims.email,
            full_name=claims.name,
            status=UserStatus.ACTIVE,
            last_synced_at=now,
        )
        .on_conflict_do_nothing(index_elements=[User.keycloak_user_id])
        .returning(User.id)
    )
    if user_id is None:
        # A concurrent request provisioned this user and has committed; use its row.
        await session.rollback()
        user = await _get_by_sub(session, claims.sub)
        if user is None:  # pragma: no cover - would mean the winner rolled back after all
            raise ProvisioningError(f"user {claims.sub!r} vanished during provisioning")
        return user

    user = await session.get_one(User, user_id)
    workspace = await _create_personal_workspace(session, user)
    session.add(
        WorkspaceMembership(
            workspace_id=workspace.id,
            user_id=user.id,
            status=MembershipStatus.ACTIVE,
            joined_at=now,
        )
    )
    await session.commit()
    return user


async def _create_personal_workspace(session: AsyncSession, user: User) -> Workspace:
    for _ in range(SLUG_ATTEMPTS):
        workspace = Workspace(
            name="Personal",
            slug=personal_workspace_slug(user),
            workspace_type=WorkspaceType.PERSONAL,
            owner_user_id=user.id,
            status=WorkspaceStatus.ACTIVE,
        )
        try:
            async with session.begin_nested():
                session.add(workspace)
        except IntegrityError as exc:
            if "uq_workspaces_slug" not in str(exc.orig):
                raise
            continue  # random suffix collided; savepoint rolled back, try another
        return workspace
    raise ProvisioningError("could not find a free workspace slug")


@dataclass(frozen=True)
class WorkspaceSummary:
    id: uuid.UUID
    name: str
    slug: str
    workspace_type: str
    status: str
    is_owner: bool


async def list_user_workspaces(session: AsyncSession, user: User) -> list[WorkspaceSummary]:
    """Workspaces the user can enter: ACTIVE membership, workspace not archived.
    Personal workspace first, then by name."""
    rows = await session.execute(
        select(Workspace)
        .join(WorkspaceMembership, WorkspaceMembership.workspace_id == Workspace.id)
        .where(
            WorkspaceMembership.user_id == user.id,
            WorkspaceMembership.status == MembershipStatus.ACTIVE,
            Workspace.status != WorkspaceStatus.ARCHIVED,
        )
        .order_by(
            case((Workspace.workspace_type == WorkspaceType.PERSONAL, 0), else_=1),
            Workspace.name,
        )
    )
    return [
        WorkspaceSummary(
            id=w.id,
            name=w.name,
            slug=w.slug,
            workspace_type=w.workspace_type,
            status=w.status,
            is_owner=w.owner_user_id == user.id,
        )
        for w in rows.scalars()
    ]
