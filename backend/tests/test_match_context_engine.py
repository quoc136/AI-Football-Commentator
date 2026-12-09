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

import pytest
try:
    from app.match_context_engine import MatchContextEngine,build_match_contexts
except ModuleNotFoundError:
    from match_context_engine import MatchContextEngine,build_match_contexts

def event(seq,kind='BALL_TOUCH',team=1,phase=3,match=1,**attrs):
    return dict(match_index=match,sequence=seq,event_type=kind,team=team,phase=phase,tick=seq,player_id=123,player_name='Player',attributes=attrs)

def test_goal_once():
    m=MatchContextEngine(); m.apply(event(1,'FREE_KICK')); m.apply(event(2,'SHOT_GOAL')); g=event(3,'GOAL',scoring_team=1); m.apply(g); assert not m.apply(g); assert m.context()['score']=={'team_0':0,'team_1':1}
def test_own_goal():
    m=MatchContextEngine(); m.apply(event(1,'GOAL',team=0,scoring_team=1,own_goal=True)); assert m.context()['score']['team_1']==1
def test_shootout():
    m=MatchContextEngine(); m.apply(event(1,'SHOOTOUT_GOAL',phase=9,scoring_team=1)); assert m.context()['shootout_score']['team_1']==1 and m.context()['score']['team_1']==0
def test_unknown_goal():
    m=MatchContextEngine(); m.apply(event(1,'GOAL_UNKNOWN')); assert m.context()['score']['team_1']==0
def test_stats():
    m=MatchContextEngine(); m.apply(event(1,'PASS_OFFSIDE')); m.apply(event(2,'OFFSIDE')); m.apply(event(3,'FOUL',penalty_awarded=True,card='SECOND_YELLOW_CARD',sent_off=True)); m.apply(event(4,'PENALTY_KICK')); s=m.context()['team_statistics']['1']; assert s['passes']==1 and s['FOUL']==1 and s['penalties_awarded']==1 and s['yellow_cards']==1 and s['sent_off']==1

def test_recent():
    m=MatchContextEngine(recent_limit=2); [m.apply(event(i)) for i in range(1,4)]; assert len(m.context()['recent_events'])==2 and m.context()['last_touch']['sequence']==3

def test_phase():
    m=MatchContextEngine(); m.apply(event(1)); m.apply(event(2,'FOUL',phase=5)); assert m.context()['last_touch'] is None and m.context()['clock'] is None

def test_conflict():
    m=MatchContextEngine(); m.apply(event(2));
    with pytest.raises(ValueError): m.apply(event(2,'FOUL'))
    with pytest.raises(ValueError): m.apply(event(1))

def test_isolation():
    r=build_match_contexts(dict(match_count=2,events=[event(1,'GOAL',scoring_team=1),event(2,match=2)])); assert r['matches'][1]['score']['team_1']==0

def test_unknown_identity():
    m=MatchContextEngine(); e=event(1); e['player_id']=None; m.apply(e); assert m.context()['player_statistics']==[]

def test_copy():
    m=MatchContextEngine(); e=event(1); m.apply(e); e['team']=0; c=m.context(); c['last_touch']['team']=0; assert m.context()['last_touch']['team']==1

def test_invalid_goal():
    m=MatchContextEngine();
    with pytest.raises(ValueError): m.apply(event(1,'GOAL',scoring_team=None))
    assert m.context()['event_count']==0
