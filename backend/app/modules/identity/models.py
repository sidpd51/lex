"""Identity & workspace tables. The schema itself lives in the Alembic migrations; these mappings
must match them (names, nullability). Status/type values are plain strings with CHECK constraints
in the database, as the design recommends over Postgres ENUMs."""

import uuid
from datetime import datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, Timestamps


class UserStatus(StrEnum):
    ACTIVE = "ACTIVE"
    SUSPENDED = "SUSPENDED"
    DEACTIVATED = "DEACTIVATED"


class WorkspaceType(StrEnum):
    PERSONAL = "PERSONAL"
    ORGANIZATION = "ORGANIZATION"


class WorkspaceStatus(StrEnum):
    ACTIVE = "ACTIVE"
    SUSPENDED = "SUSPENDED"
    ARCHIVED = "ARCHIVED"


class MembershipStatus(StrEnum):
    INVITED = "INVITED"
    ACTIVE = "ACTIVE"
    SUSPENDED = "SUSPENDED"
    REMOVED = "REMOVED"


_uuid_pk = {"primary_key": True, "server_default": text("gen_random_uuid()")}


class User(Timestamps, Base):
    """Application profile of a Keycloak user. Keycloak owns credentials; `keycloak_user_id` (the
    token's `sub`) is the identity key. Email and name are snapshots, never used for auth."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("status IN ('ACTIVE', 'SUSPENDED', 'DEACTIVATED')", name="status"),
        Index("ix_users_email_lower", func.lower(text("email"))),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), **_uuid_pk)
    keycloak_user_id: Mapped[str] = mapped_column(String(255), unique=True)
    email: Mapped[str | None] = mapped_column(String(255))
    full_name: Mapped[str | None] = mapped_column(Text)
    phone: Mapped[str | None] = mapped_column(String(20))
    avatar_url: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), server_default=UserStatus.ACTIVE)
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Workspace(Timestamps, Base):
    __tablename__ = "workspaces"
    __table_args__ = (
        CheckConstraint("workspace_type IN ('PERSONAL', 'ORGANIZATION')", name="type"),
        CheckConstraint("status IN ('ACTIVE', 'SUSPENDED', 'ARCHIVED')", name="status"),
        CheckConstraint("slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'", name="slug_format"),
        CheckConstraint(
            "(workspace_type = 'PERSONAL') = (keycloak_org_id IS NULL)", name="org_link"
        ),
        CheckConstraint("jsonb_typeof(settings) = 'object'", name="settings_object"),
        Index(
            "uq_workspaces_one_personal_per_owner",
            "owner_user_id",
            unique=True,
            postgresql_where=text("workspace_type = 'PERSONAL'"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), **_uuid_pk)
    name: Mapped[str] = mapped_column(String(200))
    slug: Mapped[str] = mapped_column(String(150), unique=True)
    workspace_type: Mapped[str] = mapped_column(String(20))
    owner_user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    keycloak_org_id: Mapped[str | None] = mapped_column(String(255), unique=True)
    status: Mapped[str] = mapped_column(String(20), server_default=WorkspaceStatus.ACTIVE)
    timezone: Mapped[str] = mapped_column(String(50), server_default="Asia/Kolkata")
    settings: Mapped[dict[str, Any]] = mapped_column(JSONB, server_default=text("'{}'::jsonb"))


class WorkspaceMembership(Timestamps, Base):
    __tablename__ = "workspace_memberships"
    __table_args__ = (
        UniqueConstraint("workspace_id", "user_id"),
        # Target for composite (workspace_id, membership_id) foreign keys.
        UniqueConstraint("workspace_id", "id"),
        CheckConstraint("status IN ('INVITED', 'ACTIVE', 'SUSPENDED', 'REMOVED')", name="status"),
        CheckConstraint("status <> 'ACTIVE' OR joined_at IS NOT NULL", name="active_has_joined_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), **_uuid_pk)
    workspace_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("workspaces.id"))
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), index=True)
    status: Mapped[str] = mapped_column(String(20))
    joined_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    invited_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
