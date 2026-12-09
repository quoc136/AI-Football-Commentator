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

from app.lifecycle.engine import MatchLifecycleEngine

from app.lifecycle.models import (
    MatchPhase,
    MatchStats,
    ObservationType,
    LifecycleEventType,
    LifecycleObservation,
)


MATCH_ID = "test_match_001"


@pytest.fixture
def engine():

    instance = MatchLifecycleEngine()

    instance.process(
        LifecycleObservation(
            match_id=MATCH_ID,
            sequence=1,
            kind=ObservationType.SET_TEAMS,
            home_team_id=100,
            away_team_id=101,
        )
    )

    return instance


def send_stats(
    engine,
    sequence,
    period,
    minute,
    second=0,
    added=None,
    home_score=0,
    away_score=0,
    pk_home_score=0,
    pk_away_score=0,
):

    return engine.process(
        LifecycleObservation(
            match_id=MATCH_ID,
            sequence=sequence,
            kind=ObservationType.STATS,
            stats=MatchStats(
                period=period,
                minute=minute,
                second=second,
                added_minutes=added,
                home_score=home_score,
                away_score=away_score,
                pk_home_score=pk_home_score,
                pk_away_score=pk_away_score,
            ),
        )
    )


def send_resource(engine, sequence, resource):

    return engine.process(
        LifecycleObservation(
            match_id=MATCH_ID,
            sequence=sequence,
            kind=ObservationType.RESOURCE,
            resource=resource,
        )
    )


def enter_second_half(engine):

    send_stats(engine, 2, 1, 0, 17)
    send_stats(engine, 3, 1, 48, 30)
    send_stats(engine, 4, 2, 45)

    send_resource(
        engine, 5, "MatchHalfTime.json"
    )

    send_stats(engine, 6, 2, 45, 1)


def enter_extra_time(engine):

    enter_second_half(engine)

    send_stats(engine, 7, 3, 90)

    send_resource(
        engine, 8, "MatchHalfTime.json"
    )

    send_stats(engine, 9, 3, 90, 1)


def enter_penalty_shootout(engine):

    enter_extra_time(engine)

    send_stats(engine, 10, 4, 105)

    send_resource(
        engine, 11, "MatchHalfTime.json"
    )

    send_stats(engine, 12, 4, 105, 1)

    send_stats(engine, 13, 4, 120)

    send_resource(
        engine, 14, "MatchHalfTime.json"
    )

    send_stats(engine, 15, 5, 120)


def test_match_preparation(engine):

    state = engine.get_state(MATCH_ID)

    assert state.phase == MatchPhase.PRE_MATCH
    assert state.home_team_id == 100
    assert state.away_team_id == 101

    assert state.events[0].event_type == (
        LifecycleEventType.MATCH_PREPARATION
    )


def test_match_start(engine):

    events = send_stats(engine, 2, 1, 0)

    assert events == []

    events = send_stats(engine, 3, 1, 0, 1)

    assert len(events) == 1

    assert events[0].event_type == (
        LifecycleEventType.MATCH_START
    )

    assert engine.get_state(MATCH_ID).phase == (
        MatchPhase.FIRST_HALF
    )


def test_added_time(engine):

    send_stats(engine, 2, 1, 0, 17)

    events = send_stats(
        engine, 3, 1, 45, added=3
    )

    assert len(events) == 1

    assert events[0].event_type == (
        LifecycleEventType.ADDED_TIME_ANNOUNCED
    )

    assert events[0].added_minutes == 3
    assert events[0].commentary is True


def test_added_time_duplicate(engine):

    send_stats(engine, 2, 1, 0, 17)

    send_stats(engine, 3, 1, 45, added=3)

    events = send_stats(
        engine, 4, 1, 46, added=3
    )

    assert events == []


def test_added_time_zero(engine):

    send_stats(engine, 2, 1, 0, 17)

    events = send_stats(
        engine, 3, 1, 45, added=0
    )

    assert len(events) == 1
    assert events[0].added_minutes == 0
    assert events[0].commentary is False


def test_added_time_unknown(engine):

    send_stats(engine, 2, 1, 0, 17)

    events = send_stats(
        engine, 3, 1, 45, added=None
    )

    assert events == []


def test_added_time_changed(engine):

    send_stats(engine, 2, 1, 0, 17)
    send_stats(engine, 3, 1, 45, added=3)

    events = send_stats(
        engine, 4, 1, 46, added=4
    )

    assert len(events) == 1
    assert events[0].added_minutes == 4


def test_half_time(engine):

    send_stats(engine, 2, 1, 0, 17)
    send_stats(engine, 3, 1, 54, 45)

    events = send_stats(engine, 4, 2, 45)

    assert events == []

    events = send_resource(
        engine, 5, "MatchHalfTime.json"
    )

    assert events[0].event_type == (
        LifecycleEventType.HALF_TIME
    )

    assert engine.get_state(MATCH_ID).phase == (
        MatchPhase.HALF_TIME
    )


def test_second_half_start(engine):

    enter_second_half(engine)

    state = engine.get_state(MATCH_ID)

    assert state.phase == MatchPhase.SECOND_HALF

    assert state.events[-1].event_type == (
        LifecycleEventType.SECOND_HALF_START
    )


def test_false_period_change(engine):

    enter_second_half(engine)

    events = send_stats(engine, 7, 3, 92, 53)

    assert events == []

    assert engine.get_state(MATCH_ID).phase == (
        MatchPhase.SECOND_HALF
    )

    send_stats(engine, 8, 2, 92, 55)

    assert engine.get_state(MATCH_ID).phase == (
        MatchPhase.SECOND_HALF
    )


