
import html
import json
import re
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

    usage_summary = report.get("usage_summary") or {}
    model_meta = get_llm_metadata()
    reasoning_trace["usage_summary"] = usage_summary

    trace_path.write_text(
        json.dumps(
            reasoning_trace,
            indent=2,
            ensure_ascii=False,
            default=str
        ),
        encoding="utf-8"
    )

    # 6. Standalone human-readable HTML approval package (with clickable #ev-E001 anchors)
    def _esc(val):
        return html.escape(str(val if val is not None else ""))

    def _link_ev(text):
        escaped = _esc(text)
        return re.sub(r"\b(E\d{3})\b", r'<a class="ev" href="#ev-\1">\1</a>', escaped)

    html_evidence = "".join(
        f'<div class="ev-row" id="ev-{_esc(item.get("evidence_id"))}">'
        f'<strong>{_esc(item.get("evidence_id"))}</strong> · '
        f'<span class="muted">{_esc(item.get("source"))}</span>'
        f'<pre>{_esc(item.get("detail"))}</pre></div>'
        for item in approval_package.get("evidence", [])
    ) or '<p class="muted">No evidence collected.</p>'

    html_chain = "".join(
        f'<li>{_link_ev(step)}</li>'
        for step in approval_package.get("causal_chain", [])
    ) or '<li>No causal chain established.</li>'

    html_timeline = "".join(
        f'<tr><td><code>{_esc(ev.get("timestamp"))}</code></td>'
        f'<td>{_esc(ev.get("source"))}</td>'
        f'<td>{_link_ev(ev.get("event"))}</td></tr>'
        for ev in approval_package.get("timeline", [])
    )

    html_alerts = ""
    if approval_package.get("alert_groups"):
        groups_li = "".join(
            f'<li><strong>{_esc(g.get("service"))} / {_esc(g.get("component"))}</strong>: '
            f'{len(g.get("alert_ids", []))} alert(s) ({_esc(", ".join(g.get("alert_ids", [])))})</li>'
            for g in approval_package.get("alert_groups", [])
        )
        html_alerts = (
            f'<details open><summary>Alert Grouping '
            f'({approval_package.get("grouped_alerts_count", 0)} alerts → '
            f'{len(approval_package.get("alert_groups", []))} group(s))</summary>'
            f'<div class="body"><ul>{groups_li}</ul></div></details>'
        )

    html_flags = ""
    if security_flags:
        flags_li = "".join(
            f'<li><code>{_esc(f.get("location"))}</code>: {_esc(f.get("note"))}</li>'
            for f in security_flags
        )
        html_flags = (
            f'<div class="banner"><strong>Untrusted-data warning ({len(security_flags)} flag(s)).</strong>'
            f'<ul>{flags_li}</ul></div>'
        )

    html_risks = "".join(f'<li>{_esc(r)}</li>' for r in remediation.get("risks", []))
    html_val_plan = "".join(f'<li>{_esc(v)}</li>' for v in remediation.get("validation_plan", []))
    html_impacted = "".join(
        f'<span class="chip">{_esc(c)}</span>' for c in remediation.get("impacted_components", [])
    ) or '<span class="muted">None identified</span>'

    html_doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>TraceGate — {_esc(incident_id)} Approval Package</title>
