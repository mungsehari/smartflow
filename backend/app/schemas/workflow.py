from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.workflow import WorkflowStatus


class WorkflowCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    description: str | None = None
    definition: dict[str, Any]


class WorkflowUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=160)
    description: str | None = None
    definition: dict[str, Any] | None = None


class WorkflowTestRequest(BaseModel):
    payload: dict[str, Any] = Field(
        default_factory=lambda: {
            "lead": {
                "id": "lead_demo_001",
                "name": "Rahul Sharma",
                "email": "rahul@example.com",
                "source": "Website",
            }
        }
    )


class WorkflowVersionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    version: int
    definition: dict[str, Any]
    created_by: UUID | None
    created_at: datetime


class WorkflowRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    name: str
    description: str | None
    status: WorkflowStatus
    definition: dict[str, Any]
    version: int
    created_at: datetime
    updated_at: datetime


class WorkflowDetailRead(WorkflowRead):
    versions: list[WorkflowVersionRead] = []
