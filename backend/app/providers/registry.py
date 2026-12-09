# AI Football Commentator (AIFC)
# Copyright (c) 2026 Quốc Nguyễn
# SPDX-License-Identifier: GPL-3.0-or-later

"""Explicit provider selection; never auto-discover executable plugins."""
from .base import AudioProvider

def create_provider(config, *, confirmed=False) -> AudioProvider:
    if not config.enabled:
        raise ValueError("AI disabled; explicitly enable a provider in AI config")
    if config.provider != "gemini":
        raise ValueError("Provider not implemented: " + config.provider)
    if not confirmed:
        raise ValueError("Confirm external service terms and quota before enabling Gemini")
    from .gemini import GeminiAudio
    return GeminiAudio(config)
