from unittest.mock import patch
from fastapi.testclient import TestClient

from backend.main import app
from backend.playbooks.registry import get_registered_playbooks
from backend.workflow.graph import nexus_graph


def test_all_9_playbooks_registered():
    names = {p["name"] for p in get_registered_playbooks()}
    expected = {
        "schema_failure",
        "api_rate_limit_failure",
        "pipeline_failure",
        "sql_transformation_failure",
        "authentication_permission_failure",
        "cloud_platform_failure",
        "infrastructure_configuration_failure",
        "data_quality_source_failure",
        "application_framework_failure",
    }
    assert expected.issubset(names), f"Missing playbooks: {expected - names}"


def test_schema_remediation_and_human_gate():
    payload = {
        "incident_id": "L2-SCHEMA-001",
        "title": "Customer summary SQL failed",
        "service": "analytics-etl",
        "observed_at": "2026-12-28T10:00:00Z",
        "logs": [
            "2026-12-28 09:59:55 ERROR column customer_id not found",
            "2026-12-28 09:59:56 FAILED transformation build_customer_summary",
        ],
        "metadata": {"component": "build_customer_summary"},
        "schema_before": ["customer_id", "name"],
        "schema_after": ["client_id", "name"],
        "dependency_map": {
            "executive_dashboard": ["build_customer_summary"],
            "build_customer_summary": ["raw_customers"],
        },
    }
    with patch("backend.workflow.graph.run_llm_rca", side_effect=Exception("Rate limit exceeded")):
        out = nexus_graph.invoke({"payload": payload})["result"]

    rem = out["remediation"]
    assert rem["status"] == "proposed_not_applied"
    assert rem["applied"] is False
    assert rem["fix_type"] == "code_change"
    assert "customer_id" in rem["proposed_change"]
    assert "executive_dashboard" in rem["impacted_components"]
    assert len(rem["risks"]) >= 1
    assert len(rem["validation_plan"]) >= 1
    assert rem["rollback_considerations"]

    client = TestClient(app)
    resp = client.post(
        "/incidents/L2-SCHEMA-001/decision",
        json={"decision": "approved", "reviewer": "rahul", "comment": "Looks safe for staging"},
    )
    assert resp.status_code == 200
    updated = resp.json()
    assert updated["approval_status"] == "approved"
    assert updated["human_decision"]["reviewer"] == "rahul"
    assert updated["remediation"]["applied"] is False


def test_false_alarm_no_action_remediation():
    payload = {
        "incident_id": "L2-FALSE-002",
        "title": "Healthcheck ok",
        "service": "etl-runner",
        "observed_at": "2026-12-28T10:05:00Z",
        "logs": ["2026-12-28 10:04:55 INFO healthcheck passed with 0 errors"],
    }
    with patch("backend.workflow.graph.run_llm_rca", side_effect=Exception("Rate limit exceeded")):
        out = nexus_graph.invoke({"payload": payload})["result"]

    assert out["remediation"]["fix_type"] == "no_action"
    assert out["remediation"]["applied"] is False


if __name__ == "__main__":
    test_all_9_playbooks_registered()
    test_schema_remediation_and_human_gate()
    test_false_alarm_no_action_remediation()
    print("All Level 2 remediation and human-gate tests passed!")
