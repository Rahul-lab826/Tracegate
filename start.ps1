# TraceGate — One-Command Setup & Start (Windows PowerShell)
$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

Write-Host "=== TraceGate One-Command Setup & Launcher ===" -ForegroundColor Cyan

# 1. Python virtual environment & dependencies
if (-not (Test-Path ".venv\Scripts\python.exe")) {
    Write-Host "[1/3] Creating Python virtual environment (.venv)..." -ForegroundColor Yellow
    python -m venv .venv
}
Write-Host "[1/3] Installing/verifying Python dependencies..." -ForegroundColor Yellow
& ".venv\Scripts\pip.exe" install --quiet -r requirements.txt

# 2. Frontend dependencies
if (-not (Test-Path "frontend\node_modules")) {
    Write-Host "[2/3] Installing frontend dependencies (npm install)..." -ForegroundColor Yellow
    Push-Location frontend
    npm install
    Pop-Location
} else {
    Write-Host "[2/3] Frontend dependencies already installed." -ForegroundColor Green
}

# 3. Warn if .env is missing
if (-not (Test-Path ".env")) {
    Write-Host "WARNING: .env not found. Create .env with GOOGLE_API_KEY (or OPENROUTER_API_KEY) for live LLM RCA." -ForegroundColor Yellow
}

# 4. Launch Backend & Frontend in separate PowerShell windows
Write-Host "[3/3] Starting FastAPI backend (http://127.0.0.1:8000) and Vite frontend (http://localhost:5173)..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$Root'; .\.venv\Scripts\uvicorn.exe backend.main:app --reload --port 8000"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$Root\frontend'; npm run dev"

Write-Host ""
Write-Host "TraceGate is starting!" -ForegroundColor Cyan
Write-Host "  Backend API : http://127.0.0.1:8000/docs"
Write-Host "  Frontend UI : http://localhost:5173"
