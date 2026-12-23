
import re


def normalize_cause(cause):
    """Normalize root-cause text for comparison."""

    if not isinstance(cause, str):
        return ""

    return " ".join(cause.lower().split()).strip(" .")


CAUSE_PATTERNS = {
    "schema_mismatch": (
        r"\bschema\b.{0,100}\b(column|columns)\b",
        r"\b(column|columns)\b.{0,100}\bschema\b",
        r"\bcolumn\b.{0,60}\b(not found|missing|removed|renamed)\b",
        r"\b(removed|renamed)\b.{0,60}\bcolumn\b"
    ),

    "api_rate_limit": (
        r"\brate limit\b",
        r"\bhttp 429\b"
    ),

    "authentication_failure": (
        r"\bcredentials? expired\b",
        r"\bexpired credentials?\b",
        r"\bauthentication failed\b",
        r"\b(unauthorized|forbidden|permission denied|401|403)\b",
    ),
    "sql_transformation_failure": (
        r"\bsql\b.{0,60}\b(error|failed|syntax)\b",
        r"\btransformation\b.{0,60}\b(failed|error)\b",
    ),
    "infrastructure_configuration_failure": (
        r"\b(configuration|config|infrastructure)\b.{0,60}\b(invalid|misconfigured|failed)\b",
        r"\bout of memory\b",
        r"\bconnection refused\b",
    ),
    "pipeline_failure": (
        r"\b(pipeline|dag|workflow|task)\b.{0,60}\b(failed|aborted|stalled)\b",
    ),
}


def normalize_confidence(diagnosis_type: str, confidence: float) -> float:
    try:
        value = float(confidence)
    except (TypeError, ValueError):
        value = 0.3
    value = max(0.0, min(1.0, value))
    if diagnosis_type == "insufficient_evidence":
        return min(value, 0.5)
    if diagnosis_type == "no_confirmed_failure":
        return min(value, 0.3)
    return round(value, 2)


def identify_cause_types(cause):
    if not isinstance(cause, str):
        return set()

    text = cause.lower()
    matched = set()

    for cause_type, patterns in CAUSE_PATTERNS.items():
        if any(re.search(pattern, text) for pattern in patterns):
            matched.add(cause_type)

    return matched


def causes_are_compatible(llm_cause, playbook_cause):
    llm_types = identify_cause_types(llm_cause)
    playbook_types = identify_cause_types(playbook_cause)

    # Unknown or ambiguous causes require further review.
    if len(llm_types) != 1 or len(playbook_types) != 1:
        return False

    return llm_types == playbook_types

def select_rca_result(llm_result, playbook_result, investigation):
    """
    Reconcile LLM and deterministic RCA results.

    Supports the direct dictionary returned by diagnose()
    as well as the wrapped playbook result format.
    """

    if not isinstance(llm_result, dict):
        llm_result = {}

    if not isinstance(investigation, dict):
        investigation = {}

    evidence = investigation.get("evidence", [])
    if not isinstance(evidence, list):
        evidence = []

    available_refs = {
        item.get("evidence_id")
        for item in evidence
        if isinstance(item, dict) and item.get("evidence_id")
    }

    # Filter LLM evidence refs to only those present in available_refs (when evidence exists).
    llm_refs = llm_result.get("evidence_refs", [])
    if isinstance(llm_refs, list) and available_refs:
        llm_refs = [ref for ref in llm_refs if isinstance(ref, str) and ref in available_refs]
        llm_result = {**llm_result, "evidence_refs": llm_refs}

    if not isinstance(playbook_result, dict):
        return {
            **llm_result,
            "confidence": normalize_confidence(llm_result.get("diagnosis_type", ""), llm_result.get("confidence", 0.3)),
            "rca_decision": "llm_only"
        }

    # Support both direct RCA results and wrapped playbook results.
    if isinstance(playbook_result.get("diagnosis"), dict):
        playbook_diagnosis = playbook_result["diagnosis"]
    else:
        playbook_diagnosis = playbook_result

    playbook_name = playbook_result.get("playbook")

    playbook_refs = playbook_diagnosis.get("evidence_refs", [])

    if (
        not isinstance(playbook_refs, list)
        or not playbook_refs
        or not all(isinstance(ref, str) for ref in playbook_refs)
    ):
        return {
            **llm_result,
            "rca_decision": "llm_only"
        }

    # Reject unknown evidence references.
    if not set(playbook_refs).issubset(available_refs):
        return {
            **llm_result,
            "rca_decision": "playbook_evidence_rejected"
        }

    playbook_type = playbook_diagnosis.get("diagnosis_type")
    llm_type = llm_result.get("diagnosis_type")

    playbook_cause = playbook_diagnosis.get(
        "likely_root_cause", ""
    )

    llm_cause = llm_result.get(
        "likely_root_cause", ""
    )

    # Only a deterministic evidence-supported result
    # can promote an uncertain LLM result.
    if (
        llm_type in {
            "insufficient_evidence",
            "no_confirmed_failure"
        }
        and playbook_type in {
            "evidence_supported",
            "evidence_supported_schema_failure"
        }
    ):

        return {
            **llm_result,
            "diagnosis_type": "evidence_supported",
            "likely_root_cause": playbook_cause,
            "causal_chain": playbook_diagnosis.get(
                "causal_chain", []
            ),
            "confidence": playbook_diagnosis.get(
                "confidence", 0.4
            ),
            "evidence_refs": playbook_refs,
            "missing_evidence": playbook_diagnosis.get(
                "missing_evidence", []
            ),
            "rca_decision": "playbook_supported_llm_uncertain",
            "selected_playbook": playbook_name
        }

    # Compare two supported diagnoses.
    if (
        llm_type == "evidence_supported"
        and playbook_type in {
            "evidence_supported",
            "evidence_supported_schema_failure"
        }
    ):

        if not causes_are_compatible(llm_cause, playbook_cause):

            return {
                **llm_result,
                "diagnosis_type": "insufficient_evidence",
                "confidence": min(
                    llm_result.get("confidence", 0.4),
                    0.4
                ),
                "missing_evidence": list(dict.fromkeys(
                    llm_result.get("missing_evidence", [])
                    + [
                        "Resolve disagreement between LLM and deterministic RCA."
                    ]
                )),
                "competing_diagnoses": {
                    "llm": llm_cause,
                    "playbook": playbook_cause
                },
                "rca_decision": "conflicting_diagnoses"
            }

        return {
            **llm_result,
            "evidence_refs": list(dict.fromkeys(
                llm_result.get("evidence_refs", []) + playbook_refs
            )),
            "confidence": normalize_confidence(llm_result.get("diagnosis_type", ""), llm_result.get("confidence", 0.5)),
            "rca_decision": "corroborated",
            "selected_playbook": playbook_name
        }

    return {
        **llm_result,
        "confidence": normalize_confidence(llm_result.get("diagnosis_type", ""), llm_result.get("confidence", 0.3)),
        "rca_decision": "llm_only"
    }
