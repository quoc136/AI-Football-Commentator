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

"""Match-scoped lineup projection from ordered substitution events."""
from copy import deepcopy


class ActiveLineupManager:
    def __init__(self, roster):
        self.roster = roster
        self.match_index = roster.match_index
        self._starting = {t: tuple(roster.starting_slots(t)) for t in (0, 1)}
        self._active = dict(self._starting)
        self._history = {}

    def active_slots(self, team):
        return self._active[team]

    def starting_slots(self, team):
        return self._starting[team]

    def active_players(self, team):
        return [self.roster.resolve(team, s) for s in self.active_slots(team)]

    def history(self):
        return deepcopy(list(self._history.values()))

    def apply(self, event):
        """Return True for new substitution, False for identical replay/non-sub.

        Reject conflicts atomically. Positions are inherited from outgoing slots,
        not live tactical positions. Rebuild from roster on upstream corrections.
        """
        if event.get('match_index') != self.match_index:
            raise ValueError('Wrong match')
        if event.get('event_type') != 'SUBSTITUTION':
            return False
        seq = event.get('sequence')
        if type(seq) is not int or seq < 1:
            raise ValueError('Invalid sequence')
        pairs = event.get('attributes', {}).get('substitutions')
        if not isinstance(pairs, list) or not pairs:
            raise ValueError('Missing substitutions')
        normalized = []
        for p in pairs:
            t, i, o = (p[k] for k in ('team','player_in_slot','player_out_slot'))
            if any(type(v) is not int for v in (t,i,o)) or t not in (0,1) or i == o:
                raise ValueError('Invalid substitution')
            normalized.append(dict(team=t,player_in_slot=i,player_out_slot=o))
        record = dict(sequence=seq, substitutions=normalized)
        if seq in self._history:
            if self._history[seq] != record:
                raise ValueError('Conflicting substitution replay')
            return False
        if self._history and seq < next(reversed(self._history)):
            raise ValueError('Out-of-order substitution')
        updated = dict(self._active)
        seen = set()
        for p in normalized:
            t,i,o = (p[k] for k in ('team','player_in_slot','player_out_slot'))
            if ((t,i) in seen or (t,o) in seen or o not in self._active[t]
                    or i in self._active[t] or self.roster.resolve(t,i) is None):
                raise ValueError('Substitution inconsistent with lineup')
            seen.update(((t,i),(t,o)))
            updated[t] = tuple(i if s == o else s for s in updated[t])
        self._active = updated
        self._history[seq] = record
        return True
