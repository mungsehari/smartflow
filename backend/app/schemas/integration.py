from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.integration import IntegrationProvider, IntegrationStatus


class IntegrationConnectRequest(BaseModel):
    provider: IntegrationProvider
    name: str | None = Field(default=None, max_length=120)
    mode: str = Field(default="mock")
    config: dict[str, Any] = Field(default_factory=dict)
    credentials: dict[str, Any] = Field(default_factory=dict)


class IntegrationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    organization_id: UUID
    provider: IntegrationProvider
    name: str
    status: IntegrationStatus
    config: dict[str, Any]
    created_at: datetime
    updated_at: datetime


class OAuthStartResponse(BaseModel):
    provider: str
    auth_url: str
    mode: str
