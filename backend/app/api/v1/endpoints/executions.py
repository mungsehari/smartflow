from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_org_membership
from app.db.session import get_db
from app.models.execution import ExecutionStatus
from app.models.organization import OrganizationMember
from app.schemas.execution import WorkflowExecutionDetailRead, WorkflowExecutionRead
from app.services.execution_service import ExecutionService

router = APIRouter(prefix="/executions", tags=["executions"])


@router.get("", response_model=list[WorkflowExecutionRead])
def list_executions(
    status_filter: ExecutionStatus | None = Query(default=None, alias="status"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    membership: OrganizationMember = Depends(get_current_org_membership),
    db: Session = Depends(get_db),
) -> list[WorkflowExecutionRead]:
    items = ExecutionService(db).list_executions(
        membership.organization_id, status_filter=status_filter, limit=limit, offset=offset
    )
    return [WorkflowExecutionRead.model_validate(e) for e in items]


@router.get("/{execution_id}", response_model=WorkflowExecutionDetailRead)
def get_execution(
    execution_id: UUID,
    membership: OrganizationMember = Depends(get_current_org_membership),
    db: Session = Depends(get_db),
) -> WorkflowExecutionDetailRead:
    execution = ExecutionService(db).get_execution(membership.organization_id, execution_id)
    return WorkflowExecutionDetailRead.model_validate(execution)


@router.post("/{execution_id}/retry", response_model=WorkflowExecutionRead)
def retry_execution(
    execution_id: UUID,
    inline: bool = Query(default=False),
    membership: OrganizationMember = Depends(get_current_org_membership),
    db: Session = Depends(get_db),
) -> WorkflowExecutionRead:
    execution = ExecutionService(db).retry_execution(
        membership, execution_id, run_inline=inline
    )
    return WorkflowExecutionRead.model_validate(execution)
