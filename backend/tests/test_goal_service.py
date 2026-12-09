# ============================================================
# AI Football Commentator (AIFC)
# Copyright (c) 2026 Quốc Nguyễn
#
# Project Creator: Quốc Nguyễn
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Licensed under the GNU General Public License,
# version 3 or any later version.
# See LICENSE for details.
# ============================================================


import pytest

from app.intelligence.goal_service import GoalService

from app.intelligence.match_memory_registry import (
    MatchMemoryRegistry,
)

from app.lifecycle.engine import (
    MatchLifecycleEngine,
)

from app.lifecycle.models import (
    LifecycleObservation,
)


MATCH_ID = "goal_service_test_001"

HOME_TEAM_ID = 114
AWAY_TEAM_ID = 179

OWN_GOAL_RESOURCE = (
    r"common\demo\fixdemo\goal\cut_data"
    r"\goal_S_owngoal_02_GK.fdc"
)


# ==========================================
# Mock database
# ==========================================

class FakeDatabase:

    def get_team(self, team_id):

        teams = {
            HOME_TEAM_ID: {
                "team_id": HOME_TEAM_ID,
                "name": "Test Home FC",
            },
            AWAY_TEAM_ID: {
                "team_id": AWAY_TEAM_ID,
                "name": "Test Away FC",
            },
        }

        return teams.get(team_id)


# ==========================================
# Test environment
# ==========================================

@pytest.fixture
def environment():

    registry = MatchMemoryRegistry()

    engine = MatchLifecycleEngine()

    service = GoalService(
        database=FakeDatabase(),
        registry=registry,
    )

    return service, engine, registry


# ==========================================
# Observation helpers
# ==========================================

def send(environment, **kwargs):

    service, engine, registry = environment

    data = {
        "match_id": MATCH_ID,
    }

    data.update(kwargs)

    observation = LifecycleObservation(
        **data
    )

    previous_state = engine.get_state(
        observation.match_id
    )

    previous_sequence = (
        previous_state.last_sequence
        if previous_state is not None
        else 0
    )

    engine.process(observation)

    state = engine.get_state(
        observation.match_id
    )

    if state is None:
        return []

    accepted = (
        state.last_sequence > previous_sequence
        and state.last_sequence
        == observation.sequence
    )

    if not accepted:
        return []

    return service.process(
        observation,
        state,
    )


def set_teams(
    environment,
    match_id=MATCH_ID,
):

    return send(
        environment,
        match_id=match_id,
        sequence=1,
        kind="SET_TEAMS",
        home_team_id=HOME_TEAM_ID,
        away_team_id=AWAY_TEAM_ID,
    )


def send_stats(
    environment,
    sequence,
    minute,
    second,
    home_score,
    away_score,
    period=1,
    match_id=MATCH_ID,
):

    return send(
        environment,
        match_id=match_id,
        sequence=sequence,
        kind="STATS",
        stats={
            "period": period,
            "minute": minute,
            "second": second,
            "home_score": home_score,
            "away_score": away_score,
        },
    )


def send_resource(
    environment,
    sequence,
    minute,
    second,
    home_score,
    away_score,
    resource=OWN_GOAL_RESOURCE,
    period=1,
    match_id=MATCH_ID,
):

    return send(
        environment,
        match_id=match_id,
        sequence=sequence,
        kind="RESOURCE",
        resource=resource,
        stats={
            "period": period,
            "minute": minute,
            "second": second,
            "home_score": home_score,
            "away_score": away_score,
        },
    )


def start_match(environment):

    set_teams(environment)

    send_stats(
        environment,
        2, 0, 30, 0, 0
    )


# ==========================================
# 01. Match ownership
# ==========================================

def test_match_ownership(environment):

    service, engine, registry = environment

    assert not service.is_managed(MATCH_ID)

    set_teams(environment)

    assert service.is_managed(MATCH_ID)


# ==========================================
# 02. First stats are baseline
# ==========================================

def test_first_stats_baseline(environment):

    service, engine, registry = environment

    set_teams(environment)

    result = send_stats(
        environment,
        2, 0, 30, 0, 0
    )

    assert result == []

    assert registry.get_events(MATCH_ID) == []


# ==========================================
# 03. Goal without own goal resource
# ==========================================

def test_unknown_goal(environment):

    start_match(environment)

    events = send_stats(
        environment,
        3, 4, 5, 1, 0
    )

    assert len(events) == 1

    event = events[0]

    assert event.event_type == "goal"

    assert event.goal_type == "UNKNOWN"

    assert event.scoring_team_id == HOME_TEAM_ID

    assert event.team == "Test Home FC"

    assert event.own_goal_team_id is None


