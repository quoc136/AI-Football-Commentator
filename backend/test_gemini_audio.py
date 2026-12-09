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
from contextlib import aclosing

from app.native_audio import AIConfig, GeminiAudio
from app.live_commentary import Speaker


async def main():
    config = AIConfig.load("config/ai_config.json")
    audio = GeminiAudio(config)
    speaker = None
    total_bytes = 0

    task = {
        "topic": "greeting",
        "payload": {
            "home_team": "Bayern Munich",
            "away_team": "Barcelona",
            "instruction": (
                "Chao khan gia bang tieng Viet "
                "va gioi thieu tran dau."
            )
        }
    }

    try:
        print("MODEL:", config.model)
        print("VOICE:", config.voice)
        print("GEMINI_CONNECTING")

        await audio.connect()
        print("GEMINI_CONNECTED")

        print("COMMENTARY_REQUEST")

        async with aclosing(audio.stream(task)) as chunks:
            async for chunk in chunks:
                if speaker is None:
                    print("AUDIO_RECEIVED")
                    print("SAMPLE_RATE:", chunk.rate)

                    speaker = Speaker(chunk.rate)
                    speaker.set_play(True)

                    print("AUDIO_PLAYING")

                speaker.put(chunk.pcm)
                total_bytes += len(chunk.pcm)

        if speaker:
            async with asyncio.timeout(60):
                while not speaker.drained():
                    await asyncio.sleep(0.05)

        print("TOTAL_AUDIO_BYTES:", total_bytes)
        print("TRANSCRIPT:", audio.transcript)
        print("USAGE:", audio.usage)
        print("TEST_SUCCESS")

    except Exception as exc:
        print("TEST_FAILED:", type(exc).__name__)
        print("DETAIL:", str(exc))

    finally:
        try:
            if speaker:
                speaker.close()
        finally:
            await audio.close()


if __name__ == "__main__":
    asyncio.run(main())
