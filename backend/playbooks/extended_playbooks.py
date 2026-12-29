import re
from typing import Any


EXTENDED_PLAYBOOK_SPECS: dict[str, dict[str, Any]] = {
    "sql_transformation_failure": {
        "pattern": re.compile(r"\b(sql|syntax error|query|transformation)\b.*\b(error|failed|exception)\b", re.IGNORECASE),
        "likely_root_cause": (
            "The supplied log evidence shows a SQL syntax or transformation execution "
            "error in the failing query."
        ),
        "causal_chain": [
            "A SQL or transformation query encountered an execution/syntax error.",
            "The downstream transformation task aborted."
        ],
        "confidence": 0.78,
        "missing_evidence": [
            "Full SQL query file or recent commit diff to pinpoint the exact faulty clause"
        ],
    },
    "authentication_permission_failure": {
        "pattern": re.compile(r"\b(unauthorized|forbidden|permission denied|access denied|401|403|authentication|authorization)\b", re.IGNORECASE),
        "likely_root_cause": (
            "The supplied logs indicate an authentication or authorization failure "
            "(HTTP 401/403 or permission denied) blocking access to a required resource."
        ),
        "causal_chain": [
            "The service attempted to access a protected resource or API.",
            "Access was rejected due to invalid, expired, or insufficient credentials/permissions."
        ],
        "confidence": 0.75,
        "missing_evidence": [
            "Recent IAM policy, role binding, or secret rotation history"
        ],
    },
    "cloud_platform_failure": {
        "pattern": re.compile(r"\b(gcp|google cloud|cloud platform|quota exceeded|service unavailable)\b", re.IGNORECASE),
        "likely_root_cause": (
            "The supplied logs indicate a cloud platform service degradation or quota "
            "exhaustion affecting execution."
        ),
        "causal_chain": [
            "A cloud service call hit a quota limit or returned service unavailable.",
            "The dependent workload failed."
        ],
        "confidence": 0.74,
        "missing_evidence": [
            "Cloud provider health status and current quota utilization metrics"
        ],
    },
    "infrastructure_configuration_failure": {
        "pattern": re.compile(r"\b(configuration|config|infrastructure|resource exhausted|out of memory|connection refused)\b", re.IGNORECASE),
        "likely_root_cause": (
            "The supplied logs indicate an infrastructure, resource-exhaustion, or "
            "configuration issue (such as out-of-memory or connection refused)."
        ),
        "causal_chain": [
            "The runtime encountered a resource limit, invalid config, or refused connection.",
            "The affected component could not complete execution."
        ],
        "confidence": 0.75,
        "missing_evidence": [
            "Recent configuration diff and host/container resource utilization metrics"
        ],
    },
    "data_quality_source_failure": {
        "pattern": re.compile(r"\b(data quality|data validation|source data|null constraint|duplicate records|invalid records|empty dataset)\b", re.IGNORECASE),
        "likely_root_cause": (
            "The supplied logs indicate a source data-quality violation (nulls, "
            "duplicates, empty dataset, or validation rule failure)."
        ),
        "causal_chain": [
            "Incoming source data violated expected quality or schema-value constraints.",
            "The data validation or ingestion step rejected the batch."
        ],
        "confidence": 0.76,
        "missing_evidence": [
            "Sample failing source records and upstream producer run metadata"
        ],
    },
    "application_framework_failure": {
        "pattern": re.compile(r"\b(application|framework|runtime|traceback|unhandled exception)\b", re.IGNORECASE),
        "likely_root_cause": (
            "The supplied logs show an unhandled application or framework runtime "
            "exception."
        ),
        "causal_chain": [
            "Application or framework code raised an unhandled runtime exception.",
            "The process terminated with a failure."
        ],
        "confidence": 0.72,
        "missing_evidence": [
            "Full stack trace and recent application code commit diff"
        ],
    },
}


def _diagnose_for_class(
    failure_class: str,
    evidence: list,
    detection: dict,
    refs_for,
) -> dict | None:
    if detection.get("failure_class") != failure_class:
        return None

    spec = EXTENDED_PLAYBOOK_SPECS[failure_class]
    log_evidence = [
        item for item in evidence
        if isinstance(item, dict) and str(item.get("source", "")).lower() == "logs"
    ]
    matching_logs = [
        item for item in log_evidence
        if spec["pattern"].search(str(item.get("detail", "")))
    ]
    if not matching_logs:
        return None

    change_evidence = [
        item for item in evidence
        if isinstance(item, dict) and str(item.get("source", "")).lower() in {"recent_changes", "configuration", "git_history"}
    ]
    evidence_refs = refs_for(matching_logs + change_evidence)
    if not evidence_refs:
        return None

    # Higher confidence when corroborated by recent changes/config/git
    confidence = spec["confidence"] + (0.07 if change_evidence else 0.0)

    return {
        "diagnosis_type": "evidence_supported",
        "likely_root_cause": spec["likely_root_cause"],
        "causal_chain": list(spec["causal_chain"]),
        "confidence": round(min(confidence, 0.9), 2),
        "evidence_refs": evidence_refs,
        "missing_evidence": list(spec["missing_evidence"]),
    }


def make_class_diagnoser(failure_class: str):
    def _diagnoser(evidence: list, detection: dict, refs_for) -> dict | None:
        return _diagnose_for_class(failure_class, evidence, detection, refs_for)
    return _diagnoser
