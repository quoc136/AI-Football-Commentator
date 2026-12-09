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
from app.commentary_memory import CommentaryMemory
from test_single_match import setup

@pytest.fixture
def m():
    x=CommentaryMemory(); x.sync('a'); return x

@pytest.mark.parametrize('topic',sorted(CommentaryMemory.SINGLE))
def test_single(m,topic):
    t=m.reserve('a',topic); assert t
    assert m.reserve('a',topic) is None
    assert m.finish('a',t,True,'spoken')
    assert m.reserve('a',topic) is None

def test_subjects(m):
    t=m.reserve('a','player_bio',42); m.finish('a',t,True)
    assert m.reserve('a','player_bio',42) is None
    assert m.reserve('a','player_bio',43)
    assert m.reserve('a','player_performance','42:goal2')
    assert m.reserve('a','event','shot1')
    assert m.reserve('a','event','shot2')

def test_cancel(m):
    t=m.reserve('a','greeting'); assert m.finish('a',t,False)
    t2=m.reserve('a','greeting'); assert t2 != t
    m.cancel_pending(); assert not m.finish('a',t2,True)
    assert m.reserve('a','greeting')

def test_reset(m):
    t=m.reserve('a','greeting'); m.finish('a',t,True)
    old=m.reserve('a','lineup'); m.sync('b')
    assert not m.finish('a',old,True)
    assert m.reserve('a','lineup') is None
    assert m.reserve('b','greeting')
    assert not m.snapshot()['spoken']

def test_snapshot(m):
    for i in range(25):
        t=m.reserve('a','event',i); m.finish('a',t,True,'x'*600)
    s=m.snapshot(); assert len(s['recent'])==20 and len(s['spoken'])==25
    assert len(s['recent'][0]['text'])==500
    s['recent'][0]['text']='changed'; assert m.snapshot()['recent'][0]['text']!='changed'

def test_invalid(m):
    for topic,subject in [('unknown',None),('greeting',1),('player_bio',None)]:
        with pytest.raises(ValueError): m.reserve('a',topic,subject)

def test_integration(tmp_path):
    e,c,s,r,b=setup(tmp_path); r(); b(); s(); e.poll(); s(heartbeat=2); e.poll()
    m=e.commentary_memory; t=m.reserve('a','greeting'); assert t
    m.finish('a',t,True); pending=m.reserve('a','lineup')
    s(status='PAUSED',heartbeat=3); e.poll(); assert m.snapshot()['pending_count']==1; assert m.finish('a',pending,False)
    assert e.context()['commentary_memory']['spoken']==[{'topic':'greeting','subject':None}]
    s('b','RESETTING',4); e.poll(); assert not m.snapshot()['spoken']
