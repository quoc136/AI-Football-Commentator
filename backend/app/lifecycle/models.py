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

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class MatchPhase(str, Enum):

    PRE_MATCH = "PRE_MATCH"

    FIRST_HALF = "FIRST_HALF"

    HALF_TIME = "HALF_TIME"

    SECOND_HALF = "SECOND_HALF"

    EXTRA_TIME_BREAK = "EXTRA_TIME_BREAK"

    EXTRA_TIME_FIRST = "EXTRA_TIME_FIRST"

    EXTRA_TIME_HALF_TIME = "EXTRA_TIME_HALF_TIME"

    EXTRA_TIME_SECOND = "EXTRA_TIME_SECOND"

    PENALTY_BREAK = "PENALTY_BREAK"

    PENALTY_SHOOTOUT = "PENALTY_SHOOTOUT"

    FULL_TIME = "FULL_TIME"

    POST_MATCH = "POST_MATCH"

    ABORTED = "ABORTED"


class ObservationType(str, Enum):

    SET_TEAMS = "SET_TEAMS"

    MATCH_CONDITIONS = "MATCH_CONDITIONS"

    STATS = "STATS"

    RESOURCE = "RESOURCE"

    STATS_UNAVAILABLE = "STATS_UNAVAILABLE"


class LifecycleEventType(str, Enum):

    MATCH_PREPARATION = "MATCH_PREPARATION"

    MATCH_START = "MATCH_START"

    ADDED_TIME_ANNOUNCED = "ADDED_TIME_ANNOUNCED"

    HALF_TIME = "HALF_TIME"

    SECOND_HALF_START = "SECOND_HALF_START"

    REGULATION_END = "REGULATION_END"

    EXTRA_TIME_START = "EXTRA_TIME_START"

    EXTRA_TIME_HALF_TIME = "EXTRA_TIME_HALF_TIME"

    EXTRA_TIME_SECOND_HALF_START = (
        "EXTRA_TIME_SECOND_HALF_START"
    )

    EXTRA_TIME_END = "EXTRA_TIME_END"

    PENALTY_SHOOTOUT_START = "PENALTY_SHOOTOUT_START"

    MATCH_END = "MATCH_END"

    MATCH_PAUSED = "MATCH_PAUSED"

    MATCH_RESUMED = "MATCH_RESUMED"

    MATCH_ABORTED = "MATCH_ABORTED"


class MatchStats(BaseModel):

    period: int = Field(ge=1, le=5)

    minute: int = Field(ge=0)

    second: int = Field(ge=0, le=59)

    home_score: int = Field(default=0, ge=0)

    away_score: int = Field(default=0, ge=0)

    pk_home_score: int = Field(default=0, ge=0)

    pk_away_score: int = Field(default=0, ge=0)

    added_minutes: int | None = Field(
        default=None,
        ge=0
    )

    @property
    def clock_seconds(self) -> int:

        return self.minute * 60 + self.second


class LifecycleObservation(BaseModel):

    match_id: str

    sequence: int = Field(ge=1)

    kind: ObservationType

    home_team_id: int | None = None

    away_team_id: int | None = None

    resource: str | None = None

    stats: MatchStats | None = None

    conditions: MatchConditions | None = None


class MatchConditions(BaseModel):

    game_stadium_id: int | None = Field(
        default=None,
        ge=0
    )

    server_stadium_id: str | None = None

    server_stadium_name: str | None = None

    server_stadium_path: str | None = None

    tournament_id: int | None = Field(
        default=None,
        ge=0
    )

    allow_database_fallback: bool = False


class StadiumInfo(BaseModel):

    game_stadium_id: int | None = None

    server_stadium_id: str | None = None

    name: str | None = None

    path: str | None = None

    source: str | None = None



class LifecycleEvent(BaseModel):

    event_type: LifecycleEventType

    match_id: str

    sequence: int

    phase: MatchPhase

    period: int | None = None

    minute: int | None = None

    second: int | None = None

    home_score: int = 0

    away_score: int = 0

    pk_home_score: int = 0

    pk_away_score: int = 0

    added_minutes: int | None = None

    commentary: bool = True


class LifecycleState(BaseModel):

    match_id: str

    home_team_id: int | None = None

    away_team_id: int | None = None

    phase: MatchPhase = MatchPhase.PRE_MATCH

    paused: bool = False

    resume_pending: bool = False

    pause_clock: int | None = None

    last_sequence: int = 0

    stats: MatchStats | None = None

    conditions: MatchConditions | None = None

    stadium: StadiumInfo | None = None

    tournament_id: int | None = None

    added_time_by_period: dict[int, int] = Field(
        default_factory=dict
    )

    events: list[LifecycleEvent] = Field(
        default_factory=list
    )
