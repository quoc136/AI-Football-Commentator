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

"""E3: session-scoped roster envelopes and atomic publication.
Single trusted producer, serialized session transitions. Lua wiring is separate.
"""
import json
import os
import tempfile
from pathlib import Path
from uuid import UUID
from .full_roster_cache import FullRosterCache
from .match_session_manager import SessionState


def roster_path(directory, session_id):
    if not isinstance(session_id, str) or UUID(session_id).hex != session_id:
        raise ValueError('Invalid session ID')
    return Path(directory) / (session_id + '.json')


def _current(manager, session_id):
    session = manager.current
    if session is None or session.session_id != session_id or session.state != SessionState.PRE_MATCH:
        raise ValueError('Expected current pre-match session')
    return session


def _validate(data, session, capture_id, profiles):
    if not isinstance(capture_id, str) or not capture_id.strip():
        raise ValueError('Invalid capture ID')
    if (type(data.get('schema_version')) is not int or data['schema_version'] != 2
            or data.get('session_id') != session.session_id or data.get('capture_id') != capture_id
            or (data.get('home_team'), data.get('away_team')) != (session.home_team, session.away_team)):
        raise ValueError('Roster envelope mismatch')
    rows = data['rows']
    if len(rows) != 80 or {(r['team'],r['slot']) for r in rows} != {(t,s) for t in (0,1) for s in range(40)}:
        raise ValueError('Incomplete roster')
    return FullRosterCache(1, session.home_team, session.away_team, rows, data['starting_xi'], profiles)


def publish_roster(directory, manager, session_id, capture_id, data, profiles):
    """Publish a producer-supplied v2 envelope; never relabel legacy data."""
    session = _current(manager, session_id)
    _validate(data, session, capture_id, profiles)
    path = roster_path(directory, session_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        raise FileExistsError(path)
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, suffix='.tmp', delete=False) as f:
            tmp = Path(f.name)
            json.dump(data, f, ensure_ascii=False, allow_nan=False)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)
    return path


def load_session_roster(directory, manager, session_id, capture_id, profiles):
    session = _current(manager, session_id)
    data = json.loads(roster_path(directory, session_id).read_text(encoding='utf-8'))
    return _validate(data, session, capture_id, profiles)
