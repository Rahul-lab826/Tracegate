from pydantic import BaseModel, ConfigDict, Field
from typing import Any, Literal

class IncidentInput(BaseModel):
    model_config = ConfigDict(extra="allow")

    incident_id: str = Field(min_length=1)
    source: str = "manual_upload"
    title: str = Field(min_length=3)
    service: str = "unknown"
    observed_at: str = ""
    severity_hint: Literal["low", "medium", "high", "critical"] | None = None
    logs: list[str] = []
    alerts: list[str | dict[str, Any]] = []
    metrics: dict[str, float | int | str] = {}
    metadata: dict[str, Any] = {}
    schema_before: list[str] = []
    schema_after: list[str] = []
    recent_changes: list[str] = []

class Evidence(BaseModel):
    source: str
    detail: str

class RCAReport(BaseModel):
    incident_id: str
    is_incident: bool
    failure_class: str
    severity: str
    first_affected_component: str
    summary: str
    likely_root_cause: str
    causal_chain: list[str]
    evidence: list[Evidence]
    confidence: float = Field(ge=0, le=1)
    missing_evidence: list[str]
    read_only_notice: str = "Analysis only. No changes have been applied."
