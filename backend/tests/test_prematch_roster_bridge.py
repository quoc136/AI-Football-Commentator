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
from app.prematch_roster_bridge import load_roster

class Profiles:
    def resolve(self, p): return {'name': str(p)}

def sample():
    return dict(schema_version=1,home_team=127,away_team=108,rows=[dict(team=t,slot=s,player_id=1+t*40+s) for t in (0,1) for s in range(40)],starting_xi=[dict(team=t,position=s,slot=s) for t in (0,1) for s in range(11)])

def test_load(tmp_path):
    p=tmp_path/'roster.json'; p.write_text(json.dumps(sample()))
    assert len(load_roster(p,Profiles(),127,108))==80

def test_wrong_team(tmp_path):
    p=tmp_path/'roster.json'; p.write_text(json.dumps(sample()))
    with pytest.raises(ValueError): load_roster(p,Profiles(),108,127)

def test_missing_row(tmp_path):
    p=tmp_path/'roster.json'; d=sample(); d['rows'].pop(); p.write_text(json.dumps(d))
    with pytest.raises(ValueError): load_roster(p,Profiles(),127,108)
