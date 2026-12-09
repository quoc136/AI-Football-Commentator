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

"""Isolated in-memory API for normalized match events (V1.0)."""
from threading import RLock
from typing import Any
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, StrictInt
from .match_context_engine import MatchContextEngine

class Event(BaseModel):
    model_config = {'extra': 'allow'}
    match_index: StrictInt = Field(ge=1)
    sequence: StrictInt = Field(ge=1)
    phase: StrictInt = Field(ge=0, le=10)
    tick: StrictInt | None = Field(default=None, ge=0)
    event_type: str = Field(min_length=1)
    team: StrictInt | None = Field(default=None, ge=0, le=1)
    player_id: StrictInt | None = None
    player_name: str | None = None
    attributes: dict[str, Any] = Field(default_factory=dict)

class Submission(BaseModel):
    match_id: str = Field(min_length=1, max_length=128, pattern=r'^[a-zA-Z0-9_-]+$')
    event: Event

def create_match_context_router():
    router = APIRouter(prefix='/match-context', tags=['Match Context V1'])
    matches = {}
    lock = RLock()

    @router.post('/events')
    def ingest(body: Submission):
        e = body.event.model_dump()
        with lock:
            engine = matches.get(body.match_id)
            if engine is None:
                engine = MatchContextEngine(e['match_index'])
            try:
                accepted = engine.apply(e)
            except ValueError as exc:
                raise HTTPException(409, str(exc)) from exc
            matches[body.match_id] = engine
            return {'match_id': body.match_id, 'accepted': accepted, 'sequence': e['sequence']}

    def snapshot(match_id):
        with lock:
            if match_id not in matches:
                raise HTTPException(404, 'Match not found')
            return {'match_id': match_id, **matches[match_id].context()}

    @router.get('/{match_id}')
    def context(match_id: str):
        return snapshot(match_id)

    @router.get('/{match_id}/stats')
    def stats(match_id: str):
        c = snapshot(match_id)
        return {k: c[k] for k in ('match_id','score','shootout_score','team_statistics','statistics_source','score_source')}

    @router.get('/{match_id}/events')
    def events(match_id: str):
        c = snapshot(match_id)
        return {'match_id': match_id, 'events': c['recent_events'], 'event_count': c['event_count']}

    @router.get('/{match_id}/players')
    def players(match_id: str):
        return {'match_id': match_id, 'players': snapshot(match_id)['player_statistics']}

    return router

router = create_match_context_router()
