# TraceGate — Usage Declaration (Level 1 & Level 2)

## 1. AI Model Providers & Models
- **Primary Provider**: Google Gemini API (`langchain-google-genai` / `ChatGoogleGenerativeAI`)
  - **Model**: `gemini-3.5-flash-lite` (configurable via `GEMINI_MODEL` in `.env`)
  - **Observed Live Run Performance**: **26 seconds total** across all 3 core scenarios (`DEMO-001`, `TEST-002`, `TEST-003`), including the bounded loop-back on `TEST-002`.
- **Fallback Provider**: OpenRouter (`langchain-openrouter` / `ChatOpenRouter`)
  - **Model**: `openrouter/free` (configurable via `OPENROUTER_MODEL` in `.env`, used when `LLM_PROVIDER=openrouter` or when `GOOGLE_API_KEY` is absent)
  - **Observed Live Run Performance**: 3m 9s total across all 3 core scenarios.
- **Structured Output**: Enforced via LangChain `PydanticOutputParser` (`backend/models/llm_rca.py`).

## 2. External APIs & Services
- **Google Gemini API / OpenRouter API**: Used exclusively by `backend/agents/llm_rca_agent.py` for structured root-cause reasoning. All payloads are redacted by `mask_sensitive_data()` before leaving the local environment.
- **No external production write APIs**: All incident bundles are supplied locally via JSON (`POST /analyze`, UI dropzone, or test scripts).

## 3. Frameworks & Libraries
- **Backend**: `fastapi`, `uvicorn`, `langgraph`, `langchain-core`, `langchain-google-genai`, `langchain-openrouter`, `pydantic`, `python-dotenv`
- **Frontend**: `react` (`^18.3.1`), `react-dom` (`^18.3.1`), `vite` (`^5.4.11`), `tailwindcss` (`^4.3.5`), `@tailwindcss/vite` (`^4.3.5`)

## 4. Investigation Tools Used (All Read-Only)
- `search_logs` (`backend/tools/log_search.py`): Filters supplied log lines for failure indicators.
- `inspect_schema` (`backend/tools/schema_inspector.py`): Computes added/removed columns between `schema_before` and `schema_after`.
- `inspect_git_changes` (`backend/tools/git_inspector.py`): Runs read-only `git log` (`shell=False`, 10s timeout) when `repo_path` is provided.
- `inspect_config` (`backend/tools/config_inspector.py`): Reads JSON config keys (without exposing secret values) when `config_path` is provided.
- `trace_dependencies` (`backend/tools/dependency_tracer.py`): Traces upstream and downstream blast-radius dependencies from `dependency_map`.

## 5. Per-Incident Traceability & Environment
- **OS / Runtime**: Windows (Python 3.13 virtual environment `.venv`, Node.js / npm for Vite frontend).
- **Per-Run Trace Logging**: Every run records active `model_metadata` (`provider`, `model`), `tools_executed`, `timeline`, `loops`, `security_flags`, `remediation_recommendation` (`applied: false`), and `human_approval_gate` decisions in `outputs/reasoning_traces/<ID>_reasoning_trace.json`.
- **Wall-Clock Budget**: Typical single-incident analysis completes in ~5–12 seconds on Gemini (`gemini-3.5-flash-lite`), well within the 15-minute budget.
