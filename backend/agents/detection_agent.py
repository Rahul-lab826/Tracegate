import re
from typing import Any


# Failure patterns are deliberately broad.
# They are indicators, not proof of root cause.
FAILURE_PATTERNS = {
    "schema_or_data_contract_failure": [
        r"\b(schema|column|field)\b.*\b(not found|missing|mismatch|incompatible)\b",
        r"\b(unknown|undefined) column\b",
        r"\bdata contract\b.*\b(failed|violation|mismatch)\b",
        r"\bschema evolution\b.*\b(failed|incompatible)\b",
    ],
    "pipeline_failure": [
        r"\bpipeline\b.*\b(failed|failure|aborted|stalled)\b",
        r"\b(dag|workflow|job|task)\b.*\b(failed|failure|aborted|stalled)\b",
        r"\btask execution failed\b",
    ],
    "sql_transformation_failure": [
        r"\bsql\b.*\b(error|failed|exception)\b",
        r"\bsyntax error\b",
        r"\b(query|transformation)\b.*\b(failed|error)\b",
    ],
    "cloud_platform_failure": [
        r"\b(gcp|google cloud|cloud platform)\b.*\b(unavailable|degraded|error|failed)\b",
        r"\bquota exceeded\b",
        r"\bservice unavailable\b",
    ],
    "authentication_permission_failure": [
        r"\b(unauthorized|forbidden|permission denied|access denied)\b",
        r"\b(authentication|authorization)\b.*\b(failed|error)\b",
        r"\b401\b|\b403\b",
    ],
    "infrastructure_configuration_failure": [
        r"\b(configuration|config|infrastructure)\b.*\b(invalid|failed|misconfigured)\b",
        r"\bresource exhausted\b",
        r"\bout of memory\b",
        r"\bconnection refused\b",
    ],
    "api_dependency_failure": [
        r"\b(api|dependency|external service)\b.*\b(failed|unavailable|error)\b",
        r"\brate limit\b",
        r"\b429\b",
        r"\bupstream timeout\b",
    ],
    "data_quality_source_failure": [
        r"\b(data quality|data validation|source data)\b.*\b(failed|invalid|error)\b",
        r"\b(null constraint|duplicate records|invalid records)\b",
        r"\bempty dataset\b",
    ],
    "application_framework_failure": [
        r"\b(application|framework|runtime)\b.*\b(crash|exception|failed|error)\b",
        r"\btraceback\b",
        r"\bunhandled exception\b",
    ],
}

GENERAL_ERROR_PATTERN = re.compile(
    r"\b(error|failed|failure|exception|timeout|crash|aborted|stalled|unavailable|denied|429|401|403|500|502|503)\b",
    re.IGNORECASE,
)

# Patterns indicating a benign / non-incident message rather than an active failure.
FALSE_ALARM_PATTERNS = [
    re.compile(r"\b(0|zero|no)\s+(errors?|failures?|exceptions?|issues?)\b", re.IGNORECASE),
    re.compile(r"\b(error_count|failure_count|failed_count)\s*[:=]\s*0\b", re.IGNORECASE),
    re.compile(r"\b(false alarm|test alert|synthetic check|dry[- ]?run|healthcheck passed|recovered)\b", re.IGNORECASE),
    re.compile(r"\b(non[- ]?fatal|resolved automatically|retry succeeded)\b", re.IGNORECASE),
]

COMPONENT_IN_LOG_PATTERN = re.compile(
    r"\b(?:component|task|job|dag|service|transformation|table)\s*[:=]?\s*([a-zA-Z0-9_.-]+)",
    re.IGNORECASE,
)


def _is_false_alarm_line(line: str) -> bool:
    return any(pattern.search(line) for pattern in FALSE_ALARM_PATTERNS)


