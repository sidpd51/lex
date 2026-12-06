import base64
import hashlib
import hmac
import json
import time
from typing import Any

import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from jwt.algorithms import RSAAlgorithm

from app.integrations.keycloak.token_validator import (
    JwksCache,
    KeycloakTokenValidator,
    SigningKeysUnavailableError,
    TokenValidationError,
)

ISSUER = "http://localhost:8080/realms/lexworkspace"
AUDIENCE = "lexworkspace-api"
WEB_CLIENT = "lexworkspace-web"


def b64url_json(data: dict[str, Any]) -> str:
    raw = json.dumps(data, separators=(",", ":")).encode()
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def new_key() -> rsa.RSAPrivateKey:
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


def public_jwk(key: rsa.RSAPrivateKey, kid: str, use: str = "sig") -> dict[str, Any]:
    jwk = RSAAlgorithm.to_jwk(key.public_key(), as_dict=True)
    return {**jwk, "kid": kid, "use": use, "alg": "RS256" if use == "sig" else "RSA-OAEP"}


class FakeJwks:
    """Stands in for Keycloak's certs endpoint and counts how often it is hit."""

    def __init__(self, *jwks: dict[str, Any]) -> None:
        self.keys = list(jwks)
        self.calls = 0
        self.down = False

    async def __call__(self) -> dict[str, Any]:
        self.calls += 1
        if self.down:
            raise SigningKeysUnavailableError("keycloak down")
        return {"keys": self.keys}


class FakeClock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


@pytest.fixture(scope="module")
def signing_key() -> rsa.RSAPrivateKey:
    return new_key()


@pytest.fixture
def jwks(signing_key: rsa.RSAPrivateKey) -> FakeJwks:
    # Keycloak publishes an encryption key alongside the signing key; it must be ignored.
    return FakeJwks(public_jwk(signing_key, "kid-1"), public_jwk(new_key(), "enc-1", use="enc"))


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def validator(jwks: FakeJwks, clock: FakeClock) -> KeycloakTokenValidator:
    return KeycloakTokenValidator(
        issuer=ISSUER,
        audience=AUDIENCE,
        allowed_clients=[WEB_CLIENT],
        jwks=JwksCache(jwks, clock=clock),
    )


def make_token(
    key: rsa.RSAPrivateKey,
    kid: str = "kid-1",
    drop: tuple[str, ...] = (),
    **overrides: Any,
) -> str:
    now = int(time.time())
    claims: dict[str, Any] = {
        "iss": ISSUER,
        "aud": [AUDIENCE, "account"],
        "azp": WEB_CLIENT,
        "typ": "Bearer",
        "sub": "user-123",
        "email": "dev@example.com",
        "iat": now,
        "exp": now + 300,
    }
    claims.update(overrides)
    for name in drop:
        claims.pop(name)
    return jwt.encode(claims, key, algorithm="RS256", headers={"kid": kid})


async def test_valid_access_token(validator, signing_key) -> None:
    claims = await validator.validate(make_token(signing_key))
    assert claims.sub == "user-123"
    assert claims.email == "dev@example.com"


async def test_single_string_audience_is_accepted(validator, signing_key) -> None:
    claims = await validator.validate(make_token(signing_key, aud=AUDIENCE))
    assert claims.sub == "user-123"


@pytest.mark.parametrize(
    ("overrides", "drop"),
    [
        pytest.param({"exp": int(time.time()) - 60}, (), id="expired"),
        pytest.param({"nbf": int(time.time()) + 600}, (), id="not-yet-valid"),
        pytest.param({"iss": "http://127.0.0.1:8080/realms/lexworkspace"}, (), id="wrong-issuer"),
        pytest.param({"iss": "http://localhost:8080/realms/other"}, (), id="other-realm"),
        pytest.param({"aud": ["account"]}, (), id="audience-missing-api"),
        pytest.param({}, ("aud",), id="no-audience"),
        pytest.param({}, ("sub",), id="no-subject"),
        pytest.param({}, ("exp",), id="no-expiry"),
        # Keycloak ID tokens: typ=ID, aud=the frontend client. Must never work as API creds.
        pytest.param({"typ": "ID", "aud": WEB_CLIENT}, (), id="id-token"),
        # Even an ID-typed token that happens to carry our audience is rejected.
        pytest.param({"typ": "ID"}, (), id="id-token-with-api-audience"),
        pytest.param({"typ": "Refresh"}, (), id="refresh-token"),
        pytest.param({}, ("typ",), id="no-token-type"),
        pytest.param({"azp": "some-other-client"}, (), id="unaccepted-client"),
    ],
)
async def test_rejected_claims(validator, signing_key, overrides, drop) -> None:
    with pytest.raises(TokenValidationError):
        await validator.validate(make_token(signing_key, drop=drop, **overrides))


