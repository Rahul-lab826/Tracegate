#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

echo "=== TraceGate Launcher ==="

if [ ! -d ".venv" ]; then
  echo "[1/3] Creating Python virtual environment (.venv)..."
  python3 -m venv .venv
fi
echo "[1/3] Verifying Python dependencies..."
.venv/bin/pip install --quiet -r requirements.txt

if [ ! -d "frontend/node_modules" ]; then
  echo "[2/3] Installing frontend dependencies (npm install)..."
  (cd frontend && npm install)
else
  echo "[2/3] Frontend dependencies ready."
fi

if [ ! -f ".env" ]; then
  echo "WARNING: .env not found. Create .env with GOOGLE_API_KEY (or OPENROUTER_API_KEY) for live LLM RCA."
fi

echo "[3/3] Starting TraceGate backend & frontend..."
.venv/bin/uvicorn backend.main:app --port 8000 >/tmp/tracegate_backend.log 2>&1 &
BACK_PID=$!
(cd frontend && npm run dev -- --port 5173) >/tmp/tracegate_frontend.log 2>&1 &
FRONT_PID=$!

cleanup() {
  echo "Stopping TraceGate servers..."
  kill "$BACK_PID" "$FRONT_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

URL="http://localhost:5173"
for _ in $(seq 1 30); do
  if curl -fsS "$URL" >/dev/null 2>&1; then
    break
  fi
  sleep 0.5
done

if command -v xdg-open >/dev/null 2>&1; then
  xdg-open "$URL" >/dev/null 2>&1 || true
elif command -v open >/dev/null 2>&1; then
  open "$URL" >/dev/null 2>&1 || true
fi

echo ""
echo "TraceGate is running!"
echo "  Dashboard : $URL"
echo "  API Docs  : http://127.0.0.1:8000/docs"
echo "Press Ctrl+C to stop both servers."
wait
