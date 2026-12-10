# SPDX-License-Identifier: GPL-3.0-or-later
import asyncio
from backend.app.providers.catalog import get_provider, create_audio_provider

async def probe(provider, values, language, *, factory=None):
    spec = get_provider(provider)
    if not spec or any(not values.get(f.name, '').strip() for f in spec.fields if f.required):
        return False, 'Complete required provider fields.'
    adapter = None
    async def test():
        await adapter.connect()
        stream = adapter.stream({'topic':'event','payload':{'event_type':'CONNECTION_TEST'}})
        total = 0
        try:
            async for chunk in stream:
                if not chunk.pcm or len(chunk.pcm)%2 or chunk.rate <= 0:
                    raise ValueError('Invalid audio')
                total += len(chunk.pcm)
        finally:
            await stream.aclose()
        if not total: raise ValueError('No audio')
    try:
        adapter = factory() if factory else create_audio_provider(provider, values, language)
        await asyncio.wait_for(test(), 45)
        return True, 'Native audio received successfully. Live commentary not connected.'
    except ImportError:
        return False, 'Optional provider dependencies are missing.'
    except TimeoutError:
        return False, 'Connection or audio test timed out.'
    except Exception:
        return False, 'Test failed. Check credentials, model, voice, network and quota.'
    finally:
        if adapter is not None:
            try: await asyncio.wait_for(adapter.close(), 12)
            except Exception: pass
