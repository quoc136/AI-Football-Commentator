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


class MatchContextService:

    def __init__(
        self,
        database,
        registry,
        lineup_detector,
        lifecycle_engine,
    ):

        self.database = database
        self.registry = registry
        self.lineup_detector = lineup_detector
        self.lifecycle_engine = lifecycle_engine

    @staticmethod
    def serialize(value):

        if value is None:
            return None

        if hasattr(value, "model_dump"):
            return value.model_dump(mode="json")

        if isinstance(value, list):
            return [
                MatchContextService.serialize(item)
                for item in value
            ]

        return value

    def get_team_info(self, team_id, fallback_name=None):

        team = None

        if team_id is not None:
            team = self.database.get_team(team_id)

        if team is None:

            return {
                "team_id": team_id,
                "name": fallback_name,
                "coach": None,
            }

        return {
            "team_id": team_id,
            "name": team["name"],
            "coach": team.get("coach"),
        }


    def build_context(self, match_id: str):

        # ==================================================
        # 1. Collect match data
        # ==================================================

        snapshot = self.registry.get_snapshot(match_id)

        lifecycle_state = self.lifecycle_engine.get_state(
            match_id
        )

        starting_lineup = (
            self.lineup_detector.get_starting_lineup(
                match_id
            )
        )

        current_lineup = (
            self.lineup_detector.get_current_lineup(
                match_id
            )
        )

        if (
            snapshot is None
            and lifecycle_state is None
            and starting_lineup is None
            and current_lineup is None
        ):
            return None

        # ==================================================
        # 2. Resolve team IDs
        # ==================================================

        home_team_id = None
        away_team_id = None

        if lifecycle_state is not None:

            home_team_id = lifecycle_state.home_team_id
            away_team_id = lifecycle_state.away_team_id

        lineup = current_lineup or starting_lineup

        if lineup is not None:

            if (
                home_team_id is not None
                and home_team_id != lineup.home_team_id
            ):
                raise ValueError("Home team ID mismatch")

            if (
                away_team_id is not None
                and away_team_id != lineup.away_team_id
            ):
                raise ValueError("Away team ID mismatch")

            home_team_id = lineup.home_team_id
            away_team_id = lineup.away_team_id

        # ==================================================
        # 3. Resolve team information
        # ==================================================

        home_team_name = (
            snapshot.get("home_team")
            if snapshot is not None
            else None
        )

        away_team_name = (
            snapshot.get("away_team")
            if snapshot is not None
            else None
        )

        home_team = self.get_team_info(
            home_team_id,
            home_team_name
        )

        away_team = self.get_team_info(
            away_team_id,
            away_team_name
        )

        # ==================================================
        # 4. Resolve stadium and tournament
        # ==================================================

        stadium = None
        tournament = None

        if lifecycle_state is not None:

            if lifecycle_state.stadium is not None:

                stadium = (
                    lifecycle_state.stadium.model_dump(
                        mode="json"
                    )
                )

            if lifecycle_state.tournament_id is not None:

                tournament = {
                    "tournament_id": (
                        lifecycle_state.tournament_id
                    ),
                    "name": None
                }

        # ==================================================
        # 5. Resolve score and match time
        # ==================================================

        score = None
        score_source = None
        match_time = None

        if (
            lifecycle_state is not None
            and lifecycle_state.stats is not None
        ):

            stats = lifecycle_state.stats

            score = {
                "home": stats.home_score,
                "away": stats.away_score,
            }

            score_source = "lifecycle"

            match_time = {
                "period": stats.period,
                "minute": stats.minute,
                "second": stats.second,
            }

        elif snapshot is not None:

            score = {
                "home": snapshot.get("home_score"),
                "away": snapshot.get("away_score"),
            }

            score_source = "match_snapshot"

            match_time = {
                "period": snapshot.get("period"),
                "minute": snapshot.get("minute"),
                "second": snapshot.get("second"),
            }

        # ==================================================
        # 6. Resolve lifecycle information
        # ==================================================

        lifecycle = None

        if lifecycle_state is not None:

            added_time = (
                lifecycle_state.added_time_by_period
            )

            lifecycle = {
                "phase": lifecycle_state.phase.value,

                "paused": lifecycle_state.paused,

                "last_sequence": (
                    lifecycle_state.last_sequence
                ),

                "added_time": {
                    "first_half": added_time.get(1),

                    "second_half": added_time.get(2),

                    "extra_time_first": added_time.get(3),

                    "extra_time_second": added_time.get(4),
                },
            }

        # ==================================================
        # 7. Collect match events
        # ==================================================

        goals = self.registry.get_events(match_id)

        substitutions = self.serialize(
            self.lineup_detector.get_events(match_id)
        )

        lifecycle_events = self.serialize(
            self.lifecycle_engine.get_events(match_id)
        )

        goals = goals or []
        substitutions = substitutions or []
        lifecycle_events = lifecycle_events or []

        # ==================================================
        # 8. Calculate event counts
        # ==================================================

        goal_count = len(goals)

        substitution_count = len(substitutions)

        lifecycle_event_count = len(lifecycle_events)

        total_event_count = (
            goal_count
            + substitution_count
            + lifecycle_event_count
        )

        # ==================================================
        # 9. Build unified match context
        # ==================================================

        return {
            "match_id": match_id,

            "teams": {
                "home": home_team,
                "away": away_team,
            },

            "stadium": stadium,

            "tournament": tournament,

            "score": score,

            "score_source": score_source,

            "match_time": match_time,

            "lifecycle": lifecycle,

            "starting_lineup": self.serialize(
                starting_lineup
            ),

            "current_lineup": self.serialize(
                current_lineup
            ),

            "goals": goals,

            "substitutions": substitutions,

            "lifecycle_events": lifecycle_events,

            "event_counts": {
                "goals": goal_count,

                "substitutions": substitution_count,

                "lifecycle": lifecycle_event_count,

                "total": total_event_count,
            },

            "data_availability": {
                "match_snapshot": snapshot is not None,

                "lifecycle": lifecycle_state is not None,

                "starting_lineup": (
                    starting_lineup is not None
                ),

                "current_lineup": (
                    current_lineup is not None
                ),

                "stadium": (
                    stadium is not None
                    and bool(stadium.get("name"))
                ),

                "tournament": tournament is not None,
            },
        }

