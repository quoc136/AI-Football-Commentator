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

"""Match-scoped roster lookup; no game memory access or lineup mutation."""
from copy import deepcopy


class FullRosterCache:
    def __init__(self, match_index, home_team, away_team, rows, starting_xi, profiles):
        if type(match_index) is not int or match_index < 1:
            raise ValueError('Invalid match index')
        self.match_index = match_index
        self._players = {}
        self._xi = {}
        teams = {0: home_team, 1: away_team}
        if any(type(t) is not int or t <= 0 for t in teams.values()) or home_team == away_team:
            raise ValueError('Invalid teams')
        ids = set()
        for row in rows:
            t, s, p = (row[k] for k in ('team', 'slot', 'player_id'))
            if any(type(v) is not int for v in (t,s,p)) or t not in teams or not 0 <= s < 40 or p < 0:
                raise ValueError('Invalid roster row')
            if not p:
                continue
            if (t,s) in self._players or (t,p) in ids:
                raise ValueError('Duplicate roster identity')
            profile = profiles.resolve(p)
            if profile is None:
                raise ValueError(f'Unknown player ID {p}')
            ids.add((t,p))
            self._players[t,s] = dict(profile, team=t, team_id=teams[t], slot=s, player_id=p)
        for row in starting_xi:
            t, pos, s = (row[k] for k in ('team','position','slot'))
            if any(type(v) is not int for v in (t,pos,s)) or (t,s) not in self._players or not 0 <= pos < 11 or (t,pos) in self._xi:
                raise ValueError('Invalid starting XI')
            if row.get('player_id', self._players[t,s]['player_id']) != self._players[t,s]['player_id']:
                raise ValueError('XI identity mismatch')
            self._xi[t,pos] = s
        for t in teams:
            slots = [s for (team,_),s in self._xi.items() if team == t]
            if len(slots) != 11 or len(set(slots)) != 11:
                raise ValueError('Expected eleven unique starters per team')

    def __len__(self):
        return len(self._players)

    def resolve(self, team, slot):
        if type(team) is not int or type(slot) is not int:
            return None
        return deepcopy(self._players.get((team,slot)))

    def starting_slots(self, team):
        return tuple(self._xi[team,p] for p in range(11))

    def enrich_event(self, event):
        if event.get('match_index') != self.match_index:
            raise ValueError('Event belongs to another match')
        out = deepcopy(event)
        def identity(team, slot):
            p = self.resolve(team,slot)
            return dict(player_id=p['player_id'] if p else None,
                        player_name=p.get('name') if p else None,
                        identity_confidence='observed_slot_candidate' if p else 'unknown')
        out.update(identity(out.get('team'),out.get('player_slot')))
        if out.get('source') == 'ball' and out.get('event_type', '').startswith('PASS_'):
            a = out['attributes']
            # Expose a confirmed teammate touch, not an intended target or opponent.
            receiver = self.resolve(a.get('receiver_team'), a.get('receiver_slot')) if out['event_type'] == 'PASS_COMPLETED' else None
            a.update(receiver_player_id=receiver['player_id'] if receiver else None,
                     receiver_player_name=receiver.get('name') if receiver else None,
                     receiver_identity_confidence='observed_slot_candidate' if receiver else 'unknown')
        if out.get('event_type') == 'SUBSTITUTION':
            for pair in out['attributes']['substitutions']:
                for direction in ('in','out'):
                    info = identity(pair['team'],pair[f'player_{direction}_slot'])
                    for key,value in info.items():
                        pair[f'{direction}_{key}'] = value
        return out