def _normalize_alerts(alerts: Any) -> list[dict[str, Any]]:
    if not isinstance(alerts, list):
        return []
    normalized = []
    for idx, item in enumerate(alerts, start=1):
        if isinstance(item, dict):
            normalized.append({
                "alert_id": str(item.get("alert_id") or item.get("id") or f"A{idx:03d}"),
                "message": str(item.get("message") or item.get("title") or item.get("detail") or ""),
                "service": str(item.get("service") or ""),
                "component": str(item.get("component") or ""),
                "severity": str(item.get("severity") or ""),
            })
        elif isinstance(item, str) and item.strip():
            normalized.append({
                "alert_id": f"A{idx:03d}",
                "message": item.strip(),
                "service": "",
                "component": "",
                "severity": "",
            })
    return normalized


def _group_related_alerts(alerts: list[dict[str, Any]], default_service: str) -> list[dict[str, Any]]:
    groups: dict[tuple[str, str], dict[str, Any]] = {}
    for alert in alerts:
        service = alert.get("service") or default_service or "unknown"
        component = alert.get("component") or "unspecified"
        key = (service, component)
        if key not in groups:
            groups[key] = {
                "service": service,
                "component": component,
                "alert_ids": [],
                "messages": [],
            }
        groups[key]["alert_ids"].append(alert["alert_id"])
        if alert.get("message"):
            groups[key]["messages"].append(alert["message"])
    return list(groups.values())


