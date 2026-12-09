# AI Football Commentator (AIFC)
# Copyright (c) 2026 Quốc Nguyễn
# SPDX-License-Identifier: GPL-3.0-or-later

import pytest
from app.native_audio import AIConfig
from app.providers.registry import create_provider

def test_disabled():
    with pytest.raises(ValueError, match="disabled"):
        create_provider(AIConfig("", "", ""), confirmed=True)

def test_unknown():
    with pytest.raises(ValueError, match="not implemented"):
        create_provider(AIConfig("m", "", "", provider="ollama", enabled=True), confirmed=True)

def test_confirmation():
    with pytest.raises(ValueError, match="Confirm"):
        create_provider(AIConfig("m", "", "", provider="gemini", enabled=True))

def test_explicit_gemini(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-only")
    a = create_provider(AIConfig("m", "", "", provider="gemini", enabled=True), confirmed=True)
    assert a._session is None

def test_default():
    c = AIConfig.load("config/ai_config.json")
    assert not c.enabled and c.provider == "disabled"
