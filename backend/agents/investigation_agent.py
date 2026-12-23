
import re

from backend.tools.log_search import search_logs
from backend.tools.schema_inspector import inspect_schema
from backend.tools.git_inspector import inspect_git_changes
from backend.tools.config_inspector import inspect_config
from backend.tools.dependency_tracer import trace_dependencies


def investigate(payload: dict, detection: dict) -> dict:

    evidence = []
    findings = []
    correlations = []
    missing_evidence = []
    timeline = []
    tools_executed = []

    TIMESTAMP_PATTERN = re.compile(
        r"(\d{4}-\d{2}-\d{2}[T\s]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})?)"
    )

    def add_timeline_event(timestamp: str, source: str, event: str, evidence_refs: list[str] | None = None):
        timeline.append({
            "timestamp": timestamp or "undated",
            "source": source,
            "event": event,
            "evidence_refs": evidence_refs or [],
        })

    def add_evidence(source, detail):
        evidence_id = f"E{len(evidence) + 1:03d}"

        evidence_item = {
            "evidence_id": evidence_id,
            "source": source,
            "detail": str(detail),
            "read_only": True,
        }

        # Preserve the original structure when evidence is a dictionary or list.
        if isinstance(detail, (dict, list)):
            evidence_item["structured_detail"] = detail

        evidence.append(evidence_item)

        return evidence_id

    def add_missing_evidence(detail):
        detail = str(detail).strip()

        if detail and detail not in missing_evidence:
            missing_evidence.append(detail)

    def is_missing_statement(value):
        text = str(value).strip().lower()

        patterns = [
            r"\bno\b.*\b(information|data|details|records)\b",
            r"\bnot\s+(supplied|provided|available|found|recorded)\b",
            r"\b(unavailable|unknown|not\s+known)\b",
            r"\bno\s+recent\s+deployment\b"
        ]

        return any(
            re.search(pattern, text)
            for pattern in patterns
        )

    # 1. Search logs
    raw_logs = payload.get("logs", [])
    logs = [str(x) for x in raw_logs if x is not None] if isinstance(raw_logs, list) else ([str(raw_logs)] if isinstance(raw_logs, str) else [])
    log_results = search_logs(logs)
    tools_executed.append({"tool": "search_logs", "mode": "read_only", "matches": len(log_results)})

    for item in log_results:
        evidence_id = add_evidence("logs", item["log"])

        findings.append({
            "finding": "Relevant log indicator identified",
            "evidence_refs": [evidence_id]
        })

        ts_match = TIMESTAMP_PATTERN.search(str(item["log"]))
        add_timeline_event(
            ts_match.group(1) if ts_match else "",
            "logs",
            str(item["log"]),
            [evidence_id],
        )

    # 2. Inspect schema
    schema_before = payload.get("schema_before", [])
    schema_after = payload.get("schema_after", [])
    schema_result = inspect_schema(
        schema_before if isinstance(schema_before, list) else [],
        schema_after if isinstance(schema_after, list) else [],
    )
    tools_executed.append({"tool": "inspect_schema", "mode": "read_only", "schema_changed": schema_result["schema_changed"]})

    removed_columns = schema_result["removed_columns"]
    added_columns = schema_result["added_columns"]

    if schema_result["schema_changed"]:
        evidence_id = add_evidence(
            "schema_comparison",
            schema_result
        )

        findings.append({
            "finding": "Schema differences identified",
            "evidence_refs": [evidence_id]
        })

    # 3. Inspect Git history
    repo_path = payload.get("repo_path")

    if repo_path:
        git_result = inspect_git_changes(repo_path)
        tools_executed.append({"tool": "inspect_git_changes", "mode": "read_only", "available": git_result.get("available", False)})

        if git_result["available"]:
            for commit in git_result["commits"]:
                evidence_id = add_evidence(
                    "git_history",
                    commit
                )

                findings.append({
                    "finding": "Repository commit identified",
                    "evidence_refs": [evidence_id]
                })

                add_timeline_event(
                    str(commit.get("date") or ""),
                    "git_history",
                    f"Commit {commit.get('commit_hash', '')[:8]}: {commit.get('message', '')}",
                    [evidence_id],
                )
        else:
            add_missing_evidence(
                "Repository history could not be inspected."
            )

    # 4. Inspect configuration
    config_path = payload.get("config_path")

    if config_path:
        config_result = inspect_config(config_path)
        tools_executed.append({"tool": "inspect_config", "mode": "read_only", "available": config_result.get("available", False)})

        if config_result["available"]:
            evidence_id = add_evidence(
                "configuration",
                config_result
            )

            findings.append({
                "finding": "Configuration structure inspected",
                "evidence_refs": [evidence_id]
            })
        else:
            add_missing_evidence(
                "Configuration information could not be inspected."
            )

    # 5. Trace dependencies
    dependency_map = payload.get("dependency_map", {})
    if not isinstance(dependency_map, dict):
        dependency_map = {}
    component = detection.get("first_affected_component")

    if component and dependency_map:
        dependency_result = trace_dependencies(
            component,
            dependency_map
        )
        tools_executed.append({"tool": "trace_dependencies", "mode": "read_only", "upstream_count": dependency_result["dependency_count"], "downstream_count": dependency_result["downstream_count"]})

        evidence_id = add_evidence(
            "dependency_analysis",
            dependency_result
        )

        findings.append({
            "finding": "Upstream and downstream dependencies identified",
            "evidence_refs": [evidence_id]
        })
    else:
        add_missing_evidence(
            "Dependency information was not supplied."
        )

    # 6. Collect reported recent changes
    for change in payload.get("recent_changes", []):

        if is_missing_statement(change):
            add_missing_evidence(change)
            continue

        evidence_id = add_evidence(
            "recent_changes",
            change
        )

        findings.append({
            "finding": "Recent change reported",
            "evidence_refs": [evidence_id]
        })

    # 7. Collect metadata
    raw_metadata = payload.get("metadata", {})
    metadata = raw_metadata if isinstance(raw_metadata, dict) else {}

    for key in ("component", "pipeline"):
        value = metadata.get(key)

        if value:
            evidence_id = add_evidence(
                "metadata",
                f"{key}: {value}"
            )

            findings.append({
                "finding": f"Incident metadata identifies {key}",
                "evidence_refs": [evidence_id]
            })

    # 8. Collect metrics
    raw_metrics = payload.get("metrics", {})
    metrics = raw_metrics if isinstance(raw_metrics, dict) else {}
    for name, value in metrics.items():
        evidence_id = add_evidence(
            "metrics",
            f"{name}: {value}"
        )

        findings.append({
            "finding": "Metric supplied; baseline may be required",
            "evidence_refs": [evidence_id]
        })

    # 8b. Collect correlated alerts if supplied
    raw_alerts = payload.get("alerts", [])
    if isinstance(raw_alerts, list):
        for alert in raw_alerts:
            evidence_id = add_evidence("alerts", alert)
            findings.append({
                "finding": "Correlated alert recorded",
                "evidence_refs": [evidence_id]
            })
            alert_ts = alert.get("timestamp", "") if isinstance(alert, dict) else ""
            add_timeline_event(
                str(alert_ts),
                "alerts",
                str(alert.get("message") if isinstance(alert, dict) else alert),
                [evidence_id],
            )

    # 9. Correlation helpers
    def source_items(source):
        return [
            item for item in evidence
            if item["source"] == source
        ]

    def add_correlation(relationship, items, relationship_type):

        refs = list(dict.fromkeys(
            item["evidence_id"] for item in items
        ))

        if len(refs) < 2:
            return

        signature = (
            relationship.strip().lower(),
            relationship_type,
            tuple(sorted(refs))
        )

        existing = {
            (
                item["relationship"].strip().lower(),
                item.get("relationship_type"),
                tuple(sorted(item["evidence_refs"]))
            )
            for item in correlations
        }

        if signature not in existing:
            correlations.append({
                "relationship": relationship,
                "relationship_type": relationship_type,
                "evidence_refs": refs
            })

    logs_evidence = source_items("logs")
    changes_evidence = source_items("recent_changes")
    metrics_evidence = source_items("metrics")
    schema_evidence = source_items("schema_comparison")

    # 10. Correlate removed columns with failure logs
    for column in removed_columns:

        matching_logs = [
            item for item in logs_evidence
            if column.lower() in item["detail"].lower()
        ]

        matching_changes = [
            item for item in changes_evidence
            if column.lower() in item["detail"].lower()
        ]

        if matching_logs and schema_evidence:
            add_correlation(
                f"Removed schema column '{column}' is referenced "
                "in a failure log and confirmed by schema comparison.",
                matching_logs + schema_evidence,
                "corroborates"
            )

        if matching_logs and matching_changes:
            add_correlation(
                f"Removed schema column '{column}' appears in "
                "failure logs and reported recent changes.",
                matching_logs + matching_changes,
                "corroborates"
            )

    # 11. Correlate API rate-limit logs with HTTP 429 metrics
    api_error_pattern = re.compile(
        r"\b429\b|too many requests|rate[\s-]?limit",
        re.IGNORECASE
    )

    matching_api_logs = [
        item for item in logs_evidence
        if api_error_pattern.search(item["detail"])
    ]

    matching_429_metrics = [
        item for item in metrics_evidence
        if re.search(
            r"\b(?:http_status_code|status_code):\s*429\b",
            item["detail"],
            re.IGNORECASE
        )
    ]

    if matching_api_logs and matching_429_metrics:
        add_correlation(
            "API failure logs and HTTP 429 metric corroborate "
            "an API rate-limit response.",
            matching_api_logs + matching_429_metrics,
            "corroborates"
        )

    # 12. Correlate task failures with dependency evidence
    task_failure_pattern = re.compile(
        r"\bfailed\b|\bfailure\b|\bexception\b|\btimeout\b",
        re.IGNORECASE
    )

    dependency_evidence = source_items("dependency_analysis")

    for log_item in logs_evidence:
        if task_failure_pattern.search(log_item["detail"]):
            for dependency_item in dependency_evidence:
                add_correlation(
                    "Task failure log and dependency analysis "
                    "identify related investigation evidence.",
                    [log_item, dependency_item],
                    "investigation_context"
                )

    # 13. Correlate configuration evidence with failure logs
    config_evidence = source_items("configuration")

    for log_item in logs_evidence:
        if task_failure_pattern.search(log_item["detail"]):
            for config_item in config_evidence:
                add_correlation(
                    "Configuration inspection and task failure "
                    "are available for joint investigation.",
                    [log_item, config_item],
                    "investigation_context"
                )

    # 14. Identify missing investigation inputs
    if not logs:
        add_missing_evidence(
            "No log data was supplied."
        )

    if not payload.get("metrics"):
        add_missing_evidence(
            "No incident metrics were supplied."
        )

    if payload.get("observed_at"):
        add_timeline_event(
            str(payload["observed_at"]),
            "incident_observation",
            f"Incident observed: {payload.get('title', 'Unknown incident')}",
            [],
        )

    timeline.sort(key=lambda item: (item["timestamp"] == "undated", item["timestamp"]))

    return {
        "evidence": evidence,
        "findings": findings,
        "correlations": correlations,
        "missing_evidence": missing_evidence,
        "removed_columns": removed_columns,
        "added_columns": added_columns,
        "log_search_results": log_results,
        "evidence_count": len(evidence),
        "timeline": timeline,
        "tools_executed": tools_executed,
    }
