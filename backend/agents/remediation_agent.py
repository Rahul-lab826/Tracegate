from typing import Any


REMEDIATION_TEMPLATES: dict[str, dict[str, Any]] = {
    "schema_or_data_contract_failure": {
        "fix_type": "code_change",
        "title": "Align downstream transformation with updated source schema",
        "minimal_patch_hint": (
            "Update the transformation query/model to map the renamed or missing "
            "column(s) to the current schema, or restore the contract alias."
        ),
        "risks": [
            "Downstream tables or BI dashboards may experience temporary column-name drift if contracts are not versioned.",
            "Backfilling historical partitions may be required if partial rows were dropped."
        ],
        "validation_plan": [
            "Run schema-contract and SQL dry-run tests in staging against the latest source schema.",
            "Verify row counts and non-null key checks on the affected target table."
        ],
        "rollback_considerations": (
            "Revert the transformation commit or re-enable the previous schema view alias if downstream consumers break."
        ),
    },
    "api_dependency_failure": {
        "fix_type": "configuration_change",
        "title": "Throttle request concurrency and enable exponential backoff",
        "minimal_patch_hint": (
            "Reduce client request concurrency / batch size and configure bounded "
            "exponential backoff with jitter on HTTP 429 / 5xx responses."
        ),
        "risks": [
            "Lower concurrency may increase end-to-end sync latency during peak windows.",
            "Excessive retries without jitter can prolong upstream rate-limit windows."
        ],
        "validation_plan": [
            "Replay a small batch in staging and confirm HTTP 429 rate drops to zero.",
            "Monitor API latency and retry-budget metrics after human approval."
        ],
        "rollback_considerations": (
            "Restore the previous client rate/concurrency configuration if throughput degrades below SLA."
        ),
    },
    "sql_transformation_failure": {
        "fix_type": "code_change",
        "title": "Correct SQL syntax or transformation logic",
        "minimal_patch_hint": (
            "Fix the invalid SQL clause or expression in the failing transformation "
            "and add a pre-merge SQL lint/compile check."
        ),
        "risks": [
            "Altering aggregation or grouping logic can change downstream metric totals."
        ],
        "validation_plan": [
            "Compile and run the transformation in a non-production sandbox.",
            "Compare sample output aggregates against the last known good run."
        ],
        "rollback_considerations": (
            "Revert the SQL file to the prior commit and re-run the previous stable version."
        ),
    },
    "authentication_permission_failure": {
        "fix_type": "permission_change",
        "title": "Verify and restore least-privilege service credentials / IAM role",
        "minimal_patch_hint": (
            "Rotate expired credentials or grant the minimal required read/write role "
            "to the service principal on the target resource."
        ),
        "risks": [
            "Overly broad permissions violate least-privilege security posture.",
            "Credential rotation without coordinated secret refresh can break sibling jobs."
        ],
        "validation_plan": [
            "Test authentication with a read-only dry-run query using the updated secret/role.",
            "Confirm HTTP 401/403 errors cease in service logs."
        ],
        "rollback_considerations": (
            "Revoke the newly attached role binding or restore the previous active secret version."
        ),
    },
    "cloud_platform_failure": {
        "fix_type": "wait_or_escalate",
        "title": "Verify cloud quota/service health and escalate if provider-side",
        "minimal_patch_hint": (
            "Check cloud status dashboard and quota utilization; if quota-bound, "
            "request a targeted quota increase or pause non-critical retries."
        ),
        "risks": [
            "Aggressive retries during a provider outage can exhaust remaining quotas."
        ],
        "validation_plan": [
            "Confirm cloud service health returns to green and quota headroom is above 20%.",
            "Re-trigger a single canary run after approval."
        ],
        "rollback_considerations": (
            "Re-enable default retry schedules or fail over to secondary region if configured."
        ),
    },
    "infrastructure_configuration_failure": {
        "fix_type": "configuration_change",
        "title": "Correct invalid configuration or resource allocation",
        "minimal_patch_hint": (
            "Fix the misconfigured endpoint/parameter or adjust memory/connection limits "
            "in the service configuration."
        ),
        "risks": [
            "Increasing memory or pool limits without capacity checks can contend with co-located workloads."
        ],
        "validation_plan": [
            "Validate configuration syntax against schema and run a canary health check.",
            "Verify memory/connection utilization stays within safe thresholds."
        ],
        "rollback_considerations": (
            "Restore the previous configuration revision and restart only after human sign-off."
        ),
    },
    "data_quality_source_failure": {
        "fix_type": "data_correction",
        "title": "Quarantine invalid source records and enforce validation gate",
        "minimal_patch_hint": (
            "Route null/duplicate/malformed source records to a dead-letter table "
            "and notify the upstream producer."
        ),
        "risks": [
            "Quarantining records may cause temporary completeness gaps in downstream reports."
        ],
        "validation_plan": [
            "Run data-quality assertions (null check, uniqueness, row-count bounds) on the quarantined batch.",
            "Confirm downstream pipeline completes cleanly."
        ],
        "rollback_considerations": (
            "Reprocess quarantined records once upstream data quality is restored."
        ),
    },
    "application_framework_failure": {
        "fix_type": "code_change",
        "title": "Patch unhandled runtime exception in application code",
        "minimal_patch_hint": (
            "Add defensive input/null handling at the failing stack-trace site "
            "and cover the edge case with a unit test."
        ),
        "risks": [
            "Suppressing exceptions without proper logging can hide upstream data anomalies."
        ],
        "validation_plan": [
            "Run unit and regression tests reproducing the failing input.",
            "Deploy to staging and verify zero unhandled exceptions."
        ],
        "rollback_considerations": (
            "Roll back the application artifact to the previous release tag."
        ),
    },
    "pipeline_failure": {
        "fix_type": "escalate",
        "title": "Inspect upstream task logs and execution history before retrying",
        "minimal_patch_hint": (
            "Collect task-level logs, dependency states, and recent deployment diffs "
            "before scheduling a controlled retry."
        ),
        "risks": [
            "Blindly retrying a failed pipeline can cause duplicate writes or cascading failures."
        ],
        "validation_plan": [
            "Confirm idempotency of the failing task and verify upstream dependencies are healthy."
        ],
        "rollback_considerations": (
            "Clear partial output partitions before re-running if the task is non-idempotent."
        ),
    },
}


