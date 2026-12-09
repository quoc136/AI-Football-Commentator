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


import os
import time
from google import genai
from google.genai import types

client = genai.Client(
    api_key=os.environ["GEMINI_API_KEY"],
    http_options=types.HttpOptions(
        timeout=15000,
        retry_options=types.HttpRetryOptions(attempts=1)
    )
)

models = [
    "gemini-3.5-flash-lite",
    "gemini-3.5-flash",
    "gemini-3.6-flash",
]

for model in models:
    print(f"\nTesting: {model}")
    start = time.perf_counter()

    try:
        response = client.models.generate_content(
            model=model,
            contents=(
                "Bạn là bình luận viên bóng đá. "
                "Kane ghi bàn gỡ hòa 1-1 ở phút 90. "
                "Hãy bình luận thật cảm xúc bằng một câu."
            ),
            config=types.GenerateContentConfig(
                temperature=0.7,
                max_output_tokens=256,
                thinking_config=types.ThinkingConfig(
                    thinking_level="minimal"
                )
            )
        )

        elapsed = time.perf_counter() - start
        print(f"Latency: {elapsed:.3f}s")
        print(f"Response: {response.text}")
        print("Usage:", response.usage_metadata)

        for candidate in response.candidates or []:
            print("Finish reason:", candidate.finish_reason)

    except Exception as e:
        elapsed = time.perf_counter() - start
        print(f"Latency: {elapsed:.3f}s")
        print(f"Error: {type(e).__name__}")
        print(str(e))

        if getattr(e, "code", None) in (401, 403, 429):
            break

    time.sleep(15)

client.close()
