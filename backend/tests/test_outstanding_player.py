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

from app.outstanding_player import milestone
from app.football_knowledge import FootballKnowledge
from test_commentary_scheduler import setup, done

def player(**stats):
    return dict(team=0,player_id=1,statistics=stats)

def test_shared_milestones():
    assert milestone(player(saves=3))=='saves:3'
    assert milestone(player(blocks=3))=='blocks:3'
    assert milestone(player(goals=1))=='goals:1'
    assert milestone(player(saves=2)) is None

def test_second_half_bio_once():
    s,c,t=setup('SECOND_HALF'); c['statistics']={}; c['players']={'players':[player(saves=3)]}
    c['knowledge']=[dict(kind='coach',name='Coach',summary='x'),dict(kind='player',name='A',game_id='1',summary='x')]
    a=s.next(c); assert a['topic']=='player_performance'; done(s,a)
    t[0]=21; a=s.next(c); assert a['topic']=='player_bio'; done(s,a)
    t[0]=42; assert s.next(c) is None

def test_second_half_lookup(tmp_path):
    s=FootballKnowledge(tmp_path/'db',lambda *k: {'name':k[1]})
    try:
        lineup={'active':{0:[dict(name='A',player_id=1)]}}
        s.update('a','READY',{'home':{'name':'Club'}},lineup,phase='SECOND_HALF',players={'players':[player(saves=3)]})
        assert list(s.pending)==[('player','A')]
        next(iter(s.pending.values())).result(timeout=2)
        s.update('a','READY',{},lineup,phase='SECOND_HALF',players={'players':[player(saves=3)]})
        assert s.snapshot()==[{'name':'A'}] and not s.pending
    finally: s.close()
