from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_org_membership
from app.db.session import get_db
from app.models.organization import OrganizationMember
from app.schemas.execution import DashboardSummaryRead
from app.services.execution_service import ExecutionService

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/summary", response_model=DashboardSummaryRead)
def get_dashboard_summary(
    membership: OrganizationMember = Depends(get_current_org_membership),
    db: Session = Depends(get_db),
) -> DashboardSummaryRead:
    return ExecutionService(db).get_dashboard_summary(membership.organization_id)
