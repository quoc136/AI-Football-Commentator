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
    from app.ball_event_decoder import RECORD, decode_ball_events
except ModuleNotFoundError as exc:
    if exc.name != 'app':
        raise
    from ball_event_decoder import RECORD, decode_ball_events

def record(seq, kind, team=0, slot=6, expected=19, tick=20, phase=1):
    a = [0]*200
    a[:9] = [kind, tick if kind == 7 else 10, tick, 0, phase, 7, team, slot, 0]
    a[31] = expected
    return RECORD.pack(seq, 123, *a)

@pytest.mark.parametrize('team,slot,expected,result', [(0,19,19,'PASS_COMPLETED'),(1,11,19,'PASS_INTERRUPTED'),(0,12,19,'PASS_UNKNOWN'),(0,6,6,'PASS_UNKNOWN'),(1,12,255,'PASS_INTERRUPTED')])
def test_pass(team,slot,expected,result):
    data = record(1,7,team,slot)+record(2,24,expected=expected)
    assert decode_ball_events(data)['events'][-1]['event_type'] == result

def test_missing_touch():
    assert decode_ball_events(record(1,24))['events'][0]['event_type']=='PASS_UNKNOWN'

def test_ambiguous_touch():
    data=record(1,7,0,19)+record(2,7,1,11)+record(3,24)
    assert decode_ball_events(data)['events'][-1]['event_type']=='PASS_UNKNOWN'

def test_prematch():
    assert decode_ball_events(record(1,7,phase=0))['events']==[]

def test_last_touch():
    assert decode_ball_events(record(1,7,1,12))['last_touch']['slot']==12

def test_truncated():
    with pytest.raises(ValueError): decode_ball_events(b'x')

def test_gap():
    with pytest.raises(ValueError): decode_ball_events(record(1,7)+record(3,24))
