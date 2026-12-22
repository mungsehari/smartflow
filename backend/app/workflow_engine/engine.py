from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.execution import (
    ExecutionStatus,
    ExecutionStep,
    StepStatus,
    WorkflowExecution,
)
from app.models.workflow import Workflow, WorkflowStatus
from app.workflow_engine.actions import execute_action
from app.workflow_engine.conditions import evaluate_conditions


def calculate_backoff_seconds(attempt: int, base_delay: int = 30) -> int:
    """Exponential backoff: 30s, 60s, 120s, ..."""
    return base_delay * (2 ** max(attempt - 1, 0))


class WorkflowEngine:
    """Executes workflow definitions, tracks steps, and manages retry state."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def find_matching_workflows(self, organization_id: UUID, trigger_type: str) -> list[Workflow]:
        stmt = select(Workflow).where(
            Workflow.organization_id == organization_id,
            Workflow.status == WorkflowStatus.ACTIVE,
        )
        workflows = list(self.db.scalars(stmt).all())
        return [
            wf
            for wf in workflows
            if wf.definition.get("trigger", {}).get("type") == trigger_type
        ]

    def create_execution(
        self,
        *,
        workflow: Workflow,
        trigger_payload: dict,
        event_id: UUID | None = None,
        max_attempts: int = 3,
    ) -> WorkflowExecution:
        execution = WorkflowExecution(
            organization_id=workflow.organization_id,
            workflow_id=workflow.id,
            event_id=event_id,
            status=ExecutionStatus.PENDING,
            trigger_payload=trigger_payload,
            attempt_count=0,
            max_attempts=max_attempts,
        )
        self.db.add(execution)
        self.db.commit()
        self.db.refresh(execution)
        return execution

    def execute(self, execution_id: UUID) -> WorkflowExecution:
        execution = self.db.scalar(
            select(WorkflowExecution).where(WorkflowExecution.id == execution_id)
        )
        if not execution:
            raise ValueError(f"Execution {execution_id} not found")

        workflow = self.db.scalar(
            select(Workflow).where(Workflow.id == execution.workflow_id)
        )
        if not workflow:
            execution.status = ExecutionStatus.FAILED
            execution.error_message = "Associated workflow no longer exists."
            execution.completed_at = datetime.now(timezone.utc)
            self.db.commit()
            return execution

        now = datetime.now(timezone.utc)
        execution.status = ExecutionStatus.RUNNING
        execution.attempt_count += 1
        execution.started_at = execution.started_at or now
        execution.next_retry_at = None
        execution.error_message = None
        self.db.commit()

        definition = workflow.definition or {}
        conditions = definition.get("conditions") or []
        actions = definition.get("actions") or []

        if not evaluate_conditions(conditions, execution.trigger_payload):
            execution.status = ExecutionStatus.CANCELLED
            execution.error_message = "Workflow conditions were not met."
            execution.completed_at = datetime.now(timezone.utc)
            self.db.commit()
            self.db.refresh(execution)
            return execution

        try:
            runtime_context: dict = {
                **execution.trigger_payload,
                "steps": {},
            }
            for idx, action in enumerate(actions):
                step = ExecutionStep(
                    execution_id=execution.id,
                    step_index=idx,
                    step_name=str(action.get("name") or action.get("type") or f"Step {idx + 1}"),
                    action_type=str(action.get("type", "unknown")),
                    status=StepStatus.RUNNING,
                    input_data=action.get("config") or {},
                    started_at=datetime.now(timezone.utc),
                )
                self.db.add(step)
                self.db.flush()

                try:
                    output = execute_action(action, runtime_context)
                    runtime_context["steps"][str(idx)] = output
                    step.status = StepStatus.SUCCESS
                    step.output_data = output
                    step.completed_at = datetime.now(timezone.utc)
                    self.db.commit()
                except Exception as exc:
                    step.status = StepStatus.FAILED
                    step.error_message = str(exc)
                    step.completed_at = datetime.now(timezone.utc)
                    self.db.commit()
                    raise

            execution.status = ExecutionStatus.SUCCESS
            execution.completed_at = datetime.now(timezone.utc)
            self.db.commit()
            self.db.refresh(execution)
            return execution

        except Exception as exc:
            if execution.attempt_count < execution.max_attempts:
                delay = calculate_backoff_seconds(execution.attempt_count)
                execution.status = ExecutionStatus.RETRYING
                execution.next_retry_at = datetime.now(timezone.utc) + timedelta(seconds=delay)
                execution.error_message = str(exc)
            else:
                execution.status = ExecutionStatus.FAILED
                execution.next_retry_at = None
                execution.error_message = str(exc)
                execution.completed_at = datetime.now(timezone.utc)

            self.db.commit()
            self.db.refresh(execution)
            return execution
