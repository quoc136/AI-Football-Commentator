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


class PlayerStats(BaseModel):
    match_id: str
    player_id: str
    player_name: str
    team: str
    position: str

    minutes_played: int = Field(ge=0)

    goals: int = Field(default=0, ge=0)
    assists: int = Field(default=0, ge=0)

    passes_attempted: int = Field(default=0, ge=0)
    passes_completed: int = Field(default=0, ge=0)

    shots: int = Field(default=0, ge=0)
    shots_on_target: int = Field(default=0, ge=0)

    tackles: int = Field(default=0, ge=0)
    interceptions: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def validate_statistics(self):
        if self.passes_completed > self.passes_attempted:
            raise ValueError(
                "Completed passes cannot exceed attempted passes"
            )

        if self.shots_on_target > self.shots:
            raise ValueError(
                "Shots on target cannot exceed total shots"
            )

        return self
