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
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.match_context_router import create_match_context_router

@pytest.fixture
def client():
    app = FastAPI()
    app.include_router(create_match_context_router())
    return TestClient(app)

def send(client, seq=1, kind='BALL_TOUCH', match='tc14a', index=1, **attrs):
    return client.post('/match-context/events', json={'match_id':match,'event':dict(match_index=index,sequence=seq,phase=3,tick=seq,event_type=kind,team=1,player_id=162114,player_name='YAMAL',attributes=attrs)})

def test_ingest(client):
    assert send(client).json()['accepted'] is True
    assert client.get('/match-context/tc14a').json()['event_count']==1

def test_duplicate(client):
    send(client); assert send(client).json()['accepted'] is False
    assert client.get('/match-context/tc14a').json()['event_count']==1

def test_conflict(client):
    send(client); assert send(client,kind='FOUL').status_code==409

def test_order(client):
    send(client,seq=2); assert send(client).status_code==409

def test_isolation(client):
    send(client,kind='GOAL',scoring_team=1); send(client,match='other')
    assert client.get('/match-context/other').json()['score']['team_1']==0

def test_wrong_index(client):
    send(client); assert send(client,seq=2,index=2).status_code==409

def test_missing(client):
    assert client.get('/match-context/missing').status_code==404

def test_invalid(client):
    assert client.post('/match-context/events',json={}).status_code==422
    assert send(client,kind='GOAL').status_code==409
    assert client.get('/match-context/tc14a').status_code==404

def test_stats(client):
    send(client,kind='GOAL',scoring_team=1)
    assert client.get('/match-context/tc14a/stats').json()['score']['team_1']==1

def test_events_players(client):
    send(client)
    assert len(client.get('/match-context/tc14a/events').json()['events'])==1
    assert client.get('/match-context/tc14a/players').json()['players'][0]['player_id']==162114
