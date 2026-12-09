# AI Football Commentator (AIFC)
# Copyright (c) 2026 Quốc Nguyễn
# SPDX-License-Identifier: GPL-3.0-or-later

"""Experimental Gemini adapter; explicit opt-in only."""
import asyncio
import os
import re
import time
from ..native_audio import AudioChunk, request_text

class GeminiAudio:
    """One connection and one active turn. Cancelled/failed turns invalidate session.
    Consumer must close the async generator on early exit and close adapter on shutdown.
    """
    def __init__(self, config, key=None, *, client_factory=None):
        self.config = config
        self._key = key if key is not None else os.environ.get('GEMINI_API_KEY')
        if not self._key: raise ValueError('Missing GEMINI_API_KEY')
        self._factory = client_factory
        self._client = self._cm = self._session = None
        self._busy = False
        self.transcript = ''
        self.go_away = False
        self.opened_at = 0.0
        self.turns = 0
        self.usage = {}
        self.connections = 0

    async def connect(self):
        if self._session is not None:
            if self.turns < 20 and time.monotonic()-self.opened_at < 480: return
            await self.close()
        if self._factory is None:
            from google import genai
            self._client = genai.Client(api_key=self._key, http_options={'api_version':'v1beta'})
        else:
            self._client = self._factory(self._key)
        options = dict(response_modalities=['AUDIO'], system_instruction=self.config.system_instruction, output_audio_transcription={})
        if self.config.voice:
            options['speech_config'] = {'voice_config': {'prebuilt_voice_config': {'voice_name': self.config.voice}}}
        try:
            cm = self._client.aio.live.connect(model=self.config.model, config=options)
            async with asyncio.timeout(30):
                self._session = await cm.__aenter__()
            self._cm = cm
        except BaseException:
            await self.close()
            raise
        self.go_away = False
        self.opened_at = time.monotonic()
        self.turns = 0
        self.usage = {}
        self.connections += 1

    async def stream(self, task):
        if self._busy: raise RuntimeError('Concurrent turn not allowed')
        self._busy = True
        self.transcript = ''
        complete = False
        got_audio = False
        rate = None
        try:
            await self.connect()
            # Timeout bounds network waits, not time spent in consumer playback.
            async with asyncio.timeout(15):
                await self._session.send_realtime_input(text=request_text(task, self.config.language))
                self.turns += 1
            messages = self._session.receive().__aiter__()
            while True:
                try:
                    async with asyncio.timeout(30):
                        msg = await anext(messages)
                except StopAsyncIteration:
                    break
                usage = getattr(msg, 'usage_metadata', None)
                if usage is not None:
                    self.usage = {k: getattr(usage,k,None) for k in ('prompt_token_count','response_token_count','total_token_count')}
                if getattr(msg, 'go_away', None) is not None: self.go_away = True
                c = getattr(msg, 'server_content', None)
                if not c: continue
                if getattr(c, 'interrupted', False): raise RuntimeError('Interrupted audio')
                transcription = getattr(c, 'output_transcription', None)
                if transcription and transcription.text: self.transcript += transcription.text
                turn = getattr(c, 'model_turn', None)
                for part in (turn.parts or []) if turn else []:
                    blob = getattr(part, 'inline_data', None)
                    if not blob or not blob.data or not (blob.mime_type or '').startswith('audio/pcm'): continue
                    m = re.search(r'rate=(\d+)', blob.mime_type)
                    current = int(m.group(1)) if m else 24000
                    if current <= 0 or len(blob.data)%2 or (rate is not None and current != rate): raise RuntimeError('Invalid PCM format')
                    rate = current
                    got_audio = True
                    yield AudioChunk(bytes(blob.data), rate)
                if getattr(c, 'turn_complete', False): complete = True
            if not complete or not got_audio: raise RuntimeError('Incomplete audio')
        except BaseException:
            complete = False
            raise
        finally:
            try:
                if not complete or not got_audio or self.go_away: await self.close()
            finally:
                self._busy = False

    async def close(self):
        cm, client = self._cm, self._client
        self._cm = self._client = self._session = None
        try:
            if cm is not None:
                async with asyncio.timeout(5): await cm.__aexit__(None, None, None)
        finally:
            if client is not None:
                async with asyncio.timeout(5): await client.aio.aclose()
