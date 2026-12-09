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

from app.commentary_scheduler import CommentaryScheduler
from app.commentary_memory import CommentaryMemory


def setup(phase='FIRST_HALF'):
    m=CommentaryMemory(); m.sync('a'); t=[0]
    s=CommentaryScheduler(m,clock=lambda:t[0],randint=lambda a,b:60)
    c=dict(match_id='a',session_status='READY',lifecycle=dict(phase=phase,stats=dict(minute=65,home_score=1,away_score=0)),knowledge=[dict(kind='player',name='Kane',summary='footballer')],statistics=dict(total=dict(passes=20,shots=4)))
    return s,c,t


def done(s,task):
    assert s.finish(task['match_id'],task['token'],True,'spoken')


def event(kind,seq,phase=1):
    return dict(event_type=kind,sequence=seq,match_index=1,phase=phase)


def test_priority_and_quiet():
    s,c,t=setup(); s.sync(c,dict(upserts=[event('SHOT_UNKNOWN',1),event('GOAL',2)]))
    a=s.next(c); assert a['payload']['sequence']==2; done(s,a)
    a=s.next(c); assert a['payload']['sequence']==1; done(s,a)
    assert s.next(c) is None
    t[0]=6; a=s.next(c); assert a['topic']=='player_bio'; done(s,a)
    t[0]=30; assert s.next(c) is None


def test_second_half_once():
    s,c,t=setup('SECOND_HALF'); a=s.next(c); assert a['topic']=='analysis'; assert a['payload']['possession'] is None; done(s,a)
    t[0]=30; assert s.next(c) is None


def test_wait_for_minute_and_data():
    s,c,t=setup('SECOND_HALF'); c['lifecycle']['stats']['minute']=59; assert s.next(c) is None
    c['lifecycle']['stats']['minute']=60; c['statistics']['total']={}; assert s.next(c) is None


def test_pause_and_stale_completion():
    s,c,t=setup(); a=s.next(c); c['session_status']='PAUSED'; assert s.next(c) is None
    assert not s.finish('a',a['token'],True); c['session_status']='READY'; assert s.next(c) is None; assert s.playback_state('a',a['token'])=='PLAY'; done(s,a)


def test_phase_change_drops_bio():
    s,c,t=setup(); a=s.next(c); c['lifecycle']['phase']='SECOND_HALF'; b=s.next(c); assert b['topic']=='analysis'; assert not s.finish('a',a['token'],True)


def test_final_and_abort():
    s,c,t=setup('FULL_TIME'); c['session_status']='ENDED'; a=s.next(c); assert a['topic']=='fulltime'; assert a['payload']['statistics'] is None; done(s,a); assert s.next(c) is None
    c['lifecycle']['phase']='ABORTED'; assert s.next(c) is None


def test_expiry_and_wrong_period():
    s,c,t=setup('SECOND_HALF'); s.sync(c,dict(upserts=[event('GOAL',1),event('SHOT_UNKNOWN',2,3)])); t[0]=6
    assert s.next(c)['topic']=='analysis'


def test_prematch():
    s, c, t = setup('PRE_MATCH')

    c['metadata'] = {
        'home': {'name': 'A'},
        'away': {'name': 'B'}
    }

    c['lineup'] = {
        'complete': True,
        'active': {
            0: [{}] * 11,
            1: [{}] * 11
        }
    }

    # Do not generate commentary during PRE_MATCH.
    assert s.next(c) is None
