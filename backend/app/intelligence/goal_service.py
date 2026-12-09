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


from app.models.event import (
    MatchEvent,
    create_event_id,
)

from app.lifecycle.models import (
    MatchPhase,
    ObservationType,
)

from app.intelligence.own_goal_detector import (
    OwnGoalDetector,
    GoalType,
)


class GoalService:

    ACTIVE_PHASES = {
        MatchPhase.FIRST_HALF,
        MatchPhase.SECOND_HALF,
        MatchPhase.EXTRA_TIME_FIRST,
        MatchPhase.EXTRA_TIME_SECOND,
    }

    TERMINAL_PHASES = {
        MatchPhase.FULL_TIME,
        MatchPhase.POST_MATCH,
        MatchPhase.ABORTED,
    }

    PHASE_PERIODS = {
        MatchPhase.FIRST_HALF: 1,
        MatchPhase.SECOND_HALF: 2,
        MatchPhase.EXTRA_TIME_FIRST: 3,
        MatchPhase.EXTRA_TIME_SECOND: 4,
    }

    def __init__(
        self,
        database,
        registry,
        own_goal_detector=None,
    ):

        self.database = database
        self.registry = registry

        self.own_goal_detector = (
            own_goal_detector
            if own_goal_detector is not None
            else OwnGoalDetector()
        )

        self.previous_stats = {}

        self.managed_matches = set()

    # ==========================================
    # Match ownership
    # ==========================================

    def is_managed(self, match_id: str) -> bool:

        return match_id in self.managed_matches

    # ==========================================
    # Resolve team name
    # ==========================================

    def get_team_name(
        self,
        team_id,
        fallback_name,
    ):

        if (
            self.database is not None
            and team_id is not None
        ):

            team = self.database.get_team(
                team_id
            )

            if team and team.get("name"):
                return team["name"]

        return fallback_name

    # ==========================================
    # Match management
    # ==========================================

    def start_match(self, match_id: str):

        self.reset(match_id)

        self.managed_matches.add(match_id)

    def close_match(self, match_id: str):

        self.previous_stats.pop(
            match_id,
            None,
        )

        self.own_goal_detector.close_match(
            match_id
        )

        # Keep ownership to prevent legacy
        # snapshots from creating late goals.

    def reset(self, match_id: str):

        self.previous_stats.pop(
            match_id,
            None,
        )

        self.managed_matches.discard(
            match_id
        )

        self.own_goal_detector.reset(
            match_id
        )

    # ==========================================
    # Register resource
    # ==========================================

    def _handle_resource(
        self,
        observation,
        state,
    ):

        stats = observation.stats

        if stats is None:
            return

        if not observation.resource:
            return

        previous = self.previous_stats.get(
            observation.match_id
        )

        if previous is None:
            return

        if (
            stats.period
            != self.PHASE_PERIODS.get(state.phase)
        ):
            return

        if previous.period != stats.period:
            return

        # Resource must refer to the currently
        # observed score before the goal.

        if (
            stats.home_score != previous.home_score
            or stats.away_score != previous.away_score
        ):
            return

        self.own_goal_detector.register_resource(
            match_id=observation.match_id,
            sequence=observation.sequence,
            period=stats.period,
            minute=stats.minute,
            second=stats.second,
            home_score=stats.home_score,
            away_score=stats.away_score,
            resource=observation.resource,
        )

    # ==========================================
    # Handle score observations
    # ==========================================

    def _handle_stats(
        self,
        observation,
        state,
    ):

        match_id = observation.match_id

        stats = observation.stats

        if stats is None:
            return []

        expected_period = self.PHASE_PERIODS.get(
            state.phase
        )

        if stats.period != expected_period:

            self.own_goal_detector.clear_pending(
                match_id
            )

            return []

        previous = self.previous_stats.get(
            match_id
        )

        # First valid observation is a baseline.

        if previous is None:

            self.previous_stats[match_id] = (
                stats.model_copy(deep=True)
            )

            return []

        # Do not correlate goals across periods.

        if previous.period != stats.period:

            self.own_goal_detector.clear_pending(
                match_id
            )

            self.previous_stats[match_id] = (
                stats.model_copy(deep=True)
            )

            return []

        # Update the baseline for the next sample.

        self.previous_stats[match_id] = (
            stats.model_copy(deep=True)
        )

        home_delta = (
            stats.home_score
            - previous.home_score
        )

        away_delta = (
            stats.away_score
            - previous.away_score
        )

        if home_delta == 0 and away_delta == 0:

            if (
                stats.clock_seconds
                < previous.clock_seconds
            ):

                self.own_goal_detector.clear_pending(
                    match_id
                )

            return []

        if (
            stats.clock_seconds
            < previous.clock_seconds
        ):

            self.own_goal_detector.clear_pending(
                match_id
            )

            return []

        home_team_id = state.home_team_id
        away_team_id = state.away_team_id

        if (
            home_team_id is None
            or away_team_id is None
        ):

            self.own_goal_detector.clear_pending(
                match_id
            )

            return []

        classification = (
            self.own_goal_detector.classify_score_change(
                match_id=match_id,
                sequence=observation.sequence,
                period=stats.period,
                minute=stats.minute,
                second=stats.second,
                home_team_id=home_team_id,
                away_team_id=away_team_id,
                previous_home_score=previous.home_score,
                previous_away_score=previous.away_score,
                home_score=stats.home_score,
                away_score=stats.away_score,
            )
        )

        if classification is None:
            return []

        # Resolve names from PES Database.

        home_name = self.get_team_name(
            home_team_id,
            "Home team",
        )

        away_name = self.get_team_name(
            away_team_id,
            "Away team",
        )

        if home_delta == 1:

            scoring_team_name = home_name
            opposite_team_name = away_name

        else:

            scoring_team_name = away_name
            opposite_team_name = home_name

        own_goal_team_name = None
        own_goal_type = None

        # Build a single goal event.

        if classification.goal_type == GoalType.OWN_GOAL:

            own_goal_team_name = opposite_team_name

            own_goal_type = "UNKNOWN"

            description = (
                f"{own_goal_team_name} scored "
                f"an own goal. "
                f"Goal awarded to {scoring_team_name}."
            )

        else:

            description = (
                f"Goal awarded to {scoring_team_name}."
            )

        event = MatchEvent(
            event_id=create_event_id(),
            match_id=match_id,
            event_type="goal",

            team=scoring_team_name,
            player=None,
            player_id=None,

            goal_type=classification.goal_type.value,

            scoring_team_id=(
                classification.scoring_team_id
            ),

            own_goal_team_id=(
                classification.own_goal_team_id
            ),

            own_goal_team_name=own_goal_team_name,
            own_goal_type=own_goal_type,

            period=stats.period,
            minute=stats.minute,
            second=stats.second,

            home_score=stats.home_score,
            away_score=stats.away_score,

            sequence=observation.sequence,

            source=classification.source,
            resource=classification.resource,

            description=description,
        )

        self.registry.add_events(
            match_id,
            [event],
        )

        return [event]

    # ==========================================
    # Main observation processor
    # ==========================================

    def process(
        self,
        observation,
        state,
    ):

        match_id = observation.match_id

        if observation.kind == ObservationType.SET_TEAMS:

            self.start_match(match_id)

            return []

        if not self.is_managed(match_id):
            return []

        if state.phase in self.TERMINAL_PHASES:

            self.close_match(match_id)

            return []

        if state.phase not in self.ACTIVE_PHASES:

            self.previous_stats.pop(
                match_id,
                None,
            )

            self.own_goal_detector.clear_pending(
                match_id
            )

            return []

        if state.paused:

            self.own_goal_detector.clear_pending(
                match_id
            )

            return []

        if observation.kind == ObservationType.RESOURCE:

            self._handle_resource(
                observation,
                state,
            )

            return []

        if observation.kind == ObservationType.STATS:

            return self._handle_stats(
                observation,
                state,
            )

        return []
