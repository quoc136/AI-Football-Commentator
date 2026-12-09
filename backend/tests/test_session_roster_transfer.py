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

import json
import pytest
from app.match_session_manager import MatchSessionManager, SessionState
from app.session_roster_transfer import publish_roster, load_session_roster, roster_path
from test_prematch_roster_bridge import sample, Profiles

@pytest.fixture
def setup():
    m = MatchSessionManager(); s = m.begin(127,108)
    d = sample(); d.update(schema_version=2, session_id=s.session_id, capture_id='capture-a')
    return m,s,d

def test_roundtrip(tmp_path, setup):
    m,s,d=setup
    p=publish_roster(tmp_path,m,s.session_id,'capture-a',d,Profiles())
    assert len(load_session_roster(tmp_path,m,s.session_id,'capture-a',Profiles()))==80
    assert list(tmp_path.iterdir())==[p]

@pytest.mark.parametrize('key,value',[('schema_version',1),('session_id','old'),('capture_id','other'),('home_team',108),('rows',[]),('starting_xi',[])])
def test_invalid(tmp_path,setup,key,value):
    m,s,d=setup; d[key]=value
    with pytest.raises(ValueError): publish_roster(tmp_path,m,s.session_id,'capture-a',d,Profiles())
    assert not list(tmp_path.iterdir())

def test_same_teams_new_session(tmp_path,setup):
    m,s,d=setup; publish_roster(tmp_path,m,s.session_id,'capture-a',d,Profiles())
    m.transition(s.session_id,SessionState.ABORTED); m.close(s.session_id); n=m.begin(127,108)
    with pytest.raises(FileNotFoundError): load_session_roster(tmp_path,m,n.session_id,'capture-a',Profiles())
    with pytest.raises(ValueError): publish_roster(tmp_path,m,n.session_id,'capture-a',d,Profiles())
    with pytest.raises(ValueError): load_session_roster(tmp_path,m,s.session_id,'capture-a',Profiles())

def test_duplicate(tmp_path,setup):
    m,s,d=setup; publish_roster(tmp_path,m,s.session_id,'capture-a',d,Profiles())
    with pytest.raises(FileExistsError): publish_roster(tmp_path,m,s.session_id,'capture-a',d,Profiles())

def test_failed_replace(tmp_path,setup,monkeypatch):
    m,s,d=setup
    def fail(*args): raise OSError('simulated')
    monkeypatch.setattr('app.session_roster_transfer.os.replace',fail)
    with pytest.raises(OSError): publish_roster(tmp_path,m,s.session_id,'capture-a',d,Profiles())
    assert not list(tmp_path.iterdir())

def test_partial_temp_ignored(tmp_path,setup):
    m,s,d=setup; (tmp_path/'partial.tmp').write_text('{')
    with pytest.raises(FileNotFoundError): load_session_roster(tmp_path,m,s.session_id,'capture-a',Profiles())

def test_wrong_capture_read(tmp_path,setup):
    m,s,d=setup; publish_roster(tmp_path,m,s.session_id,'capture-a',d,Profiles())
    with pytest.raises(ValueError): load_session_roster(tmp_path,m,s.session_id,'capture-b',Profiles())

def test_invalid_path():
    with pytest.raises(ValueError): roster_path('.', '../bad')
