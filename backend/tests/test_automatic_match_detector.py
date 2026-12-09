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
from app.automatic_match_detector import AutomaticMatchDetector
from app.match_session_manager import MatchSessionManager, SessionState

P = 'common/script/flow/Match/'

def make():
    m = MatchSessionManager()
    return m, AutomaticMatchDetector(m, 'capture')

def test_three_matches():
    m,d = make()
    ids = []
    for i,(h,a,end) in enumerate([(127,108,'MatchDiscontinue'),(127,108,'MatchDiscontinueTeam'),(172,119,'MatchDiscontinue')]):
        s = d.observe('capture',i*3+1,P+'MatchSetup.json',h,a).session
        ids.append(s.session_id)
        assert d.observe('capture',i*3+2,P+'MatchIdle.json').action == 'IGNORED'
        assert d.observe('capture',i*3+3,P+end+'.json').session.state == SessionState.ABORTED
        assert m.current is None
    assert len(set(ids)) == 3

def test_pause_resume_candidate():
    m,d = make()
    s=d.observe('capture',1,P+'MatchSetup.json',127,108).session
    m.transition(s.session_id,SessionState.READY)
    m.transition(s.session_id,SessionState.LIVE)
    assert d.observe('capture',2,P+'MatchPause.json').action=='PAUSE'
    assert d.observe('capture',3,P+'MatchPostPause.json').action=='IGNORED'
    assert d.observe('capture',4,P+'MatchIdle.json').action=='RESUME_CANDIDATE'
    assert m.current.state==SessionState.PAUSED
    assert m.current.session_id==s.session_id

def test_conflict_and_replay():
    m,d=make()
    s=d.observe('capture',1,P+'MatchSetup.json',127,108).session
    assert d.observe('capture',1,P+'MatchSetup.json',127,108).action=='IGNORED'
    assert d.observe('capture',2,P+'MatchSetup.json',172,119).action=='SETUP_CONFLICT'
    assert m.current==s
    d.observe('capture',3,P+'MatchDiscontinue.json')
    d.observe('capture',4,P+'MatchSetup.json',127,108)
    assert d.observe('capture',3,P+'MatchDiscontinue.json').action=='IGNORED'
    assert m.current is not None

def test_invalid_input():
    m,d=make()
    with pytest.raises(ValueError): d.observe('other',1,P+'MatchSetup.json',127,108)
    with pytest.raises(ValueError): d.observe('capture',1,P+'MatchSetup.json',127,127)
    assert d.last_sequence==0 and m.current is None

def test_exit():
    m,d=make()
    d.observe('capture',1,P+'MatchSetup.json',127,108)
    assert d.observe('capture',2,'common/script/flow/ProcExit.json').action=='CLOSE'
    assert m.current is None
    with pytest.raises(ValueError): d.observe('capture',3,P+'MatchSetup.json',127,108)

def test_unrelated_resources():
    m,d=make()
    assert d.observe('capture',1,'other/MatchSetup.json',127,108).action=='IGNORED'
    assert m.current is None
