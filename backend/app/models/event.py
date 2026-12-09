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


from typing import Literal, Optional
from pydantic import BaseModel
from uuid import uuid4


class MatchEvent(BaseModel):

    # Existing fields
    event_id: str
    match_id: str
    event_type: Literal["goal"]
    team: str
    player: Optional[str] = None
    minute: int
    second: int
    description: str

    # Goal Intelligence V1
    goal_type: Literal[
        "UNKNOWN",
        "OWN_GOAL"
    ] = "UNKNOWN"

    scoring_team_id: int | None = None

    own_goal_team_id: int | None = None
    own_goal_team_name: str | None = None

    own_goal_type: str | None = None

    player_id: int | None = None

    period: int | None = None

    home_score: int | None = None
    away_score: int | None = None

    sequence: int | None = None

    source: str = "score_change"

    resource: str | None = None


class EventCreate(BaseModel):

    match_id: str
    event_type: Literal["goal"]
    team: str
    player: Optional[str] = None
    minute: int
    second: int
    description: str


def create_event_id() -> str:

    return str(uuid4())
