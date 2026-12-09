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


from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from app.models.player import PlayerStats
from app.models.tactical import TeamTacticalStats
from app.intelligence.event_detector import EventDetector
from app.intelligence.player_analyzer import PlayerAnalyzer
from app.intelligence.tactical_analyzer import TacticalAnalyzer
from app.lineup.router import router as lineup_router
from app.lifecycle.router import router as lifecycle_router
from app.services import (
    match_registry,
    match_context_service,
    goal_service,
    match_write_lock,
)
from app.match_context_router import router as match_context_router

app = FastAPI(
    title="AI Football Commentator",
    version="0.3.0"
)
app.include_router(match_context_router)
app.include_router(lineup_router)
app.include_router(lifecycle_router)

class MatchState(BaseModel):
    match_id: str
    home_team: str
    away_team: str
    home_score: int
    away_score: int
    minute: int
    second: int
    period: int


player_stats_storage = {}

tactical_stats_storage = {}


@app.get("/")
def home():
    return {
        "application": "AI Football Commentator",
        "status": "running",
        "version": "0.3.0"
    }




@app.post("/api/v1/match/snapshot")
def receive_match(data: MatchState):

    with match_write_lock:

        new_match = data.model_dump()

        match_id = data.match_id

        previous_match = match_registry.get_snapshot(
            match_id
        )

        detected_events = []

        # Legacy mode:
        # Only detect goals when the match
        # is not managed by Goal Service.

        if not goal_service.is_managed(match_id):

            detected_events = (
                EventDetector.detect_score_changes(
                    previous_match,
                    new_match,
                )
            )

            match_registry.add_events(
                match_id,
                detected_events,
            )

        # Keep snapshot compatibility.

        match_registry.update_snapshot(
            new_match
        )

        return {
            "success": True,

            "message": "Match data received",

            "data": new_match,

            "detected_events": [
                event.model_dump()
                for event in detected_events
            ],
        }



@app.get("/api/v1/match/current")
def get_current_match():

    match_id = match_registry.current_match_id

    if match_id is None:

        return {
            "success": False,
            "message": "No match data available",
        }

    return {
        "success": True,
        "data": match_registry.get_snapshot(
            match_id
        ),
    }


@app.get("/api/v1/match/events")
def get_match_events():

    match_id = match_registry.current_match_id

    events = (
        match_registry.get_events(match_id)
        if match_id is not None
        else []
    )

    return {
        "success": True,
        "total_events": len(events),
        "data": events,
    }


@app.get("/api/v1/match/context")
def get_match_context():

    context = match_registry.get_current_context()

    if context is None:

        return {
            "success": False,
            "message": "No match data available",
        }

    return {
        "success": True,
        "data": context,
    }


@app.get("/api/v1/match/{match_id}/context")
def get_unified_match_context(match_id: str):

    try:

        context = match_context_service.build_context(
            match_id
        )

    except ValueError as exc:

        raise HTTPException(
            status_code=409,
            detail=str(exc),
        )

    if context is None:

        raise HTTPException(
            status_code=404,
            detail="Match not found",
        )

    return {
        "success": True,
        "data": context,
    }


@app.post("/api/v1/players/stats")
def receive_player_stats(data: PlayerStats):
    key = (data.match_id, data.player_id)

    player_stats_storage[key] = data

    return {
        "success": True,
        "message": "Player statistics received",
        "data": data.model_dump()
    }


@app.get("/api/v1/players/{player_id}/analysis")
def get_player_analysis(player_id: str, match_id: str):
    key = (match_id, player_id)

    player = player_stats_storage.get(key)

    if player is None:
        return {
            "success": False,
            "message": "Player statistics not found"
        }

    analysis = PlayerAnalyzer.analyze(player)

    return {
        "success": True,
        "data": analysis
    }

@app.post("/api/v1/tactics/stats")
def receive_tactical_stats(data: TeamTacticalStats):
    key = (data.match_id, data.team)

    tactical_stats_storage[key] = data

    return {
        "success": True,
        "message": "Tactical statistics received",
        "data": data.model_dump()
    }


@app.get("/api/v1/tactics/{team}/analysis")
def get_tactical_analysis(team: str, match_id: str):
    key = (match_id, team)

    stats = tactical_stats_storage.get(key)

    if stats is None:
        return {
            "success": False,
            "message": "Tactical statistics not found"
        }

    analysis = TacticalAnalyzer.analyze(stats)

    return {
        "success": True,
        "data": analysis
    }