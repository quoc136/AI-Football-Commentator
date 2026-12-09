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

from app.models.player import PlayerStats
from app.intelligence.player_analyzer import PlayerAnalyzer


def create_player():
    return PlayerStats(
        match_id="match_002",
        player_id="player_001",
        player_name="Bruno Fernandes",
        team="Manchester United",
        position="AMF",
        minutes_played=67,
        goals=1,
        assists=1,
        passes_attempted=100,
        passes_completed=90,
        shots=4,
        shots_on_target=3,
        tackles=2,
        interceptions=1
    )


def test_calculate_pass_accuracy():
    player = create_player()

    result = PlayerAnalyzer.analyze(player)

    assert result["metrics"]["pass_accuracy"] == 90.0


def test_calculate_shot_accuracy():
    player = create_player()

    result = PlayerAnalyzer.analyze(player)

    assert result["metrics"]["shot_accuracy"] == 75.0


def test_detect_goal_observation():
    player = create_player()

    result = PlayerAnalyzer.analyze(player)

    assert "Bruno Fernandes scored 1 goal(s)" in (
        result["observations"]
    )


def test_zero_attempts():
    player = create_player()

    player.passes_attempted = 0
    player.passes_completed = 0
    player.shots = 0
    player.shots_on_target = 0

    result = PlayerAnalyzer.analyze(player)

    assert result["metrics"]["pass_accuracy"] is None
    assert result["metrics"]["shot_accuracy"] is None


def test_invalid_pass_statistics():
    with pytest.raises(ValueError):
        PlayerStats(
            match_id="match_002",
            player_id="player_002",
            player_name="Test Player",
            team="Manchester United",
            position="CMF",
            minutes_played=45,
            passes_attempted=50,
            passes_completed=60
        )
