# AI Football Commentator (AIFC)
# Copyright (c) 2026 Quốc Nguyễn
# SPDX-License-Identifier: GPL-3.0-or-later
param([string]$PythonCommand = 'python', [switch]$Development)
$ErrorActionPreference = 'Stop'
$Backend = Join-Path $PSScriptRoot 'backend'
$Python = Join-Path $Backend '.venv\Scripts\python.exe'
& $PythonCommand -c "import sys; assert sys.version_info >= (3,11), 'Python 3.11+ required'"
if ($LASTEXITCODE -ne 0) { throw 'Install Python 3.11+ and ensure it is on PATH.' }
if (-not (Test-Path -LiteralPath $Python)) {
    & $PythonCommand -m venv (Join-Path $Backend '.venv')
    if ($LASTEXITCODE -ne 0) { throw 'Virtual environment creation failed.' }
}
function Invoke-Python {
    & $Python @args
    if ($LASTEXITCODE -ne 0) { throw "Python failed (exit $LASTEXITCODE)." }
}
Invoke-Python -c "import sys; assert sys.version_info >= (3,11)"
Push-Location $Backend
try {
    Invoke-Python -m pip install -r requirements.txt
    if ($Development) { Invoke-Python -m pip install -r requirements-dev.txt }
    Invoke-Python -m pip check
    foreach ($Dir in @('runtime','backend/data')) {
        New-Item -ItemType Directory -Force -Path (Join-Path $PSScriptRoot $Dir) | Out-Null
    }
    Invoke-Python -m app.demo
} finally { Pop-Location }
Write-Host 'AIFC offline setup complete. Live game setup is separate.'
