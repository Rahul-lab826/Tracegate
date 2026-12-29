# TraceGate — Self-Healing Platform (Level 1 & Level 2)

**SHAASTRA 2027 Hackathon | Outcome 01 (Observe → Detect → Diagnose) & Outcome 02 (Recommend → Human Approval Gate)**

TraceGate is a read-only, agentic incident intelligence platform built with FastAPI, LangGraph, Google Gemini (with OpenRouter fallback), and React. Given an incident bundle, it detects real failures vs. false alarms, investigates multi-source evidence, runs hybrid RCA across all 9 failure classes, validates citations, proposes minimal **non-applied** remediations, and stops at an interactive human approval gate.

## Workflow Architecture
`Incident Input` → `FastAPI` (`POST /analyze`) → `LangGraph` (`detection` → `investigation` → `hypothesis` → `rca` [LLM + 9-Class Playbook Registry + Reconciliation] → `validation` → [bounded `record_loop`] → `remediation` [`proposed_not_applied`] → `report`) → **Interactive Human Approval Gate** (`POST /incidents/{id}/decision`)

## One-Command Setup & Run

**Windows:**
```powershell
.\start.bat
```
*(Or via PowerShell directly: `powershell -ExecutionPolicy Bypass -File .\start.ps1`)*

**macOS / Linux:**
```bash
chmod +x start.sh && ./start.sh
```
This single command creates `.venv` (if missing), installs Python & frontend dependencies, starts both the FastAPI backend (`http://127.0.0.1:8000`) and React frontend (`http://localhost:5173`) silently in the same terminal, and **automatically opens the dashboard in your browser**. Press `Ctrl+C` to stop both servers.

---

## Manual Setup & Run (Windows PowerShell)

### 1. Environment Variables
Create a `.env` file in the project root:
```env
GOOGLE_API_KEY=<your-gemini-api-key>
GEMINI_MODEL=gemini-3.5-flash-lite
# Optional fallback:
OPENROUTER_API_KEY=<your-openrouter-api-key>
OPENROUTER_MODEL=openrouter/free
```

### 2. Backend
```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn backend.main:app --reload
```
- Health check: `GET http://127.0.0.1:8000/`
- Analyze incident: `POST http://127.0.0.1:8000/analyze`
- Human gate decision: `POST http://127.0.0.1:8000/incidents/{incident_id}/decision` (`approved`, `rejected`, or `more_investigation`)
- Swagger UI: `http://127.0.0.1:8000/docs`

### 3. Frontend
```powershell
cd frontend
npm install
npm run dev
```
Open the Vite URL shown in the terminal (proxies `/api/*` to `http://127.0.0.1:8000`).

### 4. Run Tests
```powershell
$env:PYTHONPATH="."
.venv\Scripts\python.exe tests\test_level2_remediation.py
.venv\Scripts\python.exe tests\test_level1_requirements.py
.venv\Scripts\python.exe tests\test_fallback_handling.py
.venv\Scripts\python.exe tests\test_rca_decision.py
.venv\Scripts\python.exe tests\test_hypothesis_validation.py
.venv\Scripts\python.exe tests\test_hypothesis_support.py
.venv\Scripts\python.exe tests\test_investigation_tools.py

# Live end-to-end LLM workflow test (uses GOOGLE_API_KEY / OpenRouter fallback)
.venv\Scripts\python.exe tests\test_langgraph_workflow.py
```

## Outputs Per Incident
- `outputs/approval_packages/<ID>_approval_package.json` (structured JSON with diagnosis, remediation, and approval status)
- `outputs/approval_packages/<ID>_incident_report.md` (human-readable Markdown report)
- `outputs/reasoning_traces/<ID>_reasoning_trace.json` (stage-by-stage audit trail including tools, loops, model metadata, and human decision)

## Documentation
- [System Design Document](docs/SYSTEM_DESIGN.md)
- [Usage Declaration](docs/USAGE_DECLARATION.md)

## Safety Boundary
All investigation tools are strictly read-only. Secrets/emails are masked before external LLM calls and in all generated outputs, prompt-injection patterns are flagged as untrusted data, and every remediation is explicitly labelled `proposed_not_applied` (`applied: false`). No automated changes are ever executed.
