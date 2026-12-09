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

import asyncio
from app.live_commentary import LiveCommentary
from app.native_audio import AudioChunk

class Engine:
    match_id='a'; status='READY'; state='PLAY'
    def __init__(self): self.task=dict(match_id='a',token=1); self.finished=[]; self.polls=0
    def poll(self): self.polls+=1
    def next_commentary(self): t,self.task=self.task,None; return t
    def commentary_playback_state(self,*a): return self.state
    def finish_commentary(self,*a): self.finished.append(a)
class Audio:
    transcript='hello'
    def __init__(self): self.release=asyncio.Event(); self.closed=0
    async def stream(self,t):
        yield AudioChunk(b'\0\0',24000)
        await self.release.wait()
    async def close(self): self.closed+=1
class Sink:
    def __init__(self,r): self.play=False; self.closed=False; self.data=[]
    def put(self,b): self.data.append(b)
    def set_play(self,p): self.play=p
    def drained(self): return True
    def close(self): self.closed=True

def test_stream_pause_resume():
    async def run():
        e=Engine(); a=Audio(); r=LiveCommentary(e,a,Sink)
        await r.tick(); await asyncio.sleep(0)
        s=r.speaker; assert s.data and s.play and not e.finished
        e.state='PAUSE'; await r.tick(); assert not s.play
        a.release.set(); await asyncio.sleep(.03); assert not e.finished
        e.state='PLAY'; await r.tick(); await asyncio.sleep(.03); await r.tick()
        assert s.closed and e.finished==[('a',1,True,'hello')]
        await r.close()
    asyncio.run(run())

def test_cancel_stale():
    async def run():
        e=Engine(); a=Audio(); r=LiveCommentary(e,a,Sink)
        await r.tick(); await asyncio.sleep(0); s=r.speaker
        e.state='CANCEL'; await r.tick(); await asyncio.sleep(0); await r.tick()
        assert s.closed and e.finished==[('a',1,False,'')]
        await r.close()
    asyncio.run(run())
