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

"""Offline TC14-A regression. Supply original capture/log via environment."""
import os
from pathlib import Path
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.unified_event_decoder import decode_unified_events
from app.player_team_identity_resolver import parse_confirmed_snapshots, enrich_events
from app.player_profile_resolver import PlayerProfileResolver
from app.match_context_router import create_match_context_router

@pytest.fixture(scope='module')
def replay():
    capture = Path(os.environ['AIFC_CAPTURE'])
    log = Path(os.environ['AIFC_LOG'])
    profiles = PlayerProfileResolver(Path(os.environ['AIFC_PROFILES']))
    decoded = decode_unified_events(capture.read_bytes())
    snapshots = parse_confirmed_snapshots(log.read_text(encoding='utf-8', errors='replace'))
    assert decoded['match_count'] == 1
    assert len(snapshots) == 3
    result = enrich_events(decoded, snapshots, profiles, {127:'Bayern Munich',108:'Barcelona'})
    app = FastAPI()
    app.include_router(create_match_context_router())
    with TestClient(app) as client:
        for event in result['events']:
            response = client.post('/match-context/events', json={'match_id':'tc14a','event':event})
            assert response.status_code == 200, response.text
            assert response.json()['accepted'] is True
        yield client, result['events']

def test_score(replay):
    client, events = replay
    c = client.get('/match-context/tc14a').json()
    assert c['score'] == {'team_0':0,'team_1':1}
    assert c['shootout_score'] == {'team_0':0,'team_1':0}
    assert c['event_count'] == len(events)
    assert len(c['goal_history']) == 1

def test_confirmed_identities(replay):
    _, events = replay
    byseq = {e['sequence']:e for e in events}
    assert byseq[2277]['event_type'] == 'OFFSIDE'
    assert byseq[2277]['player_id'] == 47287
    assert byseq[2925]['event_type'] == 'GOAL'
    assert byseq[2925]['player_id'] == 162114
    assert byseq[2925]['attributes']['set_piece'] == 'FREE_KICK'
    assert byseq[2925]['attributes']['set_piece_sequence'] == 2915

def test_duplicate_goal(replay):
    client, events = replay
    goal = next(e for e in events if e['sequence']==2925)
    r = client.post('/match-context/events',json={'match_id':'tc14a','event':goal})
    assert r.status_code == 200 and r.json()['accepted'] is False
    assert client.get('/match-context/tc14a').json()['score']['team_1']==1

def test_views(replay):
    client, events = replay
    c = client.get('/match-context/tc14a').json()
    assert client.get('/match-context/tc14a/stats').json()['team_statistics']==c['team_statistics']
    assert client.get('/match-context/tc14a/events').json()['events']==c['recent_events']
    assert client.get('/match-context/tc14a/players').json()['players']==c['player_statistics']
    assert client.get('/match-context/nonexistent').status_code==404
