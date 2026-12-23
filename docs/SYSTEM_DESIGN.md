# TraceGate — Level 1 System Design Document

## 1. Problem Statement & Proposed Solution
Modern data platforms chain together pipelines, ingestion jobs, cloud services, and application code. When a downstream alert fires, on-call engineers spend most of their time manually correlating logs, schema diffs, recent commits, configurations, and dependencies to find the root cause.

**TraceGate** automates Level 1 (*Observe → Detect → Diagnose*) as an evidence-backed, read-only advisor. It ingests an incident bundle, filters false alarms, investigates multi-source evidence, reconciles LLM reasoning with deterministic playbooks, validates every evidence reference, and produces a structured approval package and reasoning trace for a human engineer.

## 2. System Architecture & LangGraph Workflow
The backend is orchestrated via `StateGraph` in `backend/workflow/graph.py`:

1. **Detection (`detection_agent.py`)**: Filters benign/false-alarm signals, scores failure classes across 9 categories, determines severity (considering hints, SLA/downstream impact, and log indicators), groups related alerts, and identifies the first affected component.
2. **Investigation (`investigation_agent.py`)**: Executes read-only tools (`search_logs`, `inspect_schema`, `inspect_git_changes`, `inspect_config`, `trace_dependencies`), assigns unique IDs (`E001`, `E002`, ...), builds a chronological incident timeline, correlates corroborating evidence, and records missing evidence.
3. **Hypothesis Evaluation (`hypothesis_agent.py`)**: Generates candidate hypotheses and maps supporting/contradicting evidence without treating term overlap as proof of causation.
4. **Hybrid RCA (`llm_rca_agent.py`, `playbooks/`, `rca_decision_agent.py`)**: Runs both LLM-based structured RCA (via OpenRouter + Pydantic) and deterministic playbooks (`schema_failure`, `api_rate_limit_failure`, `pipeline_failure`). `select_rca_result()` promotes supported playbooks when the LLM is uncertain, flags `conflicting_diagnoses`, rejects unknown evidence refs, and normalizes confidence. If the LLM fails, the workflow falls back to deterministic RCA and records the error category.
5. **Validation & Loop-Back (`evidence_validator.py`, `graph.py`)**: Checks structural consistency, evidence ID validity, and hypothesis/correlation references. If `insufficient_evidence` is returned on a confirmed incident with missing evidence, the graph records a bounded loop-back (`record_loop`) to re-run investigation before proceeding to reporting.
6. **Report Generation (`report_generator.py`)**: Emits the Approval Package JSON, Markdown Incident Report, and Reasoning Trace JSON under `outputs/`.

## 3. Framework-Driven Extensibility (9 Failure Classes)
`backend/playbooks/registry.py` decouples diagnosis rules from the workflow. New failure classes can be added by registering a pure diagnosis function with its required context keys—without modifying the LangGraph orchestrator or other agents. Unseen or unsupported classes safely route through generic investigation + LLM/conservative `insufficient_evidence` fallback.

## 4. Safety, Security & Human Approval Boundaries
- **Read-Only Enforcement**: All tools in `backend/tools/` only read/inspect supplied data, local JSON configs, or `git log` (`shell=False`). No remediation, restart, or write operations exist.
- **Sensitive Data Protection (`backend/services/safety.py`)**: `mask_sensitive_data()` masks API keys, Bearer tokens, secret/password assignments, and emails before external LLM calls and in all generated outputs.
- **Untrusted Data Handling**: `detect_untrusted_instructions()` flags prompt-injection attempts in logs/payloads and treats all incident text strictly as data.
- **Human Gate**: Every package enforces `human_approval_required = true` and `approval_status = "pending"`.

## 5. Technology Stack & Known Limitations
- **Stack**: Python, FastAPI, LangGraph, LangChain, Pydantic, OpenRouter API, React, Vite, Tailwind CSS.
- **Known Limitations**:
  - Dedicated deterministic playbooks currently cover 3 of the 9 failure classes (`schema_failure`, `api_rate_limit_failure`, `pipeline_failure`); the remaining 6 rely on generic investigation and LLM/conservative fallback.
  - Metrics without supplied baselines/thresholds are preserved as context rather than confirmed anomalies.
  - Structural validation verifies reference integrity, not semantic causation.
