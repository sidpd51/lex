"""Identity & workspaces: users, workspaces, workspace_memberships.

Revision ID: 0001
Revises:
Create Date: 2026-12-06

Follows the Keycloak-revised model in the design doc (users is an application profile keyed by
the Keycloak `sub`; no passwords here), with these deliberate differences:

- users.email is NOT unique. Keycloak already enforces unique emails among its live users, and a
  user deleted in Keycloak who registers again gets a new `sub` with the same email; a unique
  index here would make their first login fail. Lookups use the case-insensitive index instead.
- users.full_name is TEXT, not VARCHAR(150): Keycloak allows 255 chars each for first and last
  name, and a profile snapshot must never make login fail.
- workspace_memberships has no keycloak_org_id column; it's derivable from the workspace.

Tenant-related constraints added now so later steps can rely on them:
- UNIQUE (workspace_id, id) on memberships: target for composite FKs (membership_roles, Step 3).
- One PERSONAL workspace per owner (partial unique index): makes first-login provisioning
  idempotent at the database level.
- PERSONAL workspaces have no Keycloak organization; ORGANIZATION workspaces must have one.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Alembic created alembic_version as lex_owner, so the default privileges from init.sh
    # granted lex_app write access to it. The runtime role has no business there.
    op.execute("REVOKE ALL ON TABLE alembic_version FROM lex_app")

    op.execute(
        """
        CREATE FUNCTION set_updated_at() RETURNS trigger
        LANGUAGE plpgsql AS $$
        BEGIN
          NEW.updated_at := now();
          RETURN NEW;
        END
        $$
        """
    )

    # asyncpg runs one statement per call.
    for statement in (
        """
        CREATE TABLE users (
          id               uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          keycloak_user_id varchar(255) NOT NULL,
          email            varchar(255),
          full_name        text,
          phone            varchar(20),
          avatar_url       text,
          status           varchar(20) NOT NULL DEFAULT 'ACTIVE',
          last_synced_at   timestamptz,
          created_at       timestamptz NOT NULL DEFAULT now(),
          updated_at       timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT uq_users_keycloak_user_id UNIQUE (keycloak_user_id),
          CONSTRAINT ck_users_status CHECK (status IN ('ACTIVE', 'SUSPENDED', 'DEACTIVATED'))
        )
        """,
        """
        CREATE INDEX ix_users_email_lower ON users (lower(email))
        """,
        """
        CREATE TABLE workspaces (
          id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          name            varchar(200) NOT NULL,
          slug            varchar(150) NOT NULL,
          workspace_type  varchar(20) NOT NULL,
          owner_user_id   uuid NOT NULL,
          keycloak_org_id varchar(255),
          status          varchar(20) NOT NULL DEFAULT 'ACTIVE',
          timezone        varchar(50) NOT NULL DEFAULT 'Asia/Kolkata',
          settings        jsonb NOT NULL DEFAULT '{}'::jsonb,
          created_at      timestamptz NOT NULL DEFAULT now(),
          updated_at      timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT fk_workspaces_owner_user_id_users
            FOREIGN KEY (owner_user_id) REFERENCES users (id),
          CONSTRAINT uq_workspaces_slug UNIQUE (slug),
          CONSTRAINT uq_workspaces_keycloak_org_id UNIQUE (keycloak_org_id),
          CONSTRAINT ck_workspaces_type CHECK (workspace_type IN ('PERSONAL', 'ORGANIZATION')),
          CONSTRAINT ck_workspaces_status CHECK (status IN ('ACTIVE', 'SUSPENDED', 'ARCHIVED')),
          CONSTRAINT ck_workspaces_slug_format CHECK (slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'),
          CONSTRAINT ck_workspaces_org_link
            CHECK ((workspace_type = 'PERSONAL') = (keycloak_org_id IS NULL)),
          CONSTRAINT ck_workspaces_settings_object CHECK (jsonb_typeof(settings) = 'object')
        )
        """,
        """
        CREATE UNIQUE INDEX uq_workspaces_one_personal_per_owner
          ON workspaces (owner_user_id) WHERE workspace_type = 'PERSONAL'
        """,
        """
        CREATE TABLE workspace_memberships (
          id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
          workspace_id uuid NOT NULL,
          user_id      uuid NOT NULL,
          status       varchar(20) NOT NULL,
          joined_at    timestamptz,
          invited_by   uuid,
          created_at   timestamptz NOT NULL DEFAULT now(),
          updated_at   timestamptz NOT NULL DEFAULT now(),
          CONSTRAINT fk_workspace_memberships_workspace_id_workspaces
            FOREIGN KEY (workspace_id) REFERENCES workspaces (id),
          CONSTRAINT fk_workspace_memberships_user_id_users
            FOREIGN KEY (user_id) REFERENCES users (id),
          CONSTRAINT fk_workspace_memberships_invited_by_users
            FOREIGN KEY (invited_by) REFERENCES users (id),
          CONSTRAINT uq_workspace_memberships_workspace_id_user_id UNIQUE (workspace_id, user_id),
          CONSTRAINT uq_workspace_memberships_workspace_id_id UNIQUE (workspace_id, id),
          CONSTRAINT ck_workspace_memberships_status
            CHECK (status IN ('INVITED', 'ACTIVE', 'SUSPENDED', 'REMOVED')),
          CONSTRAINT ck_workspace_memberships_active_has_joined_at
            CHECK (status <> 'ACTIVE' OR joined_at IS NOT NULL)
        )
        """,
        """
        CREATE INDEX ix_workspace_memberships_user_id ON workspace_memberships (user_id)
        """,
    ):
        op.execute(statement)

    for table in ("users", "workspaces", "workspace_memberships"):
        op.execute(
            f"CREATE TRIGGER trg_{table}_updated_at BEFORE UPDATE ON {table} "
            "FOR EACH ROW EXECUTE FUNCTION set_updated_at()"
        )


def downgrade() -> None:
    op.execute("DROP TABLE workspace_memberships")
    op.execute("DROP TABLE workspaces")
    op.execute("DROP TABLE users")
    op.execute("DROP FUNCTION set_updated_at()")