<style>
:root{{--bg:#09090b;--card:#111319;--ink:#f4f4f5;--muted:#a1a1aa;--line:#27272a;--accent:#3b82f6;--ok:#10b981;--warn:#f59e0b;--bad:#ef4444;--code:#0b0d12}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:14px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif}}
header,main,footer{{max-width:1040px;margin:0 auto;padding:18px 22px}}
h1{{margin:0;font-size:1.35rem}}h2{{margin:0 0 6px;font-size:.82rem;text-transform:uppercase;letter-spacing:.05em;color:var(--muted)}}
.muted{{color:var(--muted)}}.ev{{color:#60a5fa;font-weight:600;text-decoration:none}}
.top{{display:flex;flex-wrap:wrap;gap:8px;align-items:center}}
.badge{{padding:2px 10px;border-radius:999px;font-size:.75rem;font-weight:600;border:1px solid var(--line);background:var(--card)}}
.badge.warn{{border-color:var(--warn);color:#fbbf24}}.badge.ok{{border-color:var(--ok);color:#34d399}}.badge.bad{{border-color:var(--bad);color:#f87171}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px;margin-top:14px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px}}
.banner{{margin-top:12px;border:1px solid var(--bad);border-radius:10px;padding:12px;background:rgba(239,68,68,.08)}}
details{{background:var(--card);border:1px solid var(--line);border-radius:10px;margin:10px 0}}
summary{{cursor:pointer;padding:12px 14px;font-weight:600}}.body{{padding:0 14px 14px}}
.ev-row{{margin-bottom:10px;padding-bottom:8px;border-bottom:1px solid var(--line)}}
pre,code{{background:var(--code);border-radius:6px;font:12px/1.45 ui-monospace,Consolas,monospace}}
pre{{padding:8px 10px;overflow:auto;white-space:pre-wrap;margin:4px 0}}
table{{border-collapse:collapse;width:100%}}th,td{{text-align:left;padding:6px 8px;border-bottom:1px solid var(--line);vertical-align:top;font-size:.85rem}}
.chip{{display:inline-block;margin:2px 6px 2px 0;padding:2px 8px;border-radius:999px;border:1px solid var(--line);background:var(--code);font-size:.8rem}}
</style>
</head>
<body>
<header>
  <div class="top">
    <h1>TraceGate — {_esc(incident_id)}</h1>
    <span class="badge warn">{_esc(approval_package.get("approval_status", "pending")).upper()}</span>
    <span class="badge bad">Severity: {_esc(approval_package.get("severity"))}</span>
    <span class="badge ok">Validation: {_esc(validation.get("validation_status"))}</span>
  </div>
  <p class="muted">{_esc(approval_package.get("summary"))} · Read-only analysis · Generated {_esc(timestamp)}</p>
</header>
<main>
  <div class="grid">
    <div class="card"><h2>Failure Class</h2><strong>{_esc(approval_package.get("failure_class"))}</strong></div>
    <div class="card"><h2>First Affected Component</h2><strong>{_esc(approval_package.get("first_affected_component"))}</strong></div>
    <div class="card"><h2>Diagnosis / Decision</h2><strong>{_esc(approval_package.get("diagnosis_type"))} ({_esc(approval_package.get("rca_decision"))})</strong></div>
    <div class="card"><h2>Confidence</h2><strong>{round(float(approval_package.get("confidence") or 0)*100)}%</strong></div>
  </div>
  {html_flags}
  <details open><summary>Root Cause &amp; Causal Chain</summary><div class="body">
    <p><strong>Likely root cause:</strong> {_link_ev(approval_package.get("likely_root_cause"))}</p>
    <p><strong>Observed symptom:</strong> {_esc(approval_package.get("symptom"))}</p>
    <ol>{html_chain}</ol>
  </div></details>
  <details open><summary>Proposed Remediation <span class="badge warn">NOT APPLIED</span></summary><div class="body">
    <p><strong>Fix type:</strong> <code>{_esc(remediation.get("fix_type"))}</code> · <strong>Target:</strong> <code>{_esc(remediation.get("target_file_or_config"))}</code></p>
    <p>{_esc(remediation.get("proposed_change"))}</p>
    <p><strong>Impacted components:</strong> {html_impacted}</p>
    <p><strong>Risks:</strong></p><ul>{html_risks}</ul>
    <p><strong>Validation plan:</strong></p><ul>{html_val_plan}</ul>
    <p><strong>Rollback:</strong> {_esc(remediation.get("rollback_considerations"))}</p>
  </div></details>
  {html_alerts}
  <details><summary>Timeline ({len(approval_package.get("timeline", []))})</summary><div class="body">
    <table><tr><th>Time</th><th>Source</th><th>Event</th></tr>{html_timeline}</table>
  </div></details>
  <details><summary>Collected Evidence ({len(approval_package.get("evidence", []))})</summary><div class="body">{html_evidence}</div></details>
  <details><summary>Usage Declaration</summary><div class="body">
    <p>Provider: <strong>{_esc(model_meta.get("provider"))}</strong> · Model: <code>{_esc(model_meta.get("model"))}</code></p>
    <p>Input tokens: <strong>{_esc(usage_summary.get("input_tokens", 0))}</strong> · Output tokens: <strong>{_esc(usage_summary.get("output_tokens", 0))}</strong> · Tool calls: <strong>{_esc(usage_summary.get("tool_calls", len(investigation.get("tools_executed", []))))}</strong> · LLM time: <strong>{_esc(usage_summary.get("duration_seconds", 0))}s</strong></p>
  </div></details>
</main>
<footer class="muted">TraceGate read-only approval package · No automated changes have been executed.</footer>
</body>
</html>"""

    html_path = APPROVAL_DIR / f"{safe_id}_approval_package.html"
    html_path.write_text(html_doc, encoding="utf-8")

    return {
        "approval_package_path": str(
            approval_path.relative_to(PROJECT_ROOT)
        ),
        "incident_report_path": str(
            markdown_path.relative_to(PROJECT_ROOT)
        ),
        "html_report_path": str(
            html_path.relative_to(PROJECT_ROOT)
        ),
        "reasoning_trace_path": str(
            trace_path.relative_to(PROJECT_ROOT)
        )
    }
