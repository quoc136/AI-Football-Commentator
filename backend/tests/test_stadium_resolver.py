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
from app.intelligence.stadium_resolver import (
    StadiumResolver
)


@pytest.fixture(scope="module")
def resolver():

    database = PESDatabase()
    database.load_stadiums()

    return StadiumResolver(database)


def test_stadium_server_priority(resolver):

    result = resolver.resolve(
        game_stadium_id=7,
        server_stadium_id="011",
        server_stadium_name="Allianz Arena",
        server_stadium_path="common\\Allianz Arena",
        allow_database_fallback=True
    )

    assert result["game_stadium_id"] == 7
    assert result["server_stadium_id"] == "011"
    assert result["name"] == "Allianz Arena"
    assert result["source"] == "stadium_server"
    assert result["path"] == "common\\Allianz Arena"


def test_database_fallback(resolver):

    result = resolver.resolve(
        game_stadium_id=2,
        allow_database_fallback=True
    )

    assert result["name"] == "Spotify Camp Nou"
    assert result["source"] == "pesdb"


def test_unconfirmed_game_stadium_id(resolver):

    result = resolver.resolve(
        game_stadium_id=2
    )

    assert result["game_stadium_id"] == 2
    assert result["name"] is None
    assert result["source"] is None


def test_unknown_stadium(resolver):

    result = resolver.resolve(
        game_stadium_id=99999,
        allow_database_fallback=True
    )

    assert result["name"] is None
    assert result["source"] is None


def test_missing_stadium(resolver):

    result = resolver.resolve()

    assert result["game_stadium_id"] is None
    assert result["server_stadium_id"] is None
    assert result["name"] is None
    assert result["source"] is None
    assert result["path"] is None


@pytest.mark.parametrize(
    "stadium_id",
    [9, 69]
)
def test_placeholder_stadium(
    resolver,
    stadium_id
):

    result = resolver.resolve(
        game_stadium_id=stadium_id,
        allow_database_fallback=True
    )

    assert result["name"] is None
    assert result["source"] is None


@pytest.mark.parametrize(
    "invalid_name",
    [
        None,
        "",
        "   ",
        "nil",
        "unknown",
        "st_009",
        "For production"
    ]
)
def test_invalid_server_name(
    resolver,
    invalid_name
):

    result = resolver.resolve(
        game_stadium_id=7,
        server_stadium_name=invalid_name,
        allow_database_fallback=True
    )

    assert result["name"] == "Old Trafford"
    assert result["source"] == "pesdb"


def test_custom_stadium(resolver):

    result = resolver.resolve(
        game_stadium_id=99999,
        server_stadium_id="999",
        server_stadium_name="Custom Stadium"
    )

    assert result["name"] == "Custom Stadium"
    assert result["source"] == "stadium_server"


def test_normalize_stadium_name(resolver):

    result = resolver.resolve(
        server_stadium_name="  Wembley Stadium  "
    )

    assert result["name"] == "Wembley Stadium"


def test_no_database_available():

    database = PESDatabase()

    resolver = StadiumResolver(database)

    result = resolver.resolve(
        game_stadium_id=7,
        allow_database_fallback=True
    )

    assert result["name"] is None
    assert result["source"] is None


def test_no_database_with_server_name():

    database = PESDatabase()

    resolver = StadiumResolver(database)

    result = resolver.resolve(
        server_stadium_name="Allianz Arena"
    )

    assert result["name"] == "Allianz Arena"
    assert result["source"] == "stadium_server"
