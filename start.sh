#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

echo "=== TraceGate One-Command Setup & Launcher ==="

if [ ! -d ".venv" ]; then
  echo "[1/3] Creating Python virtual environment (.venv)..."
  python3 -m venv .venv
fi
echo "[1/3] Installing/verifying Python dependencies..."
.venv/bin/pip install --quiet -r requirements.txt

if [ ! -d "frontend/node_modules" ]; then
  echo "[2/3] Installing frontend dependencies (npm install)..."
  (cd frontend && npm install)
else
  echo "[2/3] Frontend dependencies already installed."
fi

if [ ! -f ".env" ]; then
  echo "WARNING: .env not found. Create .env with GOOGLE_API_KEY (or OPENROUTER_API_KEY) for live LLM RCA."
fi

echo "[3/3] Starting FastAPI backend (http://127.0.0.1:8000) and Vite frontend (http://localhost:5173)..."
.venv/bin/uvicorn backend.main:app --reload --port 8000 &
BACK_PID=$!
(cd frontend && npm run dev) &
FRONT_PID=$!

trap "kill $BACK_PID $FRONT_PID 2>/dev/null || true" EXIT INT TERM
wait
