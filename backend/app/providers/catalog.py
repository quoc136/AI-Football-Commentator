# SPDX-License-Identifier: GPL-3.0-or-later
"""Explicit trusted native-audio provider metadata; no SDK imports."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Field:
    name: str
    label: str
    required: bool = False
    secret: bool = False

@dataclass(frozen=True)
class Provider:
    id: str
    label: str
    fields: tuple[Field, ...]

PROVIDERS = (Provider('gemini', 'Gemini Live', (
    Field('api_key', 'API Key', True, True),
    Field('model', 'Model ID', True), Field('voice', 'Voice'),
)),)

def get_provider(provider):
    return next((p for p in PROVIDERS if p.id == provider), None)

def create_audio_provider(provider, values, language):
    if provider == 'gemini':
        from ..native_audio import AIConfig
        from .gemini import GeminiAudio
        return GeminiAudio(AIConfig(values['model'], values.get('voice', ''),
            'Connection test: say one short sentence confirming audio readiness, without match facts.', language, provider, True), key=values['api_key'])
    raise ValueError('Unsupported provider')
