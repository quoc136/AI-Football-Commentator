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

"""Decode native code 4; preserve one event per native sequence."""
import struct

RECORD = struct.Struct('<QQ200I')
LIVE_PHASES = {1, 3, 5, 7}


def decode_substitution_events(data: bytes, *, _rows=None):
    if len(data) % RECORD.size:
        raise ValueError('Incomplete native record')
    events, rejected = [], []
    previous = None
    for seq, history, *a in (RECORD.iter_unpack(data) if _rows is None else _rows):
        if previous is not None and seq != previous + 1:
            raise ValueError('Native sequence gap')
        previous = seq
        if a[0] != 4 or a[4] not in LIVE_PHASES:
            continue
        changes = []
        valid = a[2] >= a[1]
        for team in (0, 1):
            seen = set()
            for index in range(6):
                offset = 5 + team * 18 + index * 3
                active, incoming, outgoing = a[offset:offset+3]
                if active == 0 and (incoming, outgoing) == (255, 255):
                    continue
                if (active != 1 or incoming >= 40 or outgoing >= 40
                        or incoming == outgoing or incoming in seen or outgoing in seen):
                    valid = False
                    continue
                seen.update((incoming, outgoing))
                changes.append(dict(team=team, player_in_slot=incoming,
                                    player_out_slot=outgoing))
        if not valid or not changes:
            rejected.append(seq)
            continue
        teams = {c['team'] for c in changes}
        events.append(dict(sequence=seq, phase=a[4], start_tick=a[1],
                           end_tick=a[2], event_type='SUBSTITUTION',
                           team=next(iter(teams)) if len(teams)==1 else None,
                           substitutions=changes, confidence='candidate'))
    return dict(events=events, rejected_sequences=rejected)
