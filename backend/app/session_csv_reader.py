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

"""E4C.2: bounded append-only session CSV reader and offline boundary replay."""
import argparse
import csv
import math
import os
from dataclasses import dataclass
from pathlib import Path
from .automatic_match_detector import AutomaticMatchDetector
from .match_session_manager import MatchSessionManager
from .realtime_native_reader import RECORD

HEADER = 'sequence,resource,committed,exported,full,busy,nulls,home,away,cpu_time'

@dataclass(frozen=True)
class Observation:
    capture_id: str
    sequence: int
    resource: str
    committed: int
    exported: int
    full: int
    busy: int
    nulls: int
    home: int | None
    away: int | None
    cpu_time: float

    @property
    def boundary(self):
        return self.committed + 1

    def dispatch(self, detector):
        return detector.observe(self.capture_id, self.sequence, self.resource, self.home, self.away)

class SessionCSVReader:
    def __init__(self, path, max_rows=128):
        self.path = Path(path)
        if not self.path.name.endswith('_session.csv') or type(max_rows) is not int or max_rows < 1:
            raise ValueError('Invalid session reader configuration')
        self.capture_id = self.path.name[:-len('_session.csv')]
        self.max_rows = max_rows
        self.offset = 0
        self.previous = None
        self.identity = None
        self.header = False
        self.failed = False

    def poll(self):
        if self.failed:
            raise RuntimeError('Session reader stopped')
        try:
            return self._poll()
        except (OSError, ValueError, RuntimeError, csv.Error):
            self.failed = True
            raise

    def _poll(self):
        try:
            f = self.path.open('rb')
        except FileNotFoundError:
            if self.identity is None:
                return []
            raise RuntimeError('Session CSV disappeared')
        with f:
            st = os.fstat(f.fileno())
            identity = (st.st_dev, st.st_ino)
            if self.identity is not None and (identity != self.identity or st.st_size < self.offset):
                raise RuntimeError('Session CSV replaced or truncated')
            self.identity = identity
            f.seek(self.offset)
            result = []
            while len(result) < self.max_rows:
                raw = f.readline(4097)
                if len(raw) > 4096:
                    raise ValueError('Session line too long')
                if not raw.endswith(b'\n'):
                    break
                line = raw.decode('ascii').rstrip('\r\n')
                if not self.header:
                    if line != HEADER:
                        raise ValueError('Invalid session header')
                    self.header = True
                else:
                    fields = next(csv.reader([line], strict=True))
                    if len(fields) != 10:
                        raise ValueError('Invalid session row')
                    s,r,c,e,full,busy,nulls,h,a,t = fields
                    o = Observation(self.capture_id,int(s),r,int(c),int(e),int(full),int(busy),int(nulls),int(h) if h else None,int(a) if a else None,float(t))
                    p = self.previous
                    if o.sequence != (p.sequence+1 if p else 1) or not r or not math.isfinite(o.cpu_time) or o.cpu_time < 0 or not 0 <= o.exported <= o.committed or min(o.full,o.busy,o.nulls)<0:
                        raise ValueError('Invalid session counters')
                    if p and (o.committed<p.committed or o.exported<p.exported or o.cpu_time<p.cpu_time or o.full<p.full or o.busy<p.busy or o.nulls<p.nulls):
                        raise ValueError('Session counters regressed')
                    if o.full or o.busy or o.nulls:
                        raise ValueError('Native capture loss indicated')
                    self.previous = o
                    result.append(o)
                self.offset += len(raw)
            return result

def replay(path):
    """Offline only: validate closed ranges against a complete sibling BIN."""
    reader = SessionCSVReader(path)
    binary = reader.path.with_name(reader.capture_id + '.bin')
    data = binary.read_bytes()
    if len(data)%RECORD.size:
        raise ValueError('Partial native record')
    count = len(data)//RECORD.size
    for i,row in enumerate(RECORD.iter_unpack(data),1):
        if row[0]!=i:
            raise ValueError('Native sequence gap')
    detector = AutomaticMatchDetector(MatchSessionManager(),reader.capture_id)
    start = None
    ranges = []
    while True:
        batch = reader.poll()
        if not batch:
            break
        for o in batch:
            if o.committed>count:
                raise ValueError('Boundary exceeds capture')
            d = o.dispatch(detector)
            if d.action == 'SETUP_CONFLICT':
                raise ValueError('Overlapping match setup')
            if d.action == 'BEGIN':
                start = o.boundary
            elif d.action == 'CLOSE':
                ranges.append((d.session.session_id,d.session.home_team,d.session.away_team,start,o.boundary))
                start = None
    if reader.offset != reader.path.stat().st_size or not detector.exited or start is not None:
        raise ValueError('Incomplete session capture')
    return ranges

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('session_csv')
    for sid,h,a,start,end in replay(p.parse_args().session_csv):
        print(f'SESSION={sid} HOME={h} AWAY={a} FIRST={start} END_EXCLUSIVE={end} RECORDS={end-start}')

if __name__=='__main__':
    main()
