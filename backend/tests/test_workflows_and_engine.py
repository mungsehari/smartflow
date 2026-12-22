from fastapi.testclient import TestClient


def _setup_user_and_org(
    client: TestClient, name: str, email: str, org_name: str
) -> tuple[dict[str, str], str]:
    reg = client.post(
        "/api/v1/auth/register",
        json={"name": name, "email": email, "password": "Password123!"},
    )
    assert reg.status_code == 201, reg.text
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "Password123!"},
    )
    assert login.status_code == 200, login.text
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    org_res = client.post(
        "/api/v1/organizations",
        json={"name": org_name},
        headers=headers,
    )
    assert org_res.status_code == 201, org_res.text
    org_id = org_res.json()["id"]
    headers["X-Organization-Id"] = org_id
    return headers, org_id


def test_integrations_workflows_webhooks_dedup_and_dashboard(client: TestClient) -> None:
    alice_headers, _ = _setup_user_and_org(
        client, "Alice", "alice.flow@example.com", "Alice Flow Org"
    )
    bob_headers, _ = _setup_user_and_org(
        client, "Bob", "bob.flow@example.com", "Bob Flow Org"
    )

    # Connect mock Zoho CRM and Jira
    zoho_res = client.post(
        "/api/v1/integrations/connect",
        json={"provider": "zoho_crm", "mode": "mock"},
        headers=alice_headers,
    )
    assert zoho_res.status_code == 201, zoho_res.text
    zoho_id = zoho_res.json()["id"]

    jira_res = client.post(
        "/api/v1/integrations/connect",
        json={"provider": "jira", "mode": "mock"},
        headers=alice_headers,
    )
    assert jira_res.status_code == 201, jira_res.text

    # Create and activate workflow
    wf_res = client.post(
        "/api/v1/workflows",
        json={
            "name": "Zoho Lead to Jira Issue",
            "description": "Create Jira task when Zoho lead arrives",
            "definition": {
                "trigger": {"type": "zoho.lead.created"},
                "conditions": [],
                "actions": [
                    {
                        "type": "jira.create_issue",
                        "name": "Create Jira Task",
                        "config": {
                            "project_key": "CRM",
                            "summary_template": "New lead: {{lead.name}}",
                        },
                    }
                ],
            },
        },
        headers=alice_headers,
    )
    assert wf_res.status_code == 201, wf_res.text
    wf_id = wf_res.json()["id"]
    assert wf_res.json()["status"] == "DRAFT"

    act_res = client.post(f"/api/v1/workflows/{wf_id}/activate", headers=alice_headers)
    assert act_res.status_code == 200
    assert act_res.json()["status"] == "ACTIVE"

    # Cross-org isolation: Bob cannot read Alice's workflow
    bob_get = client.get(f"/api/v1/workflows/{wf_id}", headers=bob_headers)
    assert bob_get.status_code == 404

    # Send Zoho webhook (inline=true for synchronous test verification)
    wh_payload = {
        "event_key": "zoho_evt_1001",
        "event_type": "zoho.lead.created",
        "lead": {"id": "lead_1001", "name": "Rahul Sharma", "email": "rahul@example.com"},
    }
    wh_res = client.post(
        f"/api/v1/webhooks/zoho/{zoho_id}?inline=true",
        json=wh_payload,
    )
    assert wh_res.status_code == 200, wh_res.text
    wh_data = wh_res.json()
    assert wh_data["status"] == "PROCESSED"
    assert len(wh_data["triggered_executions"]) == 1
    exec_id = wh_data["triggered_executions"][0]

    # Duplicate webhook with same event_key must be deduplicated
    dup_res = client.post(
        f"/api/v1/webhooks/zoho/{zoho_id}?inline=true",
        json=wh_payload,
    )
    assert dup_res.status_code == 200
    assert dup_res.json()["status"] == "DUPLICATE"
    assert dup_res.json()["triggered_executions"] == []

    # Check execution detail & step output
    exec_detail = client.get(f"/api/v1/executions/{exec_id}", headers=alice_headers)
    assert exec_detail.status_code == 200
    detail_json = exec_detail.json()
    assert detail_json["status"] == "SUCCESS"
    assert len(detail_json["steps"]) == 1
    assert detail_json["steps"][0]["output_data"]["summary"] == "New lead: Rahul Sharma"

    # Check dashboard summary & audit logs
    summary_res = client.get("/api/v1/dashboard/summary", headers=alice_headers)
    assert summary_res.status_code == 200
    summary = summary_res.json()
    assert summary["total_workflows"] == 1
    assert summary["active_workflows"] == 1
    assert summary["successful_executions"] == 1
    assert summary["connected_integrations"] == 2

    logs_res = client.get("/api/v1/audit-logs", headers=alice_headers)
    assert logs_res.status_code == 200
    assert len(logs_res.json()) >= 4


