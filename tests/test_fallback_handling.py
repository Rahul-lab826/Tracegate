
from unittest.mock import patch

from backend.workflow.graph import rca_node
from backend.workflow.graph import classify_fallback_error


def test_fallback_error_classification():
    error = Exception(
        "Rate limit exceeded: free-models-per-day"
    )

    result = classify_fallback_error(error)

    assert result["error_type"] == "Exception"
    assert result["error_category"] == "provider_rate_limit"
    assert result["message"] == (
        "The LLM provider rate limit was exceeded."
    )

    print("Error classification test passed!")


def test_rca_fallback():
    state = {
        "payload": {"incident_id": "FALLBACK-TEST"},
        "detection": {},
        "investigation": {},
        "hypotheses": []
    }

    fake_rca = {
        "diagnosis_type": "insufficient_evidence",
        "likely_root_cause": "Test fallback diagnosis"
    }

    with patch(
        "backend.workflow.graph.run_llm_rca",
        side_effect=Exception(
            "Rate limit exceeded: free-models-per-day"
        )
    ), patch(
        "backend.workflow.graph.diagnose",
        return_value=fake_rca
    ):

        result = rca_node(state)

    assert result["rca_engine"] == "deterministic_fallback"

    assert result["rca_fallback_reason"]["error_category"] == (
        "provider_rate_limit"
    )

    assert result["rca"]["likely_root_cause"] == (
        "Test fallback diagnosis"
    )

    print("Fallback execution test passed!")


if __name__ == "__main__":
    test_fallback_error_classification()
    test_rca_fallback()
    print("\nAll fallback handling tests passed!")
