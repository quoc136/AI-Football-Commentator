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
from .models import LifecycleObservation
from app.services import (
    lifecycle_engine as engine,
    goal_service,
    match_registry,
    match_write_lock,
)

router = APIRouter(
    prefix="/api/v1/lifecycle",
    tags=["Match Lifecycle"],
)

def require_match(match_id: str):

    state = engine.get_state(match_id)

    if state is None:
        raise HTTPException(
            status_code=404,
            detail="Match not found",
        )

    return state



@router.post("/observation")
def process_observation(
    observation: LifecycleObservation,
):

    with match_write_lock:

        previous_state = engine.get_state(
            observation.match_id
        )

        previous_sequence = (
            previous_state.last_sequence
            if previous_state is not None
            else 0
        )

        new_events = engine.process(
            observation
        )

        state = require_match(
            observation.match_id
        )

        new_goal_events = []

        # Only forward observations accepted
        # by the Lifecycle Engine.

        accepted = (
            state.last_sequence > previous_sequence
            and state.last_sequence
            == observation.sequence
        )

        if accepted:

            new_goal_events = goal_service.process(
                observation,
                state,
            )

        return {
            "match_id": observation.match_id,

            "phase": state.phase,
            "paused": state.paused,

            "last_sequence": state.last_sequence,

            "new_events": new_events,

            "new_event_count": len(new_events),

            "total_event_count": len(state.events),

            "new_goal_events": [
                event.model_dump(mode="json")
                for event in new_goal_events
            ],

            "new_goal_event_count": len(
                new_goal_events
            ),

            "total_goal_event_count": len(
                match_registry.get_events(
                    observation.match_id
                )
            ),
        }



@router.get("/matches")
def get_matches():

    matches = []

    for state in engine.matches.values():

        matches.append({
            "match_id": state.match_id,
            "home_team_id": state.home_team_id,
            "away_team_id": state.away_team_id,
            "phase": state.phase,
            "paused": state.paused,
            "event_count": len(state.events),
        })

    return {
        "match_count": len(matches),
        "matches": matches,
    }


@router.get("/{match_id}/state")
def get_match_state(match_id: str):

    state = require_match(match_id)

    return state.model_dump(
        exclude={"events"}
    )


@router.get("/{match_id}/events")
def get_match_events(
    match_id: str,
    commentary_only: bool = False,
):

    state = require_match(match_id)

    events = state.events

    if commentary_only:

        events = [
            event
            for event in events
            if event.commentary
        ]

    return {
        "match_id": match_id,
        "event_count": len(events),
        "events": events,
    }


@router.get("/{match_id}/added-time")
def get_added_time(match_id: str):

    state = require_match(match_id)

    return {
        "match_id": match_id,
        "first_half": state.added_time_by_period.get(1),
        "second_half": state.added_time_by_period.get(2),
        "extra_time_first": state.added_time_by_period.get(3),
        "extra_time_second": state.added_time_by_period.get(4),
    }



@router.delete("/{match_id}")
def reset_match(match_id: str):

    with match_write_lock:

        require_match(match_id)

        engine.reset(match_id)

        goal_service.reset(match_id)

        match_registry.reset(match_id)

        return {
            "match_id": match_id,
            "status": "deleted",
        }

