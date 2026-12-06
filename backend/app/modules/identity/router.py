import uuid

from fastapi import APIRouter
from pydantic import BaseModel

from app.core.security import CurrentClaims, CurrentUser
from app.database.session import DbSession
from app.modules.identity.service import list_user_workspaces

router = APIRouter(prefix="/api/v1", tags=["identity"])


class WorkspaceOut(BaseModel):
    id: uuid.UUID
    name: str
    slug: str
    workspace_type: str
    status: str
    is_owner: bool


class MeResponse(BaseModel):
    id: uuid.UUID
    keycloak_user_id: str
    email: str | None
    email_verified: bool | None
    name: str | None
    status: str
    workspaces: list[WorkspaceOut]


@router.get("/me", response_model=MeResponse)
async def me(user: CurrentUser, claims: CurrentClaims, session: DbSession) -> MeResponse:
    workspaces = await list_user_workspaces(session, user)
    return MeResponse(
        id=user.id,
        keycloak_user_id=user.keycloak_user_id,
        email=user.email,
        # Verification is Keycloak's business; report it from the token, don't store it.
        email_verified=claims.email_verified,
        name=user.full_name,
        status=user.status,
        workspaces=[WorkspaceOut.model_validate(w, from_attributes=True) for w in workspaces],
    )
