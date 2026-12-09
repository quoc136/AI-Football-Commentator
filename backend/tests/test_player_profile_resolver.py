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

from app.player_profile_resolver import PlayerProfileResolver
import pytest

@pytest.fixture(scope='module')
def resolver():
    return PlayerProfileResolver()

def test_count(resolver):
    assert len(resolver) == 27003

@pytest.mark.parametrize('pid,role,group', [(119693,'RWF','FWD'),(107646,'LWF','FWD'),(164893,'SS','FWD'),(114593,'CB','DEF'),(117948,'GK','GK'),(107949,'DMF','MID')])
def test_position(resolver,pid,role,group):
    p=resolver.resolve(pid)
    assert p['player_id']==pid
    assert p['registered_position']==role
    assert p['position_group']==group

def test_unknown(resolver):
    assert resolver.resolve(-1) is None

def test_copy(resolver):
    p=resolver.resolve(119693)
    p['name']='changed'
    assert resolver.resolve(119693)['name']!='changed'
