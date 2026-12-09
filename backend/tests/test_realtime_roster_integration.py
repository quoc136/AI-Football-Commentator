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

from app.realtime_event_processor import RealtimeEventProcessor, RECORD
from app.full_roster_cache import FullRosterCache
from app.player_profile_resolver import PlayerProfileResolver
from test_active_lineup_manager import manager
from test_unified_substitution import record
from test_realtime_event_processor import rec


def test_no_roster():
    assert RealtimeEventProcessor().lineup_snapshot() is None


def test_sub_and_stats():
    p = RealtimeEventProcessor(roster=manager().roster)
    p.feed(rec(1,24,a6=0,a7=0))
    p.feed(record(2,changes=((0,0,11,0),)))
    p.feed(rec(3,24,a6=0,a7=11))
    assert p.lineup_snapshot()['active'][0][0]['slot']==11
    assert p.snapshot()[1]['attributes']['substitutions'][0]['in_player_id']==12
    assert not p.player_statistics()['players']
    stats=p.player_statistics(allow_observed_candidates=True)
    assert {x['player_id']:x['statistics']['passes'] for x in stats['players']}=={1:1,12:1}


def test_invalid_sub_keeps_capture():
    p=RealtimeEventProcessor(roster=manager().roster)
    p.feed(record(changes=((0,0,14,13),)))
    assert not p.lineup_snapshot()['complete']
    assert p.lineup_snapshot()['active'][0][0]['slot']==0
    assert len(p.snapshot())==1


def test_other_match_not_enriched():
    p=RealtimeEventProcessor(roster=manager().roster)
    p.feed(record(changes=((0,0,11,0),))+record(2,124,changes=((0,0,12,1),)))
    assert p.snapshot()[1]['attributes']['substitutions'][0].get('in_player_id') is None
    assert len(p.lineup_snapshot()['substitutions'])==1


def test_rebuild_on_correction(monkeypatch):
    import app.realtime_event_processor as mod
    from app.unified_event_decoder import decode_unified_events
    e=decode_unified_events(record(changes=((0,0,11,0),)))['events']
    results=iter([e,[]])
    monkeypatch.setattr(mod,'decode_unified_events',lambda *a: {'events':next(results)})
    p=RealtimeEventProcessor(roster=manager().roster)
    p.feed(rec(1)); d=p.feed(rec(2))
    assert d['removed']==[[1,1]]
    assert p.lineup_snapshot()['active'][0][0]['slot']==0
