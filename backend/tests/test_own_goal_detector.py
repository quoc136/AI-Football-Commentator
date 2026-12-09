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

from app.intelligence.own_goal_detector import (
    OwnGoalDetector,
    GoalType
)


MATCH_ID = "own_goal_test_001"

HOME_TEAM_ID = 114
AWAY_TEAM_ID = 179

OWN_GOAL_RESOURCE = (
    "goal_S_owngoal_02_GK.fdc"
)


@pytest.fixture
def detector():

    return OwnGoalDetector(
        max_clock_gap=5
    )


# ==========================================
# Test helpers
# ==========================================

def register_resource(detector, **kwargs):

    data = {
        "match_id": MATCH_ID,
        "sequence": 1,
        "period": 1,
        "minute": 11,
        "second": 10,
        "home_score": 1,
        "away_score": 1,
        "resource": OWN_GOAL_RESOURCE
    }

    data.update(kwargs)

    return detector.register_resource(
        **data
    )


def classify_goal(detector, **kwargs):

    data = {
        "match_id": MATCH_ID,
        "sequence": 2,
        "period": 1,
        "minute": 11,
        "second": 11,
        "home_team_id": HOME_TEAM_ID,
        "away_team_id": AWAY_TEAM_ID,
        "previous_home_score": 1,
        "previous_away_score": 1,
        "home_score": 2,
        "away_score": 1
    }

    data.update(kwargs)

    return detector.classify_score_change(
        **data
    )


# ==========================================
# 01. Resource detection
# ==========================================

@pytest.mark.parametrize(
    "resource,expected",
    [
        (
            "goal_S_owngoal_00_wandering.fdc",
            True
        ),
        (
            "goal_S_owngoal_02_GK.fdc",
            True
        ),
        (
            "GOAL_S_OWNGOAL_02_GK.FDC",
            True
        ),
        (
            r"common\demo\goal_S_owngoal_02_GK.fdc",
            True
        ),
        (
            "goal_normal.fdc",
            False
        ),
        (
            "goal_S_owngoal_02_GK.txt",
            False
        ),
        (
            "goal_S_owngoal_02_GK.fdc.bak",
            False
        )
    ]
)
def test_resource_pattern(
    detector,
    resource,
    expected
):

    assert (
        detector.is_own_goal_resource(resource)
        == expected
    )


# ==========================================
# 02. Away team own goal
# ==========================================

def test_away_team_own_goal(detector):

    assert register_resource(detector)

    result = classify_goal(detector)

    assert result.goal_type == GoalType.OWN_GOAL

    assert result.scoring_team_id == HOME_TEAM_ID

    assert result.own_goal_team_id == AWAY_TEAM_ID

    assert result.source == "own_goal_resource"

    assert result.resource == OWN_GOAL_RESOURCE


# ==========================================
# 03. Home team own goal
# ==========================================

def test_home_team_own_goal(detector):

    register_resource(detector)

    result = classify_goal(
        detector,
        home_score=1,
        away_score=2
    )

    assert result.goal_type == GoalType.OWN_GOAL

    assert result.scoring_team_id == AWAY_TEAM_ID

    assert result.own_goal_team_id == HOME_TEAM_ID


# ==========================================
# 04. No own goal signal
# ==========================================

def test_goal_without_resource(detector):

    result = classify_goal(detector)

    assert result.goal_type == GoalType.UNKNOWN

    assert result.scoring_team_id == HOME_TEAM_ID

    assert result.own_goal_team_id is None

    assert result.resource is None


# ==========================================
# 05. Same clock and valid time gaps
# ==========================================

@pytest.mark.parametrize(
    "gap",
    [0, 1, 2, 5]
)
def test_valid_clock_gap(detector, gap):

    register_resource(detector)

    result = classify_goal(
        detector,
        second=10 + gap
    )

    assert result.goal_type == GoalType.OWN_GOAL


# ==========================================
# 06. Expired resource
# ==========================================

def test_expired_resource(detector):

    register_resource(detector)

    result = classify_goal(
        detector,
        second=16
    )

    assert result.goal_type == GoalType.UNKNOWN

    assert detector.get_pending(MATCH_ID) is None


# ==========================================
# 07. Clock rollback
# ==========================================

def test_clock_rollback(detector):

    register_resource(detector)

    result = classify_goal(
        detector,
        second=9
    )

    assert result.goal_type == GoalType.UNKNOWN


# ==========================================
# 08. Different period
# ==========================================

def test_different_period(detector):

    register_resource(detector)

    result = classify_goal(
        detector,
        period=2
    )

    assert result.goal_type == GoalType.UNKNOWN


# ==========================================
# 09. Previous score mismatch
# ==========================================

def test_previous_score_mismatch(detector):

    register_resource(detector)

    result = classify_goal(
        detector,
        previous_home_score=2,
        previous_away_score=1,
        home_score=3,
        away_score=1
    )

    assert result.goal_type == GoalType.UNKNOWN


# ==========================================
# 10. Signal consumed only once
# ==========================================

def test_resource_consumed_once(detector):

    register_resource(detector)

    first = classify_goal(detector)

    assert first.goal_type == GoalType.OWN_GOAL

    assert detector.get_pending(MATCH_ID) is None

    second = classify_goal(
        detector,
        sequence=3,
        second=12,
        previous_home_score=2,
        previous_away_score=1,
        home_score=3,
        away_score=1
    )

    assert second.goal_type == GoalType.UNKNOWN


# ==========================================
# 11. Duplicate resource
# ==========================================

def test_duplicate_resource(detector):

    assert register_resource(detector)

    assert not register_resource(detector)

    pending = detector.get_pending(MATCH_ID)

    assert pending.sequence == 1


