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

from app.pesdb.loader import PESDatabase
from app.lineup.detector import LineupDetector

from app.lifecycle.engine import MatchLifecycleEngine

from app.lifecycle.models import (
    LifecycleObservation,
    ObservationType,
    MatchConditions,
    MatchStats,
)

from app.intelligence.stadium_resolver import (
    StadiumResolver,
)

from app.intelligence.match_memory_registry import (
    MatchMemoryRegistry,
)

from app.intelligence.match_context import (
    MatchContextService,
)


MATCH_ID = "context_test_001"


@pytest.fixture
def services():

    database = PESDatabase().load()

    registry = MatchMemoryRegistry()

    lineup_detector = LineupDetector(
        database=database
    )

    stadium_resolver = StadiumResolver(
        database=database
    )

    lifecycle_engine = MatchLifecycleEngine(
        stadium_resolver=stadium_resolver
    )

    context_service = MatchContextService(
        database=database,
        registry=registry,
        lineup_detector=lineup_detector,
        lifecycle_engine=lifecycle_engine,
    )

    return context_service, lifecycle_engine


def create_match(engine, match_id=MATCH_ID):

    return engine.process(
        LifecycleObservation(
            match_id=match_id,
            sequence=1,
            kind=ObservationType.SET_TEAMS,
            home_team_id=100,
            away_team_id=101,
        )
    )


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


def test_unknown_match(services):

    context_service, engine = services

    context = context_service.build_context(
        "unknown_match"
    )

    assert context is None


def test_pre_match_context(services):

    context_service, engine = services

    create_match(engine)

    context = context_service.build_context(MATCH_ID)

    assert context["match_id"] == MATCH_ID

    assert context["teams"]["home"]["team_id"] == 100
    assert context["teams"]["away"]["team_id"] == 101

    assert context["lifecycle"]["phase"] == "PRE_MATCH"

    assert context["stadium"] is None
    assert context["tournament"] is None

    assert context["score"] is None

    assert context["data_availability"]["stadium"] is False
    assert context["data_availability"]["tournament"] is False


def test_stadium_server_context(services):

    context_service, engine = services

    create_match(engine)

    send_conditions(
        engine,
        game_stadium_id=11,
        server_stadium_id="011",
        server_stadium_name="Allianz Arena",
        server_stadium_path="common\\Allianz Arena",
        tournament_id=65535,
    )

    context = context_service.build_context(MATCH_ID)

    stadium = context["stadium"]

    assert stadium["game_stadium_id"] == 11
    assert stadium["server_stadium_id"] == "011"
    assert stadium["name"] == "Allianz Arena"
    assert stadium["source"] == "stadium_server"

    assert stadium["path"] == "common\\Allianz Arena"

    assert context["data_availability"]["stadium"] is True


def test_database_stadium_context(services):

    context_service, engine = services

    create_match(engine)

    send_conditions(
        engine,
        game_stadium_id=7,
        allow_database_fallback=True,
    )

    context = context_service.build_context(MATCH_ID)

    assert context["stadium"]["name"] == "Old Trafford"
    assert context["stadium"]["source"] == "pesdb"

    assert context["data_availability"]["stadium"] is True


def test_unknown_stadium_context(services):

    context_service, engine = services

    create_match(engine)

    send_conditions(
        engine,
        game_stadium_id=99999,
        allow_database_fallback=True,
    )

    context = context_service.build_context(MATCH_ID)

    assert context["stadium"]["game_stadium_id"] == 99999
    assert context["stadium"]["name"] is None
    assert context["stadium"]["source"] is None

    assert context["data_availability"]["stadium"] is False


def test_unconfirmed_stadium_context(services):

    context_service, engine = services

    create_match(engine)

    send_conditions(
        engine,
        game_stadium_id=7,
    )

    context = context_service.build_context(MATCH_ID)

    assert context["stadium"]["game_stadium_id"] == 7
    assert context["stadium"]["name"] is None

    assert context["data_availability"]["stadium"] is False


def test_tournament_context(services):

    context_service, engine = services

    create_match(engine)

    send_conditions(
        engine,
        tournament_id=65535,
    )

    context = context_service.build_context(MATCH_ID)

    assert context["tournament"]["tournament_id"] == 65535

    assert context["tournament"]["name"] is None

    assert context["data_availability"]["tournament"] is True


def test_stadium_update_context(services):

    context_service, engine = services

    create_match(engine)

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

    context = context_service.build_context(MATCH_ID)

    assert context["stadium"]["game_stadium_id"] == 2

    assert context["stadium"]["name"] == "Spotify Camp Nou"

    assert context["lifecycle"]["last_sequence"] == 3


def test_stadium_after_match_start(services):

    context_service, engine = services

    create_match(engine)

    send_conditions(
        engine,
        game_stadium_id=7,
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

    context = context_service.build_context(MATCH_ID)

    assert context["lifecycle"]["phase"] == "FIRST_HALF"

    assert context["stadium"]["name"] == "Old Trafford"

    assert context["score"]["home"] == 0
    assert context["score"]["away"] == 0

    assert context["score_source"] == "lifecycle"

    assert context["match_time"]["second"] == 17


def test_no_duplicate_events(services):

    context_service, engine = services

    create_match(engine)

    for sequence in range(2, 6):

        send_conditions(
            engine,
            sequence=sequence,
            server_stadium_name="Old Trafford",
        )

    context = context_service.build_context(MATCH_ID)

    assert context["event_counts"]["lifecycle"] == 1
    assert context["event_counts"]["total"] == 1


def test_match_isolation(services):

    context_service, engine = services

    create_match(engine)

    send_conditions(
        engine,
        server_stadium_name="Old Trafford",
        tournament_id=65535,
    )

    create_match(
        engine,
        match_id="context_test_002",
    )

    first_context = context_service.build_context(
        MATCH_ID
    )

    second_context = context_service.build_context(
        "context_test_002"
    )

    assert first_context["stadium"]["name"] == "Old Trafford"

    assert second_context["stadium"] is None
    assert second_context["tournament"] is None

    assert second_context["data_availability"]["stadium"] is False


def test_invalid_stadium_name(services):

    context_service, engine = services

    create_match(engine)

    send_conditions(
        engine,
        game_stadium_id=9,
        server_stadium_name="st_009",
        allow_database_fallback=True,
    )

    context = context_service.build_context(MATCH_ID)

    assert context["stadium"]["name"] is None

    assert context["data_availability"]["stadium"] is False
