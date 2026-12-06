# LexWorkspace

Indian legal case management and research platform. Multi-tenant SaaS.

| Part | Stack |
| --- | --- |
| `frontend/` | React + TypeScript (Vite) |
| `backend/` | FastAPI, SQLAlchemy 2.x (async), Alembic, Pydantic |
| Identity | Keycloak (pinned to 26.4.0, single realm, Organizations), login pages in `keycloak-theme/` (Keycloakify + shadcn/ui) |
| Database | PostgreSQL 16 |
| Files | S3 (MinIO locally, added later) |

## Local setup

Requires Docker, [uv](https://docs.astral.sh/uv/) and Node 20+.

```bash
cp .env.example .env          # then change the passwords
(cd keycloak-theme && npm install && npm run build-keycloak-theme)   # shadcn login pages (JAR)
docker compose up -d          # Postgres :5432, Keycloak :8080 (both bound to 127.0.0.1)
./infra/keycloak/seed-dev-user.sh   # once Keycloak is up (takes ~30s on first start)

cd backend
uv sync
uv run alembic upgrade head   # creates/updates the schema (as lex_owner)
uv run uvicorn app.main:app --reload --port 8000
uv run pytest

cd ../frontend
npm install
npm run dev                   # http://localhost:5174, proxies /api -> :8000
```

- API docs: http://localhost:8000/api/docs
- Health: http://localhost:8000/api/v1/health
- Keycloak admin console: http://localhost:8080 (credentials from `.env`)

## Authentication (Keycloak)

The `lexworkspace` realm is imported from `infra/keycloak/import/lexworkspace-realm.json` on first
start. Import skips realms that already exist, so to re-apply edits, delete the realm in the
admin console and restart Keycloak. You don't need to delete the Postgres volume. Deleting the realm
also deletes its users, so run `seed-dev-user.sh` again afterwards.

The realm file is **development configuration**. It has open self-registration, no email
verification and a localhost redirect URI. A production realm needs its own settings: real
redirect URIs, SMTP with email verification, and MFA policy.

| Client | Type | Purpose |
| --- | --- | --- |
| `lexworkspace-web` | public, Authorization Code + PKCE (S256), no password grant | React app. Redirect URI `http://localhost:5174/auth/callback`. Its audience mapper adds `lexworkspace-api` to access tokens only. |
| `lexworkspace-api` | bearer-only | The API's audience identity. No login flows. |

The API accepts a token only if all of these hold:
- signed RS256 by a realm key
- `iss` equals `KEYCLOAK_ISSUER` exactly
- `aud` contains `lexworkspace-api`
- `typ` is `Bearer` (ID and refresh tokens are rejected)
- `azp` is `lexworkspace-web`
- it hasn't expired

Use `http://localhost:8080` everywhere. Keycloak's issuer is fixed to that hostname, and
`127.0.0.1` produces tokens the API rejects.

**Dev user and a token for curl.** The dev user's credentials come from `.env`:

```bash
./infra/keycloak/seed-dev-user.sh                # idempotent
cd backend
TOKEN=$(uv run python -m devtools.dev_token)     # runs the real PKCE login, no password grant
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/api/v1/me
```

`devtools/` is for development and tests only. Nothing in `app/` imports it.

**Tests.** `uv run pytest` runs the unit tests and the `integration` tests against the real
Keycloak and Postgres. Integration tests skip themselves when the stack isn't running or the schema
isn't migrated. They share the dev database, so they use random Keycloak subjects and delete
only the rows they created.

## Frontend

- **UI:** shadcn/ui only, built on Base UI with the Nova preset (Lucide icons, Geist font) and Tailwind v4.
  Add components with `npx shadcn@latest add <name>`. Style with theme tokens such as `bg-background`
  and `text-muted-foreground`, never hard-coded colors, so light and dark both work.
- **Theme:** Light, Dark or System (the default), from the toggle in the header. The choice is saved
  in `localStorage`. An inline script in `index.html` applies it before first paint, so the page
  never flashes the wrong theme.
- **Auth:** `react-oidc-context` / `oidc-client-ts` against `lexworkspace-web` (Authorization Code +
  PKCE). Tokens are kept in `sessionStorage` and renewed automatically. Config is in
  `frontend/.env.development`.
- **Data:** TanStack Query. `src/lib/api.ts` calls `/api/v1/...` with the access token, and Vite
  proxies those requests to FastAPI.
- The login, registration and password pages are served by Keycloak. They are built with the same
  shadcn setup in `keycloak-theme/`, which has its own README. The app passes the user's theme
  choice to them with `?ui_theme=`.

## Database roles

`infra/postgres/init.sh` runs once on an empty data volume and creates:

| Role | Purpose |
| --- | --- |
| `keycloak` | Owns the separate `keycloak` database. Never touches app data. |
| `lex_owner` | Owns the `lexworkspace` schema. Runs Alembic migrations. |
| `lex_app` | Runtime role for FastAPI. Read and write only, can't create tables, `NOBYPASSRLS`, so row-level security applies to it. |

If you change these settings, recreate the volume with `docker compose down -v`. **This deletes all local data.**

## Database schema and migrations

Alembic migrations live in `backend/migrations/versions/` and are written by hand. The schema uses
CHECK constraints, partial indexes and triggers, so autogenerate isn't reliable. The ORM models in
`app/modules/*/models.py` must match the migrations; `uv run alembic check` reports any drift.
Migrations connect as `lex_owner`, the API as `lex_app`.

```bash
uv run alembic upgrade head      # apply
uv run alembic downgrade -1      # undo the last migration
uv run alembic check             # ORM models vs. database
```

**Users and workspaces.** Keycloak owns identity; `users` is the application profile, keyed by the
token's `sub` (`keycloak_user_id`). On a user's first authenticated request, the API creates
the user row, a `PERSONAL` workspace and an `ACTIVE` owner membership, in one transaction. This
is safe when the app sends several requests at once: duplicates are prevented by unique constraints,
not by checks in code. Email and name are copied from the token when they change, and are never used
for authorization. `users.email` isn't unique: someone deleted in Keycloak can register again with
the same email and a new `sub`.

## Roadmap

0. Repo skeleton, compose, health endpoint ✓
1. Keycloak realm and clients, FastAPI JWT validation, `GET /me` ✓
2. `users`, `workspaces`, `workspace_memberships` and personal workspace on first login ✓
3. Roles and permissions, `X-Workspace-ID` resolution, `require_permission`
4. Postgres RLS and cross-tenant isolation tests
5. Organization provisioning and invites through Keycloak Organizations
6. Clients and matters, then cases and hearings, tasks, documents and drafts, research
