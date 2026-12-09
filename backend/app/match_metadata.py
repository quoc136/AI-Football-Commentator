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

"""Static game identities, loaded once; never infer real-world identities."""
from .pesdb.loader import PESDatabase, DATABASE_DIR
from .intelligence.stadium_resolver import StadiumResolver

class MatchMetadata:
    def __init__(self, database_dir=DATABASE_DIR, tournaments=None):
        self.database = PESDatabase(database_dir)
        self.errors = {}
        self.tournaments = dict(tournaments or {})
        for name in ('teams', 'coaches', 'stadiums'):
            try:
                if name == 'stadiums' and not (self.database.database_dir / 'Stadium.raw').is_file():
                    raise FileNotFoundError('Stadium.raw unavailable')
                getattr(self.database, 'load_'+name)()
            except (OSError, ValueError) as exc:
                getattr(self.database, name).clear()
                self.errors[name] = str(exc)
        self.stadium_resolver = StadiumResolver(self.database)

    def team(self, team_id):
        team = self.database.teams.get(team_id, {})
        coach_id = team.get('coach_id')
        coach = self.database.coaches.get(coach_id, {})
        return dict(id=team_id, name=team.get('name') or None,
                    coach=dict(id=coach_id, name=coach.get('name') or None,
                               source='pesdb' if coach.get('name') else None))

    def context(self, home, away, lifecycle):
        lifecycle = lifecycle or {}
        tid = lifecycle.get('tournament_id')
        return dict(home=self.team(home), away=self.team(away),
                    stadium=lifecycle.get('stadium'),
                    tournament=dict(id=tid, name=self.tournaments.get(tid)),
                    metadata_errors=dict(self.errors))
