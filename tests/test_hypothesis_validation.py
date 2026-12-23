
from backend.agents.evidence_validator import validate_report


evidence = [
    {
        "evidence_id": "E001",
        "source": "logs",
        "detail": "Pipeline execution failed."
    }
]

findings = []
correlations = []

rca = {
    "diagnosis_type": "insufficient_evidence",
    "symptom": "Pipeline execution failed.",
    "likely_root_cause": "Cause not established.",
    "causal_chain": ["Failure detected."],
    "evidence_refs": ["E001"],
    "confidence": 0.4
}

hypotheses = [
    {
        "hypothesis_id": "H001",
        "hypothesis": "A configuration change caused the failure.",
        "supporting_evidence_refs": ["E999"],
        "contradicting_evidence_refs": [],
        "status": "unverified"
    }
]

result = validate_report(
    evidence=evidence,
    findings=findings,
    correlations=correlations,
    rca=rca,
    hypotheses=hypotheses
)

print("Validation status:", result["validation_status"])
print("Validation issues:", result["issues"])

if result["is_valid"]:
    raise AssertionError(
        "Validator incorrectly accepted an unknown evidence ID."
    )

if not any("E999" in issue for issue in result["issues"]):
    raise AssertionError(
        "Validator did not identify the invalid hypothesis evidence reference."
    )

print("\nInvalid hypothesis evidence test passed!")
