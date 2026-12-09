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
import json
from pathlib import Path
from types import SimpleNamespace as NS
import pytest
from app.native_audio import AIConfig, GeminiAudio, request_text

ROOT = Path(__file__).resolve().parents[1]
TASK = {'topic':'event','payload':{'event_type':'GOAL_UNKNOWN','player_name':None},'token':123,'match_id':'a'}

def test_default_config():
    c=AIConfig.load(ROOT/'config/ai_config.json')
    assert c.model=='gemini-4-live' and c.voice=='Puck'
    assert 'GOAL_UNKNOWN' in c.system_instruction
    assert 'VÀO' in c.prompt

def test_custom_prompt(tmp_path):
    (tmp_path/'custom.txt').write_text('Speak French.',encoding='utf8')
    p=tmp_path/'ai.json'; p.write_text(json.dumps(dict(model='custom-model',voice='',prompt_file='custom.txt')))
    c=AIConfig.load(p)
    assert c.prompt=='Speak French.' and c.voice=='' and 'VÀO' not in c.system_instruction
    p.write_text(json.dumps(dict(model='m',voice='',prompt_file='../secret.txt')))
    with pytest.raises(ValueError): AIConfig.load(p)

def test_payload():
    assert json.loads(request_text(TASK))=={'topic':'event','facts':TASK['payload']}

class Fake:
    def __init__(self, complete=True, go=False):
        self.complete=complete; self.go=go; self.closed=0; self.connections=0; self.sent=[]
        self.aio=NS(live=NS(connect=self.connect),aclose=self.aclose)
    def connect(self, **kwargs): self.connections+=1; self.options=kwargs; return self
    async def __aenter__(self): return self
    async def __aexit__(self,*args): self.closed+=1
    async def aclose(self): pass
    async def send_realtime_input(self,**kwargs): self.sent.append(kwargs)
    async def receive(self):
        yield NS(go_away=True if self.go else None,server_content=NS(model_turn=NS(parts=[NS(inline_data=NS(data=b'\x00\x01',mime_type='audio/pcm;rate=24000'))]),output_transcription=NS(text='hello'),interrupted=False,turn_complete=self.complete))

def test_reuse():
    async def run():
        f=Fake(); a=GeminiAudio(AIConfig('m','','custom'),'fake',client_factory=lambda _:f)
        for _ in range(2):
            chunks=[x async for x in a.stream(TASK)]
            assert chunks[0].rate==24000 and a.transcript=='hello'
        assert f.connections==1 and len(f.sent)==2 and 'speech_config' not in f.options['config']
        await a.close(); assert f.closed==1
    asyncio.run(run())

@pytest.mark.parametrize('complete,go',[(False,False),(True,True)])
def test_close_bad_or_goaway(complete,go):
    async def run():
        f=Fake(complete,go); a=GeminiAudio(AIConfig('m','Puck','custom'),'fake',client_factory=lambda _:f)
        if complete: assert [x async for x in a.stream(TASK)]
        else:
            with pytest.raises(RuntimeError): [x async for x in a.stream(TASK)]
        assert f.closed==1 and a._session is None
    asyncio.run(run())

def test_cancel_and_concurrency():
    async def run():
        f=Fake(); a=GeminiAudio(AIConfig('m','','custom'),'fake',client_factory=lambda _:f)
        g=a.stream(TASK); await anext(g)
        with pytest.raises(RuntimeError): await anext(a.stream(TASK))
        await g.aclose(); assert f.closed==1
    asyncio.run(run())

def test_scheduler_envelope_and_delivery():
    from test_commentary_scheduler import setup, event
    async def run():
        s,c,t=setup(); c['metadata']={'home':{'name':'A'},'away':{'name':'B'}}
        s.sync(c,{'upserts':[event('GOAL',2)]})
        task=s.next(c); f=Fake(); a=GeminiAudio(AIConfig('m','','custom'),'fake',client_factory=lambda _:f)
        assert [x async for x in a.stream(task)]
        sent=json.loads(f.sent[0]['text'])
        assert sent['current_match']['teams']=={'home':'A','away':'B'}
        assert sent['current_match']['current_score_and_clock']['home_score']==1
        assert s.is_current('a',task['token'])
        # Receiving audio is not delivery. Simulate playback acknowledgement.
        assert s.memory.snapshot()['pending_count']==1
        assert s.finish('a',task['token'],True,a.transcript)
        await a.close()
    asyncio.run(run())
