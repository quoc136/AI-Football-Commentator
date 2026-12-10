# AI Football Commentator (AIFC)
# Copyright (c) 2026 Quốc Nguyễn
# SPDX-License-Identifier: GPL-3.0-or-later

"""Opt-in live commentary runner. One asyncio loop; PortAudio callback only.
No network or audio work in the game capture path.
"""
import asyncio
import time
from copy import deepcopy
import re
from contextlib import aclosing
from .providers.registry import create_provider
from .native_audio import AIConfig
from .fast_reaction import ReactionCache, reaction


class Speaker:
    """Bounded PCM buffer; callback consumes only while PLAY is enabled."""
    def __init__(self, rate, device=None, volume=lambda: 1.0):
        import sounddevice as sd
        import threading
        self.lock = threading.Lock()
        self.volume = volume
        self.buffer = bytearray()
        self.limit = rate * 2 * 20
        self.play = False
        self.last_output = 0.0
        self.stream = sd.RawOutputStream(samplerate=rate, channels=1,
            dtype='int16', device=device, blocksize=max(1, rate//50), callback=self.callback)
        try: self.stream.start()
        except BaseException:
            self.stream.close()
            raise

    def callback(self, outdata, frames, timing, status):
        # A single producer and callback share the buffer under a short lock.
        with self.lock:
            n = min(len(outdata), len(self.buffer)) if self.play else 0
            pcm = bytes(self.buffer[:n])
            gain = max(0.0, min(1.0, self.volume()))
            if n and gain != 1.0:
                from array import array
                samples = array("h"); samples.frombytes(pcm)
                pcm = array("h", (int(x*gain) for x in samples)).tobytes()
            outdata[:] = pcm + bytes(len(outdata)-n)
            if n:
                del self.buffer[:n]
                self.last_output = time.monotonic()

    def put(self, pcm):
        with self.lock:
            if len(self.buffer)+len(pcm)>self.limit:
                raise RuntimeError('Audio buffer limit exceeded')
            self.buffer.extend(pcm)

    def set_play(self, play):
        with self.lock: self.play = play

    def drained(self):
        with self.lock:
            return not self.buffer and time.monotonic()-self.last_output >= self.stream.latency + .04

    def close(self):
        try: self.stream.abort()
        finally: self.stream.close()


class LiveCommentary:
    def __init__(self, engine, audio, speaker_factory=Speaker):
        self.engine, self.audio, self.factory = engine, audio, speaker_factory
        self.job = None
        self.task = None
        self.speaker = None
        self.failed_match = None
        self.session_match = None
        self.retry_at = 0.0
        self.failures = 0
        self.preconnect = None
        self.last_status = None
        self.last_usage = None
        self.report = lambda message: print(message, flush=True)
        self.first_pcm_ms = None
        self.cache_hits = 0
        self.ended_closed = False
        self.cache = ReactionCache(audio.config) if hasattr(audio, "config") else None

    def state(self, task):
        return self.engine.commentary_playback_state(task['match_id'], task['token'])

    def failure(self, exc, mid):
        code = str(getattr(exc, "code", getattr(exc, "status_code", "")))
        self.failures += 1
        # Permanent credentials/config errors stop requests; transient failures retry.
        if code in ("400", "401", "403", "404", "1008"):
            self.failed_match = mid
        else:
            self.retry_at = time.monotonic() + (60 if code == "429" else min(30, 2 ** min(self.failures, 5)))
        self.report(" ".join(map(str, ("AI_ERROR", type(exc).__name__, "code=" + code, "disabled" if self.failed_match == mid else "cooldown",))))

    async def warm(self, mid):
        try:
            await self.audio.connect()
        except asyncio.CancelledError: raise
        except Exception as exc: self.failure(exc, mid)

    async def chunks(self, task):
        key = reaction(task)
        cached = self.cache.get(key) if self.cache and key else None
        if cached:
            self.cache_hits += 1
            self.report(" ".join(map(str, ("AI_FAST_REACTION", key,))))
            yield cached
            # The next generator iteration runs while the speaker plays the cache.
            if task['topic'] not in ('event','halftime','fulltime'): return
            if self.state(task)=='CANCEL': return
            task=deepcopy(task)
            task['payload']['fast_reaction_played']=key
        else:
            task=deepcopy(task)
        attrs=task['payload'].get('attributes') or {}
        if task['payload'].get('event_type')=='PASS_COMPLETED':
            attrs['receiver_player_name']=re.sub(r'^(?:[^\W\d_]\.\s*)+', '', attrs.get('receiver_player_name') or '').strip()
        request_start = time.monotonic()
        first = True
        async with aclosing(self.audio.stream(task)) as chunks:
            async for chunk in chunks:
                if first:
                    self.first_pcm_ms = round((time.monotonic()-request_start)*1000)
                    first = False
                if cached and chunk.rate != cached.rate: raise RuntimeError('Reaction and AI sample rates differ')
                yield chunk

    async def deliver(self, task):
        delivered = False
        started = False
        deadline = task.get("start_deadline", float("inf"))
        try:
            async with aclosing(self.chunks(task)) as chunks:
                async for chunk in chunks:
                    if self.state(task)=='CANCEL': return
                    if not started and time.monotonic() > deadline:
                        self.report(" ".join(map(str, ('AI_DROP_EXPIRED', task['topic'], task['subject'],))))
                        return
                    if not started: self.report(" ".join(map(str, ("AI_FIRST_PCM", task["topic"], task["subject"],))))
                    started = True
                    if self.speaker is None: self.speaker = self.factory(chunk.rate)
                    self.speaker.set_play(self.state(task)=='PLAY')
                    # Pace large pre-generated audio against the bounded speaker buffer.
                    if hasattr(self.speaker,'buffer') and hasattr(self.speaker,'limit'):
                        while len(self.speaker.buffer)+len(chunk.pcm)>self.speaker.limit:
                            if self.state(task)=='CANCEL': return
                            await asyncio.sleep(.02)
                    self.speaker.put(chunk.pcm)
            drain_deadline = time.monotonic() + 25
            while self.state(task)!='CANCEL':
                if time.monotonic() > drain_deadline: raise TimeoutError('Audio drain timeout')
                if self.state(task)=='PLAY' and self.speaker and self.speaker.drained():
                    delivered = True
                    self.failures = 0
                    usage = getattr(self.audio, "usage", None)
                    if usage:
                        self.last_usage = dict(usage)
                        self.report(" ".join(map(str, ("AI_USAGE_SESSION_SNAPSHOT", self.last_usage,))))
                    break
                await asyncio.sleep(.02)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            self.failure(exc, task['match_id'])
        finally:
            try:
                if self.speaker: self.speaker.close()
            except Exception as exc:
                delivered = False
                self.retry_at = time.monotonic() + 5
                self.report(" ".join(map(str, ('AUDIO_CLOSE_ERROR', type(exc).__name__,))))
            finally:
                self.speaker = None
                self.report(" ".join(map(str, ("AI_FINISH", task["topic"], task["subject"], "DELIVERED" if delivered else "INTERRUPTED",))))
                self.engine.finish_commentary(task['match_id'],task['token'],delivered,self.audio.transcript if delivered else '')

    async def deliver_bounded(self, task):
        try:
            async with asyncio.timeout(60):
                await self.deliver(task)
        except TimeoutError as exc:
            self.failure(exc, task["match_id"])
            await self.safe_close()

    async def tick(self):
        self.engine.poll()
        if self.job:
            state = self.state(self.task)
            if self.speaker: self.speaker.set_play(state=='PLAY')
            if state=='CANCEL' and not self.job.done() and not self.job.cancelling(): self.job.cancel()
            if not self.job.done(): return
            try: await self.job
            except asyncio.CancelledError: pass
            self.job = self.task = None
        mid = self.engine.match_id
        status = self.engine.status
        if (mid,status) != self.last_status:
            self.report(" ".join(map(str, (f'MATCH={mid} STATUS={status}',))))
            self.last_status = (mid,status)
        if self.session_match != mid or status in ('WAITING','RESETTING','ERROR'):
            if self.preconnect:
                self.preconnect.cancel()
                await asyncio.gather(self.preconnect, return_exceptions=True)
                self.preconnect = None
            if self.session_match is not None: await self.safe_close()
            if self.session_match != mid:
                self.retry_at = 0.0
                self.failures = 0
                self.ended_closed = False
            self.session_match = mid if status not in ('WAITING','RESETTING','ERROR') else None
        if not mid or status not in ('READY','PAUSED','ENDED') or self.failed_match == mid: return
        if self.preconnect:
            if not self.preconnect.done(): return
            await self.preconnect
            self.preconnect = None
        if self.failed_match == mid or time.monotonic() < self.retry_at: return
        task = self.engine.next_commentary()
        if task:
            self.task = task
            self.report(" ".join(map(str, ("AI_TASK", task["topic"], task["subject"],))))
            self.job = asyncio.create_task(self.deliver_bounded(task))
        elif status == 'ENDED' and not self.ended_closed:
            await self.safe_close()
            self.ended_closed = True
        elif status == 'READY' and hasattr(self.audio, 'connect') and getattr(self.audio, '_session', None) is None:
            self.preconnect = asyncio.create_task(self.warm(mid))

    async def safe_close(self):
        try: await self.audio.close()
        except Exception as exc: self.report(" ".join(map(str, ("AI_CLOSE_ERROR", type(exc).__name__,))))

    async def close(self):
        try:
            if self.job:
                self.job.cancel()
                try: await self.job
                except asyncio.CancelledError: pass
        finally:
            if self.preconnect:
                self.preconnect.cancel()
                await asyncio.gather(self.preconnect, return_exceptions=True)
            await self.safe_close()


async def run(engine, config_path, *, confirmed=False):
    runner = LiveCommentary(engine, create_provider(AIConfig.load(config_path), confirmed=confirmed))
    try:
        while True:
            await runner.tick()
            await asyncio.sleep(.05)
    finally: await runner.close()
