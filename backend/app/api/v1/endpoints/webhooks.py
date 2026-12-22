from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.execution import WebhookIngestResponse, ZohoWebhookPayload
from app.services.execution_service import ExecutionService

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


@router.post("/zoho/{integration_id}", response_model=WebhookIngestResponse)
def receive_zoho_webhook(
    integration_id: UUID,
    payload: ZohoWebhookPayload,
    inline: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> WebhookIngestResponse:
    return ExecutionService(db).ingest_zoho_webhook(
        integration_id, payload, run_inline=inline
    )
