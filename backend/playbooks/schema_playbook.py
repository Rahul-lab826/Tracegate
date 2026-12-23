
import re


def diagnose_schema_failure(
    evidence: list,
    removed_columns: list,
    hypotheses: list,
    evidence_lookup: dict,
    refs_for,
    has_supported_hypothesis
) -> dict | None:
    """
    Diagnose schema-related failures using supplied evidence.

    Returns None when the evidence is insufficient.
    """

    schema_evidence = [
        item for item in evidence
        if isinstance(item, dict)
        and str(item.get("source", "")).lower()
        == "schema_comparison"
    ]

    recent_change_evidence = [
    item for item in evidence
    if isinstance(item, dict)
    and str(item.get("source", "")).lower() == "recent_changes"
]

    log_evidence = [
        item for item in evidence
        if isinstance(item, dict)
        and str(item.get("source", "")).lower() == "logs"
    ]

    matching_schema_logs = []

    for column in removed_columns:

        if not isinstance(column, str) or not column.strip():
            continue

        for item in log_evidence:

            detail = str(item.get("detail", ""))

            if re.search(
                rf"\b{re.escape(column)}\b",
                detail,
                re.IGNORECASE
            ):
                matching_schema_logs.append(item)

    if not (
        removed_columns
        and schema_evidence
        and matching_schema_logs
    ):
        return None

    required_refs = set(
        refs_for(schema_evidence + matching_schema_logs)
    )

    if hypotheses and not has_supported_hypothesis(required_refs):
        return None

    evidence_refs = refs_for(
    schema_evidence
    + matching_schema_logs
    + recent_change_evidence
)

    return {
        "diagnosis_type": "evidence_supported_schema_failure",

        "likely_root_cause": (
            "The available evidence indicates that a schema change "
            "removed or renamed a column still referenced by the "
            "failing transformation."
        ),

        "causal_chain": [
            "The schema comparison confirms that a column was removed.",
            "A failure log references the removed column.",
            "The affected transformation failed."
        ],

        "confidence": 0.85,

        "evidence_refs": evidence_refs,

        "missing_evidence": [
            "Transformation SQL or source code to verify the outdated reference",
            "Pipeline execution history to confirm the failure sequence"
        ]
    }
