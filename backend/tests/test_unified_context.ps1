
$ErrorActionPreference = "Stop"

$base = "http://127.0.0.1:8000"

$matchId = "unified_" + (
    [Guid]::NewGuid().ToString("N")
)

$script:sequence = 0


function Send-Json {

    param(
        [string]$Path,
        [hashtable]$Body
    )

    Invoke-RestMethod `
        -Uri "$base$Path" `
        -Method Post `
        -ContentType "application/json" `
        -Body ($Body | ConvertTo-Json -Depth 20)
}


function Send-Lifecycle {

    param(
        [string]$Kind,
        [hashtable]$Data
    )

    $script:sequence++

    $body = @{
        match_id = $matchId
        sequence = $script:sequence
        kind = $Kind
    }

    foreach ($key in $Data.Keys) {
        $body[$key] = $Data[$key]
    }

    $result = Send-Json `
        -Path "/api/v1/lifecycle/observation" `
        -Body $body

    foreach ($event in $result.new_events) {

        Write-Host (
            "[LIFECYCLE] " + $event.event_type
        )
    }
}


function Send-Stats {

    param(
        [int]$Period,
        [int]$Minute,
        [int]$Second,
        [int]$HomeScore,
        [int]$AwayScore,
        $Added = $null
    )

    Send-Lifecycle -Kind "STATS" -Data @{
        stats = @{
            period = $Period
            minute = $Minute
            second = $Second
            home_score = $HomeScore
            away_score = $AwayScore
            pk_home_score = 0
            pk_away_score = 0
            added_minutes = $Added
        }
    }
}


function Send-MatchSnapshot {

    param(
        [int]$Period,
        [int]$Minute,
        [int]$Second,
        [int]$HomeScore,
        [int]$AwayScore
    )

    $body = @{
        match_id = $matchId
        home_team = "Manchester United"
        away_team = "Arsenal FC"
        period = $Period
        minute = $Minute
        second = $Second
        home_score = $HomeScore
        away_score = $AwayScore
    }

    $result = Send-Json `
        -Path "/api/v1/match/snapshot" `
        -Body $body

    foreach ($event in $result.detected_events) {

        Write-Host (
            "[GOAL] " + $event.description
        )
    }
}


