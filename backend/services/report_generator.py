
import json
from pathlib import Path
from datetime import datetime, timezone

from backend.services.llm_client import get_llm_metadata
from backend.services.safety import mask_sensitive_data, detect_untrusted_instructions


PROJECT_ROOT = Path(__file__).resolve().parents[2]

APPROVAL_DIR = PROJECT_ROOT / "outputs" / "approval_packages"
TRACE_DIR = PROJECT_ROOT / "outputs" / "reasoning_traces"


def generate_reports(
    report: dict,
    investigation: dict,
    rca_engine: str = "unknown",
    fallback_reason: str = None,
    workflow_state: dict = None,
) -> dict:
    """Generate JSON approval package, Markdown report and reasoning trace."""

    APPROVAL_DIR.mkdir(parents=True, exist_ok=True)
    TRACE_DIR.mkdir(parents=True, exist_ok=True)

    incident_id = str(report["incident_id"])

    safe_id = "".join(
        char if char.isalnum() or char in ("-", "_") else "_"
        for char in incident_id
    )

    timestamp = datetime.now(timezone.utc).isoformat()

    security_flags = detect_untrusted_instructions(
        {
            "evidence": report.get("evidence", []),
            "summary": report.get("summary", ""),
        },
        path="incident",
    )

    # 1. Machine-readable approval package (sensitive data masked)
    approval_package = mask_sensitive_data({
        **report,
        "rca_engine": rca_engine,
        "fallback_reason": fallback_reason,
        "security_flags": security_flags,
        "generated_at": timestamp,
        "human_approval_required": True,
        "approval_status": "pending"
    })

    approval_path = APPROVAL_DIR / f"{safe_id}_approval_package.json"

    approval_path.write_text(
        json.dumps(
            approval_package,
            indent=2,
            ensure_ascii=False,
            default=str
        ),
        encoding="utf-8"
    )

    # 2. Prepare evidence for Markdown report
    evidence_lines = []

    for item in report.get("evidence", []):
        detail = item.get("detail", "Not available")

        if isinstance(detail, (dict, list)):
            detail = json.dumps(
                detail,
                ensure_ascii=False
            )

        evidence_lines.append(
            f"- **{item.get('evidence_id', 'Unknown')} | "
            f"{item.get('source', 'Unknown')}**: {detail}"
        )

    chain_lines = [
        f"{index}. {step}"
        for index, step in enumerate(
            report.get("causal_chain", []),
            start=1
        )
    ]

    missing_lines = [
        f"- {item}"
        for item in report.get("missing_evidence", [])
    ]

    # 3. Format correlations with type and evidence references
    correlation_lines = []

    for item in report.get("correlations", []):

        relationship = item.get(
            "relationship",
            "Not available"
        )

        relationship_type = item.get(
            "relationship_type",
            "unspecified"
        )

        refs = ", ".join(
            item.get("evidence_refs", [])
        ) or "None"

        correlation_lines.append(
            f"- **Type:** {relationship_type}\n"
            f"  - **Relationship:** {relationship}\n"
            f"  - **Evidence references:** {refs}"
        )

    # 4. Format hypothesis analysis
    hypothesis_lines = []

    for item in report.get("hypotheses", []):

        hypothesis_lines.append(
            f"### {item.get('hypothesis_id', 'Unknown hypothesis')}\n"
            f"- **Explanation:** {item.get('hypothesis', 'Not available')}\n"
            f"- **Status:** {item.get('status', 'unverified')}\n"
            f"- **Supporting evidence:** "
            f"{', '.join(item.get('supporting_evidence_refs', [])) or 'None'}\n"
            f"- **Contradicting evidence:** "
            f"{', '.join(item.get('contradicting_evidence_refs', [])) or 'None'}\n"
            f"- **Missing information:** "
            f"{'; '.join(item.get('missing_information', [])) or 'None'}\n"
            f"- **Verification note:** "
            f"{item.get('verification_note', 'Not available')}"
        )

    hypothesis_section = "\n\n".join(hypothesis_lines)

    validation = report.get("validation") or {}
    remediation = report.get("remediation") or {}
    risk_lines = [f"- {r}" for r in remediation.get("risks", [])]
    val_plan_lines = [f"- {v}" for v in remediation.get("validation_plan", [])]
    impacted_str = ", ".join(remediation.get("impacted_components", [])) or "None"

    markdown = f"""# TraceGate — Incident Analysis Report

## 1. Incident Summary

- **Incident ID:** {incident_id}
- **Title:** {report.get('summary', 'Not available')}
- **Incident detected:** {report.get('is_incident')}
- **Severity:** {report.get('severity')}
- **Failure class:** {report.get('failure_class')}
- **Affected component:** {report.get('first_affected_component')}

## 2. Root Cause Analysis

**Diagnosis:** {report.get('diagnosis_type')}

**RCA engine:** {rca_engine}

{f"**Fallback reason:** {fallback_reason}{chr(10)}{chr(10)}" if fallback_reason else ""}**Observed symptom:** {report.get('symptom')}

**Likely root cause:** {report.get('likely_root_cause')}

**Confidence score:** {report.get('confidence')}

## 3. Causal Chain

{chr(10).join(chain_lines) or 'No causal chain established.'}

## 4. Supporting Evidence

{chr(10).join(evidence_lines) or 'No evidence available.'}

## 5. Evidence Correlations

{chr(10).join(correlation_lines) or 'No correlations identified.'}

## 6. Hypothesis Analysis

{hypothesis_section or 'No hypotheses generated.'}

## 7. Missing Evidence

{chr(10).join(missing_lines) or 'No missing evidence reported.'}

## 8. Validation

- **Status:** {validation.get('validation_status', 'Unknown')}
- **Evidence items checked:** {validation.get('evidence_items_checked', 0)}
- **Validation issues:** {validation.get('issues', [])}

## 9. Proposed Remediation (Not Applied)

- **Status:** {remediation.get('status', 'proposed_not_applied')} (Applied: {remediation.get('applied', False)})
- **Fix type:** {remediation.get('fix_type', 'escalate')}
- **Title:** {remediation.get('title', 'Not available')}
- **Target repository:** {remediation.get('target_repository', 'unspecified')}
- **Target file/config:** {remediation.get('target_file_or_config', 'unspecified')}
- **Impacted components:** {impacted_str}
- **Proposed change:** {remediation.get('proposed_change', 'Not available')}
- **Risks:**
{chr(10).join(risk_lines) or '- None'}
- **Validation plan:**
{chr(10).join(val_plan_lines) or '- None'}
- **Rollback considerations:** {remediation.get('rollback_considerations', 'Not available')}

## 10. Human Approval

**Approval required:** Yes

**Status:** Pending human review.

This report contains analysis only.
No production data, infrastructure, permissions or pipelines
have been modified.
Human approval is required before any proposed action.
"""

    markdown = mask_sensitive_data(markdown)
    markdown_path = APPROVAL_DIR / f"{safe_id}_incident_report.md"

    markdown_path.write_text(
        markdown,
        encoding="utf-8"
    )

    # 5. Generate reasoning trace
    reasoning_trace = mask_sensitive_data({
        "incident_id": incident_id,
        "generated_at": timestamp,
        "model_metadata": get_llm_metadata(),
        "loops": report.get("loops", []),
        "loop_count": report.get("loop_count", 0),
        "security_flags": security_flags,
        "stages": [
            {
                "stage": "detection",
                "status": "completed",
                "result": {
                    "is_incident": report.get("is_incident"),
                    "failure_class": report.get("failure_class"),
                    "severity": report.get("severity"),
                    "severity_basis": report.get("severity_basis"),
                    "first_affected_component": report.get("first_affected_component"),
                }
            },
            {
                "stage": "investigation",
                "status": "completed",
                "evidence_count": len(
                    investigation.get("evidence", [])
                ),
                "tools_executed": investigation.get("tools_executed", []),
                "timeline": investigation.get("timeline", []),
                "findings": investigation.get("findings", []),
                "correlations": investigation.get("correlations", []),
            },
            {
                "stage": "hypothesis_evaluation",
                "status": "completed",
                "hypotheses": report.get("hypotheses", []),
            },
            {
                "stage": "root_cause_analysis",
                "status": "completed",
                "engine": rca_engine,
                "rca_decision": report.get("rca_decision"),
                "selected_playbook": report.get("selected_playbook"),
                "llm_assessment": report.get("llm_assessment"),
                "deterministic_assessment": report.get("deterministic_assessment"),
                "competing_diagnoses": report.get("competing_diagnoses"),
                "fallback_used": rca_engine == "deterministic_fallback",
                "fallback_reason": fallback_reason,
                "diagnosis_type": report.get("diagnosis_type"),
                "confidence": report.get("confidence"),
                "evidence_refs": report.get("evidence_refs", []),
                "missing_evidence": report.get("missing_evidence", [])
            },
            {
                "stage": "evidence_validation",
                "status": validation.get(
                    "validation_status",
                    "unknown"
                ),
                "issues": validation.get("issues", [])
            },
            {
                "stage": "remediation_recommendation",
                "status": "completed",
                "applied": False,
                "fix_type": remediation.get("fix_type"),
                "target_file_or_config": remediation.get("target_file_or_config"),
            }
        ],
        "read_only": True,
        "approval_required": True
    })

    trace_path = TRACE_DIR / f"{safe_id}_reasoning_trace.json"

    trace_path.write_text(
        json.dumps(
            reasoning_trace,
            indent=2,
            ensure_ascii=False,
            default=str
        ),
        encoding="utf-8"
    )

    return {
        "approval_package_path": str(
            approval_path.relative_to(PROJECT_ROOT)
        ),
        "incident_report_path": str(
            markdown_path.relative_to(PROJECT_ROOT)
        ),
        "reasoning_trace_path": str(
            trace_path.relative_to(PROJECT_ROOT)
        )
    }
