from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_org_membership
from app.db.session import get_db
from app.models.integration import IntegrationProvider
from app.models.organization import OrganizationMember, OrganizationRole
from app.schemas.integration import (
    IntegrationConnectRequest,
    IntegrationRead,
    OAuthStartResponse,
)
from app.services.integration_service import IntegrationService

router = APIRouter(prefix="/integrations", tags=["integrations"])


def _require_admin_or_owner(membership: OrganizationMember) -> None:
    if membership.role not in {OrganizationRole.OWNER, OrganizationRole.ADMIN}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only OWNER or ADMIN can manage integrations.",
        )


@router.get("", response_model=list[IntegrationRead])
def list_integrations(
    membership: OrganizationMember = Depends(get_current_org_membership),
    db: Session = Depends(get_db),
) -> list[IntegrationRead]:
    items = IntegrationService(db).list_integrations(membership.organization_id)
    return [IntegrationRead.model_validate(i) for i in items]


@router.post("/connect", response_model=IntegrationRead, status_code=status.HTTP_201_CREATED)
def connect_integration(
    payload: IntegrationConnectRequest,
    membership: OrganizationMember = Depends(get_current_org_membership),
    db: Session = Depends(get_db),
) -> IntegrationRead:
    _require_admin_or_owner(membership)
    item = IntegrationService(db).connect(membership, payload)
    return IntegrationRead.model_validate(item)


@router.post("/zoho/connect", response_model=OAuthStartResponse)
def start_zoho_oauth(
    membership: OrganizationMember = Depends(get_current_org_membership),
) -> OAuthStartResponse:
    _require_admin_or_owner(membership)
    return OAuthStartResponse(
        provider="zoho_crm",
        auth_url=f"http://localhost:8000/api/v1/integrations/zoho/callback?organization_id={membership.organization_id}&code=mock_zoho_code",
        mode="mock",
    )


@router.get("/zoho/callback", response_model=IntegrationRead)
def zoho_oauth_callback(
    code: str = Query(default="mock_zoho_code"),
    membership: OrganizationMember = Depends(get_current_org_membership),
    db: Session = Depends(get_db),
) -> IntegrationRead:
    _require_admin_or_owner(membership)
    item = IntegrationService(db).connect(
        membership,
        IntegrationConnectRequest(
            provider=IntegrationProvider.ZOHO_CRM,
            mode="mock",
            credentials={"auth_code": code, "mode": "mock"},
        ),
    )
    return IntegrationRead.model_validate(item)


@router.post("/jira/connect", response_model=OAuthStartResponse)
def start_jira_oauth(
    membership: OrganizationMember = Depends(get_current_org_membership),
) -> OAuthStartResponse:
    _require_admin_or_owner(membership)
    return OAuthStartResponse(
        provider="jira",
        auth_url=f"http://localhost:8000/api/v1/integrations/jira/callback?organization_id={membership.organization_id}&code=mock_jira_code",
        mode="mock",
    )


@router.get("/jira/callback", response_model=IntegrationRead)
def jira_oauth_callback(
    code: str = Query(default="mock_jira_code"),
    membership: OrganizationMember = Depends(get_current_org_membership),
    db: Session = Depends(get_db),
) -> IntegrationRead:
    _require_admin_or_owner(membership)
    item = IntegrationService(db).connect(
        membership,
        IntegrationConnectRequest(
            provider=IntegrationProvider.JIRA,
            mode="mock",
            credentials={"auth_code": code, "mode": "mock"},
        ),
    )
    return IntegrationRead.model_validate(item)


@router.delete("/{integration_id}", status_code=status.HTTP_204_NO_CONTENT)
def disconnect_integration(
    integration_id: UUID,
    membership: OrganizationMember = Depends(get_current_org_membership),
    db: Session = Depends(get_db),
) -> None:
    _require_admin_or_owner(membership)
    IntegrationService(db).disconnect(membership, integration_id)
