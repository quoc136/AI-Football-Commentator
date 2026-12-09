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

"""V1.0 offline normalization. Native sequence is the canonical event identity."""
import struct
from collections import Counter, defaultdict
if __package__:
    from .ball_event_decoder import decode_ball_events
    from .shot_event_decoder import decode_shot_events
    from .foul_event_decoder import decode_foul_events
    from .offside_event_decoder import decode_offside_events
    from .set_piece_event_decoder import decode_set_piece_events
    from .substitution_event_decoder import decode_substitution_events
else:
    from ball_event_decoder import decode_ball_events
    from shot_event_decoder import decode_shot_events
    from foul_event_decoder import decode_foul_events
    from offside_event_decoder import decode_offside_events
    from set_piece_event_decoder import decode_set_piece_events
    from substitution_event_decoder import decode_substitution_events
RECORD = struct.Struct('<QQ200I')
LIVE = {1,3,5,7}

def decode_unified_events(data, goalkeeper_slots=None):
    if len(data)%RECORD.size: raise ValueError('Incomplete native record')
    return decode_unified_rows(list(RECORD.iter_unpack(data)), goalkeeper_slots)

def decode_unified_rows(rows, goalkeeper_slots=None):
    if any(b[0]!=a[0]+1 for a,b in zip(rows,rows[1:])): raise ValueError('Native sequence gap')
    chunks=[]
    for row in rows:
        if not chunks or row[1]!=chunks[-1][-1][1] or (row[6]==0 and row[3]<=1 and chunks[-1][-1][6]!=0 and chunks[-1][-1][4]>row[3]): chunks.append([])
        chunks[-1].append(row)
    events=[]
    for match,chunk in enumerate(chunks,1):
        # Shot decoder requires local sequence starting at one. Restore global IDs below.
        offset=chunk[0][0]-1
        local=[(i,*r[1:]) for i,r in enumerate(chunk,1)]
        byseq={}
        def add(e,source,slotkey,teamkey='team'):
            seq=e['sequence']; attrs={k:v for k,v in e.items() if k not in {'sequence','phase','tick','end_tick','event_type',teamkey,slotkey,'match_index','confidence'}}
            byseq[seq]=dict(match_index=match,sequence=seq,phase=e['phase'],tick=e.get('tick',e.get('end_tick')),event_type=e['event_type'],team=e.get(teamkey),player_slot=e.get(slotkey),player_id=None,player_name=None,confidence=e.get('confidence','candidate'),source=source,attributes=attrs)
        for e in decode_ball_events(b'', _rows=local)['events']: add(e,'ball','slot' if e['event_type']=='BALL_TOUCH' else 'passer_slot')
        for e in decode_shot_events(b'',goalkeeper_slots, _rows=local)['events']: add(e,'shot','shooter_slot')
        for e in decode_foul_events(b'', _rows=local)['events']: add(e,'foul','slot')
        for e in decode_offside_events(b'', _rows=local)['events']:
            add(e,'offside','offside_player_slot','offside_team')
            p=byseq.get(e['pass_sequence'])
            if p and p['source']=='ball': p['event_type']='PASS_OFFSIDE'; p['attributes']['offside_sequence']=e['sequence']
        # One canonical GOAL per native Type31; shots remain separate actions.
        for i,r in enumerate(chunk,1):
            a=r[2:]; kind,team,slot=a[7:10]
            if a[0]!=31 or a[4] not in LIVE: continue
            own=kind==6 and a[91]&255==0 and a[90] in (0,1) and a[90]!=team
            normal=kind==5 and a[91]&255==1
            valid=team in (0,1) and slot<40
            typ=('SHOOTOUT_GOAL' if a[4]==9 else 'GOAL') if valid and (normal or own) else 'GOAL_UNKNOWN'
            add(dict(sequence=i,phase=a[4],tick=a[1],event_type=typ,team=team if valid else None,slot=slot if valid else None,own_goal=own,scoring_team=(a[90] if own else team) if typ!='GOAL_UNKNOWN' else None,confidence='candidate' if typ!='GOAL_UNKNOWN' else 'unknown'),'goal','slot')
        # Type 41 is the completed shootout attempt, including misses.
        kicks=[0,0]; scores=[0,0]
        for i,r in enumerate(chunk,1):
            a=r[2:]; side,slot=a[6:8]
            if a[0]!=41 or a[4]!=9 or a[5] not in (1,256) or side not in (0,1): continue
            scored=a[5]==1
            kicks[side]+=1; scores[side]+=int(scored)
            winner=None
            if max(kicks)<=5:
                for t in (0,1):
                    if scores[t]>scores[1-t]+5-kicks[1-t]: winner=t
            elif kicks[0]==kicks[1] and scores[0]!=scores[1]: winner=int(scores[1]>scores[0])
            add(dict(sequence=i,phase=9,tick=a[1],event_type='SHOOTOUT_GOAL' if scored else 'SHOOTOUT_MISS',team=side,slot=slot if slot<40 else None,scoring_team=side if scored else None,shootout_score=list(scores),attempts=list(kicks),decisive=winner is not None,winner_candidate=winner,confidence='candidate'),'goal','slot')
        for e in decode_set_piece_events(b'', _rows=local)['events']:
            add(e,'set_piece','player_slot')
            for key in ('shot_sequence','goal_sequence'):
                target=byseq.get(e[key])
                if target and target['source']==('shot' if key=='shot_sequence' else 'goal'):
                    target['attributes']['set_piece']=e['event_type']; target['attributes']['set_piece_sequence']=e['sequence']
                    if key=='shot_sequence':
                        target['attributes']['shot_context'] = ('PENALTY' if e['event_type']=='PENALTY_KICK' else 'DIRECT_FREE_KICK')
                        target['attributes']['shot_context_confidence'] = 'candidate'
        for e in decode_substitution_events(b'', _rows=local)['events']:
            add(e, 'substitution', 'player_slot')
        for e in byseq.values():
            e['sequence']+=offset
            for k,v in e['attributes'].items():
                if k.endswith('_sequence') and isinstance(v,int): e['attributes'][k]=v+offset
                elif k.endswith('_sequences') and isinstance(v,list): e['attributes'][k]=[x+offset for x in v]
        events.extend(sorted(byseq.values(),key=lambda e:e['sequence']))
    return dict(match_count=len(chunks),events=events,counts=dict(Counter(e['event_type'] for e in events)))

if __name__=='__main__':
    import argparse,json
    from pathlib import Path
    p=argparse.ArgumentParser(); p.add_argument('capture',type=Path); p.add_argument('--output',type=Path,required=True); args=p.parse_args()
    result=decode_unified_events(args.capture.read_bytes()); args.output.write_text(json.dumps(result,indent=2),encoding='utf-8'); print(result['counts'])
