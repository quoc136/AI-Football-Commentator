# SPDX-License-Identifier: GPL-3.0-or-later
param([switch]$InstallDependencies)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$python = Join-Path $PSScriptRoot 'backend\.venv\Scripts\python.exe'
if (!(Test-Path $python)) { throw 'Missing backend virtual environment.' }
function Assert-Exit { if ($LASTEXITCODE -ne 0) { throw "Command failed: $LASTEXITCODE" } }
if ($InstallDependencies) { & $python -m pip install -r backend/requirements-build.txt; Assert-Exit }
& $python -c 'import PyInstaller, PySide6, psutil, sounddevice; from google import genai'; Assert-Exit
& $python -m pytest -q tests; Assert-Exit
& $python -m PyInstaller --noconfirm --clean AIFC.spec; Assert-Exit
$release = Join-Path $PSScriptRoot 'dist\AIFC'
foreach ($file in @('LICENSE','THIRD_PARTY_NOTICES.md')) { Copy-Item $file $release -Force }
Copy-Item docs/RELEASE.md $release -Force
Copy-Item docs/README.txt (Join-Path $release 'README.txt') -Force
foreach ($dir in @('backend/data','pesdb/decoded','runtime')) { New-Item -ItemType Directory -Path (Join-Path $release $dir) -Force | Out-Null }
# Include game database
Copy-Item "$PSScriptRoot\pesdb\decoded\*" `
    (Join-Path $release 'pesdb\decoded') -Recurse -Force

# Include player profiles
Copy-Item "$PSScriptRoot\backend\data\player_profiles.json" `
    (Join-Path $release 'backend\data\player_profiles.json') -Force
$exe = Join-Path $release 'AIFC.exe'
$demo = & $exe --offline-task app.demo; Assert-Exit
$result = ($demo -join "`n") | ConvertFrom-Json
if (!$result.synthetic) { throw 'Frozen demo smoke test failed' }
$envReport = & $exe --offline-task app.environment_check; Assert-Exit
$null = ($envReport -join "`n") | ConvertFrom-Json
& $python -m pip freeze | Set-Content (Join-Path $release 'BUILD_DEPENDENCIES.txt') -Encoding UTF8
$zip = Join-Path $PSScriptRoot 'dist\AIFC-V381-Beta.zip'
Compress-Archive -Path $release -DestinationPath $zip -Force
Write-Host "Beta built: $zip"
