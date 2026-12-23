# TraceGate — Usage Declaration (Level 1)

## 1. AI Model Provider & Models
- **Provider**: OpenRouter (`https://openrouter.ai`)
- **Client**: `langchain-openrouter` (`ChatOpenRouter`)
- **Model**: Configurable via `OPENROUTER_MODEL` in `.env` (default: `openrouter/free`; supports Gemini / OpenRouter-routed models)
- **Structured Output**: Enforced via LangChain `PydanticOutputParser` (`backend/models/llm_rca.py`)

## 2. External APIs & Services
- **OpenRouter Chat Completions API**: Used exclusively by `backend/agents/llm_rca_agent.py` for structured root cause analysis. All payloads are passed through `mask_sensitive_data()` prior to invocation.
- **No external production cloud/database writes**: All incident bundles are supplied locally via JSON (`POST /analyze` or test scripts).

## 3. Frameworks & Libraries
- **Backend**: `fastapi`, `uvicorn`, `langgraph`, `langchain-core`, `langchain-openrouter`, `pydantic`, `python-dotenv`
- **Frontend**: `react` (`^18.3.1`), `react-dom` (`^18.3.1`), `vite` (`^5.4.11`), `tailwindcss` (`^4.3.5`), `@tailwindcss/vite` (`^4.3.5`)

## 4. Investigation Tools Used (All Read-Only)
- `search_logs` (`backend/tools/log_search.py`): Filters supplied log lines for failure indicators.
- `inspect_schema` (`backend/tools/schema_inspector.py`): Computes added/removed columns between `schema_before` and `schema_after`.
- `inspect_git_changes` (`backend/tools/git_inspector.py`): Runs read-only `git log` (`shell=False`, 10s timeout) when `repo_path` is provided.
- `inspect_config` (`backend/tools/config_inspector.py`): Reads JSON config keys (without exposing secret values) when `config_path` is provided.
- `trace_dependencies` (`backend/tools/dependency_tracer.py`): Traces upstream and downstream dependencies from `dependency_map`.

## 5. Development & Testing Environment
- **OS**: Windows (Python 3.13 virtual environment `.venv`, Node.js / npm for Vite frontend)
- **Per-Incident Traceability**: Every run records `model_metadata`, `tools_executed`, `loops`, `security_flags`, and stage outcomes in `outputs/reasoning_traces/<ID>_reasoning_trace.json`.