def detect_incident(payload: dict[str, Any]) -> dict:
    """Detect and classify an incident using supplied evidence."""
    input_warnings: list[str] = []

    if not isinstance(payload, dict):
        return {
            "is_incident": False,
            "false_alarm": False,
            "failure_class": "malformed_input",
            "severity": "low",
            "severity_basis": "Malformed incident payload (expected JSON object).",
            "error_logs": [],
            "matched_categories": [],
            "first_affected_component": "unknown",
            "first_component_basis": "Malformed payload.",
            "detection_basis": "Malformed incident payload could not be inspected.",
            "metrics_available": False,
            "metrics_limitation": None,
            "matched_failure_classes": [],
            "classification_ambiguous": False,
            "alert_groups": [],
            "grouped_alerts_count": 0,
            "input_warnings": ["Incident payload is not a dictionary."],
        }

    raw_logs = payload.get("logs")
    if raw_logs is None:
        logs: list[str] = []
    elif isinstance(raw_logs, str):
        logs = [raw_logs]
        input_warnings.append("Coerced string 'logs' field into a single-item list.")
    elif isinstance(raw_logs, list):
        logs = [str(line) for line in raw_logs if line is not None and str(line).strip()]
        if len(logs) < len(raw_logs):
            input_warnings.append("Ignored empty or null log entries.")
    else:
        logs = []
        input_warnings.append("Ignored malformed 'logs' field (expected list of strings).")

    metadata = payload.get("metadata")
    if not isinstance(metadata, dict):
        if metadata is not None:
            input_warnings.append("Ignored malformed 'metadata' field (expected object).")
        metadata = {}

    metrics = payload.get("metrics")
    if not isinstance(metrics, dict):
        if metrics is not None:
            input_warnings.append("Ignored malformed 'metrics' field (expected object).")
        metrics = {}

    alerts = _normalize_alerts(payload.get("alerts"))
    alert_messages = [a["message"] for a in alerts if a.get("message")]
    combined_signals = logs + alert_messages

    # Separate genuine error signals from false-alarm / benign lines.
    error_logs = [
        line for line in combined_signals
        if GENERAL_ERROR_PATTERN.search(line) and not _is_false_alarm_line(line)
    ]
    false_alarm_logs = [
        line for line in combined_signals
        if _is_false_alarm_line(line)
    ]

    # Score failure categories by number of matching logs and pattern hits.
    matched_categories = []
    for category, patterns in FAILURE_PATTERNS.items():
        matching_logs = []
        pattern_hits = 0
        for line in error_logs:
            hits = sum(1 for pattern in patterns if re.search(pattern, line, re.IGNORECASE))
            if hits > 0:
                matching_logs.append(line)
                pattern_hits += hits
        if matching_logs:
            matched_categories.append({
                "category": category,
                "matching_logs": matching_logs,
                "score": (len(matching_logs), pattern_hits),
            })

    matched_categories.sort(key=lambda item: item["score"], reverse=True)
    for item in matched_categories:
        item.pop("score", None)

    is_incident = bool(error_logs)
    false_alarm = (not is_incident) and bool(false_alarm_logs)

    if matched_categories:
        failure_class = matched_categories[0]["category"]
    elif is_incident:
        failure_class = "unclassified_failure"
    elif false_alarm:
        failure_class = "false_alarm"
    else:
        failure_class = "no_confirmed_failure"

    matched_failure_classes = [item["category"] for item in matched_categories]
    classification_ambiguous = len(matched_failure_classes) > 1

    # Severity classification: never assign high/critical to a non-incident/false alarm.
    severity_hint = payload.get("severity_hint")
    sla_breach = bool(metadata.get("sla_breach") or metrics.get("sla_breach"))
    downstream_impact = bool(metadata.get("downstream_impact") or metadata.get("business_impact"))

    if not is_incident:
        severity = "low"
        severity_basis = (
            "Benign/false-alarm indicators only; no active incident confirmed."
            if false_alarm
            else "No confirmed failure indicators found."
        )
    elif severity_hint in {"low", "medium", "high", "critical"}:
        severity = severity_hint
        severity_basis = "Provided severity hint"
    elif sla_breach or any(
        re.search(r"\b(critical|fatal|data loss|outage)\b", line, re.IGNORECASE)
        for line in error_logs
    ):
        severity = "critical"
        severity_basis = (
            "SLA breach or critical impact indicators found"
            if sla_breach
            else "Critical indicators found in logs"
        )
    elif downstream_impact or any(
        re.search(r"\b(timeout|unavailable|crash|429|500|502|503)\b", line, re.IGNORECASE)
        for line in error_logs
    ):
        severity = "high"
        severity_basis = (
            "Downstream/business impact or high-severity failure indicators found"
        )
    else:
        severity = "medium"
        severity_basis = "General failure indicators found in logs"

    # Identify first affected component.
    first_component = "unknown"
    first_component_basis = "No component metadata or service name supplied."
    if metadata.get("component"):
        first_component = str(metadata["component"])
        first_component_basis = "Identified from metadata.component."
    elif alerts and any(a.get("component") for a in alerts):
        first_component = next(a["component"] for a in alerts if a.get("component"))
        first_component_basis = "Identified from correlated alert component."
    else:
        for line in error_logs:
            match = COMPONENT_IN_LOG_PATTERN.search(line)
            if match:
                first_component = match.group(1)
                first_component_basis = "Extracted from error log entry."
                break
        if first_component == "unknown" and payload.get("service"):
            first_component = str(payload["service"])
            first_component_basis = "Defaulted to payload.service."

    alert_groups = _group_related_alerts(alerts, str(payload.get("service") or "unknown"))

    return {
        "is_incident": is_incident,
        "false_alarm": false_alarm,
        "failure_class": failure_class,
        "severity": severity,
        "severity_basis": severity_basis,
        "error_logs": error_logs,
        "false_alarm_logs": false_alarm_logs,
        "matched_categories": matched_categories,
        "first_affected_component": first_component,
        "first_component_basis": first_component_basis,
        "detection_basis": (
            "Failure indicators found in supplied logs/alerts"
            if is_incident
            else (
                "Only benign or false-alarm indicators found"
                if false_alarm
                else "No failure indicators found in supplied logs/alerts"
            )
        ),
        "metrics_available": bool(metrics),
        "metrics_limitation": (
            "Metrics were supplied, but no baseline or threshold "
            "was available to confirm an anomaly."
            if metrics else None
        ),
        "matched_failure_classes": matched_failure_classes,
        "classification_ambiguous": classification_ambiguous,
        "alert_groups": alert_groups,
        "grouped_alerts_count": len(alerts),
        "input_warnings": input_warnings,
    }
