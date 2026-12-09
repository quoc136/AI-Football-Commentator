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


from app.models.event import MatchEvent, create_event_id


class EventDetector:

    @staticmethod
    def detect_score_changes(previous_match, current_match):

        events = []

        if previous_match is None:
            return events

        if previous_match["match_id"] != current_match["match_id"]:
            return events

        home_goals = (
            current_match["home_score"]
            - previous_match["home_score"]
        )

        for _ in range(max(0, home_goals)):

            events.append(
                MatchEvent(
                    event_id=create_event_id(),
                    match_id=current_match["match_id"],
                    event_type="goal",
                    team=current_match["home_team"],
                    minute=current_match["minute"],
                    second=current_match["second"],
                    description=(
                        f"{current_match['home_team']} scored a goal"
                    )
                )
            )

        away_goals = (
            current_match["away_score"]
            - previous_match["away_score"]
        )

        for _ in range(max(0, away_goals)):

            events.append(
                MatchEvent(
                    event_id=create_event_id(),
                    match_id=current_match["match_id"],
                    event_type="goal",
                    team=current_match["away_team"],
                    minute=current_match["minute"],
                    second=current_match["second"],
                    description=(
                        f"{current_match['away_team']} scored a goal"
                    )
                )
            )

        return events
