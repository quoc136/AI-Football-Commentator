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

"""Read-only projection of current normalized events; no slot guessing."""
from collections import Counter

LIVE = {1, 3, 5, 7}
FIELDS = ('goals', 'shots', 'off_target', 'hit_post', 'hit_crossbar',
          'saves', 'blocks', 'passes', 'fouls', 'own_goals')
SHOT_RESULTS = {'SHOT_OFF_TARGET': 'off_target', 'SHOT_HIT_POST': 'hit_post',
                'SHOT_HIT_CROSSBAR': 'hit_crossbar'}

def build_player_statistics(events, match_index=1, *, allow_observed_candidates=False):
    """Rebuild from latest snapshot, not a stream of historical upserts.

    Candidate identities are opt-in for offline diagnostics only.
    Defender identity must be supplied separately by an identity provider.
    """
    players = {}
    unresolved = Counter()
    current = {e['sequence']: e for e in events if e['match_index'] == match_index}

    def count(team, pid, name, confidence, field):
        if (team not in (0, 1) or type(pid) is not int or pid <= 0
                or confidence == 'unknown' or
                (confidence == 'observed_slot_candidate' and not allow_observed_candidates)):
            unresolved[field] += 1
            return
        key = (team, pid)
        p = players.setdefault(key, dict(team=team, player_id=pid, player_name=None,
            candidate_identity=False, statistics=dict.fromkeys(FIELDS, 0)))
        if name: p['player_name'] = name
        p['candidate_identity'] |= confidence == 'observed_slot_candidate'
        p['statistics'][field] += 1

    for e in sorted(current.values(), key=lambda e: e['sequence']):
        if e.get('phase') not in LIVE: continue
        kind, source = e['event_type'], e.get('source')
        a = e.get('attributes', {})
        actor = (e.get('team'), e.get('player_id'), e.get('player_name'), e.get('identity_confidence'))
        if source == 'goal' and kind == 'GOAL':
            if a.get('own_goal') is True:
                count(*actor, 'own_goals')
            elif a.get('scoring_team') == e.get('team') and a.get('own_goal') is False:
                count(*actor, 'goals')
        elif source == 'shot' and kind.startswith('SHOT_'):
            count(*actor, 'shots')
            if kind in SHOT_RESULTS: count(*actor, SHOT_RESULTS[kind])
            if kind in ('SHOT_SAVED', 'SHOT_BLOCKED'):
                count(a.get('defender_team'), a.get('defender_player_id'),
                      a.get('defender_player_name'), a.get('defender_identity_confidence'),
                      'saves' if kind == 'SHOT_SAVED' else 'blocks')
        elif source == 'ball' and kind.startswith('PASS_'):
            count(*actor, 'passes')
        elif source == 'foul' and kind == 'FOUL':
            count(*actor, 'fouls')
    for p in players.values():
        goals = p['statistics']['goals']
        p['goal_milestone'] = {2:'BRACE', 3:'HAT_TRICK', 4:'POKER'}.get(goals, 'FIVE_PLUS' if goals >= 5 else None)
    return dict(match_index=match_index, source='provisional_decoded_events',
                players=list(players.values()), unresolved=dict(unresolved))
