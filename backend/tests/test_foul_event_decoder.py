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
    from app.foul_event_decoder import RECORD, decode_foul_events
except ModuleNotFoundError as exc:
    if exc.name != 'app': raise
    from foul_event_decoder import RECORD, decode_foul_events

def rec(seq,kind,phase=1,tick=10,code=3,decision=5,marker=0x20001,flag=0,slot=11):
    a=[0]*200; a[:5]=[kind,tick,tick,0,phase]
    if kind==30: a[7:12]=[code,1,slot,0,13]; a[16]=flag
    if kind==36: a[6]=decision
    if kind==47: a[5]=marker
    return RECORD.pack(seq,123,*a)

def test_second_yellow():
    data=rec(1,36)+rec(2,30)+rec(3,47)+rec(4,36,phase=3,tick=20)+rec(5,30,phase=3,tick=20)+rec(6,47,phase=3,tick=20,marker=0x20004)
    e=decode_foul_events(data)['events']; assert [x['card'] for x in e]==['YELLOW_CARD','SECOND_YELLOW_CARD']; assert e[1]['sent_off']

def test_reset():
    data=rec(1,30)+rec(2,47)+rec(3,0,phase=0,tick=0)+rec(4,30)+rec(5,47)
    e=decode_foul_events(data); assert e['match_count']==2; assert [x['yellow_cards'] for x in e['events']]==[1,1]

@pytest.mark.parametrize('decision,flag,expected',[(6,0x1000000,True),(5,0,False),(6,0,None),(5,0x1000000,None)])
def test_penalty(decision,flag,expected):
    assert decode_foul_events(rec(1,36,decision=decision)+rec(2,30,flag=flag))['events'][0]['penalty_awarded'] is expected

@pytest.mark.parametrize('marker',[0x20004,0x20009,0x20011,0])
def test_unknown_card(marker):
    assert decode_foul_events(rec(1,30)+rec(2,47,marker=marker))['events'][0]['card']=='UNKNOWN'

def test_invalid_slot(): assert not decode_foul_events(rec(1,30,slot=255))['events']
def test_truncated():
    with pytest.raises(ValueError): decode_foul_events(b'x')
def test_gap():
    with pytest.raises(ValueError): decode_foul_events(rec(1,30)+rec(3,47))
