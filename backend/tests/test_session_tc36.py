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
from app.native_audio import GeminiAudio, AIConfig
from app.live_commentary import LiveCommentary
from test_native_audio_tc34 import Fake, TASK
from test_live_commentary_tc35 import Engine, Audio, Sink

def test_rotation():
    async def run():
        f=Fake(); a=GeminiAudio(AIConfig('m','','style'),'fake',client_factory=lambda _:f)
        await a.connect(); a.turns=20
        assert [c async for c in a.stream(TASK)]
        assert f.connections==2 and f.closed==1 and a.turns==1
        await a.close()
    asyncio.run(run())

def test_backoff_and_quota():
    r=LiveCommentary(Engine(),None,Sink)
    r.failure(TimeoutError(),'a'); assert r.retry_at>0 and r.failed_match is None
    e=RuntimeError(); e.code=429
    r.failure(e,'a'); assert r.failed_match=='a'

def test_preconnect_and_close():
    class A(Audio):
        _session=None
        async def connect(self): self._session=True
    async def run():
        e=Engine(); e.task=None; a=A(); r=LiveCommentary(e,a,Sink)
        await r.tick(); await asyncio.sleep(0); await r.tick()
        assert a._session and r.preconnect is None
        e.status='ENDED'; await r.tick(); await r.tick(); assert a.closed==1
        await r.close()
    asyncio.run(run())
