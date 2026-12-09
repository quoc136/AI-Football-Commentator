
$ErrorActionPreference = "Stop"

$base = "http://127.0.0.1:8000"

$script:passed = 0
$script:failed = 0

function Assert-Equal {
    param(
        [string]$Name,
        $Actual,
        $Expected
    )

    if ($Actual -eq $Expected) {
        Write-Host "[PASS] $Name" -ForegroundColor Green
        $script:passed++
    }
    else {
        Write-Host "[FAIL] $Name" -ForegroundColor Red
        Write-Host "  Expected: $Expected"
        Write-Host "  Actual:   $Actual"
        $script:failed++
    }
}

function Send-Observation {
    param($Body)

    Invoke-RestMethod `
        -Uri "$base/api/v1/lifecycle/observation" `
        -Method Post `
        -ContentType "application/json" `
        -Body ($Body | ConvertTo-Json -Depth 10)
}

function New-Match {
    param([string]$MatchId)

    Send-Observation @{
        match_id = $MatchId
        sequence = 1
        kind = "SET_TEAMS"
        home_team_id = 100
        away_team_id = 101
    }
}

function Get-Context {
    param([string]$MatchId)

    $response = Invoke-RestMethod `
        -Uri "$base/api/v1/match/$MatchId/context" `
        -Method Get

    return $response.data
}

Write-Host ""
Write-Host "=========================================="
Write-Host "STADIUM REST API INTEGRATION TEST"
Write-Host "=========================================="

# ==========================================
# CASE 1: Stadium Server
# ==========================================

Write-Host ""
Write-Host "CASE 1: Stadium Server"

$match1 = "stadium_" + [guid]::NewGuid().ToString("N")

New-Match $match1 | Out-Null

$result = Send-Observation @{
    match_id = $match1
    sequence = 2
    kind = "MATCH_CONDITIONS"
    conditions = @{
        game_stadium_id = 11
        server_stadium_id = "2"
        server_stadium_name = "Spotify Camp Nou"
        server_stadium_path = "common\Camp Nou"
        tournament_id = 65535
        allow_database_fallback = $false
    }
}

Assert-Equal "No new lifecycle event" `
    $result.new_event_count 0

Send-Observation @{
    match_id = $match1
    sequence = 3
    kind = "MATCH_CONDITIONS"
    conditions = @{
        game_stadium_id = 2
        server_stadium_id = "2"
        server_stadium_name = "Spotify Camp Nou"
        server_stadium_path = "common\Camp Nou"
        tournament_id = 65535
        allow_database_fallback = $false
    }
} | Out-Null

$context = Get-Context $match1

Assert-Equal "Stadium name" `
    $context.stadium.name "Spotify Camp Nou"

Assert-Equal "Updated game stadium ID" `
    $context.stadium.game_stadium_id 2

Assert-Equal "Server stadium ID" `
    $context.stadium.server_stadium_id "2"

Assert-Equal "Stadium source" `
    $context.stadium.source "stadium_server"

Assert-Equal "Stadium availability" `
    $context.data_availability.stadium $true

Assert-Equal "Tournament ID" `
    $context.tournament.tournament_id 65535

Assert-Equal "Lifecycle phase" `
    $context.lifecycle.phase "PRE_MATCH"

Assert-Equal "Lifecycle event count" `
    $context.event_counts.lifecycle 1

# ==========================================
# CASE 2: PES Database Fallback
# ==========================================

Write-Host ""
Write-Host "CASE 2: PES Database Fallback"

$match2 = "stadium_" + [guid]::NewGuid().ToString("N")

New-Match $match2 | Out-Null

Send-Observation @{
    match_id = $match2
    sequence = 2
    kind = "MATCH_CONDITIONS"
    conditions = @{
        game_stadium_id = 7
        allow_database_fallback = $true
    }
} | Out-Null

$context = Get-Context $match2

Assert-Equal "Database stadium name" `
    $context.stadium.name "Old Trafford"

Assert-Equal "Database stadium source" `
    $context.stadium.source "pesdb"

Assert-Equal "Database stadium availability" `
    $context.data_availability.stadium $true

# ==========================================
# CASE 3: Unknown Stadium
# ==========================================

Write-Host ""
Write-Host "CASE 3: Unknown Stadium"

$match3 = "stadium_" + [guid]::NewGuid().ToString("N")

New-Match $match3 | Out-Null

Send-Observation @{
    match_id = $match3
    sequence = 2
    kind = "MATCH_CONDITIONS"
    conditions = @{
        game_stadium_id = 99999
        allow_database_fallback = $true
    }
} | Out-Null

$context = Get-Context $match3

Assert-Equal "Unknown stadium ID" `
    $context.stadium.game_stadium_id 99999

Assert-Equal "Unknown stadium name" `
    $context.stadium.name $null

Assert-Equal "Unknown stadium availability" `
    $context.data_availability.stadium $false

# ==========================================
# CASE 4: Unconfirmed Stadium ID
# ==========================================

Write-Host ""
Write-Host "CASE 4: Unconfirmed Stadium ID"

$match4 = "stadium_" + [guid]::NewGuid().ToString("N")

New-Match $match4 | Out-Null

Send-Observation @{
    match_id = $match4
    sequence = 2
    kind = "MATCH_CONDITIONS"
    conditions = @{
        game_stadium_id = 7
        allow_database_fallback = $false
    }
} | Out-Null

$context = Get-Context $match4

Assert-Equal "Unconfirmed stadium name" `
    $context.stadium.name $null

Assert-Equal "Unconfirmed stadium availability" `
    $context.data_availability.stadium $false

# ==========================================
# CASE 5: Match Isolation
# ==========================================

Write-Host ""
Write-Host "CASE 5: Match Isolation"

$match5 = "stadium_" + [guid]::NewGuid().ToString("N")

New-Match $match5 | Out-Null

$context = Get-Context $match5

Assert-Equal "New match stadium" `
    $context.stadium $null

Assert-Equal "New match tournament" `
    $context.tournament $null

Assert-Equal "New match stadium availability" `
    $context.data_availability.stadium $false

$context = Get-Context $match1

Assert-Equal "Previous match stadium preserved" `
    $context.stadium.name "Spotify Camp Nou"

# ==========================================
# SUMMARY
# ==========================================

Write-Host ""
Write-Host "=========================================="
Write-Host "TEST SUMMARY"
Write-Host "=========================================="

Write-Host "Passed: $script:passed" -ForegroundColor Green
Write-Host "Failed: $script:failed" -ForegroundColor Red
Write-Host "Total:  $($script:passed + $script:failed)"

if ($script:failed -gt 0) {
    exit 1
}

Write-Host ""
Write-Host "ALL STADIUM TESTS PASSED" -ForegroundColor Green

exit 0
