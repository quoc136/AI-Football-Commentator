# AI Football Commentator (AIFC)
# Copyright (c) 2026 Quốc Nguyễn
# SPDX-License-Identifier: GPL-3.0-or-later
from app.demo import run_demo


def test_offline_demo(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv('GEMINI_API_KEY', raising=False)
    result = run_demo()
    assert result['synthetic'] and not result['audio_generated']
    assert result['context']['score'] == {'team_0':1,'team_1':0}
    assert result['context']['event_count'] == 3
    assert result['commentary_request']['topic'] == 'event'
    assert result['commentary_request']['facts']['player_name'] == 'Demo Player A'
    assert not list(tmp_path.iterdir())
