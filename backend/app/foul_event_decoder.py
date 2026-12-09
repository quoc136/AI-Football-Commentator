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

"""Offline native foul decoder. Classification is provisional, not referee truth."""
import struct
import json
from collections import Counter
RECORD = struct.Struct('<QQ200I')
LIVE = {1,3,5,7}

def decode_foul_events(data: bytes, *, _rows=None):
    if len(data) % RECORD.size:
        raise ValueError('Truncated record')
    rows = list(RECORD.iter_unpack(data)) if _rows is None else _rows
    if any(b[0] != a[0]+1 for a,b in zip(rows,rows[1:])):
        raise ValueError('Sequence gap')
    events, cards, decisions = [], Counter(), {}
    match, live, previous, last_tick = 1, False, None, 0
    for i,row in enumerate(rows):
        seq,h,*a = row
        kind,tick,_,_,phase = a[:5]
        if previous is not None and (h != previous or (phase == 0 and live and tick < last_tick and tick <= 1)):
            match += 1
            cards.clear(); decisions.clear(); live = False
        previous = h
        last_tick = a[2]
        if phase in LIVE: live = True
        if phase not in LIVE: continue
        key = (h,phase,tick)
        if kind == 36:
            decisions[key] = a[6]
        if kind != 30: continue
        code,team,slot,vteam,vslot = a[7:12]
        if team not in (0,1) or vteam != 1-team or not (slot < 40 and vslot < 40): continue
        decision = decisions.get(key)
        marker = None
        for nxt in rows[i+1:i+13]:
            b = nxt[2:]
            if nxt[1]!=h or b[4]!=phase or b[0] in (30,36) or not 0 <= b[2]-tick <= 8: break
            if b[0]==47:
                marker=b[5]; break
        actor=(team,slot)
        card='UNKNOWN'
        if code==3 and marker==0x20001 and cards[actor]==0:
            cards[actor]=1; card='YELLOW_CARD'
        elif code==3 and marker==0x20004 and cards[actor]==1:
            cards[actor]=2; card='SECOND_YELLOW_CARD'
        events.append(dict(event_type='FOUL',sequence=seq,match_index=match,phase=phase,tick=tick,team=team,slot=slot,victim_team=vteam,victim_slot=vslot,foul_code=code,decision_code=decision,card_marker=marker,penalty_awarded=(True if decision==6 and a[16]==0x1000000 else False if decision==5 and a[16]==0 else None),card=card,yellow_cards=cards[actor],sent_off=(card=='SECOND_YELLOW_CARD'),confidence='candidate'))
    return {'events':events,'match_count':match}

if __name__=='__main__':
    import argparse
    from pathlib import Path
    p=argparse.ArgumentParser(); p.add_argument('capture'); p.add_argument('--output',required=True); args=p.parse_args()
    Path(args.output).write_text(json.dumps(decode_foul_events(Path(args.capture).read_bytes()),indent=2),encoding='utf-8')
