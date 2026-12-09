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

"""Offline offside candidates from native records (one confirmed gameplay sample)."""
import struct
import json
RECORD = struct.Struct('<QQ200I')
LIVE = {1, 3, 5, 7}

def decode_offside_events(data: bytes, *, _rows=None):
    if len(data) % RECORD.size:
        raise ValueError('Truncated record')
    rows = list(RECORD.iter_unpack(data)) if _rows is None else _rows
    if any(b[0] != a[0]+1 for a,b in zip(rows,rows[1:])):
        raise ValueError('Sequence gap')
    events = []
    for i, (seq,h,*a) in enumerate(rows):
        if a[0]!=30 or a[4] not in LIVE or a[6]!=1:
            continue
        team,slot = a[8:10]
        if team not in (0,1) or slot>=40 or a[10:12]!=[2,255]:
            continue
        # Observed referee decision immediately precedes Type 30.
        if not i: continue
        _,ph,*p = rows[i-1]
        if ph!=h or p[0]!=36 or p[2]!=a[1] or p[4]!=a[4] or p[6]!=5:
            continue
        event = dict(event_type='OFFSIDE',sequence=seq,phase=a[4],tick=a[1],offside_team=team,offside_player_slot=slot,passer_slot=None,pass_sequence=None,confidence='candidate')
        # Type 24 can be published AFTER the referee decision.
        if i+1<len(rows):
            ps,hh,*b = rows[i+1]
            if hh==h and b[0]==24 and b[4]==a[4] and b[2]==a[1] and b[1]<=b[2] and b[6]==team and b[31]==slot and b[7]<40 and b[7]!=slot:
                event.update(passer_slot=b[7],pass_sequence=ps)
        events.append(event)
    return {'events':events}

if __name__=='__main__':
    import argparse
    from pathlib import Path
    p=argparse.ArgumentParser(); p.add_argument('capture'); p.add_argument('--output',required=True); args=p.parse_args()
    Path(args.output).write_text(json.dumps(decode_offside_events(Path(args.capture).read_bytes()),indent=2),encoding='utf-8')
