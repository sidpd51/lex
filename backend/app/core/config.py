from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/app/core/config.py -> repo root holds the shared .env used by docker compose too.
REPO_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=REPO_ROOT / ".env", extra="ignore")

    app_name: str = "LexWorkspace API"
    environment: str = "development"

    # Runtime DB connection (least-privileged role). Migrations use the owner role.
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    lex_db_name: str = "lexworkspace"
    lex_app_password: str = ""
    lex_owner_password: str = ""

    # Keycloak / OIDC. The issuer must match the `iss` claim byte for byte.
    keycloak_issuer: str = "http://localhost:8080/realms/lexworkspace"
    # Where the backend fetches signing keys. Defaults to the issuer's certs endpoint, but can
    # point at an internal hostname when the API runs inside Docker.
    keycloak_jwks_url: str | None = None
    keycloak_audience: str = "lexworkspace-api"
    # Only access tokens issued to these clients are accepted (`azp` claim).
    keycloak_allowed_clients: list[str] = ["lexworkspace-web"]

    @property
    def resolved_jwks_url(self) -> str:
        return self.keycloak_jwks_url or f"{self.keycloak_issuer}/protocol/openid-connect/certs"

    @property
    def app_database_url(self) -> str:
        return (
            f"postgresql+asyncpg://lex_app:{self.lex_app_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.lex_db_name}"
        )

    @property
    def owner_database_url(self) -> str:
        return (
            f"postgresql+asyncpg://lex_owner:{self.lex_owner_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.lex_db_name}"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
