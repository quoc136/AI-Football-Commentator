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
    from app.set_piece_event_decoder import RECORD, decode_set_piece_events
except ModuleNotFoundError:
    from set_piece_event_decoder import RECORD, decode_set_piece_events

def rec(seq,kind,**kw):
    a=[0]*200; a[:5]=[kind,100,100,0,3]
    for k,v in kw.items(): a[int(k[1:])]=v
    return RECORD.pack(seq,123,*a)
def restart(seq=1,context=5,action=5,phase=3):
    return rec(seq,37,a4=phase,a5=1,a6=context,a8=1,a9=21,a10=action)
def shot(seq=2,slot=21): return rec(seq,23,a2=150,a7=1,a8=slot)
def goal(seq=3,slot=21): return rec(seq,31,a1=150,a2=150,a7=5,a8=1,a9=slot,a91=1)
@pytest.mark.parametrize('context,action,kind',[(2,16,'THROW_IN'),(4,3,'CORNER_KICK'),(5,3,'FREE_KICK'),(6,5,'PENALTY_KICK')])
def test_kind(context,action,kind): assert decode_set_piece_events(restart(context=context,action=action))['events'][0]['event_type']==kind
@pytest.mark.parametrize('context,kind',[(5,'FREE_KICK_GOAL'),(6,'PENALTY_GOAL')])
def test_goal(context,kind):
    e=decode_set_piece_events(restart(context=context)+shot()+goal())['events'][0]; assert (e['shot_sequence'],e['goal_sequence'],e['goal_event'])==(2,3,kind)
@pytest.mark.parametrize('context,action,phase',[(3,1,3),(1,1,3),(6,5,9)])
def test_excluded(context,action,phase): assert not decode_set_piece_events(restart(context=context,action=action,phase=phase))['events']
def test_wrong_shooter(): assert decode_set_piece_events(restart()+shot(slot=20)+goal())['events'][0]['shot_sequence'] is None
def test_wrong_scorer(): assert decode_set_piece_events(restart()+shot()+goal(slot=20))['events'][0]['goal_event'] is None
def test_restart(): assert decode_set_piece_events(restart()+rec(2,0,a4=0)+shot(3)+goal(4))['events'][0]['shot_sequence'] is None
def test_ambiguous(): assert decode_set_piece_events(restart()+shot()+shot(3)+goal(4))['events'][0]['shot_sequence'] is None
def test_truncated():
    with pytest.raises(ValueError): decode_set_piece_events(b'x')
def test_gap():
    with pytest.raises(ValueError): decode_set_piece_events(restart()+shot(3))
