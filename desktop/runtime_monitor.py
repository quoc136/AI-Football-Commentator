# AI Football Commentator (AIFC)
# Copyright (c) 2026 Quốc Nguyễn
# SPDX-License-Identifier: GPL-3.0-or-later
"""Bounded, read-only runtime polling; no game memory or AI access."""
import json
import time
from pathlib import Path

class RuntimeMonitor:
    def __init__(self, directory, stale_after=5):
        self.directory = Path(directory)
        self.stale_after = stale_after
        self.reset()

    def reset(self):
        self.match_id = None
        self.offset = 0
        self.identity = None
        self.stats = {}
        self.sequence = -1
        self.resource = ''
        self.shootout = False
        self.pending = False

    def poll(self, now=None):
        now = time.time() if now is None else now
        path = self.directory / 'match.json'
        try:
            with path.open('rb') as f:
                import os
                stamp = os.fstat(f.fileno()).st_mtime
                meta = json.loads(f.read(65536))
            mid = meta['match_id']
            if not isinstance(mid, str) or not mid: raise ValueError('missing match id')
        except FileNotFoundError:
            self.reset(); return {'state':'Disconnected'}
        except (OSError, ValueError, KeyError, TypeError):
            return {'state':'Runtime temporarily unavailable'}
        if mid != self.match_id:
            self.reset(); self.match_id = mid
        self.read_journal()
        status = meta.get('status')
        fresh = -2 <= now-stamp <= self.stale_after
        period = self.stats.get('period')
        if status == 'ENDED': state = 'Match ended' if self.resource == 'matchresult.json' else 'Capture ended'
        elif not fresh: state = 'Connection lost / stale runtime'
        elif status == 'ERROR': state = 'Capture error'
        elif status == 'RESETTING': state = 'Loading'
        elif status == 'PAUSED': state = 'Paused'
        elif status == 'READY':
            if self.resource == 'matchresult.json': state = 'Match ended'
            elif self.shootout or self.resource == 'matchpkorder.json': state = 'Penalty shootout'
            elif self.resource in ('matchhalftime.json','matchprehalftime.json','matchposthalftime.json','matchstatshalf.json'): state = 'Interval'
            else: state = {1:'First half',2:'Second half',3:'Extra time — first half',4:'Extra time — second half'}.get(period,'Waiting for match')
        else: state = 'Waiting for match'
        return {'state':state,'match_id':mid,'home_team':meta.get('home_team'),'away_team':meta.get('away_team'), 'stats':dict(self.stats),'shootout':self.shootout,'final_records':meta.get('final_records'),'catching_up':self.pending}

    def read_journal(self):
        try:
            with (self.directory/'lifecycle.jsonl').open('rb') as f:
                import os
                st = os.fstat(f.fileno()); identity = (st.st_dev,st.st_ino)
                if self.identity != identity or st.st_size < self.offset:
                    self.offset=0; self.stats={}; self.sequence=-1; self.resource=''; self.shootout=False
                self.identity=identity
                f.seek(self.offset)
                data=f.read(256*1024)
                end=data.rfind(b'\n')+1
                self.offset+=end
                self.pending=self.offset < st.st_size
                for line in data[:end].splitlines():
                    try:
                        event=json.loads(line)
                        if event.get('match_id') != self.match_id: continue
                        seq=event['sequence']
                        if not isinstance(seq,int) or seq<=self.sequence: continue
                        self.sequence=seq
                        stats=event.get('stats')
                        if isinstance(stats,dict):
                            self.stats=stats.copy()
                            self.shootout |= stats.get('period')==5
                        if event.get('kind')=='RESOURCE':
                            self.resource=event.get('resource','').replace('\\','/').split('/')[-1].lower()
                        elif event.get('kind')=='STATS' and self.resource in ('matchhalftime.json','matchprehalftime.json','matchposthalftime.json','matchstatshalf.json'):
                            # Keep interval until clock advances beyond the boundary.
                            if self.stats.get('minute') not in (45,90,105,120): self.resource=''
                    except (ValueError,KeyError,TypeError,AttributeError): continue
        except OSError: pass
