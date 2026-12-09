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
from app.substitution_event_decoder import RECORD, decode_substitution_events


def record(changes=(), seq=1, phase=1, code=4):
    a = [0]*200
    a[:5] = [code, 990, 990, 0, phase]
    a[5:41] = [0,255,255]*12
    for team, index, incoming, outgoing in changes:
        offset = 5 + team*18 + index*3
        a[offset:offset+3] = [1,incoming,outgoing]
    return RECORD.pack(seq, 123, *a)


@pytest.mark.parametrize('changes', [[(0,0,14,13)], [(0,0,21,22),(0,1,16,18)], [(1,0,14,12)], [(0,0,14,13),(1,0,14,12)], [(1,5,39,0)]])
def test_valid(changes):
    result = decode_substitution_events(record(changes))
    assert result['rejected_sequences'] == []
    assert len(result['events']) == 1
    assert result['events'][0]['substitutions'] == [dict(team=t,player_in_slot=i,player_out_slot=o) for t,_,i,o in changes]


@pytest.mark.parametrize('changes', [[], [(0,0,40,13)], [(0,0,13,13)], [(0,0,14,13),(0,1,14,22)]])
def test_invalid(changes):
    assert decode_substitution_events(record(changes)) == dict(events=[],rejected_sequences=[1])


def test_ignored():
    assert not decode_substitution_events(record([(0,0,14,13)],phase=0))['events']
    assert not decode_substitution_events(record(code=7))['events']


def test_incomplete():
    with pytest.raises(ValueError): decode_substitution_events(b'x')


def test_gap():
    with pytest.raises(ValueError): decode_substitution_events(record()+record(seq=3))
