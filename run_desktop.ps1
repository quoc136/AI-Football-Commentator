# SPDX-License-Identifier: GPL-3.0-or-later
$ErrorActionPreference = 'Stop'
$Python = Join-Path $PSScriptRoot 'backend\.venv\Scripts\python.exe'
if (-not (Test-Path $Python)) { throw 'Run setup.ps1 first.' }
Push-Location $PSScriptRoot
try {
    & $Python -m desktop.main
    if ($LASTEXITCODE -ne 0) { throw 'Desktop failed. Install backend/requirements-desktop.txt first.' }
} finally { Pop-Location }
