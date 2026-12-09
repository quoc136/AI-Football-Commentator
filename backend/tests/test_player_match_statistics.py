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

from app.player_match_statistics import build_player_statistics as build

def event(seq, kind='GOAL', source='goal', pid=47287, phase=1, match=1, **attrs):
    return dict(sequence=seq, match_index=match, phase=phase, event_type=kind,
                source=source, team=0, player_id=pid, player_name='Kane',
                attributes={'own_goal':False,'scoring_team':0, **attrs})

def test_hat_trick_no_double_count():
    es=[event(i) for i in range(1,4)]+[event(4,'SHOT_GOAL','shot')]
    p=build(es+[es[0]])['players'][0]
    assert p['statistics']['goals']==3 and p['statistics']['shots']==1
    assert p['goal_milestone']=='HAT_TRICK'

def test_poker():
    assert build([event(i) for i in range(4)])['players'][0]['goal_milestone']=='POKER'

def test_own_goal_shootout():
    p=build([event(1,own_goal=True,scoring_team=1),event(2,phase=9)])['players'][0]
    assert p['statistics']['goals']==0 and p['statistics']['own_goals']==1

def test_update_and_remove():
    a=event(1,'SHOT_UNKNOWN','shot'); b=event(1,'SHOT_OFF_TARGET','shot')
    s=build([a,b])['players'][0]['statistics']
    assert s['shots']==1 and s['off_target']==1
    assert build([])['players']==[]

def test_defender():
    e=event(1,'SHOT_SAVED','shot',defender_team=1,defender_player_id=33185)
    p=build([e])['players']; assert p[0]['statistics']['saves']==0
    assert p[1]['statistics']['saves']==1

def test_unknown_defender():
    r=build([event(1,'SHOT_BLOCKED','shot',defender_team=1,defender_slot=3)])
    assert len(r['players'])==1 and r['unresolved']['blocks']==1

def test_unknown_actor():
    r=build([event(1,pid=None)])
    assert not r['players'] and r['unresolved']['goals']==1

def test_match_isolation():
    assert build([event(1,match=2)])['players']==[]

def test_candidate_opt_in():
    e=event(1); e['identity_confidence']='observed_slot_candidate'
    assert not build([e])['players']
    assert build([e],allow_observed_candidates=True)['players'][0]['candidate_identity']

def test_pass_foul_woodwork():
    p=build([event(1,'PASS_OFFSIDE','ball'),event(2,'FOUL','foul'),event(3,'SHOT_HIT_POST','shot'),event(4,'SHOT_HIT_CROSSBAR','shot')])['players'][0]['statistics']
    assert (p['passes'],p['fouls'],p['shots'],p['hit_post'],p['hit_crossbar'])==(1,1,2,1,1)
