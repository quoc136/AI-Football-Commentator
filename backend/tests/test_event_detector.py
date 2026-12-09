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


from app.intelligence.event_detector import EventDetector


def create_match(home_score, away_score):
    return {
        "match_id": "match_001",
        "home_team": "Manchester United",
        "away_team": "Real Madrid",
        "home_score": home_score,
        "away_score": away_score,
        "minute": 67,
        "second": 12,
        "period": 2
    }


def test_detect_home_goal():
    previous = create_match(0, 0)
    current = create_match(1, 0)

    events = EventDetector.detect_score_changes(
        previous, current
    )

    assert len(events) == 1
    assert events[0].event_type == "goal"
    assert events[0].team == "Manchester United"


def test_detect_away_goal():
    previous = create_match(0, 0)
    current = create_match(0, 1)

    events = EventDetector.detect_score_changes(
        previous, current
    )

    assert len(events) == 1
    assert events[0].team == "Real Madrid"


def test_no_goal():
    previous = create_match(0, 0)
    current = create_match(0, 0)

    events = EventDetector.detect_score_changes(
        previous, current
    )

    assert len(events) == 0


def test_multiple_goals():
    previous = create_match(0, 0)
    current = create_match(2, 0)

    events = EventDetector.detect_score_changes(
        previous, current
    )

    assert len(events) == 2


def test_first_snapshot():
    current = create_match(1, 0)

    events = EventDetector.detect_score_changes(
        None, current
    )

    assert len(events) == 0
