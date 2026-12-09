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


from fastapi import APIRouter, HTTPException

from .models import LineupSnapshot


router = APIRouter(
    prefix="/api/v1/lineup",
    tags=["Lineup Intelligence"]
)


from app.services import (
    pes_database as database,
    lineup_detector as detector,
)


def get_team_info(team_id: int):

    team = database.teams.get(team_id)

    if team is None:
        return None

    coach = database.coaches.get(
        team["coach_id"]
    )

    return {
        "team_id": team_id,
        "name": team["name"],
        "coach": coach
    }


@router.get("/database/statistics")
def get_database_statistics():

    return database.statistics()


@router.post("/snapshot")
def receive_snapshot(snapshot: LineupSnapshot):

    try:
        events = detector.process(snapshot)

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )

    return {
        "match_id": snapshot.match_id,
        "home_team": get_team_info(
            snapshot.home_team_id
        ),
        "away_team": get_team_info(
            snapshot.away_team_id
        ),
        "new_events": events,
        "event_count": len(events)
    }


@router.get("/{match_id}/starting")
def get_starting_lineup(match_id: str):

    lineup = detector.get_starting_lineup(
        match_id
    )

    if lineup is None:
        raise HTTPException(
            status_code=404,
            detail="Starting lineup not found"
        )

    return {
        "home_team": get_team_info(
            lineup.home_team_id
        ),
        "away_team": get_team_info(
            lineup.away_team_id
        ),
        "lineup": lineup
    }


@router.get("/{match_id}/current")
def get_current_lineup(match_id: str):

    lineup = detector.get_current_lineup(
        match_id
    )

    if lineup is None:
        raise HTTPException(
            status_code=404,
            detail="Current lineup not found"
        )

    return lineup


@router.get("/{match_id}/substitutions")
def get_substitutions(match_id: str):

    if detector.get_current_lineup(match_id) is None:
        raise HTTPException(
            status_code=404,
            detail="Match not found"
        )

    events = detector.get_events(match_id)

    return {
        "match_id": match_id,
        "event_count": len(events),
        "events": events
    }


@router.delete("/{match_id}")
def reset_lineup(match_id: str):

    detector.reset(match_id)

    return {
        "match_id": match_id,
        "status": "reset"
    }
