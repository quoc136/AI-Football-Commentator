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

from app.unified_event_decoder import decode_unified_events, RECORD
from app.realtime_event_processor import RealtimeEventProcessor


def record(seq=1, history=123, changes=((0,0,14,13),)):
    a=[0]*200
    a[:5]=[4,990,990,0,1]
    a[5:41]=[0,255,255]*12
    for team,index,incoming,outgoing in changes:
        i=5+team*18+index*3
        a[i:i+3]=[1,incoming,outgoing]
    return RECORD.pack(seq,history,*a)


def test_single():
    e=decode_unified_events(record())['events'][0]
    assert (e['source'],e['event_type'],e['team'],e['tick'])==('substitution','SUBSTITUTION',0,990)
    assert e['player_slot'] is None and e['player_id'] is None
    assert e['attributes']['substitutions']==[dict(team=0,player_in_slot=14,player_out_slot=13)]


def test_group():
    e,=decode_unified_events(record(changes=((0,0,21,22),(0,1,16,18),(1,0,14,12))))['events']
    assert e['team'] is None and len(e['attributes']['substitutions'])==3


def test_invalid():
    assert decode_unified_events(record(changes=((0,0,40,13),)))['events']==[]


def test_match_offset():
    events=decode_unified_events(record()+record(2,124))['events']
    assert [(e['match_index'],e['sequence']) for e in events]==[(1,1),(2,2)]


def test_realtime():
    p=RealtimeEventProcessor()
    first=record(); second=record(2,changes=((1,0,14,12),))
    assert len(p.feed(first)['upserts'])==1
    d=p.feed(second)
    assert len(d['upserts'])==1 and not d['removed']
    assert p.snapshot()==decode_unified_events(first+second)['events']
    assert p.match_statistics()['total']=={'passes':0,'shots':0}
