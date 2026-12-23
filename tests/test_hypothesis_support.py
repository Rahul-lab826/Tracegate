
from backend.agents.hypothesis_agent import build_hypotheses


# Two different evidence sources containing only generic terms.
investigation = {
    "evidence": [
        {
            "evidence_id": "E001",
            "source": "logs",
            "detail": "API request failed during pipeline execution."
        },
        {
            "evidence_id": "E002",
            "source": "metrics",
            "detail": "API service request count increased during execution."
        }
    ],
    "correlations": [
        {
            "relationship": "The API service may be related to the pipeline failure.",
            "evidence_refs": ["E001", "E002"]
        }
    ]
}

hypotheses = build_hypotheses(investigation)

print("Hypotheses generated:", len(hypotheses))

if len(hypotheses) != 1:
    raise AssertionError("Expected one hypothesis.")

hypothesis = hypotheses[0]

print("Status:", hypothesis["status"])
print("Matched terms:", hypothesis["matched_terms"])

if hypothesis["status"] != "unverified":
    raise AssertionError(
        "Generic technical terms incorrectly supported the hypothesis."
    )

if hypothesis["matched_terms"]:
    raise AssertionError(
        "Generic technical terms should not appear as meaningful matches."
    )

print("\nGeneric-term false-positive test passed!")

# Test meaningful technical evidence.
strong_investigation = {
    "evidence": [
        {
            "evidence_id": "E001",
            "source": "logs",
            "detail": "SQL error: customer_id column not found."
        },
        {
            "evidence_id": "E002",
            "source": "schema_comparison",
            "detail": "Removed column: customer_id."
        }
    ],
    "correlations": [
        {
            "relationship": "The removed customer_id column caused the transformation failure.",
            "evidence_refs": ["E001", "E002"]
        }
    ]
}

strong_hypotheses = build_hypotheses(strong_investigation)

assert len(strong_hypotheses) == 1

assert strong_hypotheses[0]["status"] == "supported"

assert "customer_id" in strong_hypotheses[0]["matched_terms"]

print("Meaningful-evidence support test passed!")
