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

from app.unified_event_decoder import RECORD, decode_unified_events
from app.realtime_event_processor import RealtimeEventProcessor

def row(seq,kind,**fields):
    a=[0]*200; a[:5]=[kind,100,100,0,1]
    for k,v in fields.items(): a[int(k[1:])]=v
    return RECORD.pack(seq,123,*a)

def shot(touch):
    return decode_unified_events(touch+row(2,23,a2=120,a7=0,a8=12))['events'][-1]['attributes']

def test_header_candidate():
    assert shot(row(1,7,a5=5,a6=0,a7=12,a13=10,a14=10,a19=64))['body_part']=='HEAD'

def test_other_contact_unknown():
    for fields in [dict(a19=32),dict(a7=13),dict(a1=99),dict(a6=1)]:
        a=dict(a5=5,a6=0,a7=12,a13=10,a14=10,a19=64); a.update(fields)
        assert shot(row(1,7,**a))['body_part']=='UNKNOWN'

def test_pass_unknown_and_counts():
    p=RealtimeEventProcessor(); p.feed(row(1,24,a6=0,a7=12)); assert p.match_statistics()['total']['passes']==1
    assert decode_unified_events(row(1,24,a6=0,a7=12))['events'][0]['attributes']['pass_type']=='UNKNOWN'

def test_penalty_context():
    d=row(1,37,a5=0,a6=6,a8=0,a9=12,a10=5)+row(2,23,a2=120,a7=0,a8=12)
    assert decode_unified_events(d)['events'][-1]['attributes']['shot_context']=='PENALTY'

def test_split_batch():
    d=row(1,7,a5=5,a6=0,a7=12,a13=10,a14=10,a19=64)+row(2,23,a2=120,a7=0,a8=12)
    p=RealtimeEventProcessor(); p.feed(d[:816]); delta=p.feed(d[816:]); assert delta['upserts'][-1]['attributes']['body_part']=='HEAD'
