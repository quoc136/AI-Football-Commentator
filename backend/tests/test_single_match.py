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

import json
from app.single_match import SingleMatch
from app.realtime_native_reader import RECORD
from test_prematch_roster_bridge import Profiles, sample


def setup(tmp_path):
    clock=[0]
    e=SingleMatch(tmp_path,Profiles(),clock=lambda:clock[0])
    def state(mid='a',status='READY',heartbeat=1):
        (tmp_path/'match.json').write_text(json.dumps(dict(match_id=mid,status=status,heartbeat=heartbeat,home_team=127,away_team=108)))
    def roster(mid='a'):
        r=sample(); r.update(schema_version=2,match_id=mid)
        (tmp_path/'prematch_roster.json').write_text(json.dumps(r))
    def binary(n=1):
        (tmp_path/'native_events.bin').write_bytes(b''.join(RECORD.pack(i,0,*([0]*200)) for i in range(1,n+1)))
    return e,clock,state,roster,binary


def test_stale_start_and_new_match(tmp_path):
    e,c,s,r,b=setup(tmp_path); r(); b(3); s(); e.poll(); assert e.reader is None
    s(heartbeat=2); e.poll(); assert e.reader.next_sequence==4
    old=e.processor
    s('b','RESETTING',3); e.poll(); assert e.processor is None
    r('b'); b(); s('b','READY',4); e.poll(); assert e.reader.next_sequence==2 and e.processor is not old


def test_wrong_roster(tmp_path):
    e,c,s,r,b=setup(tmp_path); r(); b(); s('b','RESETTING'); e.poll()
    s('b','READY',2); e.poll(); assert e.processor is None and e.status=='ERROR'


def test_pause_end(tmp_path):
    e,c,s,r,b=setup(tmp_path); r(); b(); s(); e.poll(); s(heartbeat=2); e.poll(); old=e.processor
    s(status='PAUSED',heartbeat=3); e.poll(); assert e.processor is old
    s(heartbeat=4); e.poll(); assert e.processor is old
    s(status='ENDED',heartbeat=5); e.poll(); assert e.processor is None


def test_heartbeat_timeout(tmp_path):
    e,c,s,r,b=setup(tmp_path); r(); b(); s(); e.poll(); s(heartbeat=2); e.poll(); c[0]=6; e.poll(); assert e.processor is None
    s(heartbeat=3); e.poll(); assert e.processor is None


def test_change_during_read(tmp_path,monkeypatch):
    e,c,s,r,b=setup(tmp_path); r(); b(); s(); e.poll(); s(heartbeat=2); e.poll()
    def race():
        s('b','RESETTING',3); return RECORD.pack(2,0,*([0]*200))
    monkeypatch.setattr(e.reader,'poll',race); assert e.poll()==[] and e.processor is None


def test_failed_roster_resetting(tmp_path):
    e,c,s,r,b=setup(tmp_path); r(); b(); s(); e.poll(); s(heartbeat=2); e.poll()
    s('b','RESETTING',3); e.poll(); s('b','ERROR',4); e.poll(); assert e.processor is None


def test_missing_state_waits(tmp_path):
    e,c,s,r,b=setup(tmp_path)
    assert e.poll()==[] and e.status=='WAITING' and e.blocked is None


def test_permission_retry_preserves_reader(tmp_path,monkeypatch):
    e,c,s,r,b=setup(tmp_path); r(); b(); s(); e.poll(); s(heartbeat=2); e.poll()
    old=e.processor; original=e.state
    def denied(): raise PermissionError('sharing violation')
    monkeypatch.setattr(e,'state',denied); e.poll()
    assert e.processor is old and e.reader.next_sequence==2 and e.status=='RETRYING'
    monkeypatch.setattr(e,'state',original); b(2); e.poll()
    assert e.processor is old and e.reader.next_sequence==3


def test_permission_after_batch_rewinds(tmp_path,monkeypatch):
    e,c,s,r,b=setup(tmp_path); r(); b(); s(); e.poll(); s(heartbeat=2); e.poll()
    b(2); original=e.state; calls=[0]
    def denied():
        calls[0]+=1
        if calls[0]==2: raise PermissionError('sharing violation')
        return original()
    monkeypatch.setattr(e,'state',denied); e.poll()
    assert e.reader.next_sequence==2
    monkeypatch.setattr(e,'state',original); e.poll(); assert e.reader.next_sequence==3


def test_permission_timeout(tmp_path,monkeypatch):
    e,c,s,r,b=setup(tmp_path); r(); b(); s(); e.poll(); s(heartbeat=2); e.poll()
    def denied(): raise PermissionError('sharing violation')
    monkeypatch.setattr(e,'state',denied); c[0]=6; e.poll()
    assert e.processor is None and e.blocked=='a'


def test_empty_ended_stays_waiting(tmp_path):
    e,c,s,r,b=setup(tmp_path)
    for i in range(1,5):
        s('', 'ENDED', i); e.poll()
        assert e.status=='WAITING' and e.processor is None
    r(); b(); s(heartbeat=5); e.poll(); assert e.reader is None
    s(heartbeat=6); e.poll(); assert e.reader.next_sequence==2