def test_full_time(engine):

    enter_second_half(engine)

    send_stats(
        engine, 7, 3, 90,
        home_score=2,
        away_score=1,
    )

    events = send_resource(
        engine, 8, "MatchResult.json"
    )

    assert events[0].event_type == (
        LifecycleEventType.MATCH_END
    )

    assert events[0].home_score == 2
    assert events[0].away_score == 1

    assert engine.get_state(MATCH_ID).phase == (
        MatchPhase.FULL_TIME
    )


def test_extra_time_start(engine):

    enter_extra_time(engine)

    assert engine.get_state(MATCH_ID).phase == (
        MatchPhase.EXTRA_TIME_FIRST
    )


def test_extra_time_second_half(engine):

    enter_extra_time(engine)

    send_stats(engine, 10, 4, 105)

    events = send_resource(
        engine, 11, "MatchHalfTime.json"
    )

    assert events[0].event_type == (
        LifecycleEventType.EXTRA_TIME_HALF_TIME
    )

    events = send_stats(
        engine, 12, 4, 105, 1
    )

    assert events[0].event_type == (
        LifecycleEventType.EXTRA_TIME_SECOND_HALF_START
    )


def test_penalty_shootout(engine):

    enter_penalty_shootout(engine)

    assert engine.get_state(MATCH_ID).phase == (
        MatchPhase.PENALTY_SHOOTOUT
    )

    # Period may return to 4 after the shootout.
    send_stats(
        engine, 16, 4, 120,
        home_score=2,
        away_score=2,
        pk_home_score=5,
        pk_away_score=4,
    )

    assert engine.get_state(MATCH_ID).phase == (
        MatchPhase.PENALTY_SHOOTOUT
    )

    events = send_resource(
        engine, 17, "MatchResult.json"
    )

    assert events[0].event_type == (
        LifecycleEventType.MATCH_END
    )

    assert events[0].pk_home_score == 5
    assert events[0].pk_away_score == 4


def test_pause_resume(engine):

    send_stats(engine, 2, 1, 27, 50)

    events = send_resource(
        engine, 3, "MatchPause.json"
    )

    assert events[0].event_type == (
        LifecycleEventType.MATCH_PAUSED
    )

    assert events[0].commentary is False

    assert engine.get_state(MATCH_ID).paused

    send_resource(engine, 4, "MatchIdle.json")

    events = send_stats(engine, 5, 1, 27, 50)

    assert events == []

    events = send_stats(engine, 6, 1, 27, 51)

    assert events[0].event_type == (
        LifecycleEventType.MATCH_RESUMED
    )

    assert not engine.get_state(MATCH_ID).paused


def test_pause_during_half_time(engine):

    send_stats(engine, 2, 1, 0, 17)
    send_stats(engine, 3, 2, 45)

    send_resource(
        engine, 4, "MatchHalfTime.json"
    )

    events = send_resource(
        engine, 5, "MatchPause.json"
    )

    assert events == []

    assert engine.get_state(MATCH_ID).phase == (
        MatchPhase.HALF_TIME
    )


def test_abort_without_commentary(engine):

    send_stats(engine, 2, 1, 10)

    events = send_resource(
        engine, 3, "MatchDiscontinueTeam.json"
    )

    assert events[0].event_type == (
        LifecycleEventType.MATCH_ABORTED
    )

    assert events[0].commentary is False

    assert engine.get_state(MATCH_ID).phase == (
        MatchPhase.ABORTED
    )


def test_duplicate_sequence(engine):

    send_stats(engine, 2, 1, 0, 17)

    events = send_stats(
        engine, 2, 1, 45, added=3
    )

    assert events == []


def test_out_of_order_sequence(engine):

    send_stats(engine, 10, 1, 0, 17)

    events = send_stats(
        engine, 9, 1, 45, added=3
    )

    assert events == []


def test_duplicate_match_result(engine):

    enter_second_half(engine)

    send_resource(engine, 7, "MatchResult.json")

    events = send_resource(
        engine, 8, "MatchResult.json"
    )

    assert events == []


def test_post_match(engine):

    enter_second_half(engine)

    send_resource(engine, 7, "MatchResult.json")
    send_resource(engine, 8, "MatchEnd.json")

    assert engine.get_state(MATCH_ID).phase == (
        MatchPhase.POST_MATCH
    )


def test_stats_unavailable(engine):

    send_stats(engine, 2, 1, 10)

    events = engine.process(
        LifecycleObservation(
            match_id=MATCH_ID,
            sequence=3,
            kind=ObservationType.STATS_UNAVAILABLE,
        )
    )

    assert events == []

    assert engine.get_state(MATCH_ID).phase == (
        MatchPhase.FIRST_HALF
    )


def test_added_time_each_period(engine):

    send_stats(engine, 2, 1, 0, 17)

    send_stats(engine, 3, 1, 45, added=3)

    send_stats(engine, 4, 2, 45)
    send_resource(engine, 5, "MatchHalfTime.json")
    send_stats(engine, 6, 2, 45, 1)

    send_stats(engine, 7, 2, 90, added=6)

    send_stats(engine, 8, 3, 90)
    send_resource(engine, 9, "MatchHalfTime.json")
    send_stats(engine, 10, 3, 90, 1)

    send_stats(engine, 11, 3, 105, added=0)

    send_stats(engine, 12, 4, 105)
    send_resource(engine, 13, "MatchHalfTime.json")
    send_stats(engine, 14, 4, 105, 1)

    send_stats(engine, 15, 4, 120, added=0)

    state = engine.get_state(MATCH_ID)

    assert state.added_time_by_period == {
        1: 3,
        2: 6,
        3: 0,
        4: 0,
    }
