
from typing import TypedDict, Any

from langgraph.graph import StateGraph, START, END

from backend.agents.detection_agent import detect_incident
from backend.agents.investigation_agent import investigate
from backend.agents.llm_rca_agent import run_llm_rca
from backend.agents.evidence_validator import validate_report
from backend.services.report_generator import generate_reports
from backend.services.safety import mask_sensitive_data, detect_untrusted_instructions
from backend.agents.hypothesis_agent import build_hypotheses
from backend.agents.rca_agent import diagnose
from backend.agents.rca_decision_agent import select_rca_result
from backend.agents.remediation_agent import recommend_remediation


# 1. Define the shared workflow state
class WorkflowState(TypedDict, total=False):
    payload: dict
    detection: dict
    investigation: dict
    hypotheses: list
    rca: dict
    rca_engine: str
    rca_fallback_reason: str
    validation: dict
    remediation: dict
    report: dict
    result: dict
    loop_count: int
    loops: list
    


# 2. Detection node
def detection_node(state: WorkflowState):
    detection = detect_incident(state["payload"])
    return {"detection": detection}


# 3. Investigation node
def investigation_node(state: WorkflowState):
    investigation = investigate(
        state["payload"],
        state["detection"]
    )
    return {"investigation": investigation}




# 3b. Hypothesis generation node
def hypothesis_node(state: WorkflowState):
    hypotheses = build_hypotheses(state["investigation"])
    return {"hypotheses": hypotheses}

def classify_fallback_error(error: Exception) -> dict:
    message = str(error)
    error_type = type(error).__name__
    message_lower = message.lower()

    if "rate limit" in message_lower or "free-models-per-day" in message_lower:
        category = "provider_rate_limit"
        summary = "The LLM provider rate limit was exceeded."

    elif "timeout" in message_lower:
        category = "provider_timeout"
        summary = "The LLM provider request timed out."

    elif "api key" in message_lower or "authentication" in message_lower:
        category = "provider_authentication"
        summary = "LLM provider authentication failed."

    else:
        category = "llm_provider_error"
        summary = "The LLM RCA request failed."

    return {
        "error_type": error_type,
        "error_category": category,
        "message": summary
    }
# 4. AI Root Cause Analysis node

def rca_node(state: WorkflowState):
    rca_fallback_reason = None

    # -----------------------------------------------
    # Step 1: Run deterministic RCA independently.
    # -----------------------------------------------

    deterministic_rca = None
    deterministic_error = None

    try:
        deterministic_rca = diagnose(
            state["payload"],
            state["detection"],
            state["investigation"],
            state.get("hypotheses", [])
        )

    except Exception as error:
        deterministic_error = error
        print(f"Deterministic RCA failed: {error}")

    # -----------------------------------------------
    # Step 2: Run LLM RCA.
    # -----------------------------------------------

    try:
        llm_rca = run_llm_rca(
            state["payload"],
            state["detection"],
            state["investigation"],
            state.get("hypotheses", [])
        )

        # -----------------------------------------------
        # Step 3: Reconcile both RCA results.
        # -----------------------------------------------

        rca = select_rca_result(
            llm_result=llm_rca,
            playbook_result=deterministic_rca,
            investigation=state["investigation"]
        )

                # Preserve both RCA outputs for auditability.
        rca["llm_assessment"] = llm_rca

        rca["deterministic_assessment"] = (
            deterministic_rca
            if deterministic_rca is not None
            else {
                "status": "unavailable"
            }
        )

        if deterministic_rca is not None:
            rca_engine = "llm_with_deterministic_check"
        else:
            rca_engine = "llm_only"

        if deterministic_error:
            rca["deterministic_error"] = (
                "Deterministic RCA was unavailable."
            )

    except Exception as error:

        # -----------------------------------------------
        # Step 4: Use deterministic RCA if LLM fails.
        # -----------------------------------------------

        rca_fallback_reason = classify_fallback_error(error)

        print(f"LLM RCA failed. Using deterministic RCA: {error}")

        if deterministic_rca is None:
            raise RuntimeError(
                "Both LLM and deterministic RCA failed."
            ) from error

        rca = deterministic_rca

        rca["rca_decision"] = "deterministic_fallback"

        rca_engine = "deterministic_fallback"

    return {
        "rca": rca,
        "rca_engine": rca_engine,
        "rca_fallback_reason": rca_fallback_reason
    }

# 5. Evidence validation node
def validation_node(state: WorkflowState):
    investigation = state["investigation"]
    rca = state["rca"]
    hypotheses = state.get("hypotheses", [])

    validation = validate_report(
        evidence=investigation["evidence"],
        findings=investigation["findings"],
        correlations=investigation["correlations"],
        rca=rca,
        hypotheses=hypotheses
    )

    return {"validation": validation}


# 5b. Remediation recommendation node (Level 2 - always non-applied)
def remediation_node(state: WorkflowState):
    remediation = recommend_remediation(
        payload=state["payload"],
        detection=state["detection"],
        investigation=state["investigation"],
        rca=state["rca"],
    )
    return {"remediation": remediation}


