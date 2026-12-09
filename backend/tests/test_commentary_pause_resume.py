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

from test_commentary_scheduler import setup, event, done
from test_single_match import setup as match_setup
from test_lifecycle_stream import write, obs, stats


def test_long_pause_same_token():
    s,c,t=setup(); a=s.next(c); c['session_status']='PAUSED'; s.sync(c)
    t[0]=600; assert s.next(c) is None; assert s.playback_state('a',a['token'])=='PAUSE'
    assert not s.finish('a',a['token'],True)
    c['session_status']='READY'; s.sync(c); assert s.playback_state('a',a['token'])=='PLAY'; done(s,a)


def test_goal_on_resume():
    s,c,t=setup(); a=s.next(c); c['session_status']='PAUSED'; s.sync(c)
    c['session_status']='READY'; s.sync(c,{'upserts':[event('GOAL',1)]})
    assert s.playback_state('a',a['token'])=='CANCEL'; assert s.next(c)['priority']==100


def test_halftime_while_transport_paused():
    s,c,t=setup(); a=s.next(c); c['session_status']='PAUSED'; c['lifecycle']['phase']='HALF_TIME'; s.sync(c)
    assert s.playback_state('a',a['token'])=='CANCEL'; b=s.next(c); assert b['topic']=='halftime'; done(s,b); assert s.next(c) is None
    c['session_status']='READY'; c['lifecycle']['phase']='SECOND_HALF'; assert s.next(c) is None


def test_final_from_pause_and_postmatch():
    s,c,t=setup(); a=s.next(c); c['session_status']='PAUSED'; s.sync(c)
    c['session_status']='ENDED'; c['lifecycle'].update(phase='FULL_TIME',paused=True)
    b=s.next(c); assert b['topic']=='fulltime'; assert s.playback_state('a',a['token'])=='CANCEL'
    c['lifecycle']['phase']='POST_MATCH'; s.sync(c); assert s.playback_state('a',b['token'])=='PLAY'; done(s,b); assert s.next(c) is None


def test_abort_while_paused():
    s,c,t=setup(); a=s.next(c); c['session_status']='PAUSED'; s.sync(c)
    c['session_status']='ENDED'; c['lifecycle']['phase']='ABORTED'; assert s.next(c) is None; assert s.playback_state('a',a['token'])=='CANCEL'


def test_integrated_halftime_and_final(tmp_path):
    e,t,state,roster,binary=match_setup(tmp_path); roster(); binary(); state(); e.poll()
    p=tmp_path/'lifecycle.jsonl'; write(p,[obs(1,'SET_TEAMS'),obs(2,'STATS',stats=stats(1,1))]); state(heartbeat=2); e.poll()
    write(p,[obs(3,'RESOURCE',resource='matchhalftime.json',stats=stats(2,45))]); state(status='PAUSED',heartbeat=3); e.poll()
    a=e.next_commentary(); assert a['topic']=='halftime'; assert e.commentary_playback_state('a',a['token'])=='PLAY'; assert e.finish_commentary('a',a['token'],True)
    assert e.next_commentary() is None
    write(p,[obs(4,'STATS',stats=stats(2,46)),obs(5,'RESOURCE',resource='matchresult.json',stats=stats(2,90))]); state(status='ENDED',heartbeat=4); e.poll()
    b=e.next_commentary(); assert b['topic']=='fulltime'; assert e.finish_commentary('a',b['token'],True); assert e.next_commentary() is None
