"""Print an access token for the dev user, for curl:

    TOKEN=$(uv run python -m devtools.dev_token)
    curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/api/v1/me
"""

import sys

from devtools.keycloak_login import DevLoginSettings, LoginFailed, login


def main() -> int:
    settings = DevLoginSettings()
    if not (settings.dev_user_email and settings.dev_user_password):
        print("DEV_USER_EMAIL / DEV_USER_PASSWORD missing from .env", file=sys.stderr)
        return 1
    try:
        tokens = login(
            settings.dev_user_email, settings.dev_user_password, settings.keycloak_issuer
        )
    except LoginFailed as exc:
        print(f"login failed: {exc}", file=sys.stderr)
        return 1
    print(tokens["access_token"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
