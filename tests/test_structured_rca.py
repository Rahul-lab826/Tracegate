
import json
from pathlib import Path

from backend.agents.detection_agent import detect_incident
from backend.agents.investigation_agent import investigate
from backend.agents.rca_agent import diagnose
from backend.agents.hypothesis_agent import build_hypotheses
from backend.agents.evidence_validator import validate_report


INCIDENTS = [
    "incident_bundles/schema_mismatch/incident.json",
    "incident_bundles/pipeline_failure/incident.json",
    "incident_bundles/api_rate_limit/incident.json"
]

EXPECTED_DIAGNOSES = {
    "DEMO-001": "evidence_supported_schema_failure",
    "TEST-002": "insufficient_evidence",
    "TEST-003": "evidence_supported"
}


for incident_file in INCIDENTS:

    print("\n" + "=" * 55)
    print("Testing:", incident_file)
    print("=" * 55)

    path = Path(incident_file)

    with path.open("r", encoding="utf-8") as file:
        incident = json.load(file)

    # 1. Detect incident
    detection = detect_incident(incident)

    # 2. Investigate incident
    investigation = investigate(
        incident,
        detection
    )

    # 3. Generate hypotheses
    hypotheses = build_hypotheses(investigation)

    # 4. Run deterministic RCA (no external API)
    rca = diagnose(
        incident,
        detection,
        investigation
    )

    # 5. Validate the complete analysis structure
    validation = validate_report(
        evidence=investigation["evidence"],
        findings=investigation["findings"],
        correlations=investigation["correlations"],
        rca=rca,
        hypotheses=hypotheses
    )

    # 6. Verify expected diagnosis
    expected = EXPECTED_DIAGNOSES.get(
        incident["incident_id"]
    )

    if expected and rca["diagnosis_type"] != expected:
        raise AssertionError(
            f"Expected {expected}, got {rca['diagnosis_type']}"
        )

    # 7. Verify evidence references
    valid_ids = {
        item["evidence_id"]
        for item in investigation["evidence"]
    }

    unknown_ids = set(rca["evidence_refs"]) - valid_ids

    if unknown_ids:
        raise ValueError(
            f"Unknown RCA evidence IDs: {unknown_ids}"
        )

    # 8. Verify validation
    if not validation["is_valid"]:
        raise AssertionError(
            f"Validation failed: {validation['issues']}"
        )

    print("\nDiagnosis type:", rca["diagnosis_type"])
    print("Likely root cause:", rca["likely_root_cause"])
    print("Confidence estimate:", rca["confidence"])
    print("Evidence references:", rca["evidence_refs"])
    print("Hypotheses generated:", len(hypotheses))
    if "schema_mismatch" in incident_file:
        assert len(hypotheses) == 2
        assert all(h["status"] == "supported" for h in hypotheses)
    elif "api_rate_limit" in incident_file:
        assert len(hypotheses) == 1
        assert hypotheses[0]["status"] == "supported"
    elif "pipeline_failure" in incident_file:
        assert len(hypotheses) == 0

    print("Hypothesis assertions passed!")
    for hypothesis in hypotheses:
        print("\nHypothesis ID:", hypothesis["hypothesis_id"])
        print("Status:", hypothesis["status"])
        print("Explanation:", hypothesis["hypothesis"])
        print("Matched terms:", hypothesis.get("matched_terms", []))
        print("Supporting evidence:", hypothesis["supporting_evidence_refs"])
        print("Verification:", hypothesis["verification_note"])
    print("Validation:", validation["validation_status"])

    print("\nEvidence and structure validation passed!")

print("\nAll deterministic structured RCA tests completed!")
