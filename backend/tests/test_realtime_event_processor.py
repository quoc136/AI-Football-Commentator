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

import pytest
try:
    from app.realtime_event_processor import RealtimeEventProcessor, RECORD, decode_unified_events
except ModuleNotFoundError:
    from realtime_event_processor import RealtimeEventProcessor, RECORD, decode_unified_events

def rec(seq, kind=7, **fields):
    a=[0]*200; a[0]=kind; a[1]=a[2]=10; a[4]=3; a[6]=1; a[7]=21
    for k,v in fields.items(): a[int(k[1:])]=v
    return RECORD.pack(seq,123,*a)

def test_empty():
    assert RealtimeEventProcessor().feed(b'') == {'upserts':[], 'removed':[]}

def test_incremental():
    p=RealtimeEventProcessor(); a=rec(1); b=rec(2)
    p.feed(a); d=p.feed(b)
    assert len(d['upserts'])==1 and p.snapshot()==decode_unified_events(a+b)['events']

@pytest.mark.parametrize('bad',[b'x',rec(2)])
def test_invalid(bad):
    p=RealtimeEventProcessor()
    with pytest.raises(ValueError): p.feed(bad)
    assert p.snapshot()==[]
    p.feed(rec(1))

def test_duplicate():
    p=RealtimeEventProcessor(); p.feed(rec(1))
    with pytest.raises(ValueError): p.feed(rec(1))

def test_copy():
    p=RealtimeEventProcessor(); d=p.feed(rec(1)); d['upserts'][0]['team']=99
    assert p.snapshot()[0]['team']==1

def test_limit():
    p=RealtimeEventProcessor(max_records=1); p.feed(rec(1))
    with pytest.raises(ValueError): p.feed(rec(2))

def test_cross_batch_goal():
    restart=rec(1,37,a5=1,a6=5,a8=1,a9=21,a10=5)
    shot=rec(2,23,a2=20,a7=1,a8=21)
    goal=rec(3,31,a1=20,a2=20,a7=5,a8=1,a9=21,a91=1)
    p=RealtimeEventProcessor(); p.feed(restart); p.feed(shot); d=p.feed(goal)
    assert p.snapshot()==decode_unified_events(restart+shot+goal)['events']
    assert {e['sequence'] for e in d['upserts']}=={1,2,3}
    assert p.snapshot()[1]['event_type']=='SHOT_GOAL'
    assert p.snapshot()[2]['attributes']['set_piece']=='FREE_KICK'


def test_pass_statistics_batches(monkeypatch):
    import sys
    module = sys.modules[RealtimeEventProcessor.__module__]
    monkeypatch.setattr(module, 'decode_unified_events', lambda *args: {'events': []})
    p = RealtimeEventProcessor()
    p.feed(rec(1, 24, a6=0) + rec(2, 24, a6=1))
    p.feed(rec(3, 23, a6=0) + rec(4, 24, a6=0))
    assert p.pass_statistics() == dict(home_passes=2, away_passes=1, total_passes=3)
    with pytest.raises(ValueError):
        p.feed(rec(4, 24, a6=0))
    assert p.pass_statistics()['total_passes'] == 3
    assert RealtimeEventProcessor().pass_statistics()['total_passes'] == 0

def test_pass_statistics_decoder_failure(monkeypatch):
    import sys
    module = sys.modules[RealtimeEventProcessor.__module__]
    def fail(*args):
        raise ValueError('decode failed')
    monkeypatch.setattr(module, 'decode_unified_events', fail)
    p = RealtimeEventProcessor()
    with pytest.raises(ValueError):
        p.feed(rec(1, 24, a6=0))
    assert p.pass_statistics()['total_passes'] == 0


def test_match_statistics_empty():
    assert RealtimeEventProcessor().match_statistics() == {
        key: {'passes': 0, 'shots': 0} for key in ('home', 'away', 'total')
    }


def test_match_statistics_revisions(monkeypatch):
    import sys
    module = sys.modules[RealtimeEventProcessor.__module__]
    def event(seq, kind, team=0, source='shot', phase=3):
        return dict(match_index=1, sequence=seq, event_type=kind,
                    team=team, source=source, phase=phase)
    projections = iter([
        [event(1, 'SHOT_UNKNOWN')],
        [event(1, 'SHOT_GOAL'), event(2, 'GOAL', source='goal')],
        [event(1, 'SHOT_GOAL'), event(2, 'GOAL', source='goal'),
         event(3, 'SHOT_UNKNOWN', 1)],
        [event(1, 'SHOT_GOAL'), event(2, 'GOAL', source='goal'),
         event(4, 'SHOT_GOAL', 1, phase=9)],
    ])
    monkeypatch.setattr(module, 'decode_unified_events',
                        lambda *args: {'events': next(projections)})
    p = RealtimeEventProcessor()
    for i, expected in enumerate((1, 1, 2, 1), 1):
        p.feed(rec(i, 24 if i == 1 else 7, a6=0))
        assert p.match_statistics()['total'] == {'passes': 0, 'shots': expected}
    assert p.match_statistics()['away']['shots'] == 0


def test_live_pass_totals_exclude_nonlive_and_invalid_slots():
    p = RealtimeEventProcessor()
    p.feed(rec(1,24,a4=0,a6=0)+rec(2,24,a4=1,a6=0))
    p.feed(rec(3,24,a4=2,a6=1)+rec(4,24,a4=3,a6=1)+rec(5,24,a4=3,a6=1,a7=255))
    assert p.pass_statistics()['total_passes'] == 5
    assert p.match_statistics() == {'home': {'passes':1,'shots':0}, 'away': {'passes':1,'shots':0}, 'total': {'passes':2,'shots':0}}
