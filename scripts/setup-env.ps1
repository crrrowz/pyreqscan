#!/usr/bin/env pwsh
<#
.SYNOPSIS
    PyReqScan quick setup — creates venv, generates requirements.txt, installs, and activates.

.DESCRIPTION
    Run this script from your project root:
        .\setup-env.ps1
        .\setup-env.ps1 -Path .\my-project

.PARAMETER Path
    Project directory to scan (default: current directory).

.PARAMETER EnvName
    Virtual environment name (default: .venv).
#>

param(
    [string]$Path = ".",
    [string]$EnvName = ".venv"
)

$ErrorActionPreference = "Stop"
$ProjectDir = Resolve-Path $Path
$EnvDir = Join-Path $ProjectDir $EnvName

Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Cyan
Write-Host "  📦 PyReqScan — Full Environment Setup" -ForegroundColor White
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Cyan
Write-Host ""

# Step 1: Create venv
if (Test-Path (Join-Path $EnvDir "Scripts\python.exe")) {
    Write-Host "  ℹ  venv already exists at $EnvDir" -ForegroundColor Yellow
} else {
    Write-Host "  🐍 Creating virtual environment..." -ForegroundColor Cyan
    python -m venv $EnvDir
    Write-Host "  ✓  Created $EnvDir" -ForegroundColor Green
}

# Step 2: Activate (runs in THIS shell)
Write-Host "  ⚡ Activating virtual environment..." -ForegroundColor Cyan
& "$EnvDir\Scripts\Activate.ps1"
Write-Host "  ✓  Activated!" -ForegroundColor Green

# Step 3: Run pyreqscan
Write-Host "  📦 Scanning & generating requirements.txt..." -ForegroundColor Cyan
pyreqscan $ProjectDir --install --no-backup
Write-Host ""
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Cyan
Write-Host "  ✅ Done! Your environment is ready." -ForegroundColor Green
Write-Host "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━" -ForegroundColor Cyan
Write-Host ""
