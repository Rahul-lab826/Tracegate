# TraceGate — System Design Document (Level 1 & Level 2)

## 1. Problem Statement & Proposed Solution
Modern data platforms chain together pipelines, ingestion jobs, cloud services, and application code. When a downstream alert fires, on-call engineers spend most of their time manually correlating logs, schema diffs, recent commits, configurations, and dependencies to diagnose the root cause and plan a safe fix.

**TraceGate** automates the complete **Observe → Detect → Investigate → Diagnose → Recommend** workflow as a strictly read-only advisor. It produces a decision-ready approval package (JSON + human-readable Markdown + React SRE workbench) and stops at a mandatory **human-in-the-loop approval gate**.

## 2. System Architecture & LangGraph Workflow
The backend (`backend/main.py`, v0.3.0) orchestrates a `StateGraph` in `backend/workflow/graph.py`:

1. **Detection (`detection_agent.py`)**: Filters benign/false-alarm signals (`0 errors`, `healthcheck passed`, etc.), scores failure classes across all 9 categories, assigns severity (considering hints, SLA/downstream impact, and log indicators), groups related alerts, and identifies the first affected component.
2. **Investigation (`investigation_agent.py`)**: Executes read-only tools (`search_logs`, `inspect_schema`, `inspect_git_changes`, `inspect_config`, `trace_dependencies`), assigns unique IDs (`E001`, `E002`, ...), reconstructs a chronological incident timeline, correlates corroborating evidence, traces upstream and downstream dependencies, and records missing evidence.
3. **Hypothesis Evaluation (`hypothesis_agent.py`)**: Generates candidate hypotheses and maps supporting/contradicting evidence without treating term overlap as proof of causation.
4. **Hybrid RCA (`llm_rca_agent.py`, `playbooks/`, `rca_decision_agent.py`)**: Runs structured LLM reasoning (primary: **Google Gemini** `gemini-3.5-flash-lite`; fallback: **OpenRouter** `openrouter/free`) alongside deterministic playbooks. `select_rca_result()` promotes supported playbooks when the LLM is uncertain, flags `conflicting_diagnoses`, rejects unknown evidence IDs, and normalizes confidence. If the LLM provider fails, the workflow falls back cleanly to deterministic RCA.
5. **Validation & Bounded Loop-Back (`evidence_validator.py`, `graph.py`)**: Verifies structural consistency and evidence-reference integrity. If `insufficient_evidence` is returned on a confirmed incident with missing gaps, the graph records a bounded loop-back (`record_loop`) to re-check investigation before continuing.
6. **Remediation Recommendation (`remediation_agent.py`)**: Generates a minimal, clearly **non-applied** recommendation (`status: "proposed_not_applied"`, `applied: false`) specifying `fix_type` (`code_change`, `configuration_change`, `permission_change`, `data_correction`, `wait_or_escalate`, `escalate`, or `no_action`), `target_repository`, `target_file_or_config`, `proposed_change`, `risks`, `impacted_components` (downstream blast radius), `validation_plan`, and `rollback_considerations`.
7. **Report Generation & Human Approval Gate (`report_generator.py`, `main.py`)**: Emits Approval Package JSON, Markdown Report, and Reasoning Trace JSON under `outputs/`. Engineers submit **Approve**, **Reject**, or **Request more investigation** via `POST /incidents/{incident_id}/decision`, updating both the approval package and reasoning trace without executing any change.

## 3. Framework-Driven Design (All 9 Failure Classes)
`backend/playbooks/registry.py` decouples failure-class logic from the LangGraph orchestrator. All 9 required classes are registered:
1. `pipeline_failure`
2. `schema_failure` (`schema_or_data_contract_failure`)
3. `sql_transformation_failure`
4. `cloud_platform_failure`
5. `authentication_permission_failure`
6. `infrastructure_configuration_failure`
7. `api_rate_limit_failure` (`api_dependency_failure`)
8. `data_quality_source_failure`
9. `application_framework_failure`

### How to Add a New Failure Class
Create a pure diagnosis function in `backend/playbooks/` accepting declared context keys (e.g., `evidence`, `detection`, `refs_for`), then call `register_playbook(name, diagnose, arguments)` in `registry.py`—no changes to the LangGraph graph or other agents are needed. Unseen classes safely fall back to generic investigation and conservative `insufficient_evidence` reporting.

## 4. Safety, Security & Human Approval Boundaries
- **Read-Only Enforcement**: All tools in `backend/tools/` only read/inspect supplied data, local JSON configs, or `git log` (`shell=False`, 10s timeout).
- **Sensitive Data Protection (`backend/services/safety.py`)**: `mask_sensitive_data()` redacts API keys, Bearer tokens, secret/password fields, and emails before external LLM calls and in all outputs.
- **Untrusted Data Handling**: `detect_untrusted_instructions()` flags prompt-injection attempts inside logs/payloads and treats all incident text strictly as data.
- **Hard Human Gate**: Every package starts at `approval_status = "pending"` with `remediation.applied = false`. Human decisions are recorded for auditability and never trigger automated execution.

## 5. Technology Stack & Known Limitations
- **Stack**: Python, FastAPI, LangGraph, LangChain, Pydantic, Google Gemini (`langchain-google-genai`), OpenRouter fallback (`langchain-openrouter`), React, Vite, Tailwind CSS.
- **Known Limitations**:
  - Metrics supplied without baselines or thresholds are retained as context rather than confirmed anomalies.
  - Structural validation verifies evidence-reference integrity rather than semantic causation.
  - Approval packages and reasoning traces are persisted locally under `outputs/` (single-instance demo storage).
