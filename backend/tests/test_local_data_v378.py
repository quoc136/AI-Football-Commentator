# AI Football Commentator (AIFC)
# Copyright (c) 2026 Quốc Nguyễn
# SPDX-License-Identifier: GPL-3.0-or-later
import json
import pytest
from app.pesdb.loader import PESDatabase, REQUIRED_FILES
from app.player_profile_resolver import PlayerProfileResolver


def test_missing_database(tmp_path):
    with pytest.raises(FileNotFoundError, match='docs/INSTALLATION.md') as err:
        PESDatabase(tmp_path).load()
    assert all(n in str(err.value) for n in REQUIRED_FILES)


def test_missing_profiles(tmp_path):
    with pytest.raises(FileNotFoundError, match='app.demo'):
        PlayerProfileResolver(tmp_path / 'missing.json')


def test_synthetic_profiles(tmp_path):
    p = tmp_path / 'profiles.json'
    p.write_text(json.dumps({'schema_version':1,'player_count':1,'players':{'900001':{'player_id':900001,'name':'Demo Player'}}}))
    assert PlayerProfileResolver(p).resolve(900001)['name'] == 'Demo Player'
