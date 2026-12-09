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
from app.native_session_binding import NativeSessionBinding, RECORD
from app.match_session_manager import MatchSessionManager, SessionState


def records(a,b):
    return b''.join(RECORD.pack(i, 42, *([0]*200)) for i in range(a,b+1))


def setup():
    m=MatchSessionManager(); s=m.begin(127,108)
    return m,s,NativeSessionBinding(m,'capture-A')


def test_two_matches_same_teams():
    m,s,b=setup(); b.begin(s.session_id,2); b.end(s.session_id,5)
    x=b.feed('capture-A',records(1,4))
    assert (x.first_sequence,x.last_sequence,x.data)==(2,4,records(2,4))
    m.transition(s.session_id,SessionState.ABORTED); m.close(s.session_id)
    b.discard_gap('capture-A',records(5,6))
    t=m.begin(127,108); b.begin(t.session_id,7)
    y=b.feed('capture-A',records(7,8))
    assert y.session_id==t.session_id!=x.session_id


@pytest.mark.parametrize('data',[records(2,3),records(1,1)+records(1,1),b'x'])
def test_bad_batch_atomic(data):
    m,s,b=setup(); b.begin(s.session_id,1)
    with pytest.raises(ValueError): b.feed('capture-A',data)
    assert b.next_sequence==1


def test_wrong_capture():
    m,s,b=setup(); b.begin(s.session_id,1)
    with pytest.raises(ValueError): b.feed('capture-B',records(1,1))
    assert b.next_sequence==1


def test_boundary_crossing():
    m,s,b=setup(); b.begin(s.session_id,1); b.end(s.session_id,3)
    with pytest.raises(ValueError): b.feed('capture-A',records(1,3))
    assert b.next_sequence==1
    assert b.feed('capture-A',records(1,2)).last_sequence==2


def test_stale_session():
    m,s,b=setup(); b.begin(s.session_id,1)
    m.transition(s.session_id,SessionState.ABORTED); m.close(s.session_id)
    with pytest.raises(ValueError): b.feed('capture-A',records(1,1))


def test_unbound_rejected():
    m,s,b=setup()
    with pytest.raises(ValueError): b.feed('capture-A',records(1,1))
    assert b.next_sequence==1


def test_pause_keeps_binding():
    m,s,b=setup(); b.begin(s.session_id,1)
    for state in [SessionState.READY,SessionState.LIVE,SessionState.PAUSED,SessionState.LIVE,SessionState.HALF_TIME,SessionState.LIVE]:
        m.transition(s.session_id,state)
        assert b.feed('capture-A',records(b.next_sequence,b.next_sequence)).session_id==s.session_id


def test_late_end_rejected():
    m,s,b=setup(); b.begin(s.session_id,1); b.feed('capture-A',records(1,3))
    with pytest.raises(ValueError): b.end(s.session_id,3)


def test_no_overlapping_binding():
    m,s,b=setup(); b.begin(s.session_id,1)
    with pytest.raises(ValueError): b.begin(s.session_id,2)
    with pytest.raises(ValueError): b.discard_gap('capture-A',records(1,1))
