
import re
from typing import Any
from backend.playbooks.registry import run_registered_playbooks


def diagnose(
    payload: dict[str, Any],
    detection: dict,
    investigation: dict,
    hypotheses: list = None
) -> dict:
    """
    Deterministic, evidence-grounded RCA fallback.

    Uses collected evidence to identify supported failure
    mechanisms when the external LLM is unavailable.
    """

    evidence = investigation.get("evidence", [])
    correlations = investigation.get("correlations", [])
    removed_columns = investigation.get("removed_columns", [])
    error_logs = detection.get("error_logs", [])

    if not isinstance(evidence, list):
        evidence = []

    if not isinstance(correlations, list):
        correlations = []

    if not isinstance(removed_columns, list):
        removed_columns = []

    if not isinstance(error_logs, list):
        error_logs = []

    if not isinstance(hypotheses, list):
        hypotheses = []

    # Build a safe evidence lookup.
    evidence_lookup = {
        item["evidence_id"]: item
        for item in evidence
        if isinstance(item, dict)
        and isinstance(item.get("evidence_id"), str)
        and item.get("evidence_id").strip()
    }

    def evidence_text(item):
        structured = item.get("structured_detail")

        if isinstance(structured, (dict, list)):
            return str(structured)

        return str(item.get("detail", ""))

    def evidence_source(item):
        return str(item.get("source", "")).lower()

    def refs_for(items):
        return list(dict.fromkeys(
            item["evidence_id"]
            for item in items
            if item.get("evidence_id") in evidence_lookup
        ))

    def has_supported_hypothesis(required_refs):
        """
        Check whether a supported hypothesis covers
        all required evidence references.
        """

        for hypothesis in hypotheses:

            if not isinstance(hypothesis, dict):
                continue

            if hypothesis.get("status") != "supported":
                continue

            hypothesis_refs = hypothesis.get(
                "supporting_evidence_refs", []
            )

            if not isinstance(hypothesis_refs, list):
                continue

            valid_hypothesis_refs = {
                ref for ref in hypothesis_refs
                if isinstance(ref, str)
                and ref in evidence_lookup
            }

            if required_refs.issubset(valid_hypothesis_refs):
                return True

        return False

    # Start with conservative defaults.
    diagnosis_type = "insufficient_evidence"
    cause = (
        "A failure is confirmed by the supplied evidence, "
        "but its underlying cause has not been established."
    )

    causal_chain = [
        "Failure indicators were identified in the supplied evidence.",
        "Additional investigation is required to establish the cause."
    ]

    confidence = 0.40

    missing_evidence = [
        "Relevant source code or SQL",
        "Pipeline execution history",
        "Recent configuration and dependency information"
    ]

    evidence_refs = []
    selected_playbook = None

    # --------------------------------------------------
    # RULE 1: Schema or data contract failure
    # --------------------------------------------------

    
    # --------------------------------------------------
    # RULE 1 & 2: Execute registered diagnosis playbooks
    # --------------------------------------------------

    playbook_context = {
        "evidence": evidence,
        "removed_columns": removed_columns,
        "hypotheses": hypotheses,
        "evidence_lookup": evidence_lookup,
        "refs_for": refs_for,
        "has_supported_hypothesis": has_supported_hypothesis,
        "detection": detection,
        "payload": payload
    }

    playbook_result = run_registered_playbooks(
        playbook_context
    )

    if playbook_result:

        selected_playbook = playbook_result["playbook"]

        diagnosis = playbook_result["diagnosis"]
        diagnosis_type = diagnosis["diagnosis_type"]

        cause = diagnosis["likely_root_cause"]

        causal_chain = diagnosis["causal_chain"]

        confidence = diagnosis["confidence"]

        evidence_refs = diagnosis["evidence_refs"]

        missing_evidence = diagnosis["missing_evidence"]


    # --------------------------------------------------
    # RULE 3: Generic failure without established cause
    # --------------------------------------------------

    if not evidence_refs:

        log_evidence = [
            item for item in evidence
            if isinstance(item, dict)
            and evidence_source(item) == "logs"
        ]

        if error_logs:

            diagnosis_type = "insufficient_evidence"

            cause = (
                "A failure is confirmed by the supplied logs, "
                "but the available evidence does not establish "
                "its underlying cause."
            )

            causal_chain = [
                "The supplied logs contain failure indicators.",
                "Additional evidence is needed to identify the cause."
            ]

            confidence = 0.40

            evidence_refs = refs_for([
                item for item in log_evidence
                if any(
                    str(log).lower() in evidence_text(item).lower()
                    for log in error_logs
                    if isinstance(log, str) and log.strip()
                )
            ])

        else:

            diagnosis_type = "no_confirmed_failure"

            cause = (
                "No confirmed failure was identified from the "
                "available evidence."
            )

            causal_chain = [
                "The supplied evidence does not establish a confirmed failure."
            ]

            confidence = 0.20

            missing_evidence = [
                "Additional logs and execution records",
                "Metric baselines and anomaly thresholds"
            ]

    # Ensure all returned evidence references exist.
    evidence_refs = [
        ref for ref in dict.fromkeys(evidence_refs)
        if ref in evidence_lookup
    ]

    return {
        "playbook": selected_playbook,
        "diagnosis_type": diagnosis_type,
        "symptom": (
            str(error_logs[0])
            if error_logs
            else "No failure symptom confirmed"
        ),
        "likely_root_cause": cause,
        "causal_chain": causal_chain,
        "confidence": confidence,
        "evidence_refs": evidence_refs,
        "correlations": correlations,
        "missing_evidence": missing_evidence
    }
