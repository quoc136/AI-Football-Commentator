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
from app.lifecycle_stream import LifecycleStream
from test_single_match import setup

def write(path, rows):
    with path.open('ab') as f:
        for row in rows: f.write((json.dumps(row)+'\n').encode())

def obs(n,kind,mid='a',**kw):
    return dict(match_id=mid,sequence=n,kind=kind,**kw)

def stats(period,minute,second=0):
    return dict(period=period,minute=minute,second=second,home_score=1,away_score=0)

def test_incremental_partial(tmp_path):
    p=tmp_path/'lifecycle.jsonl'; write(p,[obs(1,'SET_TEAMS')]); stream=LifecycleStream(p,'a')
    stream.commit(*stream.read()); assert stream.sequence==1
    with p.open('ab') as f: f.write(json.dumps(obs(2,'STATS',stats=stats(1,1))).encode())
    stream.commit(*stream.read()); assert stream.sequence==1
    with p.open('ab') as f: f.write(b'\n')
    stream.commit(*stream.read()); assert stream.snapshot()['phase']=='FIRST_HALF'

def test_wrong_generation(tmp_path):
    import pytest
    p=tmp_path/'lifecycle.jsonl'; write(p,[obs(1,'SET_TEAMS',mid='old')]); stream=LifecycleStream(p,'a')
    with pytest.raises(ValueError): stream.read()
    assert stream.offset==0

def test_integrated_pause_half_result_reset(tmp_path):
    e,c,s,r,b=setup(tmp_path); r(); b(); s(); e.poll()
    p=tmp_path/'lifecycle.jsonl'; write(p,[obs(1,'SET_TEAMS'),obs(2,'STATS',stats=stats(1,1))]); s(heartbeat=2); e.poll()
    assert e.context()['lifecycle']['phase']=='FIRST_HALF'
    write(p,[obs(3,'RESOURCE',resource='matchhalftime.json',stats=stats(2,45))]); s(status='PAUSED',heartbeat=3); e.poll()
    assert e.context()['lifecycle']['phase']=='HALF_TIME'
    write(p,[obs(4,'STATS',stats=stats(2,46)),obs(5,'RESOURCE',resource='matchresult.json',stats=stats(2,90))]); s(status='ENDED',heartbeat=4); e.poll()
    assert e.context()['lifecycle']['phase']=='FULL_TIME' and e.final_statistics is not None
    s('b','RESETTING',5); e.poll(); assert e.context()['lifecycle'] is None and e.final_statistics is None

def test_crash_clears_context(tmp_path):
    e,c,s,r,b=setup(tmp_path); r(); b(); s(); e.poll(); write(tmp_path/'lifecycle.jsonl',[obs(1,'SET_TEAMS')]); s(heartbeat=2); e.poll(); c[0]=6; e.poll(); assert e.context()['lifecycle'] is None
