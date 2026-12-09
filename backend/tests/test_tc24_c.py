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

from app.realtime_event_processor import RealtimeEventProcessor, RECORD
from app.unified_event_decoder import decode_unified_events

def record(seq, code, **fields):
    a=[0]*200; a[0]=code; a[1]=a[2]=10; a[4]=1; a[6]=0; a[7]=2
    for k,v in fields.items(): a[int(k[1:])]=v
    return RECORD.pack(seq,123,*a)

def test_irrelevant_batch_keeps_history():
    p=RealtimeEventProcessor(); data=record(1,24)
    p.feed(data)
    for i in range(2,20):
        b=record(i,0); data+=b
        assert p.feed(b)=={'upserts':[], 'removed':[]}
    assert p.decode_calls==1
    b=record(20,7); p.feed(b)
    assert p.snapshot()==decode_unified_events(data+b)['events']

def test_player_cache_isolated():
    p=RealtimeEventProcessor(); p.feed(record(1,24))
    a=p.player_statistics(); a['unresolved'].clear()
    assert p.player_statistics()['unresolved']=={'passes':1}
    p.feed(record(2,24)); assert p.player_statistics()['unresolved']=={'passes':2}
