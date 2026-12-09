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

"""Offline set-piece candidates. No goal kicks or shootout attempts."""
import struct
from collections import defaultdict
RECORD = struct.Struct('<QQ200I')
LIVE = {1,3,5,7}

def decode_set_piece_events(data: bytes, *, _rows=None):
    if len(data)%RECORD.size: raise ValueError('Truncated record')
    rows=list(RECORD.iter_unpack(data)) if _rows is None else _rows
    if any(b[0]!=a[0]+1 for a,b in zip(rows,rows[1:])): raise ValueError('Sequence gap')
    indexed=defaultdict(list); restarts=[]; match=0; previous=None
    for seq,h,*a in rows:
        if previous is not None and (h!=previous[0] or (a[4]==0 and previous[1]!=0)):
            match+=1
        previous=(h,a[4])
        if a[4] not in LIVE: continue
        key=(match,h,a[4])
        if a[0]==37: restarts.append((key,seq,a))
        elif a[0] in (23,31): indexed[key,a[0],a[1]].append((seq,a))
    events=[]
    for key,seq,a in restarts:
        team,slot,action=a[8:11]; context=a[6]
        if team not in (0,1) or a[5]!=team or slot>=40: continue
        kind={(2,16):'THROW_IN',(4,3):'CORNER_KICK',(4,1):'CORNER_KICK',(6,5):'PENALTY_KICK'}.get((context,action))
        if context==5: kind='FREE_KICK'
        if not kind: continue
        e=dict(event_type=kind,sequence=seq,match_index=key[0],phase=a[4],tick=a[1],team=team,player_slot=slot,context_code=context,action_code=action,shot_sequence=None,goal_sequence=None,shot_event=None,goal_event=None,confidence='candidate')
        if kind in ('FREE_KICK','PENALTY_KICK') and action==5:
            shots=[(s,b) for s,b in indexed[key,23,a[1]] if s>seq and b[7:9]==[team,slot] and b[2]>=b[1]]
            if len(shots)==1:
                s,b=shots[0]; e['shot_sequence']=s
                if kind=='FREE_KICK': e['shot_event']='DIRECT_FREE_KICK_SHOT'
                goals=[g for g,c in indexed[key,31,b[2]] if g>s and c[2]==b[2] and c[7:10]==[5,team,slot] and c[91]&255==1]
                if len(goals)==1:
                    e['goal_sequence']=goals[0]; e['goal_event']='FREE_KICK_GOAL' if kind=='FREE_KICK' else 'PENALTY_GOAL'
        events.append(e)
    return {'events':events}

if __name__=='__main__':
    import argparse,json
    from pathlib import Path
    p=argparse.ArgumentParser(); p.add_argument('capture'); p.add_argument('--output',required=True); args=p.parse_args()
    Path(args.output).write_text(json.dumps(decode_set_piece_events(Path(args.capture).read_bytes()),indent=2),encoding='utf-8')
