# AI Football Commentator (AIFC)
# Copyright (c) 2026 Quốc Nguyễn
# SPDX-License-Identifier: GPL-3.0-or-later
$ErrorActionPreference = 'Stop'
$Backend = Join-Path $PSScriptRoot 'backend'
$Python = Join-Path $Backend '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $Python -PathType Leaf)) { throw 'Run setup.ps1 first.' }
function Invoke-Python {
    & $Python @args
    if ($LASTEXITCODE -ne 0) { throw "Python failed (exit $LASTEXITCODE)." }
}
Push-Location $Backend
try {
    Invoke-Python --version
    Invoke-Python -m pip check
    Invoke-Python -m app.environment_check
} finally { Pop-Location }
