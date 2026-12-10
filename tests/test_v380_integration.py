import asyncio
import subprocess
import sys
from pathlib import Path
import desktop
from app.native_audio import AIConfig, AudioChunk
from app.fast_reaction import ReactionCache
from app.live_commentary import LiveCommentary

ROOT = Path(__file__).resolve().parents[1]

def test_backend_namespace_from_root():
    subprocess.run([sys.executable, '-c', 'import desktop; from app.single_match import SingleMatch'], cwd=ROOT, check=True)

def test_cache_language_and_prompt_isolation(tmp_path):
    a=ReactionCache(AIConfig('m','v','p','vi','gemini',True),tmp_path)
    b=ReactionCache(AIConfig('m','v','p','en','gemini',True),tmp_path)
    c=ReactionCache(AIConfig('m','v','new','vi','gemini',True),tmp_path)
    a.save('goal',b'\0\0'*100,24000)
    assert a.get('goal') and not b.get('goal') and not c.get('goal')


def test_first_pcm_metric_and_cache_hit(tmp_path):
    class Audio:
        config=AIConfig('m','v','p','vi','gemini',True)
        async def stream(self,task):
            yield AudioChunk(b'\0\0',24000)
    async def run():
        r=LiveCommentary(None,Audio()); r.cache=ReactionCache(Audio.config,tmp_path)
        task={'topic':'story','payload':{}}
        assert len([c async for c in r.chunks(task)])==1
        assert r.first_pcm_ms is not None
        r.cache.save('kickoff',b'\0\0',24000)
        assert len([c async for c in r.chunks({'topic':'kickoff','payload':{}})])==1
        assert r.cache_hits==1
    asyncio.run(run())
