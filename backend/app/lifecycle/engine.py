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
    MatchPhase,
    MatchStats,
    MatchConditions,
    StadiumInfo,
    ObservationType,
    LifecycleEventType,
    LifecycleObservation,
    LifecycleEvent,
    LifecycleState,
)

from app.intelligence.stadium_resolver import (
    StadiumResolver,
)


class MatchLifecycleEngine:

    PERIOD_LIMITS = {
        1: 45,
        2: 90,
        3: 105,
        4: 120,
    }

    ACTIVE_PHASES = {
        MatchPhase.FIRST_HALF,
        MatchPhase.SECOND_HALF,
        MatchPhase.EXTRA_TIME_FIRST,
        MatchPhase.EXTRA_TIME_SECOND,
    }

    PHASE_PERIODS = {
        MatchPhase.FIRST_HALF: 1,
        MatchPhase.SECOND_HALF: 2,
        MatchPhase.EXTRA_TIME_FIRST: 3,
        MatchPhase.EXTRA_TIME_SECOND: 4,
    }

    TERMINAL_PHASES = {
        MatchPhase.FULL_TIME,
        MatchPhase.POST_MATCH,
        MatchPhase.ABORTED,
    }

    def __init__(
        self,
        stadium_resolver: StadiumResolver | None = None
    ):

        self.matches: dict[str, LifecycleState] = {}

        self.stadium_resolver = stadium_resolver

    def get_state(self, match_id: str):

        return self.matches.get(match_id)

    def get_events(self, match_id: str):

        state = self.get_state(match_id)

        return state.events if state else []

    def reset(self, match_id: str):

        self.matches.pop(match_id, None)

    def _emit(
        self,
        state,
        event_type,
        commentary=True,
        added_minutes=None,
    ):

        stats = state.stats

        event = LifecycleEvent(
            event_type=event_type,
            match_id=state.match_id,
            sequence=state.last_sequence,
            phase=state.phase,

            period=stats.period if stats else None,
            minute=stats.minute if stats else None,
            second=stats.second if stats else None,

            home_score=stats.home_score if stats else 0,
            away_score=stats.away_score if stats else 0,

            pk_home_score=stats.pk_home_score if stats else 0,
            pk_away_score=stats.pk_away_score if stats else 0,

            added_minutes=added_minutes,
            commentary=commentary,
        )

        state.events.append(event)

        return event

    def _transition(
        self,
        state,
        phase,
        event_type,
        commentary=True,
    ):

        if state.phase == phase:
            return

        state.phase = phase
        state.paused = False
        state.resume_pending = False
        state.pause_clock = None

        self._emit(
            state,
            event_type,
            commentary=commentary,
        )

    def _detect_added_time(self, state):

        stats = state.stats

        if stats is None:
            return

        expected_period = self.PHASE_PERIODS.get(
            state.phase
        )

        if stats.period != expected_period:
            return

        limit = self.PERIOD_LIMITS.get(stats.period)

        if limit is None:
            return

        if stats.minute < limit:
            return

        added = stats.added_minutes

        if added is None:
            return

        previous = state.added_time_by_period.get(
            stats.period
        )

        if previous == added:
            return

        state.added_time_by_period[stats.period] = added

        self._emit(
            state,
            LifecycleEventType.ADDED_TIME_ANNOUNCED,
            commentary=added > 0,
            added_minutes=added,
        )

    def _handle_match_conditions(
        self,
        state: LifecycleState,
        conditions: MatchConditions
    ):

        # Stadium information can only be updated
        # during match preparation.
        if state.phase != MatchPhase.PRE_MATCH:
            return

        resolver = self.stadium_resolver

        if resolver is None:
            resolver = StadiumResolver(database=None)

        stadium_data = resolver.resolve(
            game_stadium_id=conditions.game_stadium_id,
            server_stadium_id=conditions.server_stadium_id,
            server_stadium_name=conditions.server_stadium_name,
            server_stadium_path=conditions.server_stadium_path,
            allow_database_fallback=(
                conditions.allow_database_fallback
                and self.stadium_resolver is not None
            )
        )

        state.conditions = conditions.model_copy(deep=True)

        state.stadium = StadiumInfo(**stadium_data)

        state.tournament_id = conditions.tournament_id


    def _handle_stats(self, state, stats: MatchStats):

        if state.phase in self.TERMINAL_PHASES:
            return

        state.stats = stats

        period = stats.period
        clock = stats.clock_seconds
        phase = state.phase

        if phase == MatchPhase.PRE_MATCH:

            if period == 1 and clock > 0:

                self._transition(
                    state,
                    MatchPhase.FIRST_HALF,
                    LifecycleEventType.MATCH_START,
                )

        elif phase == MatchPhase.HALF_TIME:

            if period == 2 and clock > 45 * 60:

                self._transition(
                    state,
                    MatchPhase.SECOND_HALF,
                    LifecycleEventType.SECOND_HALF_START,
                )

        elif phase == MatchPhase.EXTRA_TIME_BREAK:

            if period == 3 and clock > 90 * 60:

                self._transition(
                    state,
                    MatchPhase.EXTRA_TIME_FIRST,
                    LifecycleEventType.EXTRA_TIME_START,
                )

        elif phase == MatchPhase.EXTRA_TIME_HALF_TIME:

            if period == 4 and clock > 105 * 60:

                self._transition(
                    state,
                    MatchPhase.EXTRA_TIME_SECOND,
                    LifecycleEventType.EXTRA_TIME_SECOND_HALF_START,
                )

        elif phase == MatchPhase.PENALTY_BREAK:

            if period == 5:

                self._transition(
                    state,
                    MatchPhase.PENALTY_SHOOTOUT,
                    LifecycleEventType.PENALTY_SHOOTOUT_START,
                )

        # Resume only after MatchIdle and clock movement.
        if state.paused and state.resume_pending:

            expected = self.PHASE_PERIODS.get(
                state.phase
            )

            if (
                period == expected
                and state.pause_clock is not None
                and clock > state.pause_clock
            ):

                state.paused = False
                state.resume_pending = False
                state.pause_clock = None

                self._emit(
                    state,
                    LifecycleEventType.MATCH_RESUMED,
                    commentary=False,
                )

        self._detect_added_time(state)

    def _handle_half_time(self, state):

        stats = state.stats

        if stats is None:
            return

        phase = state.phase
        period = stats.period
        clock = stats.clock_seconds

        # End of first half.
        if (
            phase == MatchPhase.FIRST_HALF
            and period == 2
            and clock == 45 * 60
        ):

            self._transition(
                state,
                MatchPhase.HALF_TIME,
                LifecycleEventType.HALF_TIME,
            )

        # End of regulation time.
        elif (
            phase == MatchPhase.SECOND_HALF
            and period == 3
            and clock == 90 * 60
        ):

            self._transition(
                state,
                MatchPhase.EXTRA_TIME_BREAK,
                LifecycleEventType.REGULATION_END,
            )

        # End of first extra-time half.
        elif (
            phase == MatchPhase.EXTRA_TIME_FIRST
            and period == 4
            and clock == 105 * 60
        ):

            self._transition(
                state,
                MatchPhase.EXTRA_TIME_HALF_TIME,
                LifecycleEventType.EXTRA_TIME_HALF_TIME,
            )

        # End of extra time.
        elif (
            phase == MatchPhase.EXTRA_TIME_SECOND
            and period == 4
            and clock == 120 * 60
        ):

            self._transition(
                state,
                MatchPhase.PENALTY_BREAK,
                LifecycleEventType.EXTRA_TIME_END,
            )

    def _handle_resource(self, state, resource):

        filename = (
            resource
            .replace("\\", "/")
            .rsplit("/", 1)[-1]
            .lower()
        )

        if filename == "matchend.json":

            if state.phase == MatchPhase.FULL_TIME:
                state.phase = MatchPhase.POST_MATCH

            return

        if state.phase in self.TERMINAL_PHASES:
            return

        if filename == "matchhalftime.json":

            self._handle_half_time(state)

        elif filename == "matchresult.json":

            if state.stats is None:
                return

            self._transition(
                state,
                MatchPhase.FULL_TIME,
                LifecycleEventType.MATCH_END,
            )

        elif filename == "matchpause.json":

            if (
                state.phase in self.ACTIVE_PHASES
                and not state.paused
                and state.stats is not None
            ):

                state.paused = True
                state.resume_pending = False

                state.pause_clock = (
                    state.stats.clock_seconds
                )

                self._emit(
                    state,
                    LifecycleEventType.MATCH_PAUSED,
                    commentary=False,
                )

        elif filename == "matchidle.json":

            if state.paused:
                state.resume_pending = True

        elif filename in {
            "matchdiscontinue.json",
            "matchdiscontinueteam.json",
            "procexit.json",
        }:
            self._transition(
                state,
                MatchPhase.ABORTED,
                LifecycleEventType.MATCH_ABORTED,
                commentary=False,
            )

    def process(
        self,
        observation: LifecycleObservation,
    ) -> list[LifecycleEvent]:

        match_id = observation.match_id

        state = self.matches.get(match_id)

        if observation.kind == ObservationType.SET_TEAMS:

            # A match ID must be unique per match session.
            if state is not None:
                return []

            state = LifecycleState(
                match_id=match_id,
                home_team_id=observation.home_team_id,
                away_team_id=observation.away_team_id,
                last_sequence=observation.sequence,
            )

            self.matches[match_id] = state

            event = self._emit(
                state,
                LifecycleEventType.MATCH_PREPARATION,
            )

            return [event]

        if state is None:
            return []

        # Ignore duplicated or out-of-order observations.
        if observation.sequence <= state.last_sequence:
            return []

        state.last_sequence = observation.sequence

        previous_count = len(state.events)

        if observation.kind == ObservationType.MATCH_CONDITIONS:

            if observation.conditions is not None:

                self._handle_match_conditions(
                    state,
                    observation.conditions,
                )

        elif observation.kind == ObservationType.STATS:

            if observation.stats is not None:

                self._handle_stats(
                    state,
                    observation.stats,
                )

        elif observation.kind == ObservationType.RESOURCE:

            if (
                observation.stats is not None
                and state.phase not in self.TERMINAL_PHASES
            ):

                state.stats = observation.stats

            if observation.resource:

                self._handle_resource(
                    state,
                    observation.resource,
                )

        elif observation.kind == ObservationType.STATS_UNAVAILABLE:

            # Missing stats alone do not mean match end.
            pass

        return state.events[previous_count:]
