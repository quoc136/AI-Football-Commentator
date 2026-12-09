# AI Football Commentator (AIFC)
# Copyright (c) 2026 Quốc Nguyễn
# SPDX-License-Identifier: GPL-3.0-or-later
param([Parameter(Mandatory=$true)][string]$ArchiveDirectory)
$ErrorActionPreference = 'Stop'
$Root = [IO.Path]::GetFullPath($PSScriptRoot).TrimEnd('\')
$Destination = [IO.Path]::GetFullPath($ArchiveDirectory).TrimEnd('\')
if ($Destination -eq $Root -or $Destination.StartsWith($Root + '\', [StringComparison]::OrdinalIgnoreCase)) { throw 'Choose an archive directory outside the repository.' }
$Names = @('test_gemini_audio.py','test_gemini_connection.py','test_gemini_live.py','test_gemini_live_v3.py','test_gemini_live_v31.py','test_gemini_live_v32.py','test_gemini_live_v33.py','benchmark_tc33_cloud_a.py','benchmark_tc33_cloud_a_v2.py')
New-Item -ItemType Directory -Force -Path $Destination | Out-Null
foreach ($Name in $Names) {
    $Source = Join-Path (Join-Path $Root 'backend') $Name
    $Target = Join-Path $Destination $Name
    if (Test-Path -LiteralPath $Source -PathType Leaf) {
        if (Test-Path -LiteralPath $Target) { throw "Archive already contains $Name; refusing overwrite." }
        Move-Item -LiteralPath $Source -Destination $Target
        Write-Host "Archived $Name"
    }
}
Write-Host 'Review git status. Historical commits are unchanged.'
