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


from .models import (
    LineupPlayer,
    LineupSnapshot,
    SubstitutionEvent,
)


class LineupDetector:

    def __init__(self, database=None):
        self.database = database

        self.starting_lineups = {}
        self.current_lineups = {}
        self.events = {}

    def enrich_player(
        self,
        team_id: int,
        player: LineupPlayer
    ) -> LineupPlayer:

        if self.database is None:
            return player.model_copy(deep=True)

        data = player.model_dump()

        db_player = self.database.players.get(
            player.player_id
        )

        if db_player and not data["name"]:
            data["name"] = db_player["name"]

        roster = self.database.rosters.get(
            team_id, []
        )

        for assignment in roster:
            if assignment["player_id"] == player.player_id:

                if data["jersey_number"] is None:
                    data["jersey_number"] = (
                        assignment["jersey_number"]
                    )
                    data["jersey_source"] = "pesdb"

                break

        return LineupPlayer(**data)

    def enrich_snapshot(
        self,
        snapshot: LineupSnapshot
    ) -> LineupSnapshot:

        data = snapshot.model_dump()

        data["home_players"] = [
            self.enrich_player(
                snapshot.home_team_id, p
            )
            for p in snapshot.home_players
        ]

        data["away_players"] = [
            self.enrich_player(
                snapshot.away_team_id, p
            )
            for p in snapshot.away_players
        ]

        return LineupSnapshot(**data)

    def compare_team(
        self,
        previous_players,
        current_players,
        snapshot,
        team_id,
        side
    ):

        previous = {
            p.player_id: p
            for p in previous_players
        }

        current = {
            p.player_id: p
            for p in current_players
        }

        out_ids = previous.keys() - current.keys()
        in_ids = current.keys() - previous.keys()

        if not out_ids and not in_ids:
            return None

        if len(out_ids) != len(in_ids):
            return None

        return SubstitutionEvent(
            match_id=snapshot.match_id,
            team_id=team_id,
            side=side,

            period=snapshot.period,
            minute=snapshot.minute,
            second=snapshot.second,

            players_out=[
                previous[pid]
                for pid in sorted(out_ids)
            ],

            players_in=[
                current[pid]
                for pid in sorted(in_ids)
            ]
        )

    def process(
        self,
        snapshot: LineupSnapshot
    ) -> list[SubstitutionEvent]:

        snapshot = self.enrich_snapshot(snapshot)

        match_id = snapshot.match_id

        previous = self.current_lineups.get(
            match_id
        )

        # First observed lineup
        if previous is None:

            self.starting_lineups[match_id] = (
                snapshot.model_copy(deep=True)
            )

            self.current_lineups[match_id] = (
                snapshot.model_copy(deep=True)
            )

            self.events[match_id] = []

            return []

        # Reject inconsistent match identity
        if (
            previous.home_team_id
            != snapshot.home_team_id
            or previous.away_team_id
            != snapshot.away_team_id
        ):
            raise ValueError(
                "Team IDs changed for the same match"
            )

        # Ignore older snapshots
        previous_time = (
            previous.period,
            previous.minute,
            previous.second
        )

        current_time = (
            snapshot.period,
            snapshot.minute,
            snapshot.second
        )

        if current_time < previous_time:
            return []

        detected_events = []

        home_event = self.compare_team(
            previous.home_players,
            snapshot.home_players,
            snapshot,
            snapshot.home_team_id,
            "HOME"
        )

        away_event = self.compare_team(
            previous.away_players,
            snapshot.away_players,
            snapshot,
            snapshot.away_team_id,
            "AWAY"
        )

        if home_event:
            detected_events.append(home_event)

        if away_event:
            detected_events.append(away_event)

        self.current_lineups[match_id] = (
            snapshot.model_copy(deep=True)
        )

        self.events[match_id].extend(
            detected_events
        )

        return detected_events

    def get_starting_lineup(self, match_id):
        return self.starting_lineups.get(match_id)

    def get_current_lineup(self, match_id):
        return self.current_lineups.get(match_id)

    def get_events(self, match_id):
        return self.events.get(match_id, [])

    def reset(self, match_id):
        self.starting_lineups.pop(match_id, None)
        self.current_lineups.pop(match_id, None)
        self.events.pop(match_id, None)
