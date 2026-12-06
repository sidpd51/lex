from fastapi import APIRouter
from pydantic import BaseModel

from app.core.security import CurrentClaims

router = APIRouter(prefix="/api/v1", tags=["identity"])


class MeResponse(BaseModel):
    keycloak_user_id: str
    email: str | None
    email_verified: bool | None
    name: str | None


@router.get("/me", response_model=MeResponse)
async def me(claims: CurrentClaims) -> MeResponse:
    # Step 1: straight from the validated token. Step 2 replaces this with the application
    # user profile (looked up / created by keycloak_user_id) plus the user's workspaces.
    return MeResponse(
        keycloak_user_id=claims.sub,
        email=claims.email,
        email_verified=claims.email_verified,
        name=claims.name,
    )
