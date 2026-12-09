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

from app.realtime_event_processor import RealtimeEventProcessor
from app.player_match_statistics import build_player_statistics
from test_tc24_c import record


def test_touch_preserves_player_cache(monkeypatch):
    import app.realtime_event_processor as mod
    p = RealtimeEventProcessor()
    p.feed(record(1,24))
    expected = p.player_statistics()
    p.player_statistics(2)
    calls = []
    def build(*args, **kwargs):
        calls.append(1)
        return build_player_statistics(*args, **kwargs)
    monkeypatch.setattr(mod, 'build_player_statistics', build)
    p.feed(record(2,7))
    assert p.player_statistics() == expected
    assert not calls
    p.feed(record(3,24))
    assert p.player_statistics(2)['players'] == []
    assert not calls
    assert p.player_statistics()['unresolved'] == {'passes':2}
    assert len(calls) == 1


def test_delta_removal_invalidates(monkeypatch):
    import app.realtime_event_processor as mod
    p = RealtimeEventProcessor()
    p.feed(record(1,24))
    assert p.player_statistics()['unresolved'] == {'passes':1}
    monkeypatch.setattr(mod, 'decode_unified_events', lambda *a: {'events':[]})
    p.feed(record(2,7))
    assert p.player_statistics()['unresolved'] == {}
    assert p.match_statistics()['total']['passes'] == 0
    assert p.pass_statistics()['total_passes'] == 1
