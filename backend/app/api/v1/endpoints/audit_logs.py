from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_org_membership
from app.db.session import get_db
from app.models.organization import OrganizationMember
from app.schemas.audit_log import AuditLogRead
from app.services.audit_service import AuditService

router = APIRouter(prefix="/audit-logs", tags=["audit-logs"])


@router.get("", response_model=list[AuditLogRead])
def list_audit_logs(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    membership: OrganizationMember = Depends(get_current_org_membership),
    db: Session = Depends(get_db),
) -> list[AuditLogRead]:
    items = AuditService(db).list_logs(membership.organization_id, limit=limit, offset=offset)
    return [AuditLogRead.model_validate(item) for item in items]
