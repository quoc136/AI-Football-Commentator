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

"""Select actual match identities; the model supplies the narrative."""
def topics(context):
    meta = context.get('metadata') or {}
    starters = (context.get('lineup') or {}).get('starting_players') or {}
    for index, side in enumerate(('home', 'away')):
        team = meta.get(side) or {}
        group = starters.get(index, starters.get(str(index), starters.get(side, []))) or []
        for player in group:
            if not player or not player.get('name'): continue
            name = player['name']
            pid = player.get('player_id') or name
            for angle in ('career turning point', 'distinctive playing style', 'memorable career achievement'):
                yield 'story', f'player:{pid}:{angle}', dict(kind='player', name=name, team=team.get('name'), angle=angle)
        coach = team.get('coach') or {}
        if coach.get('name'):
            for angle in ('coaching philosophy', 'career turning point', 'memorable coaching achievement'):
                yield 'story', f"coach:{coach.get('id') or coach['name']}:{angle}", dict(kind='coach', name=coach['name'], team=team.get('name'), angle=angle)
    stadium = meta.get('stadium') or {}
    if isinstance(stadium, dict) and stadium.get('name'):
        for angle in ('architecture', 'history', 'distinctive atmosphere'):
            yield 'story', f"stadium:{stadium['name']}:{angle}", dict(kind='stadium', name=stadium['name'], angle=angle)
