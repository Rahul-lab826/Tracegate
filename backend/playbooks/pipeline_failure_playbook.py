
def diagnose_pipeline_failure(
    evidence: list,
    detection: dict,
    payload: dict,
    refs_for
) -> dict | None:
    """
    Diagnose pipeline failures only when evidence supports
    an underlying technical cause.

    A task failure alone is not sufficient for root-cause diagnosis.
    """

    if detection.get("failure_class") != "pipeline_failure":
        return None

    evidence_text = [
        str(item.get("detail", "")).lower()
        for item in evidence
        if isinstance(item, dict)
    ]

    has_execution_failure = any(
        "pipeline failed" in detail
        or "pipeline execution failed" in detail
        for detail in evidence_text
    )

    has_task_failure = any(
        "task" in detail
        and ("failed" in detail or "failure" in detail)
        for detail in evidence_text
    )

    if not (has_execution_failure and has_task_failure):
        return None

    # Execution failure is confirmed, but its technical cause
    # is not established by the available evidence.
    # Let the generic RCA fallback report insufficient evidence.
    return None
