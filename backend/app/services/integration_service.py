from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.encryption import encrypt_dict
from app.models.integration import (
    Integration,
    IntegrationCredential,
    IntegrationProvider,
    IntegrationStatus,
)
from app.models.organization import OrganizationMember
from app.schemas.integration import IntegrationConnectRequest
from app.services.audit_service import AuditService


class IntegrationService:
    """Manage organization-scoped integrations and encrypted credentials."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.audit = AuditService(db)

    def list_integrations(self, organization_id: UUID) -> list[Integration]:
        stmt = (
            select(Integration)
            .where(Integration.organization_id == organization_id)
            .order_by(Integration.created_at.desc())
        )
        return list(self.db.scalars(stmt).all())

    def get_integration(self, organization_id: UUID, integration_id: UUID) -> Integration:
        integration = self.db.scalar(
            select(Integration).where(
                Integration.id == integration_id,
                Integration.organization_id == organization_id,
            )
        )
        if not integration:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Integration not found.",
            )
        return integration

    def connect(
        self, membership: OrganizationMember, payload: IntegrationConnectRequest
    ) -> Integration:
        default_names = {
            IntegrationProvider.ZOHO_CRM: "Zoho CRM (Mock)",
            IntegrationProvider.JIRA: "Jira Cloud (Mock)",
            IntegrationProvider.WEBHOOK: "Incoming Webhook",
        }
        name = payload.name or default_names.get(payload.provider, payload.provider.value)

        integration = Integration(
            organization_id=membership.organization_id,
            provider=payload.provider,
            name=name,
            status=IntegrationStatus.CONNECTED,
            config={**payload.config, "mode": payload.mode},
        )
        self.db.add(integration)
        self.db.flush()

        creds_payload = payload.credentials or {
            "mode": payload.mode,
            "token_type": "mock_oauth",
        }
        credential = IntegrationCredential(
            integration_id=integration.id,
            encrypted_data=encrypt_dict(creds_payload),
        )
        self.db.add(credential)
        self.db.commit()
        self.db.refresh(integration)

        self.audit.log(
            organization_id=membership.organization_id,
            user_id=membership.user_id,
            action="integration.connected",
            resource_type="integration",
            resource_id=str(integration.id),
            details={"provider": integration.provider.value, "mode": payload.mode},
        )
        return integration

    def disconnect(self, membership: OrganizationMember, integration_id: UUID) -> None:
        integration = self.get_integration(membership.organization_id, integration_id)
        provider_val = integration.provider.value
        self.db.delete(integration)
        self.db.commit()

        self.audit.log(
            organization_id=membership.organization_id,
            user_id=membership.user_id,
            action="integration.disconnected",
            resource_type="integration",
            resource_id=str(integration_id),
            details={"provider": provider_val},
        )
