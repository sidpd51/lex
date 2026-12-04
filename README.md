# LexWorkspace

Indian legal case management and research platform. Multi-tenant SaaS.

| Part | Stack |
| --- | --- |
| `frontend/` | React + TypeScript (Vite) |
| `backend/` | FastAPI, SQLAlchemy 2.x (async), Alembic, Pydantic |
| Identity | Keycloak (pinned to 26.4.0, single realm, Organizations) |
| Database | PostgreSQL 16 |
| Files | S3 (MinIO locally, added later) |

## Local setup

Requires Docker, [uv](https://docs.astral.sh/uv/) and Node 20+.

```bash
cp .env.example .env          # then change the passwords
docker compose up -d          # Postgres :5432, Keycloak :8080 (both bound to 127.0.0.1)

cd backend
uv sync
uv run uvicorn app.main:app --reload --port 8000
uv run pytest

cd ../frontend
npm install
npm run dev                   # http://localhost:5174, proxies /api -> :8000
```

- API docs: http://localhost:8000/api/docs
- Health: http://localhost:8000/api/v1/health
- Keycloak admin console: http://localhost:8080 (credentials from `.env`)

## Database roles

`infra/postgres/init.sh` runs once on an empty data volume and creates:

| Role | Purpose |
| --- | --- |
| `keycloak` | Owns the separate `keycloak` database. Never touches app data. |
| `lex_owner` | Owns the `lexworkspace` schema. Runs Alembic migrations. |
| `lex_app` | Runtime role for FastAPI. Read and write only, can't create tables, `NOBYPASSRLS`, so row-level security applies to it. |

If you change these settings, recreate the volume with `docker compose down -v`. **This deletes all local data.**

## Roadmap

0. Repo skeleton, compose, health endpoint ← *done*
1. Keycloak realm and clients, FastAPI JWT validation, `GET /me`
2. `users`, `workspaces`, `workspace_memberships` and personal workspace on first login
3. Roles and permissions, `X-Workspace-ID` resolution, `require_permission`
4. Postgres RLS and cross-tenant isolation tests
5. Organization provisioning and invites through Keycloak Organizations
6. Clients and matters, then cases and hearings, tasks, documents and drafts, research
