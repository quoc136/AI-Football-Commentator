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


def test_goal_preempts_bio():
    s,c,t=setup(); a=s.next(c)
    s.sync(c,dict(upserts=[event('GOAL',2)]))
    assert not s.is_current('a',a['token'])
    assert not s.finish('a',a['token'],True)
    b=s.next(c); assert b['priority']==100; done(s,b)


def test_lower_priority_does_not_preempt():
    s,c,t=setup(); s.sync(c,dict(upserts=[event('GOAL',1)])); a=s.next(c)
    s.sync(c,dict(upserts=[event('FOUL',2)])); assert s.is_current('a',a['token']); done(s,a)
    assert s.next(c)['priority']==80


def test_pause_drops_pending_events():
    s,c,t=setup(); s.sync(c,dict(upserts=[event('SHOT_UNKNOWN',1),event('FOUL',2)])); a=s.next(c)
    c['session_status']='PAUSED'; s.sync(c); assert s.is_current('a',a['token']); assert s.playback_state('a',a['token'])=='PAUSE'; assert s.next(c) is None
    c['session_status']='READY'; s.sync(c,dict(upserts=[event('SHOT_UNKNOWN',1),event('FOUL',2)])); assert s.next(c) is None


def test_expired_upsert_not_revived():
    s,c,t=setup(); s.sync(c,dict(upserts=[event('SHOT_UNKNOWN',1)])); t[0]=6; s.sync(c)
    s.sync(c,dict(upserts=[event('SHOT_UNKNOWN',1)])); assert s.next(c)['topic']=='player_bio'


def test_new_match_invalidates_token():
    s,c,t=setup(); a=s.next(c); c['match_id']='b'; s.memory.sync('b'); s.sync(c)
    assert not s.is_current('a',a['token']); assert not s.finish('a',a['token'],True)


def test_duplicate_inflight_upsert():
    s,c,t=setup(); e=event('GOAL',1); s.sync(c,dict(upserts=[e])); a=s.next(c)
    s.sync(c,dict(upserts=[e])); assert s.is_current('a',a['token']); done(s,a); assert s.next(c) is None
