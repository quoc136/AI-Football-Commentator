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

"""E1: explicit, single-owner session lifecycle; no capture inference or I/O."""
from dataclasses import dataclass, replace
from enum import Enum
from uuid import uuid4


class SessionState(str, Enum):
    PRE_MATCH = 'PRE_MATCH'
    READY = 'READY'
    LIVE = 'LIVE'
    PAUSED = 'PAUSED'
    HALF_TIME = 'HALF_TIME'
    FINISHED = 'FINISHED'
    ABORTED = 'ABORTED'


@dataclass(frozen=True)
class MatchSession:
    session_id: str
    home_team: int
    away_team: int
    state: SessionState = SessionState.PRE_MATCH


class MatchSessionManager:
    """One active session; caller serializes calls and supplies trusted transitions."""
    _allowed = {
        SessionState.PRE_MATCH: {SessionState.READY, SessionState.ABORTED},
        SessionState.READY: {SessionState.LIVE, SessionState.ABORTED},
        SessionState.LIVE: {SessionState.PAUSED, SessionState.HALF_TIME, SessionState.FINISHED, SessionState.ABORTED},
        SessionState.PAUSED: {SessionState.LIVE, SessionState.ABORTED},
        SessionState.HALF_TIME: {SessionState.LIVE, SessionState.ABORTED},
    }

    def __init__(self):
        self._current = None

    @property
    def current(self):
        return self._current

    def begin(self, home_team, away_team):
        if any(type(t) is not int or t <= 0 for t in (home_team, away_team)) or home_team == away_team:
            raise ValueError('Invalid teams')
        if self._current is not None:
            raise ValueError('Close current session first')
        self._current = MatchSession(uuid4().hex, home_team, away_team)
        return self._current

    def _require(self, session_id):
        if self._current is None or self._current.session_id != session_id:
            raise ValueError('Unknown or stale session')
        return self._current

    def transition(self, session_id, state):
        current = self._require(session_id)
        state = SessionState(state)
        if state == current.state:
            return current
        if state not in self._allowed.get(current.state, set()):
            raise ValueError('Invalid session transition')
        self._current = replace(current, state=state)
        return self._current

    def close(self, session_id):
        current = self._require(session_id)
        if current.state not in (SessionState.FINISHED, SessionState.ABORTED):
            raise ValueError('Session is not terminal')
        self._current = None
        return current
