from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_org_membership
from app.db.session import get_db
from app.models.organization import OrganizationMember, OrganizationRole
from app.models.workflow import WorkflowStatus
from app.schemas.execution import WorkflowExecutionRead
from app.schemas.workflow import (
    WorkflowCreate,
    WorkflowDetailRead,
    WorkflowRead,
    WorkflowTestRequest,
    WorkflowUpdate,
)
from app.services.workflow_service import WorkflowService

router = APIRouter(prefix="/workflows", tags=["workflows"])


def _require_admin_or_owner(membership: OrganizationMember) -> None:
    if membership.role not in {OrganizationRole.OWNER, OrganizationRole.ADMIN}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only OWNER or ADMIN can modify workflows.",
        )


@router.post("", response_model=WorkflowRead, status_code=status.HTTP_201_CREATED)
def create_workflow(
    payload: WorkflowCreate,
    membership: OrganizationMember = Depends(get_current_org_membership),
    db: Session = Depends(get_db),
) -> WorkflowRead:
    _require_admin_or_owner(membership)
    wf = WorkflowService(db).create_workflow(membership, payload)
    return WorkflowRead.model_validate(wf)


@router.get("", response_model=list[WorkflowRead])
def list_workflows(
    membership: OrganizationMember = Depends(get_current_org_membership),
    db: Session = Depends(get_db),
) -> list[WorkflowRead]:
    items = WorkflowService(db).list_workflows(membership.organization_id)
    return [WorkflowRead.model_validate(w) for w in items]


@router.get("/{workflow_id}", response_model=WorkflowDetailRead)
def get_workflow(
    workflow_id: UUID,
    membership: OrganizationMember = Depends(get_current_org_membership),
    db: Session = Depends(get_db),
) -> WorkflowDetailRead:
    wf = WorkflowService(db).get_workflow(membership.organization_id, workflow_id)
    return WorkflowDetailRead.model_validate(wf)


@router.put("/{workflow_id}", response_model=WorkflowRead)
def update_workflow(
    workflow_id: UUID,
    payload: WorkflowUpdate,
    membership: OrganizationMember = Depends(get_current_org_membership),
    db: Session = Depends(get_db),
) -> WorkflowRead:
    _require_admin_or_owner(membership)
    wf = WorkflowService(db).update_workflow(membership, workflow_id, payload)
    return WorkflowRead.model_validate(wf)


@router.post("/{workflow_id}/activate", response_model=WorkflowRead)
def activate_workflow(
    workflow_id: UUID,
    membership: OrganizationMember = Depends(get_current_org_membership),
    db: Session = Depends(get_db),
) -> WorkflowRead:
    _require_admin_or_owner(membership)
    wf = WorkflowService(db).set_status(membership, workflow_id, WorkflowStatus.ACTIVE)
    return WorkflowRead.model_validate(wf)


@router.post("/{workflow_id}/deactivate", response_model=WorkflowRead)
def deactivate_workflow(
    workflow_id: UUID,
    membership: OrganizationMember = Depends(get_current_org_membership),
    db: Session = Depends(get_db),
) -> WorkflowRead:
    _require_admin_or_owner(membership)
    wf = WorkflowService(db).set_status(membership, workflow_id, WorkflowStatus.PAUSED)
    return WorkflowRead.model_validate(wf)


@router.post("/{workflow_id}/test", response_model=WorkflowExecutionRead)
def test_workflow(
    workflow_id: UUID,
    payload: WorkflowTestRequest = WorkflowTestRequest(),
    inline: bool = Query(default=False),
    membership: OrganizationMember = Depends(get_current_org_membership),
    db: Session = Depends(get_db),
) -> WorkflowExecutionRead:
    execution = WorkflowService(db).test_workflow(
        membership, workflow_id, payload.payload, run_inline=inline
    )
    return WorkflowExecutionRead.model_validate(execution)
