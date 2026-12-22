from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.execution import WorkflowExecution
from app.models.organization import OrganizationMember
from app.models.workflow import Workflow, WorkflowStatus, WorkflowVersion
from app.schemas.workflow import WorkflowCreate, WorkflowUpdate
from app.services.audit_service import AuditService
from app.workers.tasks import execute_workflow_task
from app.workflow_engine.engine import WorkflowEngine


class WorkflowService:
    """Manage workflow definitions, versioning, activation, and test runs."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.audit = AuditService(db)
        self.engine = WorkflowEngine(db)

    def create_workflow(self, membership: OrganizationMember, payload: WorkflowCreate) -> Workflow:
        workflow = Workflow(
            organization_id=membership.organization_id,
            name=payload.name.strip(),
            description=payload.description,
            status=WorkflowStatus.DRAFT,
            definition=payload.definition,
            version=1,
        )
        self.db.add(workflow)
        self.db.flush()

        version_row = WorkflowVersion(
            workflow_id=workflow.id,
            version=1,
            definition=payload.definition,
            created_by=membership.user_id,
        )
        self.db.add(version_row)
        self.db.commit()
        self.db.refresh(workflow)

        self.audit.log(
            organization_id=membership.organization_id,
            user_id=membership.user_id,
            action="workflow.created",
            resource_type="workflow",
            resource_id=str(workflow.id),
            details={"name": workflow.name, "version": 1},
        )
        return workflow

    def list_workflows(self, organization_id: UUID) -> list[Workflow]:
        stmt = (
            select(Workflow)
            .where(Workflow.organization_id == organization_id)
            .order_by(Workflow.created_at.desc())
        )
        return list(self.db.scalars(stmt).all())

    def get_workflow(self, organization_id: UUID, workflow_id: UUID) -> Workflow:
        workflow = self.db.scalar(
            select(Workflow)
            .options(joinedload(Workflow.versions))
            .where(
                Workflow.id == workflow_id,
                Workflow.organization_id == organization_id,
            )
        )
        if not workflow:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Workflow not found.",
            )
        return workflow

    def update_workflow(
        self, membership: OrganizationMember, workflow_id: UUID, payload: WorkflowUpdate
    ) -> Workflow:
        workflow = self.get_workflow(membership.organization_id, workflow_id)
        if payload.name is not None:
            workflow.name = payload.name.strip()
        if payload.description is not None:
            workflow.description = payload.description
        if payload.definition is not None:
            workflow.definition = payload.definition
            workflow.version += 1
            self.db.add(
                WorkflowVersion(
                    workflow_id=workflow.id,
                    version=workflow.version,
                    definition=payload.definition,
                    created_by=membership.user_id,
                )
            )
        self.db.commit()
        self.db.refresh(workflow)

        self.audit.log(
            organization_id=membership.organization_id,
            user_id=membership.user_id,
            action="workflow.updated",
            resource_type="workflow",
            resource_id=str(workflow.id),
            details={"version": workflow.version},
        )
        return workflow

    def set_status(
        self, membership: OrganizationMember, workflow_id: UUID, new_status: WorkflowStatus
    ) -> Workflow:
        workflow = self.get_workflow(membership.organization_id, workflow_id)
        workflow.status = new_status
        self.db.commit()
        self.db.refresh(workflow)

        self.audit.log(
            organization_id=membership.organization_id,
            user_id=membership.user_id,
            action=f"workflow.{new_status.value.lower()}",
            resource_type="workflow",
            resource_id=str(workflow.id),
            details={"status": new_status.value},
        )
        return workflow

    def test_workflow(
        self,
        membership: OrganizationMember,
        workflow_id: UUID,
        payload: dict,
        run_inline: bool = False,
    ) -> WorkflowExecution:
        workflow = self.get_workflow(membership.organization_id, workflow_id)
        execution = self.engine.create_execution(workflow=workflow, trigger_payload=payload)

        self.audit.log(
            organization_id=membership.organization_id,
            user_id=membership.user_id,
            action="workflow.tested",
            resource_type="workflow",
            resource_id=str(workflow.id),
            details={"execution_id": str(execution.id)},
        )

        if run_inline:
            return self.engine.execute(execution.id)

        execute_workflow_task.delay(str(execution.id))
        return execution
