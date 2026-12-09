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

"""E4B: ordered, capture-scoped flow observations; no I/O or native boundaries."""
from dataclasses import dataclass
from .match_session_manager import SessionState


@dataclass(frozen=True)
class Detection:
    action: str
    session: object = None


class AutomaticMatchDetector:
    def __init__(self, manager, capture_id):
        if not isinstance(capture_id, str) or not capture_id.strip():
            raise ValueError('Invalid capture ID')
        self.manager = manager
        self.capture_id = capture_id
        self.last_sequence = 0
        self.exited = False

    def observe(self, capture_id, sequence, resource, home=None, away=None):
        if capture_id != self.capture_id:
            raise ValueError('Wrong capture')
        if type(sequence) is not int or sequence < 1 or not isinstance(resource, str):
            raise ValueError('Invalid observation')
        if sequence <= self.last_sequence:
            return Detection('IGNORED')
        if self.exited:
            raise ValueError('Capture exited')
        key = resource.lower().replace('/', '\\')
        prefix = 'common\\script\\flow\\match\\'
        current = self.manager.current
        result = Detection('IGNORED')
        if key == prefix + 'matchsetup.json':
            if any(type(t) is not int or t <= 0 for t in (home, away)) or home == away:
                raise ValueError('Invalid teams')
            if current is not None:
                # Do not destroy a live session on an ambiguous setup callback.
                result = Detection('SETUP_CONFLICT', current)
            else:
                result = Detection('BEGIN', self.manager.begin(home, away))
        elif key in (prefix+'matchdiscontinue.json', prefix+'matchdiscontinueteam.json', 'common\\script\\flow\\procexit.json'):
            if current is not None:
                if current.state not in (SessionState.FINISHED, SessionState.ABORTED):
                    self.manager.transition(current.session_id, SessionState.ABORTED)
                result = Detection('CLOSE', self.manager.close(current.session_id))
            if key.endswith('\\procexit.json'):
                self.exited = True
        elif current is not None:
            if key == prefix+'matchpause.json' and current.state == SessionState.LIVE:
                result = Detection('PAUSE', self.manager.transition(current.session_id, SessionState.PAUSED))
            elif key == prefix+'matchidle.json' and current.state == SessionState.PAUSED:
                # Caller must confirm clock progression before resuming.
                result = Detection('RESUME_CANDIDATE', current)
        self.last_sequence = sequence
        return result
