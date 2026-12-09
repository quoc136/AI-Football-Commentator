
$ErrorActionPreference = "Stop"

$base = "http://127.0.0.1:8000"

$matchId = "own_goal_" + [guid]::NewGuid().ToString("N")

$script:passed = 0

$resource = "common\demo\fixdemo\goal\cut_data\goal_S_owngoal_02_GK.fdc"


function Assert-Equal {

    param(
        $Actual,
        $Expected,
        [string]$Message
    )

    if ($Actual -ne $Expected) {

        throw "FAIL: $Message | Expected=$Expected Actual=$Actual"
    }

    $script:passed++

    Write-Host "PASS: $Message" -ForegroundColor Green
}


function Send-Observation {

    param($Body)

    Invoke-RestMethod `
        -Uri "$base/api/v1/lifecycle/observation" `
        -Method Post `
        -ContentType "application/json" `
        -Body ($Body | ConvertTo-Json -Depth 10)
}


function Send-Stats {

    param(
        [int]$Sequence,
        [int]$Minute,
        [int]$Second,
        [int]$HomeScore,
        [int]$AwayScore
    )

    Send-Observation @{
        match_id = $matchId
        sequence = $Sequence
        kind = "STATS"
        stats = @{
            period = 1
            minute = $Minute
            second = $Second
            home_score = $HomeScore
            away_score = $AwayScore
        }
    }
}


function Send-Resource {

    param(
        [int]$Sequence,
        [int]$Minute,
        [int]$Second,
        [int]$HomeScore,
        [int]$AwayScore,
        [string]$Resource
    )

    Send-Observation @{
        match_id = $matchId
        sequence = $Sequence
        kind = "RESOURCE"
        resource = $Resource
        stats = @{
            period = 1
            minute = $Minute
            second = $Second
            home_score = $HomeScore
            away_score = $AwayScore
        }
    }
}


function Get-Context {

    $response = Invoke-RestMethod `
        -Uri "$base/api/v1/match/$matchId/context"

    return $response.data
}


Write-Host "`nOWN GOAL INTEGRATION TEST" -ForegroundColor Cyan

Write-Host "Match ID: $matchId"


# ==========================================
# 1. Create match
# ==========================================

$r = Send-Observation @{
    match_id = $matchId
    sequence = 1
    kind = "SET_TEAMS"
    home_team_id = 100
    away_team_id = 101
}

Assert-Equal $r.phase "PRE_MATCH" "Match initialized"

Assert-Equal $r.new_goal_event_count 0 "No initial goal"


# ==========================================
# 2. Start match
# ==========================================

$r = Send-Stats 2 0 30 0 0

Assert-Equal $r.phase "FIRST_HALF" "Match started"

Assert-Equal $r.new_goal_event_count 0 "Baseline creates no goal"


# ==========================================
# 3. Goal 1 - Home
# ==========================================

$r = Send-Stats 3 4 5 1 0

Assert-Equal $r.new_goal_event_count 1 "First goal detected"

Assert-Equal $r.new_goal_events[0].goal_type "UNKNOWN" "First goal classification"

Assert-Equal $r.new_goal_events[0].scoring_team_id 100 "Home scoring team"


# ==========================================
# 4. Goal 2 - Away
# ==========================================

$r = Send-Stats 4 7 35 1 1

Assert-Equal $r.new_goal_event_count 1 "Second goal detected"

Assert-Equal $r.new_goal_events[0].scoring_team_id 101 "Away scoring team"


# ==========================================
# 5. Goal 3 - Away own goal
# ==========================================

$r = Send-Resource 5 11 10 1 1 $resource

Assert-Equal $r.new_goal_event_count 0 "Resource alone creates no goal"

$r = Send-Stats 6 11 11 2 1

Assert-Equal $r.new_goal_event_count 1 "Third goal detected"

Assert-Equal $r.new_goal_events[0].goal_type "OWN_GOAL" "Away own goal classification"

Assert-Equal $r.new_goal_events[0].scoring_team_id 100 "Goal awarded to home"

Assert-Equal $r.new_goal_events[0].own_goal_team_id 101 "Away team own goal"

Assert-Equal $r.new_goal_events[0].player_id $null "Own goal player not guessed"


# ==========================================
# 6. Goal 4 - Home own goal
# ==========================================

$r = Send-Resource 7 16 51 2 1 $resource

$r = Send-Stats 8 16 51 2 2

Assert-Equal $r.new_goal_event_count 1 "Fourth goal detected"

Assert-Equal $r.new_goal_events[0].goal_type "OWN_GOAL" "Home own goal classification"

Assert-Equal $r.new_goal_events[0].scoring_team_id 101 "Goal awarded to away"

Assert-Equal $r.new_goal_events[0].own_goal_team_id 100 "Home team own goal"


# ==========================================
# 7. Duplicate observation
# ==========================================

$r = Send-Stats 8 16 51 2 2

Assert-Equal $r.new_goal_event_count 0 "Duplicate observation ignored"

Assert-Equal $r.total_goal_event_count 4 "Exactly four goals"


# ==========================================
# 8. Unified Match Context
# ==========================================

$context = Get-Context

Assert-Equal $context.score.home 2 "Context home score"

Assert-Equal $context.score.away 2 "Context away score"

Assert-Equal $context.event_counts.goals 4 "Context goal count"

$ownGoals = @(
    $context.goals |
        Where-Object {
            $_.goal_type -eq "OWN_GOAL"
        }
)

Assert-Equal $ownGoals.Count 2 "Context own goal count"

Assert-Equal $context.goals[2].own_goal_team_id 101 "Context away own goal"

Assert-Equal $context.goals[3].own_goal_team_id 100 "Context home own goal"


# ==========================================
# 9. Legacy snapshot duplicate protection
# ==========================================

function Send-Snapshot {

    param(
        [int]$HomeScore,
        [int]$AwayScore
    )

    $body = @{
        match_id = $matchId
        home_team = "Manchester United"
        away_team = "Arsenal FC"
        home_score = $HomeScore
        away_score = $AwayScore
        period = 1
        minute = 16
        second = 51
    }

    Invoke-RestMethod `
        -Uri "$base/api/v1/match/snapshot" `
        -Method Post `
        -ContentType "application/json" `
        -Body ($body | ConvertTo-Json)
}

$r = Send-Snapshot 1 1

$r = Send-Snapshot 2 2

Assert-Equal $r.detected_events.Count 0 "Snapshot cannot duplicate goals"

$context = Get-Context

Assert-Equal $context.event_counts.goals 4 "Goal count remains unchanged"


# ==========================================
# 10. Match abort
# ==========================================

$r = Send-Resource `
    9 17 0 2 2 `
    "common\script\flow\Match\MatchDiscontinue.json"

Assert-Equal $r.phase "ABORTED" "Match aborted"

$r = Send-Stats 10 17 1 3 2

Assert-Equal $r.new_goal_event_count 0 "No goal after abort"

Assert-Equal $r.total_goal_event_count 4 "Previous goals preserved"


# ==========================================
# Summary
# ==========================================

Write-Host "`n====================================" -ForegroundColor Cyan

Write-Host "ALL $script:passed ASSERTIONS PASSED" -ForegroundColor Green

Write-Host "====================================" -ForegroundColor Cyan
