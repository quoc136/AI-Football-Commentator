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
    MatchConditions,
    ObservationType,
    LifecycleObservation,
)

from app.pesdb.loader import PESDatabase

from app.intelligence.stadium_resolver import (
    StadiumResolver,
)


MATCH_ID = "stadium_test_001"


@pytest.fixture
def engine():

    database = PESDatabase()
    database.load_stadiums()

    resolver = StadiumResolver(database)

    engine = MatchLifecycleEngine(
        stadium_resolver=resolver
    )

    engine.process(
        LifecycleObservation(
            match_id=MATCH_ID,
            sequence=1,
            kind=ObservationType.SET_TEAMS,
            home_team_id=100,
            away_team_id=101,
        )
    )

    return engine


def send_conditions(
    engine,
    sequence=2,
    match_id=MATCH_ID,
    **kwargs
):

    return engine.process(
        LifecycleObservation(
            match_id=match_id,
            sequence=sequence,
            kind=ObservationType.MATCH_CONDITIONS,
            conditions=MatchConditions(**kwargs),
        )
    )


def test_initial_state(engine):

    state = engine.get_state(MATCH_ID)

    assert state.phase == MatchPhase.PRE_MATCH
    assert state.conditions is None
    assert state.stadium is None
    assert state.tournament_id is None


def test_stadium_server(engine):

    events = send_conditions(
        engine,
        game_stadium_id=11,
        server_stadium_id="011",
        server_stadium_name="Allianz Arena",
        server_stadium_path="common\\Allianz Arena",
        tournament_id=65535,
    )

    state = engine.get_state(MATCH_ID)

    assert state.stadium.name == "Allianz Arena"
    assert state.stadium.game_stadium_id == 11
    assert state.stadium.server_stadium_id == "011"
    assert state.stadium.source == "stadium_server"
    assert state.tournament_id == 65535
    assert state.phase == MatchPhase.PRE_MATCH

    assert events == []


def test_stadium_id_update(engine):

    send_conditions(
        engine,
        sequence=2,
        game_stadium_id=11,
        server_stadium_id="2",
        server_stadium_name="Spotify Camp Nou",
    )

    send_conditions(
        engine,
        sequence=3,
        game_stadium_id=2,
        server_stadium_id="2",
        server_stadium_name="Spotify Camp Nou",
    )

    state = engine.get_state(MATCH_ID)

    assert state.stadium.game_stadium_id == 2
    assert state.stadium.name == "Spotify Camp Nou"
    assert state.last_sequence == 3


def test_stadium_selection_change(engine):

    send_conditions(
        engine,
        sequence=2,
        server_stadium_name="Old Trafford",
    )

    send_conditions(
        engine,
        sequence=3,
        server_stadium_name="Wembley Stadium",
    )

    state = engine.get_state(MATCH_ID)

    assert state.stadium.name == "Wembley Stadium"


def test_database_fallback(engine):

    send_conditions(
        engine,
        game_stadium_id=7,
        allow_database_fallback=True,
    )

    state = engine.get_state(MATCH_ID)

    assert state.stadium.name == "Old Trafford"
    assert state.stadium.source == "pesdb"


def test_unconfirmed_stadium_id(engine):

    send_conditions(
        engine,
        game_stadium_id=7,
    )

    state = engine.get_state(MATCH_ID)

    assert state.stadium.game_stadium_id == 7
    assert state.stadium.name is None
    assert state.stadium.source is None


def test_unknown_stadium(engine):

    send_conditions(
        engine,
        game_stadium_id=99999,
        allow_database_fallback=True,
    )

    state = engine.get_state(MATCH_ID)

    assert state.stadium.name is None
    assert state.stadium.source is None


def test_missing_stadium(engine):

    send_conditions(
        engine,
        tournament_id=65535,
    )

    state = engine.get_state(MATCH_ID)

    assert state.stadium.name is None
    assert state.tournament_id == 65535


