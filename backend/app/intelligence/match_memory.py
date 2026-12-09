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


from app.models.event import MatchEvent


class MatchMemory:

    def __init__(self, max_events=50):
        self.match_id = None
        self.events = []
        self.max_events = max_events

    def reset(self, match_id):
        """Reset memory when a new match starts."""
        self.match_id = match_id
        self.events = []

    def add_events(self, events):
        """Store newly detected match events."""
        self.events.extend(events)

        # Keep only the latest events
        self.events = self.events[-self.max_events:]

    def get_events(self):
        """Return all events currently stored."""
        return [
            event.model_dump()
            for event in self.events
        ]

    def build_context(self, current_match):
        """Build match context for AI commentary."""

        return {
            "match_id": current_match["match_id"],
            "teams": {
                "home": current_match["home_team"],
                "away": current_match["away_team"]
            },
            "score": {
                "home": current_match["home_score"],
                "away": current_match["away_score"]
            },
            "match_time": {
                "minute": current_match["minute"],
                "second": current_match["second"],
                "period": current_match["period"]
            },
            "total_events": len(self.events),
            "recent_events": self.get_events()
        }
