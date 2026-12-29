# TraceGate — One-Command Setup, Launch & Auto-Open Dashboard (Windows PowerShell)
$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

Write-Host "=== TraceGate Launcher ===" -ForegroundColor Cyan

# 1. Python virtual environment & dependencies
if (-not (Test-Path ".venv\Scripts\python.exe")) {
    Write-Host "[1/3] Creating Python virtual environment (.venv)..." -ForegroundColor Yellow
    python -m venv .venv
}
Write-Host "[1/3] Verifying Python dependencies..." -ForegroundColor Yellow
& ".venv\Scripts\pip.exe" install --quiet -r requirements.txt

# 2. Frontend dependencies
if (-not (Test-Path "frontend\node_modules")) {
    Write-Host "[2/3] Installing frontend dependencies (npm install)..." -ForegroundColor Yellow
    Push-Location frontend
    npm install
    Pop-Location
} else {
    Write-Host "[2/3] Frontend dependencies ready." -ForegroundColor Green
}

if (-not (Test-Path ".env")) {
    Write-Host "WARNING: .env not found. Create .env with GOOGLE_API_KEY (or OPENROUTER_API_KEY) for live LLM RCA." -ForegroundColor Yellow
}

# 3. Start Backend & Frontend hidden in background (no extra popup windows)
Write-Host "[3/3] Starting TraceGate backend & frontend..." -ForegroundColor Green
$Backend = Start-Process -FilePath "$Root\.venv\Scripts\uvicorn.exe" `
    -ArgumentList "backend.main:app", "--port", "8000" `
    -WorkingDirectory $Root `
    -WindowStyle Hidden `
    -PassThru

$Frontend = Start-Process -FilePath "cmd.exe" `
    -ArgumentList "/c", "npm run dev -- --port 5173" `
    -WorkingDirectory "$Root\frontend" `
    -WindowStyle Hidden `
    -PassThru

try {
    # Wait briefly until frontend responds (max ~15s)
    $Url = "http://localhost:5173"
    for ($i = 0; $i -lt 30; $i++) {
        try {
            Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 1 | Out-Null
            break
        } catch {
            Start-Sleep -Milliseconds 500
        }
    }

    # Open the web dashboard in default browser
    Start-Process $Url

    Write-Host ""
    Write-Host "TraceGate is running!" -ForegroundColor Green
    Write-Host "  Dashboard : $Url" -ForegroundColor Cyan
    Write-Host "  API Docs  : http://127.0.0.1:8000/docs"
    Write-Host ""
    Write-Host "Press Ctrl+C to stop both servers." -ForegroundColor Yellow

    while (-not $Backend.HasExited -and -not $Frontend.HasExited) {
        Start-Sleep -Seconds 1
    }
} finally {
    Write-Host "Stopping TraceGate servers..." -ForegroundColor Yellow
    if ($Backend -and -not $Backend.HasExited) { Stop-Process -Id $Backend.Id -Force -ErrorAction SilentlyContinue }
    if ($Frontend -and -not $Frontend.HasExited) { Stop-Process -Id $Frontend.Id -Force -ErrorAction SilentlyContinue }
    # Clean up any child node process spawned by cmd /c npm run dev
    Get-NetTCPConnection -LocalPort 5173 -State Listen -ErrorAction SilentlyContinue |
        ForEach-Object { Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue }
}
