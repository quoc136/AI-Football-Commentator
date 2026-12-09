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

"""Optional, bounded background lookup. Exact Wikipedia title and category only."""
import json
import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlencode, quote
from urllib.request import Request, urlopen
from pathlib import Path
from .knowledge_provider import KnowledgeProvider
from copy import deepcopy
from .outstanding_player import milestone


def subjects(metadata, lineup, scoped=False):
    result = []
    def add(kind, obj):
        name = (obj or {}).get('name')
        if isinstance(name, str) and name.strip():
            identity = (obj or {}).get('player_id' if kind == 'player' else 'id')
            key = (kind, name.strip(), str(identity) if identity is not None else '', (obj or {}).get('registered_position') or (obj or {}).get('position_group') or '') if scoped else (kind, name.strip())
            if key not in result: result.append(key)
    for side in ('home', 'away'):
        team = (metadata or {}).get(side) or {}
        add('team', team); add('coach', team.get('coach'))
    add('stadium', (metadata or {}).get('stadium'))
    for players in ((lineup or {}).get('active') or (lineup or {}).get('starting_players') or {}).values():
        for player in players: add('player', player)
    return result


def wikipedia(kind, name):
    params = dict(action='query', format='json', formatversion=2, titles=name,
                  prop='extracts|categories|pageprops', exintro=1, explaintext=1,
                  exsentences=3, cllimit=100, redirects=1)
    req = Request('https://en.wikipedia.org/w/api.php?' + urlencode(params),
                  headers={'User-Agent':'AIFC-FootballKnowledge/1.0 (local game commentary; Python urllib)'})
    with urlopen(req, timeout=5) as response:
        data = json.loads(response.read(512000))
    pages = data.get('query', {}).get('pages', [])
    if len(pages) != 1: return None
    p = pages[0]
    if 'missing' in p or 'disambiguation' in p.get('pageprops', {}): return None
    # Reject redirects to a different title rather than guess identity.
    if p.get('title','').casefold() != name.casefold(): return None
    categories = ' '.join(c['title'].lower() for c in p.get('categories', []))
    terms = {'player':('footballers','soccer players'), 'coach':('football managers','football coaches','soccer coaches'),
             'team':('football clubs','national football teams','soccer clubs'), 'stadium':('stadiums','football venues','sports venues')}
    if not any(t in categories for t in terms[kind]): return None
    extract = p.get('extract','').strip()
    if not extract: return None
    return dict(kind=kind, name=name, summary=extract[:900], source='Wikipedia',
                url='https://en.wikipedia.org/wiki/'+quote(p['title'].replace(' ','_')), fetched_at=int(time.time()), identity='unverified_name_match')


class FootballKnowledge:
    def __init__(self, path, provider=None, ttl=7*86400, limit=64):
        self.path = str(path)
        if provider is None:
            bindings = {}
            try:
                rows = json.loads(Path(path).with_name('knowledge_bindings.json').read_text(encoding='utf-8'))
                bindings = {(r['kind'], str(r['game_id'])): r['qid'] for r in rows}
            except (OSError, ValueError, TypeError, KeyError): pass
            provider = KnowledgeProvider(bindings=bindings)
        self.provider = provider; self.scoped = provider is None or isinstance(provider, KnowledgeProvider); self.ttl=ttl; self.limit=limit
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix='football-knowledge')
        self.match_id=None; self.pending={}; self.results={}; self.attempted=set(); self.closed=False; self.candidates={}; self.player_limit=22

    def _lookup(self, key):
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        cache_key = (key[0], json.dumps(["name-v3", *key[1:], self.provider.bindings.get((key[0],key[2]))], ensure_ascii=False)) if self.scoped else key
        with sqlite3.connect(self.path, timeout=2) as db:
            db.execute('CREATE TABLE IF NOT EXISTS knowledge (kind TEXT, name TEXT, ts INTEGER, payload TEXT, PRIMARY KEY(kind,name))')
            row=db.execute('SELECT ts,payload FROM knowledge WHERE kind=? AND name=?',cache_key).fetchone()
            if row and time.time()-row[0]<self.ttl: return json.loads(row[1])
            value=self.provider(*key)
            if value:
                db.execute('INSERT OR REPLACE INTO knowledge VALUES (?,?,?,?)',(*cache_key,int(time.time()),json.dumps(value,ensure_ascii=False)))
                db.execute('DELETE FROM knowledge WHERE rowid IN (SELECT rowid FROM knowledge ORDER BY ts DESC LIMIT -1 OFFSET 5000)')
            return value

    def update(self, match_id, status, metadata=None, lineup=None, *, phase=None, events=(), players=None):
        if self.closed: return
        if match_id != self.match_id or status in ('WAITING','RESETTING','ERROR'):
            for future in self.pending.values(): future.cancel()
            self.pending.clear(); self.results.clear(); self.attempted.clear(); self.candidates.clear(); self.match_id=match_id
        if status not in ('READY','PAUSED','ENDED'): return
        for key,future in list(self.pending.items()):
            if future.done():
                del self.pending[key]
                try:
                    value=future.result()
                    if value and (not self.scoped or value.get('identity') in ('verified_binding','matched_name')):
                        self.results[key]=dict(value, game_id=key[2]) if self.scoped and key[2] else value
                except Exception: pass  # optional enrichment must not stop match processing
        if phase not in ('PRE_MATCH','FIRST_HALF','SECOND_HALF'):
            for key, future in list(self.pending.items()):
                if future.cancel():
                    del self.pending[key]; self.attempted.discard(key)
            return
        if status != 'READY': return
        
        if phase in ('FIRST_HALF','SECOND_HALF'):
            active = {(p.get('team', t),p.get('player_id')): p for t,group in ((lineup or {}).get('active') or {}).items() for p in group if p}
            selected = []
            if phase == 'FIRST_HALF':
                for event in events:
                    kind = event.get('event_type','')
                    if event.get('phase') != 1 or not (kind.startswith('SHOT_') or kind in ('FOUL','GOAL')): continue
                    p = active.get((event.get('team'),event.get('player_id')))
                    if p is None and event.get('team') is None:  # legacy caller, only unique identity
                        matches = [v for (_,pid),v in active.items() if pid == event.get('player_id')]
                        p = matches[0] if len(matches)==1 else None
                    if p: selected.append(p)
            for p in (players or {}).get('players', []):
                if milestone(p):
                    actor = active.get((p.get('team'),p.get('player_id')))
                    if actor: selected.append(actor)
            for p in selected:
                for key in subjects({}, {'active': {0:[p]}}, self.scoped):
                    if key not in self.candidates and len(self.candidates)<self.player_limit:
                        self.candidates[key] = None
        if phase in ('PRE_MATCH','FIRST_HALF'):
            for key in subjects({}, lineup, self.scoped):
                if len(self.candidates)<self.player_limit: self.candidates.setdefault(key,None)
        keys = list(self.candidates)
        keys = subjects(metadata,None,self.scoped) + keys
        for key in keys:
            if len(self.attempted)>=self.limit or len(self.pending)>=2: break
            if key not in self.attempted:
                self.attempted.add(key); self.pending[key]=self.pool.submit(self._lookup,key)

    def snapshot(self):
        return deepcopy(list(self.results.values()))

    def close(self):
        self.closed=True; self.pool.shutdown(wait=False,cancel_futures=True)
