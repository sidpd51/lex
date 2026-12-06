"""DEV/TEST ONLY: log in through Keycloak's real browser flow (Authorization Code + PKCE).

This plays the part of the browser: it opens the login page, submits the form, catches the
redirect with the authorization code and exchanges it for tokens. It lets us get real tokens
without enabling the password grant on any client. Never import this from `app/`.
"""

import base64
import hashlib
import html
import json
import re
import secrets
from urllib.parse import parse_qs, urljoin, urlparse

import httpx
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.config import REPO_ROOT

WEB_CLIENT_ID = "lexworkspace-web"
WEB_REDIRECT_URI = "http://localhost:5174/auth/callback"

# Keycloak's built-in theme renders the form server-side...
_LOGIN_FORM = re.compile(r'<form\b[^>]*\bid="kc-form-login"[^>]*>', re.IGNORECASE)
_ACTION = re.compile(r'\baction="([^"]+)"')
# ...while our Keycloakify theme renders it in the browser from an embedded `kcContext` object.
_KC_CONTEXT_LOGIN_ACTION = re.compile(r'"loginAction"\s*:\s*("(?:[^"\\]|\\.)*")')


def _login_action_url(page: httpx.Response) -> str | None:
    form = _LOGIN_FORM.search(page.text)
    action = _ACTION.search(form.group(0)) if form else None
    if action:
        return urljoin(str(page.url), html.unescape(action.group(1)))
    embedded = _KC_CONTEXT_LOGIN_ACTION.search(page.text)
    if embedded:
        return urljoin(str(page.url), json.loads(embedded.group(1)))  # decodes JS string escapes
    return None


class DevLoginSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=REPO_ROOT / ".env", extra="ignore")

    keycloak_issuer: str = "http://localhost:8080/realms/lexworkspace"
    dev_user_email: str | None = None
    dev_user_password: str | None = None


class LoginFailed(Exception):
    pass


def _pkce_pair() -> tuple[str, str]:
    verifier = secrets.token_urlsafe(64)
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
    return verifier, challenge


def login(
    username: str,
    password: str,
    issuer: str,
    client_id: str = WEB_CLIENT_ID,
    redirect_uri: str = WEB_REDIRECT_URI,
) -> dict:
    """Return Keycloak's token response (access_token, id_token, refresh_token, ...)."""
    verifier, challenge = _pkce_pair()
    state = secrets.token_urlsafe(16)

    with httpx.Client(follow_redirects=False, timeout=10) as client:
        page = client.get(
            f"{issuer}/protocol/openid-connect/auth",
            params={
                "client_id": client_id,
                "redirect_uri": redirect_uri,
                "response_type": "code",
                "scope": "openid",
                "state": state,
                "nonce": secrets.token_urlsafe(16),
                "code_challenge": challenge,
                "code_challenge_method": "S256",
            },
        )
        if page.status_code != 200:
            raise LoginFailed(f"login page returned {page.status_code}: {page.text[:200]}")
        action_url = _login_action_url(page)
        if not action_url:
            raise LoginFailed("could not find the Keycloak login action (theme changed?)")

        # Keycloak marks its session cookies `Secure`. Browsers still send them to
        # http://localhost (a "potentially trustworthy" origin), but httpx's cookie jar
        # won't over plain http, so forward them explicitly. Dev-only concern.
        session_cookies = "; ".join(f"{k}={v}" for k, v in page.cookies.items())
        submitted = client.post(
            action_url,
            data={"username": username, "password": password, "credentialId": ""},
            headers={"Cookie": session_cookies},
        )
        location = submitted.headers.get("Location", "")
        if submitted.status_code not in (302, 303) or not location.startswith(redirect_uri):
            raise LoginFailed(
                "login did not redirect back with a code: wrong credentials, user temporarily "
                "locked by brute-force protection after failed logins, or Keycloak wants a "
                "required action (update profile / verify email) for this user"
            )

        query = parse_qs(urlparse(location).query)
        if query.get("state") != [state]:
            raise LoginFailed("state mismatch")

        tokens = client.post(
            f"{issuer}/protocol/openid-connect/token",
            data={
                "grant_type": "authorization_code",
                "client_id": client_id,
                "redirect_uri": redirect_uri,
                "code": query["code"][0],
                "code_verifier": verifier,
            },
        )
        if tokens.status_code != 200:
            raise LoginFailed(f"token exchange failed: {tokens.text[:200]}")
        return tokens.json()
