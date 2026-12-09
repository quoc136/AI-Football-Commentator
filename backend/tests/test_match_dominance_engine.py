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

from app.match_dominance_engine import (
    MatchDominanceEngine
)


def analyze(hp, ap, hs, ass):

    engine = MatchDominanceEngine()

    return engine.analyze({
        "home": {
            "passes": hp,
            "shots": hs
        },
        "away": {
            "passes": ap,
            "shots": ass
        }
    })


def test_empty():
    result = analyze(0, 0, 0, 0)

    assert result["enough_data"] is False
    assert result["overall"]["home"] == 50
    assert result["overall"]["status"] == (
        "INSUFFICIENT_DATA"
    )


def test_balanced():
    result = analyze(100, 100, 5, 5)

    assert result["overall"]["status"] == "BALANCED"


def test_home_dominant():
    result = analyze(150, 50, 12, 2)

    assert result["overall"]["status"] == (
        "HOME_DOMINANT"
    )


def test_away_dominant():
    result = analyze(50, 150, 2, 12)

    assert result["overall"]["status"] == (
        "AWAY_DOMINANT"
    )


def test_passing_advantage():
    result = analyze(150, 50, 5, 5)

    assert result["passing"]["status"] == (
        "HOME_DOMINANT"
    )

    assert result["attacking"]["status"] == (
        "BALANCED"
    )


def test_attacking_advantage():
    result = analyze(50, 150, 10, 2)

    assert result["passing"]["status"] == (
        "AWAY_DOMINANT"
    )

    assert result["attacking"]["status"] == (
        "HOME_DOMINANT"
    )


def test_tc21a():
    result = analyze(6, 5, 0, 0)

    assert result["overall"]["status"] == "BALANCED"


def test_tc21b():
    result = analyze(14, 2, 1, 1)

    assert result["passing"]["home"] == 87.5
    assert result["attacking"]["home"] == 50
    assert result["overall"]["home"] == 65

    assert result["overall"]["status"] == (
        "HOME_ADVANTAGE"
    )


def test_insufficient_shots():
    result = analyze(0, 0, 1, 0)

    assert result["enough_data"] is False


def test_no_fake_possession():
    result = analyze(150, 50, 10, 2)

    assert result["possession"] is None


def test_invalid_weights():

    with pytest.raises(ValueError):
        MatchDominanceEngine(
            pass_weight=0,
            shot_weight=0
        )
