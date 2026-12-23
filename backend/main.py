
from fastapi import FastAPI, HTTPException

from backend.models.incident import IncidentInput
from backend.workflow.graph import nexus_graph

app = FastAPI(
    title="TraceGate - Level 1 Self-Healing Platform",
    version="0.2.0"
)


@app.get("/")
def health():
    return {
        "status": "online",
        "project": "TraceGate",
        "level": 1,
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
