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
    from app.shot_event_decoder import RECORD, decode_shot_events
except ModuleNotFoundError as exc:
    if exc.name != 'app':
        raise
    from shot_event_decoder import RECORD, decode_shot_events


def rec(seq, kind, phase=1, team=0, slot=19, tick=20, code=3, touch=13, history=123):
    a=[0]*200
    a[:5]=[kind,10 if kind==23 else tick,tick,0,phase]
    if kind==23: a[6:9]=[999,team,slot]
    if kind==7: a[5:8]=[touch,team,slot]
    if kind==36: a[6],a[8]=code,999
    if kind==31: a[7:10]=[5,team,slot]; a[91]=1
    return RECORD.pack(seq,history,*a)

KEEPERS={(0,0),(1,0)}

@pytest.mark.parametrize('team,slot,touch,expected',[(1,0,10,'SHOT_SAVED'),(1,0,13,'SHOT_SAVED'),(1,3,13,'SHOT_BLOCKED'),(1,3,7,'SHOT_UNKNOWN'),(0,3,13,'SHOT_UNKNOWN')])
def test_contact(team,slot,touch,expected):
    data=rec(1,7,team=team,slot=slot,touch=touch)+rec(2,23)
    assert decode_shot_events(data,KEEPERS)['events'][0]['event_type']==expected

def test_goal():
    assert decode_shot_events(rec(1,23)+rec(2,31))['events'][0]['event_type']=='SHOT_GOAL'

def test_wrong_goal_actor():
    assert decode_shot_events(rec(1,23)+rec(2,31,slot=25))['events'][0]['event_type']=='SHOT_UNKNOWN'

def test_off_target():
    assert decode_shot_events(rec(1,36)+rec(2,23))['events'][0]['event_type']=='SHOT_OFF_TARGET'

def test_missing_mapping():
    assert decode_shot_events(rec(1,7,team=1,slot=0)+rec(2,23))['events'][0]['event_type']=='SHOT_UNKNOWN'

def test_wrong_phase():
    assert decode_shot_events(rec(1,23,phase=0))['events']==[]

def test_conflicting_code():
    assert decode_shot_events(rec(1,36)+rec(2,36,code=4)+rec(3,23))['events'][0]['event_type']=='SHOT_UNKNOWN'

def test_outside_window():
    assert decode_shot_events(rec(1,7,team=1,slot=0,tick=9)+rec(2,23),KEEPERS)['events'][0]['event_type']=='SHOT_UNKNOWN'

def test_truncated():
    with pytest.raises(ValueError): decode_shot_events(b'x')

def test_gap():
    with pytest.raises(ValueError): decode_shot_events(rec(2,23))

def test_multiple_histories():
    with pytest.raises(ValueError): decode_shot_events(rec(1,23)+rec(2,31,history=456))


def crossbar(seq, tick=15, field=2):
    a=list(RECORD.unpack(rec(seq,7,team=2,slot=255,touch=14,tick=tick)))
    a[21]=field
    return RECORD.pack(*a)

@pytest.mark.parametrize('field,expected',[(1,'SHOT_HIT_POST'),(2,'SHOT_HIT_CROSSBAR'),(5,'SHOT_UNKNOWN'),(9,'SHOT_UNKNOWN'),(11,'SHOT_UNKNOWN')])
def test_woodwork(field,expected):
    assert decode_shot_events(crossbar(1,field=field)+rec(2,23))['events'][0]['event_type']==expected

def test_crossbar_outside_window():
    assert decode_shot_events(crossbar(1,tick=9)+rec(2,23))['events'][0]['event_type']=='SHOT_UNKNOWN'

def test_rebound_goal():
    a=list(RECORD.unpack(rec(4,23,slot=22,tick=30))); a[3]=20
    data=crossbar(1)+rec(2,7,team=0,slot=22,tick=20,touch=5)+rec(3,23)+RECORD.pack(*a)+rec(5,31,slot=22,tick=30)
    e=decode_shot_events(data)['events']
    assert e[1]['event_type']=='SHOT_GOAL'
    assert e[1]['rebound_event']=='REBOUND_GOAL'
    assert e[1]['rebound_from_sequence']==3

def test_no_rebound_without_contact():
    a=list(RECORD.unpack(rec(3,23,slot=22,tick=30))); a[3]=20
    e=decode_shot_events(crossbar(1)+rec(2,23)+RECORD.pack(*a))['events']
    assert e[1]['rebound_event'] is None


def test_double_rebound():
    def shot(seq, slot, start, end):
        a=list(RECORD.unpack(rec(seq,23,slot=slot,tick=end))); a[3]=start
        return RECORD.pack(*a)
    data=(crossbar(1)+rec(2,7,team=0,slot=22,tick=20,touch=5)+rec(3,23)
          +crossbar(4,tick=25,field=1)+rec(5,7,team=0,slot=25,tick=30,touch=5)
          +shot(6,22,20,30)+shot(7,25,30,40)+rec(8,31,slot=25,tick=40))
    e=decode_shot_events(data)['events']
    assert [x['event_type'] for x in e]==['SHOT_HIT_CROSSBAR','SHOT_HIT_POST','SHOT_GOAL']
    assert [x['rebound_depth'] for x in e]==[0,1,2]
    assert e[2]['rebound_event']=='REBOUND_GOAL'

def test_ambiguous_woodwork():
    e=decode_shot_events(crossbar(1)+crossbar(2,field=1)+rec(3,23))['events'][0]
    assert e['event_type']=='SHOT_UNKNOWN'
