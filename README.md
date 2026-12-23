# TraceGate — Level 1 Self-Healing Platform

**SHAASTRA 2027 Hackathon | Level 1: Observe, Detect, and Diagnose (RCA)**

TraceGate is a read-only, agentic incident investigation platform built with FastAPI, LangGraph, and React. Given an incident bundle, it detects whether a real incident occurred, gathers and correlates multi-source evidence, evaluates hypotheses, runs hybrid RCA (LLM + deterministic playbooks), validates evidence grounding, and outputs a human-reviewable approval package and reasoning trace.

## Architecture
`Incident Input` → `FastAPI (/analyze)` → `LangGraph` (`detection` → `investigation` → `hypothesis` → `rca` [LLM + Playbook Registry + Decision Reconciliation] → `validation` → [optional recorded loop-back] → `report_generator`) → `Human Engineer Review`

## Quick Setup & Run (Windows PowerShell)

### 1. Backend
```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn backend.main:app --reload
```
- Health check: `GET http://127.0.0.1:8000/`
- Analyze endpoint: `POST http://127.0.0.1:8000/analyze` (Swagger UI at `http://127.0.0.1:8000/docs`)

### 2. Frontend
```powershell
cd frontend
npm install
npm run dev
```
Open the Vite URL shown in the terminal (proxies `/api/*` to `http://127.0.0.1:8000`).

### 3. Run Offline Regression Tests
```powershell
$env:PYTHONPATH="."
.venv\Scripts\python.exe tests\test_fallback_handling.py
.venv\Scripts\python.exe tests\test_level1_requirements.py
.venv\Scripts\python.exe tests\test_rca_decision.py
.venv\Scripts\python.exe tests\test_hypothesis_validation.py
.venv\Scripts\python.exe tests\test_hypothesis_support.py
.venv\Scripts\python.exe tests\test_investigation_tools.py
```

## Outputs
Each analysis writes three artifacts under `outputs/`:
- `outputs/approval_packages/<ID>_approval_package.json`
- `outputs/approval_packages/<ID>_incident_report.md`
- `outputs/reasoning_traces/<ID>_reasoning_trace.json`

## Safety Boundary
All investigation tools are strictly read-only. Sensitive secrets/emails are masked before external LLM calls and in generated packages, prompt-injection patterns are flagged as untrusted data, and every package ends at `human_approval_required = true` (`approval_status = "pending"`).
