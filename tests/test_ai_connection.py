import asyncio
from types import SimpleNamespace
from desktop.ai_connection import probe
class Adapter:
    closed = False
    async def connect(self): pass
    async def close(self): self.closed = True
    async def stream(self, task): yield SimpleNamespace(pcm=b'\x00\x01',rate=24000)

def run(a, values=None):
    return asyncio.run(probe('gemini',values if values is not None else {'model':'m','api_key':'secret'},'vi',factory=lambda:a))
def test_success():
    a=Adapter(); assert run(a)[0] and a.closed
def test_failure_redacts_secret():
    class Bad(Adapter):
        async def connect(self): raise RuntimeError('secret')
    a=Bad(); ok,msg=run(a); assert not ok and 'secret' not in msg and a.closed
def test_missing_key(): assert not run(Adapter(),{'model':'m'})[0]
def test_empty_audio():
    class Empty(Adapter):
        async def stream(self, task):
            if False: yield None
    a=Empty(); assert not run(a)[0] and a.closed
