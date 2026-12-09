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
try:
    from app.unified_event_decoder import RECORD,decode_unified_events
except ModuleNotFoundError:
    from unified_event_decoder import RECORD,decode_unified_events

def rec(seq,kind,**kw):
    a=[0]*200; a[:5]=[kind,100,100,0,3]
    for k,v in kw.items(): a[int(k[1:])]=v
    return RECORD.pack(seq,123,*a)
def chain(n=1):
    return rec(n,37,a5=1,a6=5,a8=1,a9=21,a10=5)+rec(n+1,23,a2=150,a7=1,a8=21)+rec(n+2,31,a1=150,a2=150,a7=5,a8=1,a9=21,a91=1)
def test_goal():
    r=decode_unified_events(chain()); assert r['counts']=={'FREE_KICK':1,'SHOT_GOAL':1,'GOAL':1}; assert r['events'][2]['attributes']['set_piece']=='FREE_KICK'
def test_offset():
    r=decode_unified_events(chain(10)); assert r['events'][2]['attributes']['set_piece_sequence']==10

def test_restart():
    r=decode_unified_events(chain()+rec(4,0,a4=0,a1=0,a2=0)+chain(5)); assert r['match_count']==2; assert r['events'][-1]['match_index']==2

def test_empty(): assert decode_unified_events(b'')['events']==[]
def test_truncated():
    with pytest.raises(ValueError): decode_unified_events(b'x')
def test_gap():
    with pytest.raises(ValueError): decode_unified_events(rec(1,0)+rec(3,0))
def test_shootout():
    r=decode_unified_events(rec(1,31,a4=9,a7=5,a8=1,a9=21,a91=1)); assert r['counts']=={'SHOOTOUT_GOAL':1}
def test_own_goal():
    e=decode_unified_events(rec(1,31,a7=6,a8=0,a9=4,a90=1))['events'][0]; assert e['attributes']['scoring_team']==1
