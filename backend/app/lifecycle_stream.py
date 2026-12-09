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

"""Generation-bound incremental lifecycle journal."""
import json
from .lifecycle.engine import MatchLifecycleEngine
from .lifecycle.models import LifecycleObservation

class LifecycleStream:
    def __init__(self, path, match_id, stadium_resolver=None):
        self.path, self.match_id = path, match_id
        self.offset = self.sequence = 0
        self.engine = MatchLifecycleEngine(stadium_resolver=stadium_resolver)

    def read(self):
        with self.path.open('rb') as f:
            f.seek(self.offset)
            raw = f.read(1024*1024)
        lines = raw.split(b'\n')[:-1]
        observations = []
        for i, line in enumerate(lines, self.sequence+1):
            o = LifecycleObservation.model_validate_json(line)
            if o.match_id != self.match_id or o.sequence != i:
                raise ValueError('Lifecycle generation/sequence mismatch')
            observations.append(o)
        return observations, sum(len(line)+1 for line in lines)

    def commit(self, observations, size):
        events = []
        for o in observations:
            events.extend(self.engine.process(o))
        self.offset += size
        self.sequence += len(observations)
        return events

    def snapshot(self):
        s = self.engine.get_state(self.match_id)
        return s.model_dump(mode='json', exclude={'events'}) if s else None
