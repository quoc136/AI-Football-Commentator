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
from app.realtime_event_processor import RealtimeEventProcessor
from app.unified_event_decoder import decode_unified_events
from test_tc24_c import record
from test_single_match import setup

def test_buffer_reuse_and_rollback(monkeypatch):
    p=RealtimeEventProcessor(); buf=p._data; a=record(1,24); p.feed(a)
    import app.realtime_event_processor as mod
    def fail(*args): raise ValueError('decoder failure')
    with monkeypatch.context() as m:
        m.setattr(mod,'decode_unified_events',fail)
        with pytest.raises(ValueError): p.feed(record(2,24))
    assert p._data is buf and bytes(buf)==a
    b=record(2,24); p.feed(b)
    assert p._data is buf and p.snapshot()==decode_unified_events(a+b)['events']

@pytest.mark.parametrize('pause',[True,False])
def test_committed_delta_survives_hold(tmp_path,monkeypatch,pause):
    e,c,s,r,b=setup(tmp_path); r(); b(); s(); e.poll(); s(heartbeat=2); e.poll()
    with (tmp_path/'native_events.bin').open('ab') as f: f.write(record(2,24))
    original=e.processor.feed
    with monkeypatch.context() as m:
        # use context for both patches
        def feed(data):
            delta=original(data)
            if pause: s(status='PAUSED',heartbeat=3)
            else:
                def denied(): raise PermissionError('state replacement')
                m.setattr(e,'state',denied)
            return delta
        m.setattr(e.processor,'feed',feed)
        assert e._poll_native()==[]
    s(heartbeat=4)
    delta=e._poll_native(); assert delta['upserts'][0]['sequence']==2
    assert e._poll_native()==[]
