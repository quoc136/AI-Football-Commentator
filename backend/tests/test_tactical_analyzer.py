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

from app.models.tactical import TeamTacticalStats
from app.intelligence.tactical_analyzer import TacticalAnalyzer


def create_team_stats():
    return TeamTacticalStats(
        match_id="match_002",
        team="Real Madrid",
        possession=65,
        shots=12,
        shots_on_target=7,
        passes_attempted=500,
        passes_completed=450
    )


def test_calculate_pass_accuracy():
    stats = create_team_stats()

    result = TacticalAnalyzer.analyze(stats)

    assert result["metrics"]["pass_accuracy"] == 90.0


def test_high_possession():
    stats = create_team_stats()

    result = TacticalAnalyzer.analyze(stats)

    assert "High ball possession" in result["observations"]


def test_high_number_of_shots():
    stats = create_team_stats()

    result = TacticalAnalyzer.analyze(stats)

    assert "High number of shots" in result["observations"]


def test_low_possession():
    stats = create_team_stats()
    stats.possession = 35

    result = TacticalAnalyzer.analyze(stats)

    assert "Low ball possession" in result["observations"]


def test_invalid_possession():
    with pytest.raises(ValueError):
        TeamTacticalStats(
            match_id="match_002",
            team="Real Madrid",
            possession=120
        )
