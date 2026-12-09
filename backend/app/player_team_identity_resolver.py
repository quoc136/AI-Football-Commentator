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

"""Offline identity enrichment for a single match. No inferred event clock."""
import re
from copy import deepcopy

HEADER = re.compile(r'SNAPSHOT=(\d+) PERIOD=(\d+) CLOCK=(\d+:\d+) HOME=(\d+) AWAY=(\d+) SCORE=(\d+:\d+)')
PLAYER = re.compile(r'SNAPSHOT=(\d+) TEAM=(\d+) SIDE=(\d+) POSITION=(\d+) SLOT=(\d+) INDEX=\d+ OBJECT=\S+ PLAYER_ID=(\d+) NAME=(.*)$')

def parse_confirmed_snapshots(log):
    pending = {}; ended = set(); confirmed = []
    for line in log.splitlines():
        if '[AI_PLAYER_MAP]' not in line: continue
        m = HEADER.search(line)
        if m:
            n,p,c,h,a,s = m.groups(); pending[int(n)] = dict(number=int(n), period=int(p), clock=c, home=int(h), away=int(a), players=[]); ended.discard(int(n)); continue
        m = PLAYER.search(line)
        if m:
            n,t,side,pos,slot,pid,name = m.groups()
            if int(n) in pending: pending[int(n)]['players'].append(dict(team=int(t),side=int(side),position=int(pos),slot=int(slot),player_id=int(pid),name=name.strip()))
            continue
        m = re.search(r'SNAPSHOT_END=(\d+) PLAYERS=22 STATUS=CANDIDATE',line)
        if m: ended.add(int(m[1])); continue
        m = re.search(r'SNAPSHOT_CONFIRMED=(\d+) VALID_OBSERVATIONS=(\d+)',line)
        if m and int(m[2])>=3:
            n=int(m[1]); s=pending.pop(n,None)
            if not s or n not in ended: continue
            ps=s['players']; keys={(p['team'],p['slot']) for p in ps}
            if len(ps)!=22 or len(keys)!=22 or any(p['team'] not in (0,1) or p['side'] not in (0,1) or not 0<=p['slot']<40 for p in ps): continue
            if any(sum(p['team']==t for p in ps)!=11 or len({p['side'] for p in ps if p['team']==t})!=1 for t in (0,1)): continue
            if len({p['side'] for p in ps})!=2: continue
            confirmed.append(s)
    return confirmed

def enrich_events(result, snapshots, profiles=None, team_names=None):
    """Only resolve identities consistent across observed snapshots; no temporal guessing."""
    if result['match_count']!=1: raise ValueError('Single match required')
    out=deepcopy(result); team_names=team_names or {}; identities={}; teams={}
    if len({(s['home'],s['away']) for s in snapshots})>1: raise ValueError('Mixed match snapshots')
    for s in snapshots:
        for p in s['players']:
            key=(p['team'],p['slot']); identities.setdefault(key,{})[p['player_id']]=p
            teams.setdefault(p['team'],set()).add(s['home'] if p['side']==0 else s['away'])
    for e in out['events']:
        t=e.get('team'); slot=e.get('player_slot'); ids=identities.get((t,slot),{}); ts=teams.get(t,set())
        tid=next(iter(ts)) if len(ts)==1 else None
        e.update(team_id=tid,team_name=team_names.get(tid),player_id=None,player_name=None,identity_confidence='unknown',registered_position=None,position_group=None)
        if len(ids)==1 and tid is not None:
            p=next(iter(ids.values())); e.update(player_id=p['player_id'],player_name=p['name'],identity_confidence='observed_slot_candidate')
            profile=profiles.resolve(p['player_id']) if profiles else None
            if profile: e.update(registered_position=profile.get('registered_position'),position_group=profile.get('position_group'))
    return out
