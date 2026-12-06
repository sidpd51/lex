"""FastAPI dependencies for authentication.

Layering, so later steps extend rather than rewrite:
  get_token_claims    (Step 1) valid Keycloak access token -> claims
  get_current_user    (Step 2) claims.sub -> application user row
  get_current_member  (Step 3) user + X-Workspace-ID -> active membership + roles
"""

from functools import lru_cache
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status

from app.core.config import get_settings
from app.database.session import DbSession
from app.integrations.keycloak.token_validator import (
    JwksCache,
    KeycloakTokenValidator,
    SigningKeysUnavailableError,
    TokenClaims,
    TokenValidationError,
    http_jwks_fetcher,
)
from app.modules.identity.models import User, UserStatus
from app.modules.identity.service import get_or_provision_user


@lru_cache
def get_token_validator() -> KeycloakTokenValidator:
    settings = get_settings()
    return KeycloakTokenValidator(
        issuer=settings.keycloak_issuer,
        audience=settings.keycloak_audience,
        allowed_clients=settings.keycloak_allowed_clients,
        jwks=JwksCache(http_jwks_fetcher(settings.resolved_jwks_url)),
    )


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def _bearer_token(request: Request) -> str:
    scheme, _, token = request.headers.get("Authorization", "").partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        raise _unauthorized("Not authenticated")
    return token.strip()


async def get_token_claims(
    request: Request,
    validator: Annotated[KeycloakTokenValidator, Depends(get_token_validator)],
) -> TokenClaims:
    token = _bearer_token(request)
    try:
        return await validator.validate(token)
    except TokenValidationError as exc:
        # Don't echo validation details to the caller; they help attackers, not users.
        raise _unauthorized("Invalid or expired token") from exc
    except SigningKeysUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service unavailable",
        ) from exc


CurrentClaims = Annotated[TokenClaims, Depends(get_token_claims)]


async def get_current_user(claims: CurrentClaims, session: DbSession) -> User:
    """The application user behind the token. Created on first login, together with the user's
    personal workspace. Suspended or deactivated accounts get 403: their token is still valid,
    but the application has revoked access."""
    user = await get_or_provision_user(session, claims)
    if user.status != UserStatus.ACTIVE:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is not active")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
