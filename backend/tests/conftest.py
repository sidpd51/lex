from collections.abc import AsyncIterator

import pytest

from app.database.session import dispose_engine


@pytest.fixture(autouse=True)
async def _fresh_app_engine() -> AsyncIterator[None]:
    """pytest-asyncio gives each test its own event loop, and asyncpg connections are bound to the
    loop that opened them. Drop the app's pooled engine after every test so the next test's loop
    starts clean."""
    yield
    await dispose_engine()
