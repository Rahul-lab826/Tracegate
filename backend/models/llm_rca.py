
from pydantic import BaseModel, Field
from typing import Literal


class LLMRCAResult(BaseModel):
    diagnosis_type: Literal[
        "evidence_supported",
        "insufficient_evidence",
        "no_confirmed_failure"
    ]

    symptom: str

    likely_root_cause: str

    causal_chain: list[str]

    evidence_refs: list[str]

    missing_evidence: list[str]

    confidence: float = Field(ge=0, le=1)
