# SPDX-License-Identifier: GPL-3.0-or-later
"""Run existing match engine outside the GUI thread; credentials stay in memory."""
import asyncio
import time
import sys
from pathlib import Path
from PySide6.QtCore import QThread, Signal
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "backend") not in sys.path:
    sys.path.insert(0, str(ROOT / "backend"))
from app.release_paths import RESOURCE_ROOT, USER_ROOT
from app.native_audio import AIConfig
from app.providers.gemini import GeminiAudio
from app.single_match import SingleMatch
from app.player_profile_resolver import PlayerProfileResolver
from app.live_commentary import LiveCommentary, Speaker
from app.fast_reaction import ReactionCache, LINES, EN_LINES
from contextlib import aclosing

class LiveWorker(QThread):
    message = Signal(str)
    snapshot = Signal(dict)
    def __init__(self, runtime, values, language, prompt, volume, device, cache_only=False):
        super().__init__()
        self.runtime, self.values = runtime, dict(values)
        self.settings = (language, prompt)
        self.volume, self.device = volume, device
        self.cache_only = cache_only
        self.loop = self.task = None
    def config(self):
        language, prompt = self.settings
        return AIConfig(self.values['model'], self.values.get('voice',''), prompt or (RESOURCE_ROOT/'backend/config/prompts/default.txt').read_text(encoding='utf-8-sig'), language, 'gemini', True)
    def cache(self, config):
        return ReactionCache(config, USER_ROOT/'reaction_cache' if getattr(sys, 'frozen', False) else ROOT/'backend/config/reaction_cache')
    def run(self):
        try: asyncio.run(self.run_async())
        except asyncio.CancelledError: pass
        except Exception as exc: self.message.emit('ERROR: '+type(exc).__name__)
        finally: self.values.clear(); self.loop = self.task = None
    async def run_async(self):
        self.loop = asyncio.get_running_loop(); self.task = asyncio.current_task()
        if not self.isInterruptionRequested(): await self.execute()
    def stop(self):
        self.requestInterruption()
        if self.loop and self.task:
            try: self.loop.call_soon_threadsafe(self.task.cancel)
            except RuntimeError: pass
    async def execute(self):
        config = self.config()
        audio = GeminiAudio(config, key=self.values['api_key'])
        if self.cache_only:
            try: await self.prepare(config, audio)
            finally: await audio.close()
            return
        engine = SingleMatch(self.runtime, PlayerProfileResolver())
        runner = LiveCommentary(engine,audio,lambda rate: Speaker(rate, device=self.device, volume=lambda:self.volume))
        runner.cache = self.cache(config)
        runner.report = self.message.emit
        cache_task = None
        async def prepare_background(cfg):
            adapter = GeminiAudio(cfg, key=self.values["api_key"])
            try: await self.prepare(cfg, adapter)
            except Exception as exc: self.message.emit("WARNING: Cache preparation: " + type(exc).__name__)
            finally: await adapter.close()
        last=0
        last_cache_check=0
        applied=self.settings
        try:
            while not self.isInterruptionRequested():
                if (runner.job is None or runner.job.done()) and (runner.preconnect is None or runner.preconnect.done()) and self.settings!=applied:
                    if runner.preconnect is not None:
                        await runner.preconnect; runner.preconnect = None
                    if cache_task:
                        cache_task.cancel(); await asyncio.gather(cache_task, return_exceptions=True); cache_task = None
                    await audio.close(); audio.config=self.config(); runner.cache=self.cache(audio.config); applied=self.settings
                    last_cache_check=0
                await runner.tick()
                # Prepare missing reactions only while waiting for a match; avoid competing with live audio.
                if engine.status in ("WAITING", "ENDED") and runner.job is None and cache_task is None:
                    cache_task = asyncio.create_task(prepare_background(audio.config))
                elif engine.status not in ("WAITING", "ENDED") and cache_task and not cache_task.done():
                    cache_task.cancel(); await asyncio.gather(cache_task, return_exceptions=True); cache_task = None
                if time.monotonic()-last>=1:
                    last=time.monotonic(); ctx=engine.context()
                    self.snapshot.emit({'status':engine.status,'statistics':ctx.get('statistics'),'metadata':ctx.get('metadata'),'playing':runner.job is not None,'buffer_bytes':len(runner.speaker.buffer) if runner.speaker else 0,'failures':runner.failures,'first_pcm_ms':runner.first_pcm_ms,'cache_hits':runner.cache_hits,'cache_ready':sum(runner.cache.get(k) is not None for k in LINES) if runner.cache and last_cache_check == 0 else None})
                    last_cache_check += 1
                    if last_cache_check >= 10: last_cache_check=0
                await asyncio.sleep(.05)
        finally:
            if cache_task:
                cache_task.cancel(); await asyncio.gather(cache_task, return_exceptions=True)
            await runner.close()
    async def prepare(self, config, audio):
        cache = self.cache(config)
        for key,line in (LINES if config.language=="vi" else EN_LINES).items():
            if self.isInterruptionRequested(): return
            if cache.get(key): continue
            pcm=bytearray(); rate=0
            async with aclosing(audio.stream({"topic":"reaction_sample","payload":{"exact_text":line,"delivery":"excited" if key in ("shot","goal") else "clear"}})) as chunks:
                async for chunk in chunks:
                    if rate and rate != chunk.rate: raise ValueError("Sample rate changed")
                    rate=chunk.rate; pcm.extend(chunk.pcm)
                    if len(pcm)>rate*8: raise ValueError("Reaction too long")
            cache.save(key,bytes(pcm),rate)
            self.message.emit("INFO: Cached "+key)
