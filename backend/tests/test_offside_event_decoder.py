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
    from app.offside_event_decoder import RECORD, decode_offside_events
except ModuleNotFoundError:
    from offside_event_decoder import RECORD, decode_offside_events

def rec(seq,kind,**kw):
    a=[0]*200; a[:5]=[kind,100,100,0,3]
    for k,v in kw.items(): a[int(k[1:])]=v
    return RECORD.pack(seq,123,*a)

def sample(code=1,phase=3,team=0,slot=22,decision=5,receiver=22,after=24):
    return rec(1,36,a4=phase,a6=decision)+rec(2,30,a4=phase,a6=code,a8=team,a9=slot,a10=2,a11=255)+rec(3,after,a4=phase,a1=90,a6=team,a7=4,a31=receiver)

def test_link():
    e=decode_offside_events(sample())['events'][0]
    assert (e['offside_team'],e['offside_player_slot'],e['passer_slot'],e['pass_sequence'])==(0,22,4,3)

@pytest.mark.parametrize('kw',[{'code':2},{'phase':0},{'team':2},{'slot':255},{'decision':6}])
def test_reject(kw): assert decode_offside_events(sample(**kw))['events']==[]

@pytest.mark.parametrize('kw',[{'receiver':21},{'after':25}])
def test_unknown_passer(kw): assert decode_offside_events(sample(**kw))['events'][0]['passer_slot'] is None

def test_truncated():
    with pytest.raises(ValueError): decode_offside_events(b'x')

def test_gap():
    with pytest.raises(ValueError): decode_offside_events(rec(1,36)+rec(3,30))

def test_missing_decision(): assert decode_offside_events(sample()[RECORD.size:])['events']==[]