function Assert-Result {

    param(
        [bool]$Condition,
        [string]$Name
    )

    if (-not $Condition) {

        Write-Host "[FAIL] $Name" `
            -ForegroundColor Red

        throw "Integration test failed: $Name"
    }

    Write-Host "[PASS] $Name" `
        -ForegroundColor Green
}


Write-Host ""
Write-Host "======================================"
Write-Host "UNIFIED MATCH CONTEXT INTEGRATION TEST"
Write-Host "======================================"
Write-Host "Match ID: $matchId"
Write-Host ""


# 1. Prepare match

Send-Lifecycle -Kind "SET_TEAMS" -Data @{
    home_team_id = 100
    away_team_id = 101
}


# 2. Starting lineup

$homeIds = @(
    134931,
    109329,
    114105,
    118136,
    164926,
    158740,
    59801,
    60512,
    133677,
    110638,
    122333
)

$awayIds = @(
    101520,
    111207,
    126689,
    132155,
    140051,
    130202,
    108959,
    103404,
    127544,
    137990,
    114506
)

$homePlayers = @(
    for ($i = 0; $i -lt 11; $i++) {

        @{
            slot = $i
            player_id = $homeIds[$i]
        }
    }
)

$awayPlayers = @(
    for ($i = 0; $i -lt 11; $i++) {

        @{
            slot = $i + 11
            player_id = $awayIds[$i]
        }
    }
)

$lineup = @{
    match_id = $matchId
    home_team_id = 100
    away_team_id = 101
    period = 1
    minute = 0
    second = 17
    home_players = $homePlayers
    away_players = $awayPlayers
}

$result = Send-Json `
    -Path "/api/v1/lineup/snapshot" `
    -Body $lineup

Write-Host "[LINEUP] Starting lineup received"


# 3. Match start

Send-Stats 1 0 17 0 0

Send-MatchSnapshot 1 0 17 0 0


# 4. Home goal

Send-Stats 1 20 30 1 0

Send-MatchSnapshot 1 20 30 1 0


# 5. Double substitution

Send-Stats 1 30 15 1 0

$lineup.minute = 30
$lineup.second = 15

# De Ligt -> Lisandro Martinez
$lineup.home_players[2].player_id = 117793

# Amad Diallo -> Shea Lacey
$lineup.home_players[8].player_id = 177107

$result = Send-Json `
    -Path "/api/v1/lineup/snapshot" `
    -Body $lineup

Write-Host "[LINEUP] Double substitution received"


# 6. Away goal

Send-Stats 1 40 20 1 1

Send-MatchSnapshot 1 40 20 1 1


# 7. Added time

Send-Stats 1 45 0 1 1 3

Send-MatchSnapshot 1 45 0 1 1


# 8. Half time

Send-Stats 1 48 15 1 1 3

Send-Stats 2 45 0 1 1

Send-Lifecycle -Kind "RESOURCE" -Data @{
    resource = "MatchHalfTime.json"
}

Send-MatchSnapshot 2 45 0 1 1


# 9. Get unified context

$response = Invoke-RestMethod `
    "$base/api/v1/match/$matchId/context"

$context = $response.data


# 10. Assertions

Write-Host ""
Write-Host "======================================"
Write-Host "VALIDATING UNIFIED MATCH CONTEXT"
Write-Host "======================================"

Assert-Result `
    ($response.success -eq $true) `
    "Unified API success"

Assert-Result `
    ($context.match_id -eq $matchId) `
    "Match ID"

Assert-Result `
    ($context.teams.home.team_id -eq 100) `
    "Home team"

Assert-Result `
    ($context.teams.away.team_id -eq 101) `
    "Away team"

Assert-Result `
    ($null -ne $context.teams.home.coach) `
    "Home coach"

Assert-Result `
    ($null -ne $context.teams.away.coach) `
    "Away coach"

Assert-Result `
    ($context.score.home -eq 1) `
    "Home score"

Assert-Result `
    ($context.score.away -eq 1) `
    "Away score"

Assert-Result `
    ($context.score_source -eq "lifecycle") `
    "Score source"

Assert-Result `
    ($context.lifecycle.phase -eq "HALF_TIME") `
    "Half time phase"

Assert-Result `
    ($context.lifecycle.added_time.first_half -eq 3) `
    "First half added time"

Assert-Result `
    ($context.starting_lineup.home_players.Count -eq 11) `
    "Home starting lineup"

Assert-Result `
    ($context.starting_lineup.away_players.Count -eq 11) `
    "Away starting lineup"

Assert-Result `
    ($context.current_lineup.home_players.Count -eq 11) `
    "Home current lineup"

Assert-Result `
    ($context.current_lineup.away_players.Count -eq 11) `
    "Away current lineup"

Assert-Result `
    ($context.starting_lineup.home_players[2].player_id -eq 114105) `
    "Starting lineup preserved"

Assert-Result `
    ($context.current_lineup.home_players[2].player_id -eq 117793) `
    "First substitution"

Assert-Result `
    ($context.current_lineup.home_players[8].player_id -eq 177107) `
    "Second substitution"

Assert-Result `
    ($context.event_counts.goals -eq 2) `
    "Goal history"

Assert-Result `
    ($context.event_counts.substitutions -eq 1) `
    "Substitution event history"

Assert-Result `
    ($context.event_counts.lifecycle -eq 4) `
    "Lifecycle event history"

Assert-Result `
    ($context.event_counts.total -eq 7) `
    "Total event count"

Assert-Result `
    ($context.data_availability.match_snapshot -eq $true) `
    "Match snapshot available"

Assert-Result `
    ($context.data_availability.lifecycle -eq $true) `
    "Lifecycle available"

Assert-Result `
    ($context.data_availability.starting_lineup -eq $true) `
    "Starting lineup available"

Assert-Result `
    ($context.data_availability.current_lineup -eq $true) `
    "Current lineup available"


Write-Host ""
Write-Host "======================================"
Write-Host "ALL 26 INTEGRATION CHECKS PASSED" `
    -ForegroundColor Green
Write-Host "======================================"

$response | ConvertTo-Json -Depth 20
