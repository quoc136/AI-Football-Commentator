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

"""V1.0: offline context derived from normalized events, not official game stats."""
from collections import Counter
from copy import deepcopy

PHASES={0:'PRE_MATCH',1:'FIRST_HALF',2:'HALF_TIME',3:'SECOND_HALF',4:'EXTRA_TIME_BREAK',5:'EXTRA_TIME_FIRST',6:'EXTRA_TIME_HALF_TIME',7:'EXTRA_TIME_SECOND',8:'PENALTY_BREAK',9:'PENALTY_SHOOTOUT',10:'FULL_TIME'}

def _count(stats,e):
    kind=e['event_type']; a=e.get('attributes',{})
    stats[kind]+=1
    if kind.startswith('SHOT_'): stats['shots']+=1
    if kind.startswith('PASS_'): stats['passes']+=1
    if kind=='FOUL':
        if a.get('penalty_awarded') is True: stats['penalties_awarded']+=1
        if a.get('card') in ('YELLOW_CARD','SECOND_YELLOW_CARD'): stats['yellow_cards']+=1
        if a.get('sent_off') is True: stats['sent_off']+=1

class MatchContextEngine:
    def __init__(self,match_index=1,recent_limit=20):
        if recent_limit<1: raise ValueError('recent_limit must be positive')
        self.match_index=match_index; self.recent_limit=recent_limit
        self._events={}; self._teams={t:Counter() for t in (0,1)}; self._players={}; self._identities={}; self._score=[0,0]; self._shootout=[0,0]; self._goals=[]; self._last_touch=None; self._phase=None; self._tick=None
    def apply(self,event):
        e=deepcopy(event)
        if e['match_index']!=self.match_index: raise ValueError('Wrong match')
        seq=e['sequence']
        if seq in self._events:
            if self._events[seq]!=e: raise ValueError('Conflicting duplicate sequence')
            return False
        if self._events and seq<=next(reversed(self._events)): raise ValueError('Out of order event')
        kind=e['event_type']; t=e.get('team'); a=e.get('attributes',{}); phase=e['phase']; scoring=a.get('scoring_team')
        if kind in ('GOAL','SHOOTOUT_GOAL') and (scoring not in (0,1) or (kind=='SHOOTOUT_GOAL')!=(phase==9)): raise ValueError('Invalid goal attribution')
        self._events[seq]=e
        if phase!=self._phase: self._last_touch=None
        self._phase=phase; self._tick=e.get('tick')
        if t in (0,1):
            _count(self._teams[t],e)
            pid=e.get('player_id')
            if pid is not None:
                key=(t,pid); _count(self._players.setdefault(key,Counter()),e)
                self._identities[key]=e.get('player_name')
        if kind=='BALL_TOUCH': self._last_touch=e
        if kind in ('GOAL','SHOOTOUT_GOAL'):
            (self._shootout if kind=='SHOOTOUT_GOAL' else self._score)[scoring]+=1
            self._goals.append(e)
        return True
    def context(self):
        events=list(self._events.values())
        return deepcopy(dict(match_index=self.match_index,score={'team_0':self._score[0],'team_1':self._score[1]},shootout_score={'team_0':self._shootout[0],'team_1':self._shootout[1]},phase=PHASES.get(self._phase,'UNKNOWN'),native_tick=self._tick,clock=None,score_source='decoded_goals_candidate',statistics_source='decoded_events_not_official',event_count=len(events),team_statistics={str(t):dict(s) for t,s in self._teams.items()},player_statistics=[dict(team=t,player_id=p,player_name=self._identities[t,p],statistics=dict(s)) for (t,p),s in self._players.items()],last_touch=self._last_touch,goal_history=self._goals,recent_events=events[-self.recent_limit:]))

def build_match_contexts(result,recent_limit=20):
    engines={i:MatchContextEngine(i,recent_limit) for i in range(1,result['match_count']+1)}
    for e in result['events']: engines[e['match_index']].apply(e)
    return {'matches':[engine.context() for engine in engines.values()]}

if __name__=='__main__':
    import argparse,json
    from pathlib import Path
    p=argparse.ArgumentParser(); p.add_argument('events',type=Path); p.add_argument('--output',type=Path,required=True); args=p.parse_args()
    args.output.write_text(json.dumps(build_match_contexts(json.loads(args.events.read_text(encoding='utf-8'))),ensure_ascii=False,indent=2),encoding='utf-8')
