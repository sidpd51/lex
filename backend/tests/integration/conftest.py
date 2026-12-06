import asyncio

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import get_settings


async def _db_unready_reason() -> str | None:
    engine = create_async_engine(get_settings().app_database_url, poolclass=NullPool)
    try:
        async with engine.connect() as conn:
            found = await conn.scalar(text("SELECT to_regclass('public.workspace_memberships')"))
            return None if found else "schema not migrated: run `uv run alembic upgrade head`"
    except Exception as exc:  # noqa: BLE001 - any connection failure means "skip"
        return f"local Postgres not reachable as lex_app ({type(exc).__name__})"
    finally:
        await engine.dispose()


def db_unready_reason() -> str | None:
    """Why the database-backed tests can't run, or None. Call outside a running event loop."""
    return asyncio.run(_db_unready_reason())


@pytest.fixture(scope="session")
def require_db() -> None:
    reason = db_unready_reason()
    if reason:
        pytest.skip(reason)