def test_duplicate_sequence(engine):

    send_conditions(
        engine,
        sequence=2,
        server_stadium_name="Old Trafford",
    )

    events = send_conditions(
        engine,
        sequence=2,
        server_stadium_name="Wembley Stadium",
    )

    state = engine.get_state(MATCH_ID)

    assert state.stadium.name == "Old Trafford"
    assert events == []


def test_out_of_order_sequence(engine):

    send_conditions(
        engine,
        sequence=4,
        server_stadium_name="Old Trafford",
    )

    send_conditions(
        engine,
        sequence=3,
        server_stadium_name="Wembley Stadium",
    )

    state = engine.get_state(MATCH_ID)

    assert state.stadium.name == "Old Trafford"
    assert state.last_sequence == 4


def test_unknown_match(engine):

    events = send_conditions(
        engine,
        match_id="unknown_match",
        server_stadium_name="Old Trafford",
    )

    assert events == []
    assert engine.get_state("unknown_match") is None


def test_no_duplicate_commentary(engine):

    initial_count = len(engine.get_events(MATCH_ID))

    for sequence in range(2, 6):

        events = send_conditions(
            engine,
            sequence=sequence,
            game_stadium_id=7,
            server_stadium_name="Old Trafford",
        )

        assert events == []

    assert len(
        engine.get_events(MATCH_ID)
    ) == initial_count


def test_ignore_conditions_after_match_start(engine):

    send_conditions(
        engine,
        sequence=2,
        server_stadium_name="Old Trafford",
    )

    engine.process(
        LifecycleObservation(
            match_id=MATCH_ID,
            sequence=3,
            kind=ObservationType.STATS,
            stats=MatchStats(
                period=1,
                minute=0,
                second=17,
                home_score=0,
                away_score=0,
            ),
        )
    )

    events = send_conditions(
        engine,
        sequence=4,
        server_stadium_name="Wembley Stadium",
    )

    state = engine.get_state(MATCH_ID)

    assert state.phase == MatchPhase.FIRST_HALF
    assert state.stadium.name == "Old Trafford"
    assert events == []


def test_ignore_conditions_after_abort(engine):

    send_conditions(
        engine,
        sequence=2,
        server_stadium_name="Old Trafford",
    )

    engine.process(
        LifecycleObservation(
            match_id=MATCH_ID,
            sequence=3,
            kind=ObservationType.RESOURCE,
            resource="MatchDiscontinueTeam.json",
        )
    )

    events = send_conditions(
        engine,
        sequence=4,
        server_stadium_name="Wembley Stadium",
    )

    state = engine.get_state(MATCH_ID)

    assert state.phase == MatchPhase.ABORTED
    assert state.stadium.name == "Old Trafford"
    assert events == []


def test_match_isolation(engine):

    send_conditions(
        engine,
        server_stadium_name="Old Trafford",
    )

    engine.process(
        LifecycleObservation(
            match_id="stadium_test_002",
            sequence=1,
            kind=ObservationType.SET_TEAMS,
            home_team_id=100,
            away_team_id=101,
        )
    )

    state = engine.get_state("stadium_test_002")

    assert state.stadium is None
    assert state.conditions is None
    assert state.tournament_id is None

    assert engine.get_state(
        MATCH_ID
    ).stadium.name == "Old Trafford"


def test_engine_without_resolver():

    engine = MatchLifecycleEngine()

    engine.process(
        LifecycleObservation(
            match_id=MATCH_ID,
            sequence=1,
            kind=ObservationType.SET_TEAMS,
        )
    )

    send_conditions(
        engine,
        game_stadium_id=7,
        server_stadium_name="Old Trafford",
        allow_database_fallback=True,
    )

    state = engine.get_state(MATCH_ID)

    assert state.stadium.name == "Old Trafford"
    assert state.stadium.source == "stadium_server"

    send_conditions(
        engine,
        sequence=3,
        game_stadium_id=7,
        allow_database_fallback=True,
    )

    assert state.stadium.name is None
