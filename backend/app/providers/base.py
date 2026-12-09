# AI Football Commentator (AIFC)
# Copyright (c) 2026 Quốc Nguyễn
# SPDX-License-Identifier: GPL-3.0-or-later

from typing import Protocol, AsyncIterator
from ..native_audio import AIConfig, AudioChunk

class AudioProvider(Protocol):
    config: AIConfig
    transcript: str
    async def connect(self) -> None: ...
    def stream(self, task: dict) -> AsyncIterator[AudioChunk]: ...
    async def close(self) -> None: ...
