
import re


STOPWORDS = {
    "the", "and", "for", "from", "with", "that",
    "this", "was", "were", "has", "have", "had",
    "into", "due", "because", "identified", "evidence",
    "failure", "failed", "error", "task", "process",
    "additional", "information", "available", "supplied",
    "during", "may", "related", "increased",
    "count", "occurred", "associated"
}

GENERIC_TECHNICAL_TERMS = {
    "api", "http", "request", "response",
    "service", "server", "client", "system",
    "pipeline", "execution", "component",
    "metric", "log", "logs", "config",
    "database", "dependency", "status"
}


def extract_terms(value: str) -> set:
    """Extract meaningful technical terms from evidence text."""

    tokens = re.findall(
        r"[a-z][a-z0-9_]{2,}|\b\d{3,}\b",
        str(value).lower()
    )

    return {
    token
    for token in tokens
    if token not in STOPWORDS
    and token not in GENERIC_TECHNICAL_TERMS
}


def assess_evidence_support(
    valid_refs: list,
    evidence_lookup: dict
) -> tuple:
    """
    Check whether independent evidence sources share
    meaningful technical terms.

    This is a heuristic consistency check, not proof of causation.
    """

    matched_terms = set()
    supporting_pairs = []

    for first_index in range(len(valid_refs)):

        first_ref = valid_refs[first_index]
        first_item = evidence_lookup[first_ref]

        first_source = str(
            first_item.get("source", "")
        ).strip().lower()

        first_terms = extract_terms(
            first_item.get("detail", "")
        )

        for second_ref in valid_refs[first_index + 1:]:

            second_item = evidence_lookup[second_ref]

            second_source = str(
                second_item.get("source", "")
            ).strip().lower()

            if not first_source or not second_source:
                continue

            if first_source == second_source:
                continue

            second_terms = extract_terms(
                second_item.get("detail", "")
            )

            shared_terms = first_terms.intersection(second_terms)

            if shared_terms:
                matched_terms.update(shared_terms)

                supporting_pairs.append({
                    "evidence_refs": [first_ref, second_ref],
                    "shared_terms": sorted(shared_terms)
                })

    return sorted(matched_terms), supporting_pairs


def build_hypotheses(investigation: dict) -> list:
    """
    Generate hypotheses from investigation correlations.

    Evidence support is assessed through cross-source
    technical-term overlap. It does not prove causation.
    """

    evidence = investigation.get("evidence", [])
    correlations = investigation.get("correlations", [])

    if not isinstance(evidence, list):
        evidence = []

    if not isinstance(correlations, list):
        correlations = []

    evidence_lookup = {
        item["evidence_id"]: item
        for item in evidence
        if isinstance(item, dict)
        and isinstance(item.get("evidence_id"), str)
        and item.get("evidence_id").strip()
    }

    hypotheses = []
    seen = set()

    for correlation in correlations:

        if not isinstance(correlation, dict):
            continue

        relationship = correlation.get("relationship", "")

        if not isinstance(relationship, str) or not relationship.strip():
            continue

        refs = correlation.get("evidence_refs", [])

        if not isinstance(refs, list):
            continue

        valid_refs = list(dict.fromkeys(
            ref for ref in refs
            if isinstance(ref, str)
            and ref in evidence_lookup
        ))

        if len(valid_refs) < 2:
            continue

        signature = (
            relationship.strip().lower(),
            tuple(sorted(valid_refs))
        )

        if signature in seen:
            continue

        seen.add(signature)

        source_types = {
            str(evidence_lookup[ref].get("source", "")).strip().lower()
            for ref in valid_refs
            if evidence_lookup[ref].get("source")
        }

        matched_terms, supporting_pairs = assess_evidence_support(
            valid_refs,
            evidence_lookup
        )

        if supporting_pairs and len(source_types) >= 2:

            status = "supported"

            verification_note = (
                "Independent evidence sources contain shared technical "
                "terms. This supports the reported relationship but "
                "does not establish causation."
            )

            missing_information = [
                "Additional execution or source-code evidence is needed "
                "to establish the causal relationship."
            ]

        else:

            status = "unverified"

            verification_note = (
                "The available evidence does not contain sufficient "
                "cross-source technical overlap to support this relationship."
            )

            missing_information = [
                "Additional independent evidence is needed to assess "
                "this hypothesis."
            ]

        hypotheses.append({
            "hypothesis_id": f"H{len(hypotheses) + 1:03d}",
            "hypothesis": relationship.strip(),
            "supporting_evidence_refs": valid_refs,
            "contradicting_evidence_refs": [],
            "source_types": sorted(source_types),
            "matched_terms": matched_terms,
            "supporting_pairs": supporting_pairs,
            "missing_information": missing_information,
            "status": status,
            "verification_note": verification_note
        })

    return hypotheses
