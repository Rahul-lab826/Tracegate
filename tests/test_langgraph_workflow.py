
import json
from pathlib import Path

from backend.workflow.graph import nexus_graph


PROJECT_ROOT = Path(__file__).resolve().parent.parent

incident_files = [
    "incident_bundles/schema_mismatch/incident.json",
    "incident_bundles/pipeline_failure/incident.json",
    "incident_bundles/api_rate_limit/incident.json",
]

for incident_file in incident_files:
    full_path = PROJECT_ROOT / incident_file

    print("\n" + "=" * 60)
    print(f"Testing LangGraph: {incident_file}")
    print("=" * 60)

    if not full_path.exists():
        print(f"ERROR: Incident file not found: {full_path}")
        continue

    with full_path.open("r", encoding="utf-8") as file:
        payload = json.load(file)

    workflow_result = nexus_graph.invoke({
        "payload": payload
    })

    result = workflow_result["result"]

    print("\nDiagnosis:", result["diagnosis_type"])
    print("Failure class:", result["failure_class"])
    print("Root cause:", result["likely_root_cause"])
    print("Confidence:", result["confidence"])
    print("Validation:", result["validation"]["validation_status"])
    print("Generated files:", result["generated_files"])

print("\nAll available LangGraph workflow tests completed!")
