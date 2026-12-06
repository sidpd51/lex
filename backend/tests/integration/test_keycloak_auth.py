"""End-to-end auth against the real local Keycloak (docker compose up + seed-dev-user.sh).

Skipped automatically when Keycloak isn't reachable or the dev user isn't configured.
"""

from collections.abc import AsyncIterator

import httpx
import jwt
import pytest
from httpx import ASGITransport, AsyncClient

from app.core.security import get_token_validator
from app.main import app
from devtools.keycloak_login import DevLoginSettings, LoginFailed, login

pytestmark = pytest.mark.integration

settings = DevLoginSettings()


def _keycloak_up() -> bool:
    try:
        url = f"{settings.keycloak_issuer}/.well-known/openid-configuration"
        return httpx.get(url, timeout=2).status_code == 200
    except httpx.HTTPError:
        return False


if not _keycloak_up():
    pytest.skip("local Keycloak not reachable", allow_module_level=True)
if not (settings.dev_user_email and settings.dev_user_password):
    pytest.skip("DEV_USER_EMAIL / DEV_USER_PASSWORD not set", allow_module_level=True)


def dev_login(**kwargs) -> dict:
    try:
        return login(
            settings.dev_user_email, settings.dev_user_password, settings.keycloak_issuer, **kwargs
        )
    except LoginFailed as exc:
        pytest.fail(
            f"dev login failed ({exc}). Run ./infra/keycloak/seed-dev-user.sh: it creates the "
            "user if missing (deleting the realm deletes it), resets the password from .env "
            "and clears brute-force lockouts."
        )


@pytest.fixture(scope="module")
def web_tokens() -> dict:
    return dev_login()


@pytest.fixture
async def client() -> AsyncIterator[AsyncClient]:
    get_token_validator.cache_clear()  # real validator, fresh JWKS cache
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


def unverified(token: str) -> dict:
    return jwt.decode(token, options={"verify_signature": False})


@pytest.mark.usefixtures("require_db")  # /me provisions the user in Postgres
async def test_real_access_token_returns_keycloak_subject(client, web_tokens) -> None:
    access = web_tokens["access_token"]
    claims = unverified(access)
    assert "lexworkspace-api" in claims["aud"]
    assert claims["typ"] == "Bearer"

    response = await client.get("/api/v1/me", headers={"Authorization": f"Bearer {access}"})
    assert response.status_code == 200
    body = response.json()
    assert body["keycloak_user_id"] == claims["sub"]
    assert body["email"] == settings.dev_user_email
    # First login provisioned the application user and its personal workspace.
    assert any(w["workspace_type"] == "PERSONAL" and w["is_owner"] for w in body["workspaces"])


async def test_real_id_token_is_rejected(client, web_tokens) -> None:
    id_token = web_tokens["id_token"]
    claims = unverified(id_token)
    assert claims["typ"] == "ID"
    assert "lexworkspace-api" not in (
        claims["aud"] if isinstance(claims["aud"], list) else [claims["aud"]]
    )

    response = await client.get("/api/v1/me", headers={"Authorization": f"Bearer {id_token}"})
    assert response.status_code == 401


async def test_token_from_client_without_api_audience_is_rejected(client) -> None:
    # Keycloak's built-in account console: same realm, same user, genuine signature,
    # but it isn't our frontend and its tokens don't name our API as audience.
    tokens = dev_login(
        client_id="account-console",
        redirect_uri=f"{settings.keycloak_issuer}/account/",
    )
    access = tokens["access_token"]
    claims = unverified(access)
    assert claims["azp"] == "account-console"
    assert "lexworkspace-api" not in claims.get("aud", [])

    response = await client.get("/api/v1/me", headers={"Authorization": f"Bearer {access}"})
    assert response.status_code == 401
