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

class Profiles:
    def resolve(self,p):
        return {'name':str(p)} if p < 100 else None

def make():
    rows=[dict(team=t,slot=s,player_id=1+t*20+s) for t in (0,1) for s in range(12)]
    xi=[dict(team=t,position=s,slot=s) for t in (0,1) for s in range(11)]
    return rows,xi

def cache():
    return FullRosterCache(1,127,108,*make(),Profiles())

def test_lookup():
    c=cache(); assert len(c)==24; assert c.resolve(1,11)['player_id']==32; assert c.resolve(0,39) is None
    assert c.starting_slots(0)==tuple(range(11))

def test_copy():
    c=cache(); c.resolve(0,0)['name']='bad'; assert c.resolve(0,0)['name']=='1'

@pytest.mark.parametrize('kind',['duplicate','unknown','missing_xi','duplicate_xi','wrong_id'])
def test_invalid(kind):
    rows,xi=make()
    if kind=='duplicate': rows.append(rows[0])
    if kind=='unknown': rows[0]['player_id']=100
    if kind=='missing_xi': xi.pop()
    if kind=='duplicate_xi': xi[1]['slot']=0
    if kind=='wrong_id': xi[0]['player_id']=99
    with pytest.raises(ValueError): FullRosterCache(1,127,108,rows,xi,Profiles())

def test_event():
    e=dict(match_index=1,team=0,player_slot=11); out=cache().enrich_event(e)
    assert out['player_id']==12 and 'player_id' not in e

def test_other_match():
    with pytest.raises(ValueError): cache().enrich_event(dict(match_index=2))

def test_substitution():
    e=dict(match_index=1,event_type='SUBSTITUTION',attributes={'substitutions':[dict(team=t,player_in_slot=11,player_out_slot=0) for t in (0,1)]})
    out=cache().enrich_event(e); pairs=out['attributes']['substitutions']
    assert [p['in_player_id'] for p in pairs]==[12,32]
    assert [p['out_player_id'] for p in pairs]==[1,21]