# ==========================================
# 12. Repeated resource must not extend TTL
# ==========================================

def test_resource_does_not_refresh(detector):

    register_resource(detector)

    assert not register_resource(
        detector,
        sequence=2,
        second=14
    )

    pending = detector.get_pending(MATCH_ID)

    assert pending.second == 10

    result = classify_goal(
        detector,
        sequence=3,
        second=16
    )

    assert result.goal_type == GoalType.UNKNOWN


# ==========================================
# 13. Duplicate score observation
# ==========================================

def test_duplicate_score_change(detector):

    register_resource(detector)

    first = classify_goal(detector)

    assert first.goal_type == GoalType.OWN_GOAL

    second = classify_goal(detector)

    assert second is None


# ==========================================
# 14. Out-of-order observation
# ==========================================

def test_out_of_order_observation(detector):

    register_resource(
        detector,
        sequence=5
    )

    result = classify_goal(
        detector,
        sequence=4
    )

    assert result is None

    assert detector.get_pending(MATCH_ID) is not None


# ==========================================
# 15. Match isolation
# ==========================================

def test_match_isolation(detector):

    register_resource(detector)

    result = classify_goal(
        detector,
        match_id="another_match"
    )

    assert result.goal_type == GoalType.UNKNOWN

    assert detector.get_pending(MATCH_ID) is not None


# ==========================================
# 16. Match reset
# ==========================================

def test_reset_match(detector):

    register_resource(detector)

    detector.reset(MATCH_ID)

    assert detector.get_pending(MATCH_ID) is None

    assert register_resource(detector)


# ==========================================
# 17. Penalty shootout resource
# ==========================================

def test_shootout_resource_ignored(detector):

    result = register_resource(
        detector,
        period=5
    )

    assert result is False

    assert detector.get_pending(MATCH_ID) is None


# ==========================================
# 18. Penalty shootout score
# ==========================================

def test_shootout_score_ignored(detector):

    register_resource(detector)

    result = classify_goal(
        detector,
        period=5
    )

    assert result is None

    assert detector.get_pending(MATCH_ID) is None


# ==========================================
# 19. No score change
# ==========================================

def test_no_score_change(detector):

    register_resource(detector)

    result = classify_goal(
        detector,
        home_score=1,
        away_score=1
    )

    assert result is None

    assert detector.get_pending(MATCH_ID) is not None


# ==========================================
# 20. Invalid score change
# ==========================================

@pytest.mark.parametrize(
    "home_score,away_score",
    [
        (0, 1),
        (3, 1),
        (2, 2)
    ]
)
def test_invalid_score_change(
    detector,
    home_score,
    away_score
):

    register_resource(detector)

    result = classify_goal(
        detector,
        home_score=home_score,
        away_score=away_score
    )

    assert result is None

    assert detector.get_pending(MATCH_ID) is None


# ==========================================
# 21. Two consecutive own goals
# ==========================================

def test_consecutive_own_goals(detector):

    register_resource(detector)

    first = classify_goal(detector)

    assert first.goal_type == GoalType.OWN_GOAL

    register_resource(
        detector,
        sequence=3,
        minute=16,
        second=51,
        home_score=2,
        away_score=1
    )

    second = classify_goal(
        detector,
        sequence=4,
        minute=16,
        second=51,
        previous_home_score=2,
        previous_away_score=1,
        home_score=2,
        away_score=2
    )

    assert second.goal_type == GoalType.OWN_GOAL

    assert second.own_goal_team_id == HOME_TEAM_ID


# ==========================================
# 22. Invalid resource
# ==========================================

def test_invalid_resource(detector):

    assert not register_resource(
        detector,
        resource="goal_normal.fdc"
    )

    assert detector.get_pending(MATCH_ID) is None


# ==========================================
# 23. Aborted or finished match
# ==========================================

def test_closed_match(detector):

    register_resource(detector)

    detector.close_match(MATCH_ID)

    assert detector.get_pending(MATCH_ID) is None

    assert not register_resource(
        detector,
        sequence=3
    )

    assert classify_goal(
        detector,
        sequence=4
    ) is None


# ==========================================
# 24. Reset a closed match
# ==========================================

def test_reset_closed_match(detector):

    detector.close_match(MATCH_ID)

    detector.reset(MATCH_ID)

    assert register_resource(detector)


# ==========================================
# 25. Late resource observation
# ==========================================

def test_late_resource(detector):

    result = classify_goal(
        detector,
        sequence=5
    )

    assert result.goal_type == GoalType.UNKNOWN

    assert not register_resource(
        detector,
        sequence=4
    )

    assert detector.get_pending(MATCH_ID) is None


# ==========================================
# 26. Clock crosses minute boundary
# ==========================================

def test_minute_boundary(detector):

    register_resource(
        detector,
        minute=11,
        second=59
    )

    result = classify_goal(
        detector,
        minute=12,
        second=1
    )

    assert result.goal_type == GoalType.OWN_GOAL


# ==========================================
# 27. Clear pending at lifecycle boundary
# ==========================================

def test_clear_pending(detector):

    register_resource(detector)

    detector.clear_pending(MATCH_ID)

    result = classify_goal(detector)

    assert result.goal_type == GoalType.UNKNOWN


# ==========================================
# 28. Invalid clock
# ==========================================

def test_invalid_clock(detector):

    assert not register_resource(
        detector,
        second=60
    )

    assert classify_goal(
        detector,
        second=-1
    ) is None


# ==========================================
# 29. Invalid sequence
# ==========================================

def test_invalid_sequence(detector):

    assert not register_resource(
        detector,
        sequence=0
    )

    assert classify_goal(
        detector,
        sequence=0
    ) is None
