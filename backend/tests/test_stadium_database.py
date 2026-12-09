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


@pytest.fixture(scope="module")
def database():

    db = PESDatabase()
    db.load_stadiums()

    return db


def test_stadium_count(database):

    assert len(database.stadiums) == 37


@pytest.mark.parametrize(
    "stadium_id, expected_name",
    [
        (2, "Spotify Camp Nou"),
        (5, "Wembley Stadium"),
        (7, "Old Trafford"),
        (11, "Allianz Arena"),
        (14, "Estádio do Morumbi"),
        (52, "Emirates Stadium"),
    ]
)
def test_stadium_name(
    database,
    stadium_id,
    expected_name
):

    stadium = database.get_stadium(stadium_id)

    assert stadium is not None

    assert stadium["stadium_id"] == stadium_id

    assert stadium["name"] == expected_name


@pytest.mark.parametrize("stadium_id", [9, 69])
def test_placeholder_stadium(database, stadium_id):

    stadium = database.get_stadium(stadium_id)

    assert stadium is not None

    assert stadium["name"] is None


def test_unknown_stadium(database):

    assert database.get_stadium(99999) is None


def test_reload_stadiums(database):

    database.load_stadiums()

    assert len(database.stadiums) == 37
