import uuid
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.models.execution import (
    ExecutionStatus,
    WebhookEvent,
    WebhookEventStatus,
    WorkflowExecution,
)
from app.models.integration import Integration, IntegrationStatus
from app.models.organization import OrganizationMember
from app.models.workflow import Workflow, WorkflowStatus
from app.schemas.execution import DashboardSummaryRead, WebhookIngestResponse, ZohoWebhookPayload
from app.services.audit_service import AuditService
from app.workers.tasks import execute_workflow_task
from app.workflow_engine.engine import WorkflowEngine


class ExecutionService:
    """Handle webhook ingestion, deduplication, execution queries, and manual retries."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.audit = AuditService(db)
        self.engine = WorkflowEngine(db)

    def ingest_zoho_webhook(
        self,
        integration_id: UUID,
        payload: ZohoWebhookPayload,
        run_inline: bool = False,
    ) -> WebhookIngestResponse:
        integration = self.db.scalar(
            select(Integration).where(Integration.id == integration_id)
        )
        if not integration or integration.status != IntegrationStatus.CONNECTED:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Connected integration not found.",
            )

        lead_id = payload.lead.get("id") or uuid.uuid4().hex[:8]
        event_key = payload.event_key or f"{payload.event_type}:{lead_id}"

        existing = self.db.scalar(
            select(WebhookEvent).where(
                WebhookEvent.integration_id == integration.id,
                WebhookEvent.event_key == event_key,
            )
        )
        if existing:
            return WebhookIngestResponse(
                event_id=existing.id,
                status="DUPLICATE",
                triggered_executions=[],
            )

        raw_payload = {"event_type": payload.event_type, "lead": payload.lead}
        event = WebhookEvent(
            organization_id=integration.organization_id,
            integration_id=integration.id,
            event_key=event_key,
            event_type=payload.event_type,
            payload=raw_payload,
            status=WebhookEventStatus.RECEIVED,
        )
        self.db.add(event)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            existing = self.db.scalar(
                select(WebhookEvent).where(
                    WebhookEvent.integration_id == integration.id,
                    WebhookEvent.event_key == event_key,
                )
            )
            assert existing is not None
            return WebhookIngestResponse(
                event_id=existing.id,
                status="DUPLICATE",
                triggered_executions=[],
            )
        self.db.refresh(event)

        matching_workflows = self.engine.find_matching_workflows(
            integration.organization_id, payload.event_type
        )
        triggered_ids: list[UUID] = []

        for wf in matching_workflows:
            execution = self.engine.create_execution(
                workflow=wf,
                trigger_payload=raw_payload,
                event_id=event.id,
            )
            triggered_ids.append(execution.id)
            if run_inline:
                self.engine.execute(execution.id)
            else:
                execute_workflow_task.delay(str(execution.id))

        event.status = (
            WebhookEventStatus.PROCESSED if triggered_ids else WebhookEventStatus.IGNORED
        )
        self.db.commit()

        return WebhookIngestResponse(
            event_id=event.id,
            status=event.status.value,
            triggered_executions=triggered_ids,
        )

    def list_executions(
        self,
        organization_id: UUID,
        status_filter: ExecutionStatus | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[WorkflowExecution]:
        stmt = select(WorkflowExecution).where(
            WorkflowExecution.organization_id == organization_id
        )
        if status_filter is not None:
            stmt = stmt.where(WorkflowExecution.status == status_filter)
        stmt = stmt.order_by(WorkflowExecution.created_at.desc()).limit(limit).offset(offset)
        return list(self.db.scalars(stmt).all())

    def get_execution(self, organization_id: UUID, execution_id: UUID) -> WorkflowExecution:
        execution = self.db.scalar(
            select(WorkflowExecution)
            .options(joinedload(WorkflowExecution.steps))
            .where(
                WorkflowExecution.id == execution_id,
                WorkflowExecution.organization_id == organization_id,
            )
        )
        if not execution:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Execution not found.",
            )
        return execution

    def retry_execution(
        self,
        membership: OrganizationMember,
        execution_id: UUID,
        run_inline: bool = False,
    ) -> WorkflowExecution:
        execution = self.get_execution(membership.organization_id, execution_id)
        if execution.status not in {ExecutionStatus.FAILED, ExecutionStatus.RETRYING}:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only FAILED or RETRYING executions can be manually retried.",
            )

        execution.status = ExecutionStatus.PENDING
        execution.next_retry_at = None
        execution.error_message = None
        execution.max_attempts = max(execution.max_attempts, execution.attempt_count + 1)
        self.db.commit()
        self.db.refresh(execution)

        self.audit.log(
            organization_id=membership.organization_id,
            user_id=membership.user_id,
            action="execution.retried",
            resource_type="workflow_execution",
            resource_id=str(execution.id),
            details={"attempt_count": execution.attempt_count},
        )

        if run_inline:
            return self.engine.execute(execution.id)

        execute_workflow_task.delay(str(execution.id))
        return execution

    def get_dashboard_summary(self, organization_id: UUID) -> DashboardSummaryRead:
        total_workflows = (
            self.db.scalar(
                select(func.count(Workflow.id)).where(Workflow.organization_id == organization_id)
            )
            or 0
        )
        active_workflows = (
            self.db.scalar(
                select(func.count(Workflow.id)).where(
                    Workflow.organization_id == organization_id,
                    Workflow.status == WorkflowStatus.ACTIVE,
                )
            )
            or 0
        )
        total_executions = (
            self.db.scalar(
                select(func.count(WorkflowExecution.id)).where(
                    WorkflowExecution.organization_id == organization_id
                )
            )
            or 0
        )
        successful_executions = (
            self.db.scalar(
                select(func.count(WorkflowExecution.id)).where(
                    WorkflowExecution.organization_id == organization_id,
                    WorkflowExecution.status == ExecutionStatus.SUCCESS,
                )
            )
            or 0
        )
        failed_executions = (
            self.db.scalar(
                select(func.count(WorkflowExecution.id)).where(
                    WorkflowExecution.organization_id == organization_id,
                    WorkflowExecution.status == ExecutionStatus.FAILED,
                )
            )
            or 0
        )
        retrying_executions = (
            self.db.scalar(
                select(func.count(WorkflowExecution.id)).where(
                    WorkflowExecution.organization_id == organization_id,
                    WorkflowExecution.status == ExecutionStatus.RETRYING,
                )
            )
            or 0
        )
        connected_integrations = (
            self.db.scalar(
                select(func.count(Integration.id)).where(
                    Integration.organization_id == organization_id,
                    Integration.status == IntegrationStatus.CONNECTED,
                )
            )
            or 0
        )
        recent = self.list_executions(organization_id, limit=10, offset=0)

        return DashboardSummaryRead(
            total_workflows=total_workflows,
            active_workflows=active_workflows,
            total_executions=total_executions,
            successful_executions=successful_executions,
            failed_executions=failed_executions,
            retrying_executions=retrying_executions,
            connected_integrations=connected_integrations,
            recent_executions=recent,
        )
