# EcoTrack One-Click Startup Script
# Starts MongoDB (Docker), FastAPI Backend, React Frontend, and opens the Dashboard.

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

Write-Host "1. Starting MongoDB (ecotrack-mongo)..." -ForegroundColor Cyan
$exists = docker ps -a --filter "name=ecotrack-mongo" --format "{{.Names}}"
if ($exists -eq "ecotrack-mongo") {
    docker start ecotrack-mongo | Out-Null
} else {
    docker run -d --name ecotrack-mongo -p 27017:27017 -v ecotrack_mongo_data:/data/db mongo:7 | Out-Null
}
Start-Sleep -Seconds 2

Write-Host "2. Starting FastAPI Backend on http://localhost:8000..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$Root'; .\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --port 8000"

Write-Host "3. Starting React Frontend on http://localhost:5173..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$Root\frontend'; npm.cmd run dev"

Start-Sleep -Seconds 3
Write-Host "4. Opening EcoTrack Dashboard..." -ForegroundColor Green
Start-Process "http://localhost:5173"
