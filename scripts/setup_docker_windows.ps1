# Automated Windows Setup for Novus ProjectBill Docker Stack
# Run this script in PowerShell AS ADMINISTRATOR.
$ErrorActionPreference = "Stop"

$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $isAdmin) {
    Write-Error "Please right-click PowerShell -> 'Run as administrator' and re-run this script."
    exit 1
}

Write-Host "[1/4] Checking / installing WSL 2..." -ForegroundColor Cyan
$wslReady = $false
try {
    wsl --status | Out-Null
    if ($LASTEXITCODE -eq 0) { $wslReady = $true }
} catch {}

if (-not $wslReady) {
    wsl --install --no-distribution
    Write-Host "WSL 2 installed. Please RESTART your laptop, then re-run this script to finish Docker Desktop and start ProjectBill." -ForegroundColor Yellow
    exit 0
}

Write-Host "[2/4] Checking / installing Docker Desktop..." -ForegroundColor Cyan
$dockerExe = "C:\Program Files\Docker\Docker\resources\bin\docker.exe"
if (-not (Test-Path $dockerExe)) {
    winget install --id Docker.DockerDesktop --accept-package-agreements --accept-source-agreements
}

if (-not (Get-Process "Docker Desktop" -ErrorAction SilentlyContinue)) {
    Write-Host "Launching Docker Desktop..." -ForegroundColor Cyan
    Start-Process "C:\Program Files\Docker\Docker\Docker Desktop.exe"
}

Write-Host "Waiting for Docker engine to be ready (up to 180s)..." -ForegroundColor Cyan
Write-Host "Note: If Docker Desktop shows a License/Terms popup, please click 'Accept' so the engine starts." -ForegroundColor Yellow
$ready = $false
$prevPref = $ErrorActionPreference
$ErrorActionPreference = "Continue"
for ($i = 0; $i -lt 36; $i++) {
    & $dockerExe info 2>$null | Out-Null
    if ($LASTEXITCODE -eq 0) { $ready = $true; break }
    Write-Host "." -NoNewline
    Start-Sleep -Seconds 5
}
Write-Host ""
$ErrorActionPreference = $prevPref
if (-not $ready) {
    Write-Error "Docker Desktop is still starting. Once its status shows 'Running', re-run this script."
    exit 1
}

Write-Host "[3/4] Starting PostgreSQL 16, Dual Redis 7, FastAPI & pg-backup..." -ForegroundColor Cyan
Set-Location "c:\Users\User\Documents\Antigravity\Novus\ProjectBill"
& $dockerExe compose up -d --build

Write-Host "[4/4] Creating initial manual PostgreSQL backup..." -ForegroundColor Cyan
Start-Sleep -Seconds 5
.\scripts\backup_db.ps1

Write-Host "`nAll done! Open http://localhost:8000 (API docs: http://localhost:8000/docs)" -ForegroundColor Green
