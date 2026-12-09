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


from dataclasses import dataclass, field

EVENT_PASS = 0x18

TEAM_HOME = 0
TEAM_AWAY = 1


@dataclass
class PassStatistics:
    home_passes: int = 0
    away_passes: int = 0

    _processed_sequences: set[int] = field(
        default_factory=set,
        repr=False
    )

    def process(
        self,
        sequence_id: int,
        event_code: int,
        team_side: int
    ) -> bool:

        if event_code != EVENT_PASS:
            return False

        if team_side not in (TEAM_HOME, TEAM_AWAY):
            return False

        if sequence_id in self._processed_sequences:
            return False

        self._processed_sequences.add(sequence_id)

        if team_side == TEAM_HOME:
            self.home_passes += 1
        else:
            self.away_passes += 1

        return True

    def get_statistics(self) -> dict:
        return {
            "home_passes": self.home_passes,
            "away_passes": self.away_passes,
            "total_passes": (
                self.home_passes + self.away_passes
            )
        }

    def reset(self):
        self.home_passes = 0
        self.away_passes = 0
        self._processed_sequences.clear()
