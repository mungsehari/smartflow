from datetime import datetime, timezone
from typing import Any
import uuid

from app.integrations.base import IntegrationAdapter


class ZohoCRMAdapter(IntegrationAdapter):
    """Zero-budget mock/simulator adapter for Zoho CRM."""

    provider = "zoho_crm"

    def health_check(self, credentials: dict[str, Any]) -> dict[str, Any]:
        return {
            "provider": self.provider,
            "mode": credentials.get("mode", "mock"),
            "connected": True,
            "account": credentials.get("account_email", "demo@zoho-mock.local"),
        }

    def update_record(self, config: dict[str, Any], payload: dict[str, Any]) -> dict[str, Any]:
        """Simulate updating a Zoho CRM record."""
        if config.get("simulate_failure"):
            raise RuntimeError("Simulated Zoho CRM API failure (503 Service Unavailable)")

        module = config.get("module", "Leads")
        record_id = config.get("record_id") or payload.get("lead", {}).get("id") or f"zoho_{uuid.uuid4().hex[:8]}"
        fields = config.get("fields", {"Lead_Status": "Contacted"})

        return {
            "provider": self.provider,
            "mode": "mock",
            "module": module,
            "record_id": record_id,
            "updated_fields": fields,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
