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

from app.intelligence.match_memory_registry import (
    MatchMemoryRegistry,
)

from app.intelligence.event_detector import (
    EventDetector,
)

from app.models.event import (
    MatchEvent,
    create_event_id,
)


def make_snapshot(
    match_id,
    home_score=0,
    away_score=0,
):

    return {
        "match_id": match_id,
        "home_team": "Manchester United",
        "away_team": "Arsenal",
        "home_score": home_score,
        "away_score": away_score,
        "minute": 20,
        "second": 15,
        "period": 1,
    }


def make_event(match_id):

    return MatchEvent(
        event_id=create_event_id(),
        match_id=match_id,
        event_type="goal",
        team="Manchester United",
        minute=20,
        second=15,
        description="Manchester United scored",
    )


def test_create_memory():

    registry = MatchMemoryRegistry()

    memory = registry.get_or_create("match_001")

    assert memory.match_id == "match_001"


def test_reuse_memory():

    registry = MatchMemoryRegistry()

    first = registry.get_or_create("match_001")
    second = registry.get_or_create("match_001")

    assert first is second


def test_multiple_matches():

    registry = MatchMemoryRegistry()

    registry.update_snapshot(
        make_snapshot("match_001", 2, 1)
    )

    registry.update_snapshot(
        make_snapshot("match_002", 0, 0)
    )

    first = registry.build_context("match_001")
    second = registry.build_context("match_002")

    assert first["score"]["home"] == 2
    assert second["score"]["home"] == 0


def test_event_isolation():

    registry = MatchMemoryRegistry()

    registry.add_events(
        "match_001",
        [make_event("match_001")]
    )

    registry.get_or_create("match_002")

    assert len(registry.get_events("match_001")) == 1
    assert len(registry.get_events("match_002")) == 0


def test_event_limit():

    registry = MatchMemoryRegistry(max_events=3)

    events = [
        make_event("match_001")
        for _ in range(5)
    ]

    registry.add_events("match_001", events)

    assert len(registry.get_events("match_001")) == 3

    assert registry.get_events("match_001")[0][
        "event_id"
    ] == events[2].event_id


def test_current_match():

    registry = MatchMemoryRegistry()

    registry.update_snapshot(
        make_snapshot("match_001")
    )

    registry.update_snapshot(
        make_snapshot("match_002")
    )

    context = registry.get_current_context()

    assert context["match_id"] == "match_002"


def test_reset_match():

    registry = MatchMemoryRegistry()

    registry.update_snapshot(
        make_snapshot("match_001")
    )

    registry.update_snapshot(
        make_snapshot("match_002")
    )

    registry.reset("match_001")

    assert registry.get_memory("match_001") is None
    assert registry.get_snapshot("match_001") is None

    assert registry.get_memory("match_002") is not None


def test_unknown_match():

    registry = MatchMemoryRegistry()

    assert registry.build_context("unknown") is None
    assert registry.get_events("unknown") == []


def test_home_goal():

    previous = make_snapshot("match_001", 0, 0)

    current = make_snapshot("match_001", 1, 0)

    events = EventDetector.detect_score_changes(
        previous,
        current
    )

    assert len(events) == 1
    assert events[0].team == "Manchester United"
    assert events[0].event_id


def test_away_goal():

    previous = make_snapshot("match_001", 0, 0)

    current = make_snapshot("match_001", 0, 1)

    events = EventDetector.detect_score_changes(
        previous,
        current
    )

    assert len(events) == 1
    assert events[0].team == "Arsenal"
    assert events[0].event_id


def test_match_switch_no_false_goal():

    previous = make_snapshot("match_001", 0, 0)

    current = make_snapshot("match_002", 2, 1)

    events = EventDetector.detect_score_changes(
        previous,
        current
    )

    assert events == []


def test_duplicate_score_no_goal():

    previous = make_snapshot("match_001", 1, 1)

    current = make_snapshot("match_001", 1, 1)

    events = EventDetector.detect_score_changes(
        previous,
        current
    )

    assert events == []


def test_invalid_event_match_id():

    registry = MatchMemoryRegistry()

    with pytest.raises(ValueError):

        registry.add_events(
            "match_001",
            [make_event("match_002")]
        )
