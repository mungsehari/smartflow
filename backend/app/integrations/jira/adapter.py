from datetime import datetime, timezone
from typing import Any
import uuid

from app.integrations.base import IntegrationAdapter


class JiraAdapter(IntegrationAdapter):
    """Zero-budget mock/simulator adapter for Atlassian Jira."""

    provider = "jira"

    def health_check(self, credentials: dict[str, Any]) -> dict[str, Any]:
        return {
            "provider": self.provider,
            "mode": credentials.get("mode", "mock"),
            "connected": True,
            "site": credentials.get("site_url", "https://smartflow-mock.atlassian.net"),
        }

    def create_issue(self, config: dict[str, Any], rendered_summary: str, rendered_description: str) -> dict[str, Any]:
        """Simulate creating a Jira issue, or raise on simulated failure."""
        if config.get("simulate_failure"):
            raise RuntimeError("Simulated Jira API failure (502 Bad Gateway)")

        project_key = config.get("project_key", "CRM")
        issue_num = int(uuid.uuid4().int % 900) + 100
        issue_key = f"{project_key}-{issue_num}"

        return {
            "provider": self.provider,
            "mode": "mock",
            "issue_key": issue_key,
            "project_key": project_key,
            "summary": rendered_summary,
            "description": rendered_description,
            "issue_type": config.get("issue_type", "Task"),
            "url": f"https://smartflow-mock.atlassian.net/browse/{issue_key}",
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
