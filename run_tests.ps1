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
    Invoke-Python -m pytest -q tests/test_demo_v378.py tests/test_match_context_engine.py tests/test_provider_v377.py tests/test_native_audio_tc34.py tests/test_local_data_v378.py
} finally { Pop-Location }
