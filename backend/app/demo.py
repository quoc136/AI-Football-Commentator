# AI Football Commentator (AIFC)
# Copyright (c) 2026 Quốc Nguyễn
# SPDX-License-Identifier: GPL-3.0-or-later
"""Offline synthetic demonstration; no game, network, or audio service."""
import json
from .match_context_engine import MatchContextEngine
from .commentary_memory import CommentaryMemory
from .commentary_scheduler import CommentaryScheduler
from .native_audio import request_text


def run_demo():
    engine = MatchContextEngine()
    memory = CommentaryMemory()
    memory.sync('demo')
    scheduler = CommentaryScheduler(memory, clock=lambda: 100.0, randint=lambda a,b: a)
    events = [dict(match_index=1, sequence=i, phase=1, tick=i*100,
                   event_type=kind, team=0, player_id=900001,
                   player_name='Demo Player A', attributes=attrs)
              for i,(kind,attrs) in enumerate([
                  ('PASS_COMPLETED', {}), ('SHOT_GOAL', {}),
                  ('GOAL', {'scoring_team': 0})], 1)]
    for event in events:
        engine.apply(event)
    snapshot = engine.context()
    context = dict(match_id='demo', session_status='READY',
                   lifecycle={'phase':'FIRST_HALF','stats':{'period':1,'minute':10,'home_score':1,'away_score':0}},
                   metadata={'home':{'name':'Demo United'},'away':{'name':'Demo City'}})
    scheduler.sync(context, {'upserts':[events[-1]]})
    task = scheduler.next(context)
    if not task or task['topic'] != 'event':
        raise RuntimeError('Demo goal was not scheduled')
    envelope = json.loads(request_text(task, 'en'))
    scheduler.finish('demo', task['token'], True, 'Demo United scores!')
    return {'synthetic':True,'context':snapshot,'commentary_request':envelope,
            'mock_commentary':'Demo United scores!', 'audio_generated':False}


if __name__ == '__main__':
    print(json.dumps(run_demo(), ensure_ascii=False, indent=2))