def recommend_remediation(
    payload: dict[str, Any],
    detection: dict[str, Any],
    investigation: dict[str, Any],
    rca: dict[str, Any],
) -> dict[str, Any]:
    """
    Generate a minimal, clearly non-applied remediation recommendation
    with risks, impacted components, validation plan, and rollback notes.
    """
    is_incident = bool(detection.get("is_incident"))
    failure_class = str(detection.get("failure_class") or "unclassified_failure")
    diagnosis_type = str(rca.get("diagnosis_type") or "insufficient_evidence")
    component = str(detection.get("first_affected_component") or payload.get("service") or "unknown")
    metadata = payload.get("metadata") if isinstance(payload.get("metadata"), dict) else {}

    # Collect downstream blast-radius components from dependency analysis if present
    impacted_components = [component] if component != "unknown" else []
    for item in investigation.get("evidence", []):
        if isinstance(item, dict) and item.get("source") == "dependency_analysis":
            detail = item.get("structured_detail") or {}
            for dep in detail.get("downstream_dependencies", []):
                if dep not in impacted_components:
                    impacted_components.append(dep)

    target_repo = str(
        payload.get("repo_path")
        or metadata.get("repository")
        or payload.get("service")
        or "unspecified_repository"
    )
    target_file_or_config = str(
        payload.get("config_path")
        or metadata.get("file")
        or metadata.get("component")
        or component
    )

    # Non-incident / false alarm: no remediation needed
    if not is_incident:
        return {
            "status": "proposed_not_applied",
            "applied": False,
            "fix_type": "no_action",
            "title": "No operational change required (no confirmed incident)",
            "target_repository": target_repo,
            "target_file_or_config": target_file_or_config,
            "proposed_change": (
                "No code, configuration, or infrastructure change is recommended "
                "because no active failure was confirmed."
            ),
            "risks": ["Low risk; optionally review alert threshold if false alarms recur."],
            "impacted_components": impacted_components,
            "validation_plan": ["Confirm service healthcheck remains green."],
            "rollback_considerations": "Not applicable — no change proposed.",
            "evidence_refs": rca.get("evidence_refs", []),
        }

    # Insufficient evidence: conservative escalation rather than risky code/config edits
    if diagnosis_type not in {"evidence_supported", "evidence_supported_schema_failure"}:
        missing = rca.get("missing_evidence") or investigation.get("missing_evidence") or []
        missing_summary = "; ".join(str(m) for m in missing[:3]) or "additional logs, metrics, or recent changes"
        return {
            "status": "proposed_not_applied",
            "applied": False,
            "fix_type": "escalate",
            "title": "Gather missing evidence / escalate before applying any change",
            "target_repository": target_repo,
            "target_file_or_config": target_file_or_config,
            "proposed_change": (
                f"Do not modify code or config yet. Collect missing evidence ({missing_summary}) "
                f"for component '{component}' and re-run investigation."
            ),
            "risks": [
                "Applying a speculative fix without root-cause proof risks masking the real fault or causing data corruption."
            ],
            "impacted_components": impacted_components,
            "validation_plan": [
                "Attach missing logs, metrics, or recent deployment diffs and click 'Request More Investigation'."
            ],
            "rollback_considerations": "Not applicable — no change proposed until root cause is confirmed.",
            "evidence_refs": rca.get("evidence_refs", []),
        }

    template = REMEDIATION_TEMPLATES.get(
        failure_class,
        REMEDIATION_TEMPLATES["pipeline_failure"],
    )

    # Tailor schema patch hint with exact removed/added columns when available
    proposed_change = template["minimal_patch_hint"]
    removed = investigation.get("removed_columns") or []
    added = investigation.get("added_columns") or []
    if failure_class == "schema_or_data_contract_failure" and removed:
        proposed_change = (
            f"Update references in '{target_file_or_config}' from removed column(s) "
            f"{removed} to current schema column(s) {added or ['updated_schema']} (proposed only — not applied)."
        )

    return {
        "status": "proposed_not_applied",
        "applied": False,
        "fix_type": template["fix_type"],
        "title": template["title"],
        "target_repository": target_repo,
        "target_file_or_config": target_file_or_config,
        "proposed_change": proposed_change,
        "risks": list(template["risks"]),
        "impacted_components": impacted_components,
        "validation_plan": list(template["validation_plan"]),
        "rollback_considerations": template["rollback_considerations"],
        "evidence_refs": rca.get("evidence_refs", []),
    }
