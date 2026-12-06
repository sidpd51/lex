from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.security import get_token_validator
from app.integrations.keycloak.token_validator import (
    SigningKeysUnavailableError,
    TokenClaims,
    TokenValidationError,
)
from app.main import app


class StubValidator:
    def __init__(self, result: TokenClaims | Exception) -> None:
        self.result = result
        self.seen: list[str] = []

    async def validate(self, token: str) -> TokenClaims:
        self.seen.append(token)
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


@pytest.fixture
async def client() -> AsyncIterator[AsyncClient]:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c
    app.dependency_overrides.clear()


def use_validator(stub: StubValidator) -> StubValidator:
    app.dependency_overrides[get_token_validator] = lambda: stub
    return stub


async def test_me_returns_identity_from_token(client) -> None:
    stub = use_validator(
        StubValidator(TokenClaims(sub="kc-1", email="a@example.com", name="A", email_verified=True))
    )
    response = await client.get("/api/v1/me", headers={"Authorization": "Bearer tok"})
    assert response.status_code == 200
    assert response.json() == {
        "keycloak_user_id": "kc-1",
        "email": "a@example.com",
        "email_verified": True,
        "name": "A",
    }
    assert stub.seen == ["tok"]


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Authorization": ""},
        {"Authorization": "Bearer"},
        {"Authorization": "Bearer   "},
        {"Authorization": "Basic dXNlcjpwYXNz"},
        {"Authorization": "tok"},
    ],
)
async def test_missing_or_non_bearer_credentials_get_401(client, headers) -> None:
    stub = use_validator(StubValidator(TokenClaims(sub="never")))
    response = await client.get("/api/v1/me", headers=headers)
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert stub.seen == []  # the validator isn't even consulted


async def test_invalid_token_gets_401_without_leaking_reason(client) -> None:
    use_validator(StubValidator(TokenValidationError("invalid token: Signature has expired")))
    response = await client.get("/api/v1/me", headers={"Authorization": "Bearer tok"})
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert response.json() == {"detail": "Invalid or expired token"}
    assert "Signature" not in response.text


async def test_keycloak_unreachable_is_503_not_401(client) -> None:
    use_validator(StubValidator(SigningKeysUnavailableError("down")))
    response = await client.get("/api/v1/me", headers={"Authorization": "Bearer tok"})
    assert response.status_code == 503


async def test_health_needs_no_token(client) -> None:
    assert (await client.get("/api/v1/health")).status_code == 200
