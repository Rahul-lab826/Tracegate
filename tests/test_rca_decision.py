
from backend.agents.rca_decision_agent import select_rca_result


# Shared investigation evidence
investigation = {
    "evidence": [
        {"evidence_id": "E001"},
        {"evidence_id": "E002"}
    ]
}


# Scenario 1: LLM is uncertain, playbook has a supported diagnosis.

llm_result = {
    "diagnosis_type": "insufficient_evidence",
    "symptom": "Pipeline execution failed",
    "likely_root_cause": "Cause is not confirmed",
    "causal_chain": [],
    "evidence_refs": ["E001"],
    "missing_evidence": ["Execution details"],
    "confidence": 0.3
}

playbook_result = {
    "playbook": "pipeline_failure",
    "diagnosis": {
        "diagnosis_type": "evidence_supported",
        "likely_root_cause": "A required upstream task failed.",
        "causal_chain": [
            "Upstream task failed",
            "Downstream pipeline execution failed"
        ],
        "confidence": 0.8,
        "evidence_refs": ["E001", "E002"],
        "missing_evidence": []
    }
}

result = select_rca_result(
    llm_result,
    playbook_result,
    investigation
)

assert result["diagnosis_type"] == "evidence_supported"
assert result["rca_decision"] == "playbook_supported_llm_uncertain"
assert result["evidence_refs"] == ["E001", "E002"]

print("Scenario 1 passed: Playbook-supported diagnosis selected.")


# Scenario 2: No playbook result. Preserve the LLM result.

result = select_rca_result(
    llm_result,
    None,
    investigation
)

assert result["diagnosis_type"] == "insufficient_evidence"
assert result["rca_decision"] == "llm_only"

print("Scenario 2 passed: LLM result preserved.")


# Scenario 3: Playbook references evidence that does not exist.

invalid_playbook_result = {
    "playbook": "pipeline_failure",
    "diagnosis": {
        "diagnosis_type": "evidence_supported",
        "likely_root_cause": "A required upstream task failed.",
        "causal_chain": [
            "Upstream task failed",
            "Downstream pipeline execution failed"
        ],
        "confidence": 0.8,
        "evidence_refs": ["E001", "E999"],
        "missing_evidence": []
    }
}

result = select_rca_result(
    llm_result,
    invalid_playbook_result,
    investigation
)

assert result["diagnosis_type"] == "insufficient_evidence"
assert result["rca_decision"] == "playbook_evidence_rejected"

print("Scenario 3 passed: Invalid evidence reference rejected.")


# Scenario 4: LLM and playbook provide conflicting diagnoses.

conflicting_llm_result = {
    "diagnosis_type": "evidence_supported",
    "symptom": "System execution failed",
    "likely_root_cause": "An API dependency exceeded its rate limit.",
    "causal_chain": ["API request failed"],
    "evidence_refs": ["E001"],
    "missing_evidence": [],
    "confidence": 0.85
}

conflicting_playbook_result = {
    "playbook": "pipeline_failure",
    "diagnosis": {
        "diagnosis_type": "evidence_supported",
        "likely_root_cause": "An upstream pipeline task failed.",
        "causal_chain": [
            "Upstream task failed",
            "Downstream execution failed"
        ],
        "confidence": 0.8,
        "evidence_refs": ["E001", "E002"],
        "missing_evidence": []
    }
}

result = select_rca_result(
    conflicting_llm_result,
    conflicting_playbook_result,
    investigation
)

assert result["diagnosis_type"] == "insufficient_evidence"
assert result["rca_decision"] == "conflicting_diagnoses"
assert "competing_diagnoses" in result

print("Scenario 4 passed: Conflicting diagnoses flagged.")

from backend.agents.rca_decision_agent import causes_are_compatible


# Scenario 5: Same cause, different wording.
llm_cause = (
    "Source schema change renamed column customer_id to client_id "
    "without updating the transformation SQL."
)

playbook_cause = (
    "A schema change removed or renamed a column "
    "still referenced by the failing transformation."
)

assert causes_are_compatible(llm_cause, playbook_cause)

print("Scenario 5 passed: Compatible descriptions recognized.")


# Scenario 6: Shared terms but different causes.
llm_cause = (
    "The pipeline failed because the API rate limit was exceeded."
)

playbook_cause = (
    "The pipeline failed because the API credentials expired."
)

assert not causes_are_compatible(llm_cause, playbook_cause)

print("Scenario 6 passed: Different causes remain incompatible.")
print("\nAll RCA decision tests passed!")
