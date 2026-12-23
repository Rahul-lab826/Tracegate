
from backend.workflow.graph import nexus_graph


def run_analysis(payload: dict) -> dict:
    """
    Compatibility wrapper around the main LangGraph workflow.

    All incident analysis is handled by the same graph,
    ensuring consistent detection, investigation, RCA,
    validation and report generation.
    """

    result = nexus_graph.invoke({
        "payload": payload
    })

    return result["result"]