def test_workflow_failure_retry_and_manual_retry(client: TestClient) -> None:
    headers, _ = _setup_user_and_org(
        client, "Retry Owner", "retry@example.com", "Retry Org"
    )

    wf_res = client.post(
        "/api/v1/workflows",
        json={
            "name": "Failing Jira Workflow",
            "definition": {
                "trigger": {"type": "manual"},
                "conditions": [],
                "actions": [
                    {
                        "type": "jira.create_issue",
                        "config": {
                            "project_key": "OPS",
                            "summary_template": "Test {{lead.name}}",
                            "simulate_failure": True,
                        },
                    }
                ],
            },
        },
        headers=headers,
    )
    assert wf_res.status_code == 201
    wf_id = wf_res.json()["id"]

    # First test run fails and enters RETRYING
    test_res = client.post(
        f"/api/v1/workflows/{wf_id}/test?inline=true",
        json={"payload": {"lead": {"name": "Failure Case"}}},
        headers=headers,
    )
    assert test_res.status_code == 200
    exec_data = test_res.json()
    assert exec_data["status"] == "RETRYING"
    assert exec_data["attempt_count"] == 1
    assert exec_data["next_retry_at"] is not None
    exec_id = exec_data["id"]

    # Fix the workflow definition (remove simulate_failure)
    upd_res = client.put(
        f"/api/v1/workflows/{wf_id}",
        json={
            "definition": {
                "trigger": {"type": "manual"},
                "conditions": [],
                "actions": [
                    {
                        "type": "jira.create_issue",
                        "config": {
                            "project_key": "OPS",
                            "summary_template": "Recovered {{lead.name}}",
                        },
                    }
                ],
            }
        },
        headers=headers,
    )
    assert upd_res.status_code == 200

    # Manual retry succeeds
    retry_res = client.post(
        f"/api/v1/executions/{exec_id}/retry?inline=true",
        headers=headers,
    )
    assert retry_res.status_code == 200
    assert retry_res.json()["status"] == "SUCCESS"
    assert retry_res.json()["attempt_count"] == 2


def test_pytorch_ai_predict_chained_with_jira(client: TestClient) -> None:
    headers, _ = _setup_user_and_org(
        client, "AI Owner", "ai@example.com", "AI Org"
    )

    wf_res = client.post(
        "/api/v1/workflows",
        json={
            "name": "AI Lead Scoring to Jira",
            "definition": {
                "trigger": {"type": "zoho.lead.created"},
                "conditions": [],
                "actions": [
                    {
                        "type": "ai.predict",
                        "name": "Classify Lead (.pt)",
                        "config": {},
                    },
                    {
                        "type": "jira.create_issue",
                        "name": "Create Priority Jira Task",
                        "config": {
                            "project_key": "CRM",
                            "summary_template": "[{{steps.0.label}}] New lead: {{lead.name}}",
                        },
                    },
                ],
            },
        },
        headers=headers,
    )
    assert wf_res.status_code == 201, wf_res.text
    wf_id = wf_res.json()["id"]

    test_res = client.post(
        f"/api/v1/workflows/{wf_id}/test?inline=true",
        json={
            "payload": {
                "lead": {
                    "id": "lead_ai_1",
                    "name": "Priya Patel",
                    "source": "Website",
                    "notes": "Enterprise pricing demo urgent for 50 seats",
                }
            }
        },
        headers=headers,
    )
    assert test_res.status_code == 200, test_res.text
    exec_id = test_res.json()["id"]

    detail = client.get(f"/api/v1/executions/{exec_id}", headers=headers)
    assert detail.status_code == 200
    steps = detail.json()["steps"]
    assert len(steps) == 2
    assert steps[0]["output_data"]["label"] == "HOT_LEAD"
    assert steps[0]["output_data"]["confidence"] > 0.7
    assert steps[1]["output_data"]["summary"] == "[HOT_LEAD] New lead: Priya Patel"
