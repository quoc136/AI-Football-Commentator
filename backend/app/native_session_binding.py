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

"""Explicit capture boundaries. Caller must supply independently verified markers."""
from dataclasses import dataclass
import struct
from .realtime_native_reader import RECORD
from .match_session_manager import SessionState


@dataclass(frozen=True)
class BoundBatch:
    session_id: str
    capture_id: str
    first_sequence: int
    last_sequence: int
    data: bytes


class NativeSessionBinding:
    """One capture stream, one open interval; serialized calls only.

    Markers are exclusive end / inclusive start. Drain through end before
    opening another interval. Original sequence numbers are preserved.
    """
    def __init__(self, manager, capture_id):
        if not isinstance(capture_id, str) or not capture_id.strip():
            raise ValueError('Invalid capture ID')
        self.manager = manager
        self.capture_id = capture_id
        self.next_sequence = 1
        self._session = None
        self._start = None
        self._end = None

    def begin(self, session_id, first_sequence):
        current = self.manager.current
        if current is None or current.session_id != session_id or current.state != SessionState.PRE_MATCH:
            raise ValueError('Expected current pre-match session')
        if self._session is not None or type(first_sequence) is not int or first_sequence < self.next_sequence:
            raise ValueError('Invalid start boundary')
        self._session, self._start, self._end = session_id, first_sequence, None

    def end(self, session_id, exclusive_sequence):
        if self._session is None or session_id != self._session or self._end is not None:
            raise ValueError('Unknown or already ended binding')
        if type(exclusive_sequence) is not int or exclusive_sequence < max(self.next_sequence, self._start):
            raise ValueError('Invalid end boundary')
        self._end = exclusive_sequence
        self._release()

    def _release(self):
        if self._end is not None and self.next_sequence >= self._end:
            self._session = self._start = self._end = None

    def feed(self, capture_id, data):
        if capture_id != self.capture_id:
            raise ValueError('Wrong capture')
        if not isinstance(data, bytes) or len(data) % RECORD.size:
            raise ValueError('Incomplete record batch')
        first = self.next_sequence
        for expected, row in enumerate(RECORD.iter_unpack(data), first):
            if row[0] != expected:
                raise ValueError('Sequence gap or duplicate')
        stop = first + len(data)//RECORD.size
        # Never silently consume records beyond an unknown next boundary.
        if self._session is None and data:
            raise ValueError('No binding; explicit gap discard required')
        if self._end is not None and stop > self._end:
            raise ValueError('Split batch at end boundary before feeding')
        lo = max(first, self._start or first)
        batch = None
        if lo < stop:
            current = self.manager.current
            if current is None or current.session_id != self._session:
                raise ValueError('Stale session binding')
            batch = BoundBatch(self._session, self.capture_id, lo, stop-1, data[(lo-first)*RECORD.size:])
        self.next_sequence = stop
        self._release()
        return batch

    def discard_gap(self, capture_id, data):
        if self._session is not None or capture_id != self.capture_id:
            raise ValueError('Cannot discard bound records or wrong capture')
        if not isinstance(data, bytes) or len(data) % RECORD.size:
            raise ValueError('Incomplete record batch')
        for expected, row in enumerate(RECORD.iter_unpack(data), self.next_sequence):
            if row[0] != expected:
                raise ValueError('Sequence gap or duplicate')
        self.next_sequence += len(data)//RECORD.size