# ==========================================
# 04. Away team own goal
# ==========================================

def test_away_own_goal(environment):

    start_match(environment)

    send_resource(
        environment,
        3, 11, 10, 0, 0
    )

    events = send_stats(
        environment,
        4, 11, 11, 1, 0
    )

    assert len(events) == 1

    event = events[0]

    assert event.goal_type == "OWN_GOAL"

    assert event.scoring_team_id == HOME_TEAM_ID

    assert event.own_goal_team_id == AWAY_TEAM_ID

    assert event.own_goal_team_name == "Test Away FC"

    assert event.own_goal_type == "UNKNOWN"

    assert event.player is None

    assert event.player_id is None


# ==========================================
# 05. Home team own goal
# ==========================================

def test_home_own_goal(environment):

    start_match(environment)

    send_resource(
        environment,
        3, 11, 10, 0, 0
    )

    events = send_stats(
        environment,
        4, 11, 11, 0, 1
    )

    event = events[0]

    assert event.goal_type == "OWN_GOAL"

    assert event.scoring_team_id == AWAY_TEAM_ID

    assert event.own_goal_team_id == HOME_TEAM_ID

    assert event.own_goal_team_name == "Test Home FC"


# ==========================================
# 06. Resource alone does not emit goal
# ==========================================

def test_resource_without_goal(environment):

    service, engine, registry = environment

    start_match(environment)

    events = send_resource(
        environment,
        3, 11, 10, 0, 0
    )

    assert events == []

    assert registry.get_events(MATCH_ID) == []

    assert service.own_goal_detector.get_pending(
        MATCH_ID
    ) is not None


# ==========================================
# 07. Duplicate score observation
# ==========================================

def test_duplicate_score(environment):

    service, engine, registry = environment

    start_match(environment)

    first = send_stats(
        environment,
        3, 4, 5, 1, 0
    )

    duplicate = send_stats(
        environment,
        3, 4, 5, 1, 0
    )

    assert len(first) == 1

    assert duplicate == []

    assert len(registry.get_events(MATCH_ID)) == 1


# ==========================================
# 08. Unchanged score
# ==========================================

def test_unchanged_score(environment):

    start_match(environment)

    send_stats(
        environment,
        3, 4, 5, 1, 0
    )

    events = send_stats(
        environment,
        4, 4, 6, 1, 0
    )

    assert events == []


# ==========================================
# 09. Expired own goal resource
# ==========================================

def test_expired_resource(environment):

    start_match(environment)

    send_resource(
        environment,
        3, 11, 10, 0, 0
    )

    events = send_stats(
        environment,
        4, 11, 16, 1, 0
    )

    assert events[0].goal_type == "UNKNOWN"


# ==========================================
# 10. Resource score mismatch
# ==========================================

def test_resource_score_mismatch(environment):

    service, engine, registry = environment

    start_match(environment)

    send_resource(
        environment,
        3, 11, 10, 1, 0
    )

    assert service.own_goal_detector.get_pending(
        MATCH_ID
    ) is None

    events = send_stats(
        environment,
        4, 11, 11, 1, 0
    )

    assert events[0].goal_type == "UNKNOWN"


# ==========================================
# 11. Normal goal after own goal
# ==========================================

def test_goal_after_own_goal(environment):

    start_match(environment)

    send_resource(
        environment,
        3, 11, 10, 0, 0
    )

    first = send_stats(
        environment,
        4, 11, 11, 1, 0
    )

    second = send_stats(
        environment,
        5, 11, 13, 2, 0
    )

    assert first[0].goal_type == "OWN_GOAL"

    assert second[0].goal_type == "UNKNOWN"


# ==========================================
# 12. Match isolation
# ==========================================

def test_match_isolation(environment):

    start_match(environment)

    send_resource(
        environment,
        3, 11, 10, 0, 0
    )

    other_match = "goal_service_test_002"

    set_teams(
        environment,
        match_id=other_match,
    )

    send_stats(
        environment,
        2, 0, 30, 0, 0,
        match_id=other_match,
    )

    events = send_stats(
        environment,
        3, 11, 11, 1, 0,
        match_id=other_match,
    )

    assert events[0].goal_type == "UNKNOWN"

    original = send_stats(
        environment,
        4, 11, 11, 1, 0
    )

    assert original[0].goal_type == "OWN_GOAL"


