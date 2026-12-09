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

"""Offline shot decoder. Save/block/off-target classifications are candidates."""
import struct
from collections import defaultdict
from bisect import bisect_left, bisect_right
from pathlib import Path

RECORD = struct.Struct('<QQ200I')
LIVE_PHASES = {1, 3, 5, 7}


def decode_shot_events(data: bytes, goalkeeper_slots=None, *, _rows=None):
    """goalkeeper_slots: caller-validated set of (native team, squad slot).
    Must be valid throughout this single-match capture; omit if uncertain.
    """
    if len(data) % RECORD.size:
        raise ValueError('Incomplete native record')
    rows = list(RECORD.iter_unpack(data)) if _rows is None else _rows
    if any(r[0] != i for i, r in enumerate(rows, 1)):
        raise ValueError('Native sequence gap')
    if len({r[1] for r in rows}) > 1:
        raise ValueError('Expected single history')
    by_end = defaultdict(list)
    touches = defaultdict(list)
    for seq, history, *a in rows:
        if a[4] not in LIVE_PHASES:
            continue
        if a[0] in (31, 36):
            by_end[history, a[4], a[2]].append((seq, a))
        elif a[0] == 7:
            touches[history, a[4]].append((seq, a))
    # Index by tick once; restore native sequence order for first-contact semantics.
    touch_index = {}
    for key, entries in touches.items():
        ordered = sorted(entries, key=lambda entry: entry[1][1])
        touch_index[key] = ([b[1] for _, b in ordered], ordered)
    events = []
    previous = None
    for seq, history, *a in rows:
        if a[0] != 23 or a[4] not in LIVE_PHASES:
            continue
        _, start, end, _, phase = a[:5]
        team, slot = a[7:9]
        if team not in (0, 1) or slot >= 40 or end < start:
            continue
        linked = by_end[history, phase, end]
        goals = [s for s,b in linked if b[0] == 31 and b[7:10] == [5,team,slot] and b[91] & 255 == 1]
        codes = {b[6] for s,b in linked if b[0] == 36 and b[7+1] == a[6]}
        ticks, ordered = touch_index.get((history, phase), ((), ()))
        window = sorted((entry for entry in ordered[bisect_left(ticks, start):bisect_right(ticks, end)]
                         if entry[0] < seq), key=lambda entry: entry[0])
        contacts = [(s,b[6],b[7],b[5]) for s,b in window if s < seq and start <= b[1] <= end and b[6] == 1-team and b[7] < 40]
        woodwork = [s for s,b in window if s < seq and start <= b[1] <= end and b[5:8] == [14,2,255] and b[19] == 2]
        posts = [s for s,b in window if s < seq and start <= b[1] <= end and b[5:8] == [14,2,255] and b[19] == 1]
        rebound = previous is not None and previous['phase'] == phase and previous['team'] == team and previous['end_tick'] == start and previous['event_type'] in ('SHOT_HIT_CROSSBAR', 'SHOT_HIT_POST') and any(s < seq and s > previous['sequence'] - 2 and b[1] == start and b[6:8] == [team,slot] for s,b in window)
        result, evidence = 'SHOT_UNKNOWN', 'insufficient_evidence'
        actor = None
        if len(goals) == 1:
            result, evidence = 'SHOT_GOAL', 'linked_type31'
        elif any(b[0] == 31 for _,b in linked):
            evidence = 'ambiguous_goal'
        elif woodwork and posts:
            evidence = 'ambiguous_woodwork'
        elif posts:
            result, evidence = 'SHOT_HIT_POST', 'type7_kind14_object2_slot255_field4c_1'
        elif woodwork:
            result, evidence = 'SHOT_HIT_CROSSBAR', 'type7_kind14_object2_slot255_field4c_2'
        elif codes == {3} and not contacts:
            result, evidence = 'SHOT_OFF_TARGET', 'type36_code3'
        elif goalkeeper_slots is not None and contacts and codes in (set(), {4}):
            first = contacts[0]
            actor = (first[1], first[2])
            if actor in goalkeeper_slots:
                result, evidence = 'SHOT_SAVED', 'first_opponent_touch_goalkeeper'
            elif first[3] == 13 and not any((t,p) in goalkeeper_slots for _,t,p,_ in contacts):
                result, evidence = 'SHOT_BLOCKED', 'opponent_touch_kind13'
            else:
                actor = None
        # Exact previously observed header signature; not a universal body-part mapping.
        header_contacts = [s for s,b in window
                           if s < seq and b[1] == start and b[6:8] == [team,slot]
                           and b[5] == 5 and b[13:15] == [10,10] and b[19] == 64]
        events.append(dict(body_part='HEAD' if len(header_contacts)==1 else 'UNKNOWN',
                           body_part_confidence='candidate' if len(header_contacts)==1 else 'unknown',
                           body_part_evidence_sequences=header_contacts,
                           shot_distance='UNKNOWN', shot_technique='UNKNOWN',
                           sequence=seq, phase=phase, start_tick=start, end_tick=end,
                           team=team, shooter_slot=slot, shot_counter=a[18],
                           event_type=result, evidence=evidence,
                           confidence='linked' if result=='SHOT_GOAL' else 'unknown' if result=='SHOT_UNKNOWN' else 'candidate',
                           defender_team=actor[0] if actor else None, defender_slot=actor[1] if actor else None,
                           result_codes=sorted(codes), contact_sequences=[c[0] for c in contacts],
                           crossbar_contact_sequences=woodwork, post_contact_sequences=posts,
                           rebound_depth=(previous['rebound_depth'] + 1) if rebound else 0,
                           rebound_from_sequence=previous['sequence'] if rebound else None,
                           rebound_event=('REBOUND_GOAL' if result == 'SHOT_GOAL' else 'SHOT_REBOUND') if rebound else None,
                           rebound_confidence='candidate' if rebound else None))
        previous = events[-1]
    return {'events': events}


if __name__ == '__main__':
    import argparse, json
    from collections import Counter
    parser = argparse.ArgumentParser()
    parser.add_argument('capture', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--goalkeeper', action='append', default=[], help='Validated TEAM:SLOT, both teams required')
    args = parser.parse_args()
    keepers = {tuple(map(int, s.split(':'))) for s in args.goalkeeper}
    if keepers and ({t for t,p in keepers} != {0,1} or len(keepers)!=2 or any(not 0<=p<40 for t,p in keepers)):
        parser.error('Supply one valid goalkeeper per team')
    result = decode_shot_events(args.capture.read_bytes(), keepers or None)
    args.output.write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(dict(Counter(e['event_type'] for e in result['events'])))
