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


import re

from dataclasses import dataclass
from enum import Enum


class GoalType(str, Enum):
    UNKNOWN = "UNKNOWN"
    OWN_GOAL = "OWN_GOAL"


@dataclass(frozen=True)
class PendingOwnGoal:

    match_id: str
    sequence: int

    period: int
    minute: int
    second: int

    home_score: int
    away_score: int

    resource: str

    @property
    def clock_seconds(self) -> int:
        return self.minute * 60 + self.second


@dataclass(frozen=True)
class GoalClassification:

    goal_type: GoalType

    scoring_team_id: int
    own_goal_team_id: int | None = None

    source: str = "score_change"
    resource: str | None = None


class OwnGoalDetector:

    OWN_GOAL_PATTERN = re.compile(
        r"_owngoal_.*\.fdc$",
        re.IGNORECASE
    )

    VALID_PERIODS = {1, 2, 3, 4}

    def __init__(
        self,
        max_clock_gap: int = 5
    ):

        if max_clock_gap < 0:
            raise ValueError(
                "max_clock_gap must be >= 0"
            )

        self.max_clock_gap = max_clock_gap

        self.pending: dict[
            str, PendingOwnGoal
        ] = {}

        self.last_sequences: dict[
            str, int
        ] = {}

        self.closed_matches: set[str] = set()

    # ======================================
    # Resource validation
    # ======================================

    @classmethod
    def is_own_goal_resource(
        cls,
        resource: str
    ) -> bool:

        if not isinstance(resource, str):
            return False

        return bool(
            cls.OWN_GOAL_PATTERN.search(
                resource
            )
        )

    # ======================================
    # Observation validation
    # ======================================

    @staticmethod
    def _valid_clock(
        minute: int,
        second: int
    ) -> bool:

        return (
            minute >= 0
            and 0 <= second <= 59
        )

    def _accept_sequence(
        self,
        match_id: str,
        sequence: int
    ) -> bool:

        if match_id in self.closed_matches:
            return False

        if sequence <= 0:
            return False

        previous = self.last_sequences.get(
            match_id,
            0
        )

        if sequence <= previous:
            return False

        self.last_sequences[match_id] = sequence

        return True

    # ======================================
    # Register Own Goal resource
    # ======================================

    def register_resource(
        self,
        match_id: str,
        sequence: int,
        period: int,
        minute: int,
        second: int,
        home_score: int,
        away_score: int,
        resource: str
    ) -> bool:

        if not self.is_own_goal_resource(
            resource
        ):
            return False

        if period not in self.VALID_PERIODS:
            return False

        if not self._valid_clock(
            minute,
            second
        ):
            return False

        if home_score < 0 or away_score < 0:
            return False

        if not self._accept_sequence(
            match_id,
            sequence
        ):
            return False

        existing = self.pending.get(match_id)

        # Do not refresh an existing signal
        # for the same period and score.
        if existing is not None:

            same_situation = (
                existing.period == period
                and existing.home_score == home_score
                and existing.away_score == away_score
            )

            if same_situation:
                return False

        self.pending[match_id] = PendingOwnGoal(
            match_id=match_id,
            sequence=sequence,
            period=period,
            minute=minute,
            second=second,
            home_score=home_score,
            away_score=away_score,
            resource=resource
        )

        return True

    # ======================================
    # Classify a score change
    # ======================================

    def classify_score_change(
        self,
        match_id: str,
        sequence: int,
        period: int,
        minute: int,
        second: int,
        home_team_id: int,
        away_team_id: int,
        previous_home_score: int,
        previous_away_score: int,
        home_score: int,
        away_score: int
    ) -> GoalClassification | None:

        if not self._valid_clock(
            minute,
            second
        ):
            return None

        if min(
            previous_home_score,
            previous_away_score,
            home_score,
            away_score
        ) < 0:
            return None

        if home_team_id == away_team_id:
            return None

        if not self._accept_sequence(
            match_id,
            sequence
        ):
            return None

        # Exclude penalty shootouts.
        if period not in self.VALID_PERIODS:

            self.pending.pop(
                match_id,
                None
            )

            return None

        home_delta = (
            home_score - previous_home_score
        )

        away_delta = (
            away_score - previous_away_score
        )

        # No score change.
        if home_delta == 0 and away_delta == 0:
            return None

        # Accept only one confirmed goal.
        if home_delta == 1 and away_delta == 0:

            scoring_team_id = home_team_id
            opposite_team_id = away_team_id

        elif away_delta == 1 and home_delta == 0:

            scoring_team_id = away_team_id
            opposite_team_id = home_team_id

        else:

            # Score rollback or ambiguous change.
            self.pending.pop(
                match_id,
                None
            )

            return None

        # Consume the signal only once.
        pending = self.pending.pop(
            match_id,
            None
        )

        unknown_goal = GoalClassification(
            goal_type=GoalType.UNKNOWN,
            scoring_team_id=scoring_team_id
        )

        if pending is None:
            return unknown_goal

        # Must belong to the same period.
        if pending.period != period:
            return unknown_goal

        # Must precede the score change.
        if pending.sequence >= sequence:
            return unknown_goal

        # Must match the score before the goal.
        if (
            pending.home_score
            != previous_home_score
            or pending.away_score
            != previous_away_score
        ):
            return unknown_goal

        current_clock = minute * 60 + second

        clock_gap = (
            current_clock
            - pending.clock_seconds
        )

        # Reject expired or reversed clock.
        if not (
            0 <= clock_gap <= self.max_clock_gap
        ):
            return unknown_goal

        return GoalClassification(
            goal_type=GoalType.OWN_GOAL,
            scoring_team_id=scoring_team_id,
            own_goal_team_id=opposite_team_id,
            source="own_goal_resource",
            resource=pending.resource
        )

    # ======================================
    # Match state management
    # ======================================

    def get_pending(
        self,
        match_id: str
    ) -> PendingOwnGoal | None:

        return self.pending.get(match_id)

    def clear_pending(
        self,
        match_id: str
    ) -> None:

        self.pending.pop(
            match_id,
            None
        )

    def close_match(
        self,
        match_id: str
    ) -> None:

        self.clear_pending(match_id)

        self.last_sequences.pop(
            match_id,
            None
        )

        self.closed_matches.add(match_id)

    def reset(
        self,
        match_id: str
    ) -> None:

        self.clear_pending(match_id)

        self.last_sequences.pop(
            match_id,
            None
        )

        self.closed_matches.discard(
            match_id
        )
