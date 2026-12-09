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
    from app.player_team_identity_resolver import enrich_events, parse_confirmed_snapshots
except ModuleNotFoundError:
    from player_team_identity_resolver import enrich_events, parse_confirmed_snapshots

def snapshot(pid=162114):
    return dict(home=127,away=108,players=[dict(team=1,side=1,slot=21,player_id=pid,name='YAMAL')])
def result(team=1,slot=21):
    return dict(match_count=1,events=[dict(team=team,player_slot=slot)])
def test_resolve():
    e=enrich_events(result(),[snapshot()],team_names={108:'Barcelona'})['events'][0]
    assert (e['player_id'],e['team_id'],e['team_name'])==(162114,108,'Barcelona')
def test_conflict():
    assert enrich_events(result(),[snapshot(),snapshot(123)])['events'][0]['player_id'] is None
def test_missing():
    assert enrich_events(result(slot=22),[snapshot()])['events'][0]['player_id'] is None
def test_no_snapshot():
    assert enrich_events(result(),[])['events'][0]['team_id'] is None
def test_no_mutation():
    r=result(); enrich_events(r,[snapshot()]); assert 'player_id' not in r['events'][0]
def test_multiple_matches():
    with pytest.raises(ValueError): enrich_events(dict(match_count=2,events=[]),[])
def test_unconfirmed():
    assert parse_confirmed_snapshots('[AI_PLAYER_MAP] SNAPSHOT=1 PERIOD=1 CLOCK=00:48 HOME=127 AWAY=108 SCORE=0:0')==[]
def test_parser():
    lines=['[AI_PLAYER_MAP] SNAPSHOT=1 PERIOD=1 CLOCK=00:48 HOME=127 AWAY=108 SCORE=0:0']
    for t in range(2):
        for p in range(11): lines.append(f'[AI_PLAYER_MAP] SNAPSHOT=1 TEAM={t} SIDE={t} POSITION={p} SLOT={p} INDEX={t*11+p} OBJECT=ABC PLAYER_ID={100+t*11+p} NAME=Player {p}')
    lines+=['[AI_PLAYER_MAP] SNAPSHOT_END=1 PLAYERS=22 STATUS=CANDIDATE','[AI_PLAYER_MAP] SNAPSHOT_CONFIRMED=1 VALID_OBSERVATIONS=3']
    assert len(parse_confirmed_snapshots('\n'.join(lines))[0]['players'])==22
