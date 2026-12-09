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
import struct
from app.match_metadata import MatchMetadata
from test_single_match import setup
from test_lifecycle_stream import write, obs, stats


def test_metadata_custom_database(tmp_path):
    team = bytearray(1532); struct.pack_into('<I',team,0,42); struct.pack_into('<I',team,8,127); team[0x170:0x174]=b'Team'
    coach = bytearray(100); struct.pack_into('<I',coach,0,42); coach[8:13]=b'Coach'
    stadium = bytearray(392); struct.pack_into('<H',stadium,4,7); stadium[189:194]=b'Arena'
    for name,data in [('Team',team),('Coach',coach),('Stadium',stadium)]: (tmp_path/(name+'.raw')).write_bytes(data)
    m=MatchMetadata(tmp_path,{9:'Cup'}); assert not m.errors
    e,c,s,r,b=setup(tmp_path); e.metadata=m; r(); b(); s(); e.poll()
    write(tmp_path/'lifecycle.jsonl',[obs(1,'SET_TEAMS'),obs(2,'MATCH_CONDITIONS',conditions=dict(game_stadium_id=7,tournament_id=9,allow_database_fallback=True))]); s(heartbeat=2); e.poll()
    meta=e.context()['metadata']; assert meta['home']['coach']['name']=='Coach'; assert meta['away']['name'] is None; assert meta['stadium']['name']=='Arena'; assert meta['tournament']['name']=='Cup'
    s('b','RESETTING',3); e.poll(); assert e.context()['metadata'] is None


def test_missing_metadata(tmp_path):
    m=MatchMetadata(tmp_path); assert m.team(1)['name'] is None; assert 'teams' in m.errors
    assert m.context(1,2,{'tournament_id':9})['tournament']=={'id':9,'name':None}


def test_final_drain(tmp_path):
    e,c,s,r,b=setup(tmp_path); r(); b(); s(); e.poll(); p=tmp_path/'lifecycle.jsonl'
    write(p,[obs(1,'SET_TEAMS'),obs(2,'STATS',stats=stats(1,1))]); s(heartbeat=2); e.poll(); reader=e.reader
    b(300); write(p,[obs(3,'RESOURCE',resource='matchresult.json',stats=stats(2,90))]); s(status='ENDED',heartbeat=3)
    path=tmp_path/'match.json'; d=json.loads(path.read_text()); d['final_records']=300; path.write_text(json.dumps(d)); e.poll()
    assert reader.next_sequence==301 and e.context()['final_statistics_complete'] is True
    assert e.context()['lineup'] is not None
    e.poll(); assert e.context()['final_statistics_complete'] is True


def test_empty_ended_then_new_heartbeat(tmp_path):
    e,c,s,r,b=setup(tmp_path)
    for i in range(1,5):
        s('', 'ENDED', i); e.poll()
        assert e.status=='WAITING' and e.processor is None
    r(); b(); s(heartbeat=5); e.poll(); assert e.reader is None
    s(heartbeat=6); e.poll(); assert e.reader is not None
