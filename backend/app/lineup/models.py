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


from pydantic import BaseModel, Field, model_validator


class LineupPlayer(BaseModel):
    player_id: int = Field(gt=0)
    slot: int = Field(ge=0, le=21)

    name: str | None = None
    jersey_number: int | None = None
    jersey_source: str | None = None


class LineupSnapshot(BaseModel):
    match_id: str

    home_team_id: int
    away_team_id: int

    period: int = Field(ge=1)
    minute: int = Field(ge=0)
    second: int = Field(ge=0, le=59)

    home_players: list[LineupPlayer]
    away_players: list[LineupPlayer]

    @model_validator(mode="after")
    def validate_lineup(self):
        for players, expected_slots in (
            (self.home_players, set(range(11))),
            (self.away_players, set(range(11, 22))),
        ):
            if len(players) != 11:
                raise ValueError(
                    "Expected 11 players per team"
                )

            ids = {p.player_id for p in players}
            slots = {p.slot for p in players}

            if len(ids) != 11:
                raise ValueError("Duplicate player ID")

            if slots != expected_slots:
                raise ValueError("Invalid player slots")

        return self


class SubstitutionEvent(BaseModel):
    event_type: str = "SUBSTITUTION"

    match_id: str
    team_id: int
    side: str

    period: int
    minute: int
    second: int

    players_out: list[LineupPlayer]
    players_in: list[LineupPlayer]
