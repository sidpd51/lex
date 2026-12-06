"""Validation of Keycloak-issued OIDC access tokens.

Keycloak authenticates the person. This module only answers: "is this a genuine, unexpired
access token issued by our realm, for our API, to one of our clients?" Everything about what
the person may *do* is decided later by the application (workspaces, roles, matter access).
"""

import asyncio
import logging
import time
from collections.abc import Awaitable, Callable
from typing import Any

import httpx
import jwt
from jwt import PyJWK
from pydantic import BaseModel

logger = logging.getLogger(__name__)

# Never let the token header choose the algorithm. Keycloak realm keys are RS256 by default.
ALLOWED_ALGORITHMS = ["RS256"]
REQUIRED_CLAIMS = ["exp", "iat", "iss", "aud", "sub"]
CLOCK_SKEW_SECONDS = 10


class TokenValidationError(Exception):
    """The token is missing, malformed, forged, expired or not meant for us. Maps to 401."""


class SigningKeysUnavailableError(Exception):
    """Keycloak's JWKS endpoint couldn't be reached. Maps to 503, not 401."""


class TokenClaims(BaseModel):
    sub: str
    azp: str | None = None
    email: str | None = None
    email_verified: bool | None = None
    name: str | None = None
    preferred_username: str | None = None


JwksFetcher = Callable[[], Awaitable[dict[str, Any]]]


def http_jwks_fetcher(url: str, timeout: float = 5.0) -> JwksFetcher:
    async def fetch() -> dict[str, Any]:
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.get(url)
                response.raise_for_status()
                return response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise SigningKeysUnavailableError(f"could not fetch JWKS from {url}") from exc

    return fetch


class JwksCache:
    """Caches realm signing keys by `kid`.

    Keys are refetched when they go stale or when a token names an unknown `kid` (key rotation).
    Fetch *attempts* (successful or not) are rate limited, so neither garbage tokens nor a
    Keycloak outage turn every request into a call to Keycloak. If a refresh fails, keys we
    already hold keep working; an outage only causes 503s when we have never had keys.
    """

    def __init__(
        self,
        fetch: JwksFetcher,
        ttl_seconds: float = 3600,
        min_refetch_interval_seconds: float = 30,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._fetch = fetch
        self._ttl = ttl_seconds
        self._min_interval = min_refetch_interval_seconds
        self._clock = clock
        self._keys: dict[str, PyJWK] = {}
        self._fetched_at: float | None = None
        self._attempted_at: float | None = None
        self._lock = asyncio.Lock()

    async def get_key(self, kid: str) -> PyJWK:
        if kid in self._keys and not self._is_stale():
            return self._keys[kid]
        async with self._lock:
            if (kid not in self._keys or self._is_stale()) and self._may_attempt():
                try:
                    await self._refresh()
                except SigningKeysUnavailableError:
                    if not self._keys:
                        raise
                    logger.warning("JWKS refresh failed; continuing with cached signing keys")
        if kid in self._keys:
            return self._keys[kid]
        if self._fetched_at is None:
            # Never had keys and still inside the back-off window after a failed attempt.
            raise SigningKeysUnavailableError("signing keys not available yet")
        raise TokenValidationError("token signed with an unknown key")

    def _is_stale(self) -> bool:
        return self._fetched_at is None or self._clock() - self._fetched_at > self._ttl

    def _may_attempt(self) -> bool:
        return (
            self._attempted_at is None or self._clock() - self._attempted_at >= self._min_interval
        )

    async def _refresh(self) -> None:
        self._attempted_at = self._clock()
        jwks = await self._fetch()
        keys: dict[str, PyJWK] = {}
        for jwk in jwks.get("keys", []):
            # Keycloak also publishes an encryption key (use=enc); only signing keys count.
            if jwk.get("use", "sig") != "sig" or jwk.get("alg") not in ALLOWED_ALGORITHMS:
                continue
            if "kid" in jwk:
                keys[jwk["kid"]] = PyJWK(jwk)
        self._keys = keys
        self._fetched_at = self._clock()


class KeycloakTokenValidator:
    def __init__(
        self,
        issuer: str,
        audience: str,
        allowed_clients: list[str],
        jwks: JwksCache,
    ) -> None:
        self._issuer = issuer
        self._audience = audience
        self._allowed_clients = set(allowed_clients)
        self._jwks = jwks

    async def validate(self, token: str) -> TokenClaims:
        try:
            header = jwt.get_unverified_header(token)
        except jwt.PyJWTError as exc:
            raise TokenValidationError("malformed token") from exc

        if header.get("alg") not in ALLOWED_ALGORITHMS:
            raise TokenValidationError("unsupported signing algorithm")
        kid = header.get("kid")
        if not isinstance(kid, str) or not kid:
            raise TokenValidationError("token has no key id")

        key = await self._jwks.get_key(kid)
        try:
            claims = jwt.decode(
                token,
                key=key,
                algorithms=ALLOWED_ALGORITHMS,
                audience=self._audience,
                issuer=self._issuer,
                leeway=CLOCK_SKEW_SECONDS,
                options={"require": REQUIRED_CLAIMS},
            )
        except jwt.PyJWTError as exc:
            raise TokenValidationError(f"invalid token: {exc}") from exc

        # Keycloak marks access tokens typ=Bearer and ID tokens typ=ID. An ID token proves who
        # logged in to the frontend; it is not a credential for calling the API.
        if claims.get("typ") != "Bearer":
            raise TokenValidationError("not an access token")
        if claims.get("azp") not in self._allowed_clients:
            raise TokenValidationError("token was issued to a client this API doesn't accept")

        return TokenClaims.model_validate(claims)
