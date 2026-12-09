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

from test_single_match import setup
from test_lifecycle_stream import write, obs, stats
from test_commentary_scheduler import event

class Knowledge:
    def __init__(self): self.calls=[]
    def update(self,*args,**kw): self.calls.append((args,kw))
    def snapshot(self): return []

def start(tmp_path):
    e,t,s,r,b=setup(tmp_path); r(); b(); s(); e.poll()
    p=tmp_path/'lifecycle.jsonl'; write(p,[obs(1,'SET_TEAMS'),obs(2,'STATS',stats=stats(1,1))]); s(heartbeat=2); e.poll()
    return e,t,s,r,b,p

def test_idle_snapshot_cache(tmp_path,monkeypatch):
    e,t,s,r,b,p=start(tmp_path); e.knowledge=Knowledge()
    counts={}
    for name in ('lineup_snapshot','player_statistics','match_statistics'):
        original=getattr(e.processor,name)
        def counted(*a,_name=name,_original=original,**kw):
            counts[_name]=counts.get(_name,0)+1; return _original(*a,**kw)
        monkeypatch.setattr(e.processor,name,counted)
    for i in range(3,103):
        s(heartbeat=i); e.poll(); e.context()
    assert counts==dict(lineup_snapshot=1,player_statistics=1,match_statistics=1)
    assert len(e.knowledge.calls)==100
    assert all(x[1]['players'] is None for x in e.knowledge.calls[1:])
    a=e.context(); a['statistics']['total']['shots']=999
    assert e.context()['statistics']['total']['shots']!=999

def test_lifecycle_delivery_and_reset(tmp_path):
    e,t,s,r,b,p=start(tmp_path)
    # Synthetic decoded event; real file transport and lifecycle remain active.
    e.commentary_scheduler.sync(e.context(),{'upserts':[event('SHOT_UNKNOWN',10)]})
    a=e.next_commentary(); assert a['topic']=='event'
    s(status='PAUSED',heartbeat=3); e.poll(); assert e.commentary_playback_state('a',a['token'])=='PAUSE'
    t[0]=1; s(heartbeat=4); e.poll(); assert e.commentary_playback_state('a',a['token'])=='PLAY'
    e.commentary_scheduler.sync(e.context(),{'upserts':[event('GOAL',11)]})
    assert e.commentary_playback_state('a',a['token'])=='CANCEL'
    g=e.next_commentary(); assert g['priority']==100; assert e.finish_commentary('a',g['token'],True,'goal')
    write(p,[obs(3,'RESOURCE',resource='matchhalftime.json',stats=stats(2,45))]); s(status='PAUSED',heartbeat=5); e.poll()
    h=e.next_commentary(); assert h['topic']=='halftime'; assert e.finish_commentary('a',h['token'],True); assert e.next_commentary() is None
    write(p,[obs(4,'STATS',stats=stats(2,46)),obs(5,'RESOURCE',resource='matchresult.json',stats=stats(2,90))]); s(status='ENDED',heartbeat=6); e.poll()
    f=e.next_commentary(); assert f['topic']=='fulltime'; assert e.finish_commentary('a',f['token'],True); assert e.next_commentary() is None
    s('b','RESETTING',7); e.poll(); assert e.context()['statistics'] is None; assert not e.finish_commentary('a',f['token'],True)
    assert not e.commentary_memory.snapshot()['spoken']
