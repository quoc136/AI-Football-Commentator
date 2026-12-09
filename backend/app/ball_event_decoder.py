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

"""Offline ball event decoder V2.0; native capture records are 816 bytes."""
import struct
from collections import defaultdict
from pathlib import Path

RECORD = struct.Struct('<QQ200I')
LIVE_PHASES = {1, 3, 5, 7}

def decode_ball_events(data: bytes, *, _rows=None):
    if len(data) % RECORD.size:
        raise ValueError('Incomplete native record')
    touches = defaultdict(set)
    events = []
    last_touch = None
    previous = None
    for seq, history, *a in (RECORD.iter_unpack(data) if _rows is None else _rows):
        if previous is not None and seq != previous + 1:
            raise ValueError('Native sequence gap')
        previous = seq
        kind, start, end, _, phase = a[:5]
        if phase not in LIVE_PHASES and not (kind == 24 and phase == 0):
            last_touch = None
            continue
        if kind not in (7, 24):
            continue
        team, slot = a[6:8]
        if team not in (0, 1) or not 0 <= slot < 40:
            continue
        base = dict(sequence=seq, phase=phase, start_tick=start, end_tick=end, team=team)
        if kind == 7:
            touches[history, phase, start].add((team, slot))
            last_touch = dict(team=team, slot=slot, tick=start, sequence=seq)
            events.append(dict(base, event_type='BALL_TOUCH', slot=slot, touch_kind=a[5]))
        else:
            expected = a[31] if a[31] < 40 else None
            # A kickoff pass can begin in phase 0 and end in live phase 1.
            # Only admit that transition with a unique matching teammate touch.
            candidates = touches.get((history, 1 if phase == 0 else phase, end), set())
            if phase == 0:
                if expected is None or expected == slot or candidates != {(team, expected)}:
                    continue
                base['native_phase'] = 0
                base['phase'] = 1
            actual = next(iter(candidates)) if len(candidates) == 1 else None
            result = 'PASS_UNKNOWN'
            if actual is not None:
                if actual[0] != team:
                    result = 'PASS_INTERRUPTED'
                elif actual[1] == expected and slot != expected:
                    result = 'PASS_COMPLETED'
            events.append(dict(base, event_type=result, passer_slot=slot,
                               pass_type='UNKNOWN', pass_type_confidence='unknown',
                               expected_receiver_slot=expected,
                               receiver_team=actual[0] if actual else None,
                               receiver_slot=actual[1] if actual else None))
    return dict(events=events, last_touch=last_touch)

if __name__ == '__main__':
    import argparse, json
    from collections import Counter
    parser = argparse.ArgumentParser()
    parser.add_argument('capture', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = decode_ball_events(args.capture.read_bytes())
    args.output.write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(dict(Counter(e['event_type'] for e in result['events'])))