# ==========================================
# 13. Match aborted
# ==========================================

def test_match_aborted(environment):

    service, engine, registry = environment

    start_match(environment)

    send_resource(
        environment,
        3, 11, 10, 0, 0
    )

    send_resource(
        environment,
        4, 11, 10, 0, 0,
        resource=(
            r"common\script\flow\Match"
            r"\MatchDiscontinue.json"
        ),
    )

    assert service.own_goal_detector.get_pending(
        MATCH_ID
    ) is None

    events = send_stats(
        environment,
        5, 11, 11, 1, 0
    )

    assert events == []

    assert registry.get_events(MATCH_ID) == []

    assert service.is_managed(MATCH_ID)


# ==========================================
# 14. Half-time clears pending resource
# ==========================================

def test_half_time_clears_pending(environment):

    service, engine, registry = environment

    start_match(environment)

    send_stats(
        environment,
        3, 44, 58, 0, 0
    )

    send_resource(
        environment,
        4, 44, 59, 0, 0
    )

    send_resource(
        environment,
        5, 45, 0, 0, 0,
        resource=(
            r"common\script\flow\Match"
            r"\MatchHalfTime.json"
        ),
        period=2,
    )

    assert service.own_goal_detector.get_pending(
        MATCH_ID
    ) is None

    send_stats(
        environment,
        6, 45, 1, 0, 0,
        period=2,
    )

    events = send_stats(
        environment,
        7, 45, 3, 1, 0,
        period=2,
    )

    assert len(events) == 1

    assert events[0].goal_type == "UNKNOWN"


# ==========================================
# 15. Ambiguous score change
# ==========================================

def test_ambiguous_score_change(environment):

    service, engine, registry = environment

    start_match(environment)

    send_resource(
        environment,
        3, 11, 10, 0, 0
    )

    events = send_stats(
        environment,
        4, 11, 11, 2, 0
    )

    assert events == []

    assert service.own_goal_detector.get_pending(
        MATCH_ID
    ) is None


# ==========================================
# 16. Out-of-order observation
# ==========================================

def test_out_of_order(environment):

    start_match(environment)

    send_stats(
        environment,
        5, 11, 10, 0, 0
    )

    send_resource(
        environment,
        4, 11, 10, 0, 0
    )

    events = send_stats(
        environment,
        6, 11, 11, 1, 0
    )

    assert events[0].goal_type == "UNKNOWN"


# ==========================================
# 17. Goal event serialization
# ==========================================

def test_event_serialization(environment):

    service, engine, registry = environment

    start_match(environment)

    send_resource(
        environment,
        3, 11, 10, 0, 0
    )

    send_stats(
        environment,
        4, 11, 11, 1, 0
    )

    events = registry.get_events(MATCH_ID)

    assert len(events) == 1

    event = events[0]

    assert event["goal_type"] == "OWN_GOAL"

    assert event["own_goal_team_id"] == AWAY_TEAM_ID

    assert event["scoring_team_id"] == HOME_TEAM_ID

    assert event["home_score"] == 1

    assert event["away_score"] == 0

    assert event["resource"] == OWN_GOAL_RESOURCE


# ==========================================
# 18. Reproduce actual match sequence
# ==========================================

def test_real_match_sequence(environment):

    service, engine, registry = environment

    start_match(environment)

    # Goal 1: Home team
    send_stats(
        environment,
        3, 4, 5, 1, 0
    )

    # Goal 2: Away team
    send_stats(
        environment,
        4, 7, 35, 1, 1
    )

    # Goal 3: Away team own goal
    send_resource(
        environment,
        5, 11, 10, 1, 1
    )

    send_stats(
        environment,
        6, 11, 11, 2, 1
    )

    # Goal 4: Home team own goal
    send_resource(
        environment,
        7, 16, 51, 2, 1
    )

    send_stats(
        environment,
        8, 16, 51, 2, 2
    )

    events = registry.get_events(MATCH_ID)

    assert len(events) == 4

    assert [
        event["goal_type"]
        for event in events
    ] == [
        "UNKNOWN",
        "UNKNOWN",
        "OWN_GOAL",
        "OWN_GOAL",
    ]

    assert events[2]["own_goal_team_id"] == AWAY_TEAM_ID

    assert events[3]["own_goal_team_id"] == HOME_TEAM_ID

    assert events[3]["home_score"] == 2

    assert events[3]["away_score"] == 2
