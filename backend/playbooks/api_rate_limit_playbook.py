
import re


def diagnose_api_rate_limit_failure(
    evidence: list,
    detection: dict,
    payload: dict,
    hypotheses: list,
    refs_for,
    has_supported_hypothesis
) -> dict | None:
    """
    Diagnose API rate-limit failures using supplied evidence.

    Returns None when the evidence is insufficient.
    """

    def evidence_text(item):
        return str(item.get("detail", ""))

    http_429_pattern = re.compile(
        r"\b(?:HTTP\s*)?429\b",
        re.IGNORECASE
    )

    rate_limit_pattern = re.compile(
        r"too many requests|rate[\s-]?limit",
        re.IGNORECASE
    )

    http_429_evidence = [
        item for item in evidence
        if isinstance(item, dict)
        and http_429_pattern.search(evidence_text(item))
    ]

    rate_limit_evidence = [
        item for item in evidence
        if isinstance(item, dict)
        and rate_limit_pattern.search(evidence_text(item))
    ]

    http_429_refs = set(refs_for(http_429_evidence))
    rate_limit_refs = set(refs_for(rate_limit_evidence))

    corroborated_rate_limit = (
        bool(http_429_refs)
        and bool(rate_limit_refs)
        and len(http_429_refs | rate_limit_refs) >= 2
    )

    if not (
        detection.get("failure_class") == "api_dependency_failure"
        and corroborated_rate_limit
    ):
        return None

    required_refs = set(
        refs_for(http_429_evidence + rate_limit_evidence)
    )

    if hypotheses and not has_supported_hypothesis(required_refs):
        return None

    component = (
        detection.get("first_affected_component")
        or payload.get("service")
        or "affected component"
    )

    evidence_refs = refs_for(
        http_429_evidence + rate_limit_evidence
    )

    return {
        "diagnosis_type": "evidence_supported",

        "likely_root_cause": (
            f"The external API dependency associated with "
            f"{component} rejected requests because its "
            "rate limit was reached. The underlying reason "
            "for reaching the limit has not been established."
        ),

        "causal_chain": [
            "The affected process sent requests to an external API.",
            "The API returned HTTP 429 Too Many Requests.",
            "Additional evidence identified rate limiting.",
            "The rejected requests contributed to the observed failure."
        ],

        "confidence": 0.80,

        "evidence_refs": evidence_refs,

        "missing_evidence": [
            "Request volume compared with the API rate-limit threshold",
            "External API quota and rate-limit configuration",
            "Provider-side usage and rate-limit policy information"
        ]
    }
