import re
from typing import Any

from app.integrations.http import execute_http_request
from app.integrations.jira import JiraAdapter
from app.integrations.zoho import ZohoCRMAdapter
from app.ml import predict_lead
from app.workflow_engine.conditions import get_nested_value

_TEMPLATE_PATTERN = re.compile(r"\{\{\s*([a-zA-Z0-9_.]+)\s*\}\}")


def render_template(template: str, payload: dict[str, Any]) -> str:
    """Replace {{path.to.value}} placeholders using values from payload."""
    def _replace(match: re.Match[str]) -> str:
        val = get_nested_value(payload, match.group(1))
        return "" if val is None else str(val)

    return _TEMPLATE_PATTERN.sub(_replace, template)


def execute_action(action: dict[str, Any], payload: dict[str, Any]) -> dict[str, Any]:
    """Dispatch a single workflow action to the appropriate integration adapter."""
    action_type = str(action.get("type", ""))
    config = action.get("config") or {}

    if action_type == "jira.create_issue":
        summary_tpl = str(config.get("summary_template", "New event: {{lead.name}}"))
        desc_tpl = str(config.get("description_template", "Triggered by SmartFlow"))
        summary = render_template(summary_tpl, payload)
        description = render_template(desc_tpl, payload)
        return JiraAdapter().create_issue(config, summary, description)

    if action_type == "zoho.update_record":
        return ZohoCRMAdapter().update_record(config, payload)

    if action_type == "ai.predict":
        if config.get("simulate_failure"):
            raise RuntimeError("Simulated AI model inference failure")
        return predict_lead(payload, model_path=config.get("model_path"))

    if action_type == "http.request":
        body = config.get("body", payload)
        return execute_http_request(config, body)

    raise ValueError(f"Unsupported action type: {action_type}")
