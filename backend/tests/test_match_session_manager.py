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
from app.match_session_manager import MatchSessionManager, SessionState as S


def test_normal_lifecycle():
    m = MatchSessionManager()
    assert m.current is None
    s = m.begin(127,108)
    for state in (S.READY,S.LIVE,S.PAUSED,S.LIVE,S.HALF_TIME,S.LIVE,S.FINISHED):
        assert m.transition(s.session_id,state).state == state
    assert m.close(s.session_id).state == S.FINISHED
    assert m.current is None
    assert s.state == S.PRE_MATCH


def test_same_teams_rematch_and_stale_events():
    m = MatchSessionManager(); a = m.begin(127,108)
    m.transition(a.session_id,S.ABORTED); m.close(a.session_id)
    b = m.begin(127,108)
    assert a.session_id != b.session_id
    with pytest.raises(ValueError): m.transition(a.session_id,S.READY)
    with pytest.raises(ValueError): m.close(a.session_id)
    assert m.current == b


@pytest.mark.parametrize('teams', [(0,108),(127,127),(True,108),('127',108),(-1,108)])
def test_invalid_teams(teams):
    m = MatchSessionManager()
    with pytest.raises(ValueError): m.begin(*teams)
    assert m.current is None


def test_no_implicit_replacement_or_close():
    m = MatchSessionManager(); s = m.begin(127,108)
    with pytest.raises(ValueError): m.begin(1,2)
    with pytest.raises(ValueError): m.close(s.session_id)
    assert m.current == s


def test_invalid_transition_and_duplicate():
    m = MatchSessionManager(); s = m.begin(127,108)
    with pytest.raises(ValueError): m.transition(s.session_id,S.LIVE)
    assert m.current == s
    assert m.transition(s.session_id,S.PRE_MATCH) == s
    end = m.transition(s.session_id,S.ABORTED)
    with pytest.raises(ValueError): m.transition(s.session_id,S.READY)
    assert m.current == end


@pytest.mark.parametrize('states', [[],[S.READY],[S.READY,S.LIVE],[S.READY,S.LIVE,S.PAUSED],[S.READY,S.LIVE,S.HALF_TIME]])
def test_abort(states):
    m = MatchSessionManager(); s = m.begin(127,108)
    for state in states: m.transition(s.session_id,state)
    m.transition(s.session_id,S.ABORTED); m.close(s.session_id)
    assert m.current is None
