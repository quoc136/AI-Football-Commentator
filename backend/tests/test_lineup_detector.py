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


from app.lineup.models import (
    LineupPlayer,
    LineupSnapshot,
)

from app.lineup.detector import LineupDetector


HOME_IDS = [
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
    122333,
]

AWAY_IDS = [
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
    114506,
]


def make_snapshot(
    home_ids=None,
    away_ids=None,
    minute=0,
    second=46,
    period=1,
    match_id="match_001"
):

    if home_ids is None:
        home_ids = HOME_IDS

    if away_ids is None:
        away_ids = AWAY_IDS

    return LineupSnapshot(
        match_id=match_id,

        home_team_id=100,
        away_team_id=101,

        period=period,
        minute=minute,
        second=second,

        home_players=[
            LineupPlayer(
                player_id=pid,
                slot=i
            )
            for i, pid in enumerate(home_ids)
        ],

        away_players=[
            LineupPlayer(
                player_id=pid,
                slot=i + 11
            )
            for i, pid in enumerate(away_ids)
        ]
    )


def test_starting_lineup():

    detector = LineupDetector()

    events = detector.process(
        make_snapshot()
    )

    assert events == []

    lineup = detector.get_starting_lineup(
        "match_001"
    )

    assert len(lineup.home_players) == 11
    assert len(lineup.away_players) == 11


def test_single_substitution():

    detector = LineupDetector()
    detector.process(make_snapshot())

    home = HOME_IDS.copy()
    home[2] = 117793

    events = detector.process(
        make_snapshot(
            home_ids=home,
            minute=2
        )
    )

    assert len(events) == 1

    event = events[0]

    assert event.team_id == 100
    assert event.players_out[0].player_id == 114105
    assert event.players_in[0].player_id == 117793


def test_double_substitution():

    detector = LineupDetector()
    detector.process(make_snapshot())

    home = HOME_IDS.copy()

    home[2] = 117793
    home[8] = 177107

    events = detector.process(
        make_snapshot(
            home_ids=home,
            minute=2,
            second=20
        )
    )

    assert len(events) == 1

    event = events[0]

    assert {
        p.player_id for p in event.players_out
    } == {114105, 133677}

    assert {
        p.player_id for p in event.players_in
    } == {117793, 177107}


def test_position_swap():

    detector = LineupDetector()
    detector.process(make_snapshot())

    home = HOME_IDS.copy()

    home[2], home[8] = home[8], home[2]

    events = detector.process(
        make_snapshot(
            home_ids=home,
            minute=5
        )
    )

    assert events == []


def test_duplicate_snapshot():

    detector = LineupDetector()
    detector.process(make_snapshot())

    home = HOME_IDS.copy()
    home[2] = 117793

    snapshot = make_snapshot(
        home_ids=home,
        minute=2
    )

    first = detector.process(snapshot)
    second = detector.process(snapshot)

    assert len(first) == 1
    assert second == []

    assert len(
        detector.get_events("match_001")
    ) == 1


def test_second_half_substitution():

    detector = LineupDetector()
    detector.process(make_snapshot())

    home = HOME_IDS.copy()
    home[7] = 118096

    events = detector.process(
        make_snapshot(
            home_ids=home,
            period=2,
            minute=60
        )
    )

    assert len(events) == 1
    assert events[0].period == 2


def test_starting_lineup_unchanged():

    detector = LineupDetector()
    detector.process(make_snapshot())

    home = HOME_IDS.copy()
    home[2] = 117793

    detector.process(
        make_snapshot(
            home_ids=home,
            minute=2
        )
    )

    starting = detector.get_starting_lineup(
        "match_001"
    )

    current = detector.get_current_lineup(
        "match_001"
    )

    assert starting.home_players[2].player_id == 114105
    assert current.home_players[2].player_id == 117793


def test_jersey_number_enrichment():

    class MockDatabase:
        players = {
            60512: {
                "name": "Bruno Fernandes"
            }
        }

        rosters = {
            100: [
                {
                    "player_id": 60512,
                    "jersey_number": 8
                }
            ]
        }

    detector = LineupDetector(
        database=MockDatabase()
    )

    detector.process(make_snapshot())

    lineup = detector.get_starting_lineup(
        "match_001"
    )

    bruno = lineup.home_players[7]

    assert bruno.name == "Bruno Fernandes"
    assert bruno.jersey_number == 8
    assert bruno.jersey_source == "pesdb"
