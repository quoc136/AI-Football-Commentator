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
from app.full_roster_cache import FullRosterCache
from app.active_lineup_manager import ActiveLineupManager

class Profiles:
    def resolve(self,p): return {'name':str(p)}

def manager():
    rows=[dict(team=t,slot=s,player_id=1+t*40+s) for t in (0,1) for s in range(15)]
    xi=[dict(team=t,position=s,slot=s) for t in (0,1) for s in range(11)]
    return ActiveLineupManager(FullRosterCache(1,127,108,rows,xi,Profiles()))

def event(*pairs, seq=1, match=1):
    return dict(match_index=match,sequence=seq,event_type='SUBSTITUTION',attributes={'substitutions':[dict(team=t,player_in_slot=i,player_out_slot=o) for t,i,o in pairs]})

def test_initial():
    m=manager(); assert m.active_slots(0)==m.starting_slots(0)==tuple(range(11)); assert len(m.active_players(1))==11

def test_single():
    m=manager(); assert m.apply(event((0,11,0))); assert m.active_slots(0)[0]==11; assert m.starting_slots(0)[0]==0; assert m.roster.resolve(0,0)

def test_double():
    m=manager(); m.apply(event((0,11,0),(0,12,1))); assert m.active_slots(0)[:2]==(11,12)

def test_both():
    m=manager(); m.apply(event((0,11,0),(1,12,2))); assert m.active_slots(1)[2]==12

def test_replay():
    m=manager(); e=event((0,11,0)); m.apply(e); assert not m.apply(e); assert len(m.history())==1

def test_conflict():
    m=manager(); m.apply(event((0,11,0))); assert m.active_slots(0)[0]==11
    with pytest.raises(ValueError): m.apply(event((0,12,0)))

def test_order():
    m=manager(); m.apply(event((0,11,0),seq=3))
    with pytest.raises(ValueError): m.apply(event((0,12,1),seq=2))

@pytest.mark.parametrize('pairs',[((0,39,0),),((0,1,0),),((0,11,12),),((0,11,0),(0,12,0)),((0,11,0),(1,39,0))])
def test_atomic(pairs):
    m=manager()
    with pytest.raises(ValueError): m.apply(event(*pairs))
    assert m.active_slots(0)==tuple(range(11)); assert not m.history()

def test_wrong_match():
    with pytest.raises(ValueError): manager().apply(event((0,11,0),match=2))

def test_history_copy():
    m=manager(); m.apply(event((0,11,0))); m.history()[0]['substitutions'].clear(); assert len(m.history()[0]['substitutions'])==1

def test_non_sub():
    assert not manager().apply(dict(match_index=1,event_type='GOAL'))
