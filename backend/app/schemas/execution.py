from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.execution import ExecutionStatus, StepStatus


class ExecutionStepRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    step_index: int
    step_name: str
    action_type: str
    status: StepStatus
    input_data: dict[str, Any]
    output_data: dict[str, Any] | None
    error_message: str | None
    started_at: datetime | None
    completed_at: datetime | None


class WorkflowExecutionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    workflow_id: UUID
    event_id: UUID | None
    status: ExecutionStatus
    trigger_payload: dict[str, Any]
    attempt_count: int
    max_attempts: int
    next_retry_at: datetime | None
    error_message: str | None
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime


class WorkflowExecutionDetailRead(WorkflowExecutionRead):
    steps: list[ExecutionStepRead] = []


class ZohoWebhookPayload(BaseModel):
    event_key: str | None = None
    event_type: str = Field(default="zoho.lead.created")
    lead: dict[str, Any] = Field(
        default_factory=lambda: {
            "id": "lead_001",
            "name": "Rahul Sharma",
            "email": "rahul@example.com",
            "source": "Website",
        }
    )


class WebhookIngestResponse(BaseModel):
    event_id: UUID
    status: str
    triggered_executions: list[UUID]


class DashboardSummaryRead(BaseModel):
    total_workflows: int
    active_workflows: int
    total_executions: int
    successful_executions: int
    failed_executions: int
    retrying_executions: int
    connected_integrations: int
    recent_executions: list[WorkflowExecutionRead]