async def test_rejects_token_signed_by_another_key_with_same_kid(validator) -> None:
    forged = make_token(new_key(), kid="kid-1")
    with pytest.raises(TokenValidationError):
        await validator.validate(forged)


async def test_rejects_alg_none(validator, signing_key) -> None:
    good = jwt.decode(make_token(signing_key), options={"verify_signature": False})
    unsigned = jwt.encode(good, key=None, algorithm="none", headers={"kid": "kid-1"})
    with pytest.raises(TokenValidationError):
        await validator.validate(unsigned)


async def test_rejects_hs256_signed_with_public_key(validator, signing_key) -> None:
    # Classic algorithm-confusion attack: HMAC "signed" with the public key as the secret.
    public_pem = signing_key.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
    )
    # PyJWT refuses to produce this token itself, so forge it by hand like an attacker would.
    good = jwt.decode(make_token(signing_key), options={"verify_signature": False})
    header = {"alg": "HS256", "typ": "JWT", "kid": "kid-1"}
    signing_input = f"{b64url_json(header)}.{b64url_json(good)}".encode()
    signature = hmac.new(public_pem, signing_input, hashlib.sha256).digest()
    encoded_signature = base64.urlsafe_b64encode(signature).rstrip(b"=").decode()
    confused = f"{signing_input.decode()}.{encoded_signature}"
    with pytest.raises(TokenValidationError):
        await validator.validate(confused)


async def test_rejects_token_signed_with_encryption_key_id(validator, signing_key) -> None:
    with pytest.raises(TokenValidationError):
        await validator.validate(make_token(signing_key, kid="enc-1"))


@pytest.mark.parametrize("token", ["", "abc", "a.b.c", "not a jwt at all"])
async def test_rejects_malformed(validator, token) -> None:
    with pytest.raises(TokenValidationError):
        await validator.validate(token)


async def test_rejects_missing_kid(validator, signing_key) -> None:
    good = jwt.decode(make_token(signing_key), options={"verify_signature": False})
    no_kid = jwt.encode(good, signing_key, algorithm="RS256")
    with pytest.raises(TokenValidationError):
        await validator.validate(no_kid)


async def test_keys_are_cached(validator, jwks, signing_key) -> None:
    for _ in range(5):
        await validator.validate(make_token(signing_key))
    assert jwks.calls == 1


async def test_unknown_kid_refetches_are_rate_limited(validator, jwks, clock, signing_key) -> None:
    await validator.validate(make_token(signing_key))
    assert jwks.calls == 1

    stranger = new_key()
    for _ in range(10):
        with pytest.raises(TokenValidationError):
            await validator.validate(make_token(stranger, kid="unknown"))
    # Garbage kids inside the refetch interval must not hit Keycloak again.
    assert jwks.calls == 1


async def test_key_rotation_is_picked_up(validator, jwks, clock, signing_key) -> None:
    await validator.validate(make_token(signing_key))

    rotated = new_key()
    jwks.keys.append(public_jwk(rotated, "kid-2"))
    clock.now += 31  # past the minimum refetch interval

    claims = await validator.validate(make_token(rotated, kid="kid-2"))
    assert claims.sub == "user-123"
    assert jwks.calls == 2


async def test_stale_keys_are_refreshed(validator, jwks, clock, signing_key) -> None:
    await validator.validate(make_token(signing_key))
    clock.now += 3601  # past the TTL
    await validator.validate(make_token(signing_key))
    assert jwks.calls == 2


# --- Keycloak outage -------------------------------------------------------------------------


async def test_outage_before_any_keys_is_503_and_backs_off(validator, jwks, clock, signing_key):
    jwks.down = True
    token = make_token(signing_key)
    for _ in range(5):
        with pytest.raises(SigningKeysUnavailableError):
            await validator.validate(token)
    assert jwks.calls == 1  # failed attempts are rate limited too

    clock.now += 31
    jwks.down = False
    assert (await validator.validate(token)).sub == "user-123"
    assert jwks.calls == 2


async def test_outage_after_ttl_keeps_serving_cached_keys(validator, jwks, clock, signing_key):
    await validator.validate(make_token(signing_key))
    jwks.down = True
    clock.now += 3601  # keys are stale, refresh will fail

    for _ in range(5):
        assert (await validator.validate(make_token(signing_key))).sub == "user-123"
    assert jwks.calls == 2  # one failed refresh, then back-off


async def test_outage_still_rejects_unknown_kid_as_401(validator, jwks, clock, signing_key):
    await validator.validate(make_token(signing_key))
    jwks.down = True
    clock.now += 31
    with pytest.raises(TokenValidationError):
        await validator.validate(make_token(new_key(), kid="unknown"))
