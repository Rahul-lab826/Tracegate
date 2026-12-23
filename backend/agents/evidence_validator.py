
import math


SUPPORTED_DIAGNOSES = {
    "evidence_supported",
    "evidence_supported_schema_failure",
}

VALID_DIAGNOSES = {
    "evidence_supported",
    "evidence_supported_schema_failure",
    "insufficient_evidence",
    "no_confirmed_failure",
}


def validate_report(
    evidence: list,
    findings: list,
    correlations: list,
    rca: dict,
    hypotheses: list = None
) -> dict:
    """
    Validate evidence references and basic RCA consistency.

    This performs structural validation.
    It does not prove semantic correctness or causation.
    """

    issues = []

    # --------------------------------------------------
    # 1. Validate input structures
    # --------------------------------------------------

    if not isinstance(evidence, list):
        evidence = []
        issues.append("Evidence must be a list.")

    if not isinstance(findings, list):
        findings = []
        issues.append("Findings must be a list.")

    if not isinstance(correlations, list):
        correlations = []
        issues.append("Correlations must be a list.")

    if not isinstance(rca, dict):
        rca = {}
        issues.append("RCA result must be a dictionary.")

    # --------------------------------------------------
    # 2. Collect and validate evidence IDs
    # --------------------------------------------------

    evidence_ids = []

    for index, item in enumerate(evidence):

        if not isinstance(item, dict):
            issues.append(
                f"Evidence item {index + 1} is not a valid object."
            )
            continue

        evidence_id = item.get("evidence_id")

        if (
            not isinstance(evidence_id, str)
            or not evidence_id.strip()
        ):
            issues.append(
                f"Evidence item {index + 1} has a missing or invalid ID."
            )
            continue

        evidence_ids.append(evidence_id.strip())

    available_ids = set(evidence_ids)

        # 3. Validate hypotheses
    if hypotheses is None:
        hypotheses = []

    if not isinstance(hypotheses, list):
        hypotheses = []
        issues.append("Hypotheses must be a list.")

    hypothesis_ids = []

    for index, hypothesis in enumerate(hypotheses):

        if not isinstance(hypothesis, dict):
            issues.append(
                f"Hypothesis {index + 1} is not a valid object."
            )
            continue

        hypothesis_id = hypothesis.get("hypothesis_id")

        if (
            not isinstance(hypothesis_id, str)
            or not hypothesis_id.strip()
        ):
            issues.append(
                f"Hypothesis {index + 1} has an invalid ID."
            )
        else:
            hypothesis_ids.append(hypothesis_id.strip())

        if not isinstance(hypothesis.get("hypothesis"), str):
            issues.append(
                f"Hypothesis {index + 1} has an invalid description."
            )

        refs = hypothesis.get("supporting_evidence_refs", [])
        contradicting_refs = hypothesis.get(
            "contradicting_evidence_refs", []
        )

        if not isinstance(refs, list):
            issues.append(
                f"Hypothesis {index + 1} supporting references must be a list."
            )
            refs = []

        if not isinstance(contradicting_refs, list):
            issues.append(
                f"Hypothesis {index + 1} contradicting references must be a list."
            )
            contradicting_refs = []

        checked_refs = set()

        for ref in refs + contradicting_refs:

            if not isinstance(ref, str) or not ref.strip():
                issue = (
                    f"Hypothesis {index + 1} contains an invalid evidence reference."
                )

            elif ref not in available_ids:
                issue = (
                    f"Hypothesis {index + 1} references unknown evidence: {ref}"
                )

            else:
                continue

            if issue not in checked_refs:
                issues.append(issue)
                checked_refs.add(issue)

    # --------------------------------------------------
    # 4. Validate findings
    # --------------------------------------------------

    for index, finding in enumerate(findings):

        if not isinstance(finding, dict):
            issues.append(
                f"Finding {index + 1} is not a valid object."
            )
            continue

        refs = finding.get("evidence_refs")

        if not isinstance(refs, list) or not refs:
            issues.append(
                f"Finding {index + 1} has no valid evidence references."
            )
            continue

        if len(refs) != len(set(
            ref for ref in refs if isinstance(ref, str)
        )):
            issues.append(
                f"Finding {index + 1} contains duplicate evidence references."
            )

        for ref in refs:

            if not isinstance(ref, str) or not ref.strip():
                issues.append(
                    f"Finding {index + 1} contains an invalid evidence reference."
                )
                continue

            if ref not in available_ids:
                issues.append(
                    f"Finding {index + 1} references unknown evidence: {ref}"
                )

    # --------------------------------------------------
    # 5. Validate correlations
    # --------------------------------------------------

    
    # --------------------------------------------------
    # 5. Validate correlations
    # --------------------------------------------------

    VALID_RELATIONSHIP_TYPES = {
        "corroborates",
        "investigation_context"
    }

    for index, correlation in enumerate(correlations):

        if not isinstance(correlation, dict):
            issues.append(
                f"Correlation {index + 1} is not a valid object."
            )
            continue

        refs = correlation.get("evidence_refs")

        if not isinstance(refs, list):
            issues.append(
                f"Correlation {index + 1} evidence references must be a list."
            )
            continue

        relationship_type = correlation.get("relationship_type")

        if relationship_type not in VALID_RELATIONSHIP_TYPES:
            issues.append(
                f"Correlation {index + 1} has an invalid or missing "
                "relationship type."
            )

        valid_string_refs = [
            ref for ref in refs
            if isinstance(ref, str) and ref.strip()
        ]

        if len(set(valid_string_refs)) < 2:
            issues.append(
                f"Correlation {index + 1} must reference at least "
                "two distinct evidence items."
            )

        for ref in refs:

            if not isinstance(ref, str) or not ref.strip():
                issues.append(
                    f"Correlation {index + 1} contains an invalid reference."
                )
                continue

            if ref not in available_ids:
                issues.append(
                    f"Correlation {index + 1} references unknown evidence: {ref}"
                )

    # --------------------------------------------------
    # 6. Validate RCA diagnosis
    # --------------------------------------------------

    diagnosis_type = rca.get("diagnosis_type")

    if diagnosis_type not in VALID_DIAGNOSES:
        issues.append(
            "RCA contains a missing or unsupported diagnosis type."
        )

    # --------------------------------------------------
    # 7. Validate RCA evidence references
    # --------------------------------------------------

    rca_refs = rca.get("evidence_refs", [])

    if not isinstance(rca_refs, list):
        issues.append(
            "RCA evidence references must be a list."
        )
        rca_refs = []

    valid_rca_refs = [
        ref for ref in rca_refs
        if isinstance(ref, str) and ref.strip()
    ]

    if len(valid_rca_refs) != len(set(valid_rca_refs)):
        issues.append(
            "RCA contains duplicate evidence references."
        )

    if diagnosis_type in SUPPORTED_DIAGNOSES and not valid_rca_refs:
        issues.append(
            "Evidence-supported diagnosis has no evidence references."
        )

    for ref in rca_refs:

        if not isinstance(ref, str) or not ref.strip():
            issues.append(
                "RCA contains an invalid evidence reference."
            )
            continue

        if ref not in available_ids:
            issues.append(
                f"RCA references unknown evidence: {ref}"
            )

    # --------------------------------------------------
    # 8. Validate RCA descriptive fields
    # --------------------------------------------------

    if not isinstance(rca.get("symptom"), str) or not rca.get("symptom", "").strip():
        issues.append(
            "RCA symptom is missing or invalid."
        )

    if (
        not isinstance(rca.get("likely_root_cause"), str)
        or not rca.get("likely_root_cause", "").strip()
    ):
        issues.append(
            "RCA root cause description is missing or invalid."
        )

    causal_chain = rca.get("causal_chain")

    if not isinstance(causal_chain, list):
        issues.append(
            "RCA causal chain must be a list."
        )
    else:
        for index, step in enumerate(causal_chain):

            if not isinstance(step, str) or not step.strip():
                issues.append(
                    f"Causal chain step {index + 1} is invalid."
                )

    # --------------------------------------------------
    # 9. Validate confidence
    # --------------------------------------------------

    confidence = rca.get("confidence")

    if (
        isinstance(confidence, bool)
        or not isinstance(confidence, (int, float))
        or not math.isfinite(confidence)
        or not 0 <= confidence <= 1
    ):
        issues.append(
            "RCA confidence must be a finite number between 0 and 1."
        )

    # --------------------------------------------------
    # 10. Validate hypotheses (optional)
    # --------------------------------------------------

   

    # --------------------------------------------------
    # 11. Build validation result
    # --------------------------------------------------

    is_valid = len(issues) == 0

    return {
        "is_valid": is_valid,
        "validation_status": (
            "passed" if is_valid else "needs_review"
        ),
        "evidence_items_checked": len(evidence_ids),
        "valid_evidence_ids": sorted(available_ids),
        "issues": issues,
        "validation_scope": (
            "Structural reference and consistency validation only. "
            "Semantic correctness, evidence independence and causal "
            "relationships are not guaranteed."
        )
    }
