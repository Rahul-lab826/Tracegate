
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from backend.models.incident import IncidentInput
from backend.workflow.graph import nexus_graph

PROJECT_ROOT = Path(__file__).resolve().parent.parent
APPROVAL_DIR = PROJECT_ROOT / "outputs" / "approval_packages"
TRACE_DIR = PROJECT_ROOT / "outputs" / "reasoning_traces"

app = FastAPI(
    title="TraceGate - Level 2 Self-Healing Platform",
    version="0.3.0"
)


class HumanDecisionInput(BaseModel):
    decision: Literal["approved", "rejected", "more_investigation"]
    reviewer: str = Field(default="oncall_engineer", min_length=1)
    comment: str = ""


@app.get("/")
def health():
    return {
        "status": "online",
        "project": "TraceGate",
        "level": 2,
        "workflow": "LangGraph"
    }


@app.post("/analyze")
def analyze_incident(incident: IncidentInput):
    try:
        workflow_result = nexus_graph.invoke({
            "payload": incident.model_dump()
        })

        return workflow_result["result"]

    except Exception as error:
        print(f"Incident analysis failed: {error}")

        raise HTTPException(
            status_code=500,
            detail="Incident analysis failed. Check the backend logs."
        )


@app.post("/incidents/{incident_id}/decision")
def submit_human_decision(incident_id: str, body: HumanDecisionInput):
    safe_id = "".join(
        char if char.isalnum() or char in ("-", "_") else "_"
        for char in incident_id
    )
    approval_path = APPROVAL_DIR / f"{safe_id}_approval_package.json"
    trace_path = TRACE_DIR / f"{safe_id}_reasoning_trace.json"

    if not approval_path.is_file():
        raise HTTPException(
            status_code=404,
            detail=f"Approval package not found for incident '{incident_id}'."
        )

    package = json.loads(approval_path.read_text(encoding="utf-8"))
    decided_at = datetime.now(timezone.utc).isoformat()

    package["approval_status"] = body.decision
    package["human_decision"] = {
        "decision": body.decision,
        "reviewer": body.reviewer,
        "comment": body.comment,
        "decided_at": decided_at,
        "execution_note": "Decision recorded at human gate. No automated changes were executed.",
    }
    if isinstance(package.get("remediation"), dict):
        package["remediation"]["applied"] = False

    approval_path.write_text(
        json.dumps(package, indent=2, ensure_ascii=False, default=str),
        encoding="utf-8",
    )

    if trace_path.is_file():
        trace = json.loads(trace_path.read_text(encoding="utf-8"))
        stages = trace.get("stages", [])
        stages.append({
            "stage": "human_approval_gate",
            "status": body.decision,
            "reviewer": body.reviewer,
            "comment": body.comment,
            "decided_at": decided_at,
        })
        trace["stages"] = stages
        trace_path.write_text(
            json.dumps(trace, indent=2, ensure_ascii=False, default=str),
            encoding="utf-8",
        )

    return package