# 6. Report generation node
def report_node(state: WorkflowState):
    payload = state["payload"]
    detection = state["detection"]
    investigation = state["investigation"]
    rca = state["rca"]
    validation = state["validation"]

    # Combine missing evidence from investigation and RCA.
    investigation_gaps = investigation.get("missing_evidence", [])
    rca_gaps = rca.get("missing_evidence", [])

    combined_missing_evidence = []
    seen_gaps = set()

    for item in investigation_gaps + rca_gaps:
        gap = str(item).strip()

        if not gap:
            continue

        # Normalize case, whitespace and trailing punctuation.
        normalized = " ".join(gap.lower().split()).rstrip(".,;:!?")

        if normalized not in seen_gaps:
            seen_gaps.add(normalized)
            combined_missing_evidence.append(gap)

    report = {
        "incident_id": payload["incident_id"],
        "is_incident": detection["is_incident"],
        "failure_class": detection["failure_class"],
        "severity": detection["severity"],
        "severity_basis": detection["severity_basis"],
        "first_affected_component": detection["first_affected_component"],
        "detection_basis": detection["detection_basis"],
        "summary": payload["title"],
        "diagnosis_type": rca["diagnosis_type"],
        "rca_decision": rca.get("rca_decision", "unknown"),
        "selected_playbook": rca.get("selected_playbook"),
        "competing_diagnoses": rca.get("competing_diagnoses"),
        "llm_assessment": rca.get("llm_assessment"),
        "deterministic_assessment": rca.get(
            "deterministic_assessment"
        ),
        "symptom": rca["symptom"],
        "likely_root_cause": rca["likely_root_cause"],
        "causal_chain": rca["causal_chain"],
        "confidence": rca["confidence"],
        "evidence": investigation["evidence"],
        "findings": investigation["findings"],
        "correlations": investigation["correlations"],
        "timeline": investigation.get("timeline", []),
        "tools_executed": investigation.get("tools_executed", []),
        "alert_groups": detection.get("alert_groups", []),
        "grouped_alerts_count": detection.get("grouped_alerts_count", 0),
        "usage_summary": {
            **(rca.get("llm_assessment", {}).get("llm_usage") if isinstance(rca.get("llm_assessment"), dict) and isinstance(rca.get("llm_assessment", {}).get("llm_usage"), dict) else {}),
            "tool_calls": len(investigation.get("tools_executed", [])),
        },
        "hypotheses": state.get("hypotheses", []),
        "evidence_refs": rca["evidence_refs"],
        "missing_evidence": combined_missing_evidence,
        "validation": validation,
        "remediation": state.get("remediation", {}),
        "loops": state.get("loops", []),
        "loop_count": state.get("loop_count", 0),
        "security_flags": detect_untrusted_instructions(payload, path="incident"),
        "read_only_notice": "Analysis only. No changes have been applied."
    }

    generated_files = generate_reports(
        report,
        investigation,
        rca_engine=state.get("rca_engine", "unknown"),
        fallback_reason=state.get("rca_fallback_reason"),
        workflow_state=state,
    )

    result = mask_sensitive_data({
        **report,
        "generated_files": generated_files,
        "human_approval_required": True,
        "approval_status": "pending"
    })

    return {
        "report": report,
        "result": result
    }


def should_loop_to_investigation(state: WorkflowState) -> str:
    """Loop back once from validation to investigation if evidence is thin and untested."""
    loop_count = state.get("loop_count", 0)
    rca = state.get("rca", {})
    detection = state.get("detection", {})
    if (
        loop_count < 1
        and detection.get("is_incident")
        and rca.get("diagnosis_type") == "insufficient_evidence"
        and state.get("investigation", {}).get("evidence_count", 0) > 0
        and len(state.get("investigation", {}).get("missing_evidence", [])) > 0
    ):
        return "loop_investigate"
    return "remediation"


def record_loop_node(state: WorkflowState):
    loop_count = state.get("loop_count", 0) + 1
    loops = list(state.get("loops", []))
    loops.append({
        "loop_number": loop_count,
        "from_stage": "validation",
        "to_stage": "investigation",
        "reason": "Diagnosis returned insufficient_evidence; re-checking investigation evidence.",
        "missing_evidence": state.get("rca", {}).get("missing_evidence", []),
    })
    return {"loop_count": loop_count, "loops": loops}


# 7. Build the LangGraph workflow
builder = StateGraph(WorkflowState)

builder.add_node("detection", detection_node)
builder.add_node("investigation", investigation_node)
builder.add_node("hypothesis", hypothesis_node)
builder.add_node("rca", rca_node)
builder.add_node("validation", validation_node)
builder.add_node("record_loop", record_loop_node)
builder.add_node("remediation", remediation_node)
builder.add_node("report", report_node)


builder.add_edge(START, "detection")
builder.add_edge("detection", "investigation")
builder.add_edge("investigation", "hypothesis")
builder.add_edge("hypothesis", "rca")
builder.add_edge("rca", "validation")
builder.add_conditional_edges(
    "validation",
    should_loop_to_investigation,
    {
        "loop_investigate": "record_loop",
        "remediation": "remediation",
    },
)
builder.add_edge("record_loop", "investigation")
builder.add_edge("remediation", "report")
builder.add_edge("report", END)
# 8. Compile the graph
nexus_graph = builder.compile()
