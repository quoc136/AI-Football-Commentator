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

"""Pull-based commentary planner. No audio, network or background threads."""
from copy import deepcopy
import random
import time
from .outstanding_player import milestone


MANDATORY = {'CORNER_KICK','FREE_KICK','PENALTY_KICK','SUBSTITUTION','GOAL','SHOOTOUT_GOAL','SHOOTOUT_MISS'}

BREAKS = {'HALF_TIME','EXTRA_TIME_BREAK','EXTRA_TIME_HALF_TIME','PENALTY_BREAK','FULL_TIME'}
TRANSITIONS = {'EXTRA_TIME_BREAK':'regulation_end', 'EXTRA_TIME_FIRST':'extra_first_start', 'EXTRA_TIME_HALF_TIME':'extra_first_end', 'EXTRA_TIME_SECOND':'extra_second_start', 'PENALTY_BREAK':'extra_end', 'PENALTY_SHOOTOUT':'shootout_start'}

class CommentaryScheduler:
    def __init__(self, memory, clock=time.monotonic, randint=random.randint):
        self.memory, self.clock, self.randint = memory, clock, randint
        self.match_id = None
        self.target = None
        self.last_event = float('-inf')
        self.last_optional = float('-inf')
        self.events = {}
        self.inflight = None
        self.phase = None
        self.suppressed = set()
        self.suspended = False
        self.suspended_at = None
        self.last_pass = float("-inf")
        self.attempted_intro = set()
        self.attempted_topics = set()
        self.kickoff_pending = False
        self.story_retry = {}
        self.last_story = float("-inf")
        self.last_extra_analysis = float("-inf")

    def sync(self, context, delta=None):
        mid = context.get('match_id')
        status = context.get('session_status')
        life = context.get('lifecycle') or {}
        phase = life.get('phase')
        if phase == 'POST_MATCH': phase = 'FULL_TIME'
        if (life.get('stats') or {}).get('period') == 5 and phase not in ('FULL_TIME','ABORTED'): phase = 'PENALTY_SHOOTOUT'
        if mid != self.match_id:
            self.match_id = mid
            self.target = self.randint(46, 85)
            self.last_event = self.last_optional = float('-inf')
            self.events.clear(); self.inflight = None; self.phase = None
            self.last_pass = float("-inf")
            self.suppressed.clear()
            self.attempted_intro.clear()
            self.attempted_topics.clear(); self.story_retry.clear(); self.last_story = float("-inf"); self.kickoff_pending = False
            self.suspended = False; self.suspended_at = None
            self.last_extra_analysis = float("-inf")
        if status in ('WAITING','RESETTING','ERROR') or phase == 'ABORTED' or (status == 'ENDED' and phase != 'FULL_TIME'):
            self.suppressed.update(self.events)
            self.events.clear(); self.cancel(); self.suspended = False; self.suspended_at = None
            return False
        if phase is not None and phase != self.phase:
            if self.phase == "PRE_MATCH" and phase == "FIRST_HALF": self.kickoff_pending = True
            self.suppressed.update(self.events)
            self.events.clear(); self.cancel(); self.phase = phase
            self.suspended = False; self.suspended_at = None
        now = self.clock()
        hold = (status == 'RETRYING' or bool(context.get('lifecycle_error')) or
                ((status == 'PAUSED' or life.get('paused')) and phase not in BREAKS and not (status == 'ENDED' and phase == 'FULL_TIME')))
        if hold:
            if not self.suspended:
                self.suspended_at = now
            self.suspended = True
            if status != 'RETRYING':
                self.suppressed.update(k for k,v in self.events.items() if v[2].get('event_type') not in MANDATORY)
                self.events={k:v for k,v in self.events.items() if k not in self.suppressed}
            # Preserve validated substitutions received during a cutscene.
            for e in (delta or {}).get('upserts',[]) if isinstance(delta,dict) else []:
                if (phase != 'PENALTY_SHOOTOUT' or e.get('event_type') in ('SHOOTOUT_GOAL','SHOOTOUT_MISS')) and e.get('event_type') in MANDATORY and self.priority(e.get('event_type'),e.get('attributes') or {}) and e.get('phase') in {'FIRST_HALF':(1,), 'SECOND_HALF':(3,), 'EXTRA_TIME_FIRST':(5,), 'EXTRA_TIME_SECOND':(7,), 'PENALTY_SHOOTOUT':(9,)}.get(phase,()):
                    key=(e.get('match_index'),e.get('sequence'))
                    if key not in self.suppressed and not (self.inflight and self.inflight['subject']==f'{key[0]}:{key[1]}'):
                        self.events.setdefault(key,(now,self.priority(e.get("event_type"),e.get("attributes") or {}),deepcopy(e)))
            return False
        if self.suspended:
            elapsed = now - self.suspended_at
            self.last_event += elapsed; self.last_optional += elapsed; self.last_story += elapsed
            self.events={k:(min(now,v[0]+elapsed),v[1],v[2]) for k,v in self.events.items()}
            self.suspended = False; self.suspended_at = None
        if phase == 'PRE_MATCH' and not context.get('intro_ready'):
            self.cancel()
            return False
        if status not in ('READY','PAUSED','ENDED'):
            return False
        delta = delta if isinstance(delta, dict) else {}
        for key in delta.get('removed', []):
            if isinstance(key, (tuple,list)) and len(key)==2: self.events.pop(tuple(key),None)
        for e in delta.get('upserts', []):
            kind = e.get('event_type','')
            priority = self.priority(kind, e.get('attributes') or {})
            if phase == 'PENALTY_SHOOTOUT' and kind not in ('SHOOTOUT_GOAL','SHOOTOUT_MISS'): continue
            if priority == 20 and (now-self.last_pass < 2): continue
            if priority and e.get('phase') in {'FIRST_HALF':(1,), 'SECOND_HALF':(3,), 'EXTRA_TIME_FIRST':(5,), 'EXTRA_TIME_SECOND':(7,), 'PENALTY_SHOOTOUT':(9,)}.get(phase, ()) and phase in ('FIRST_HALF','SECOND_HALF','EXTRA_TIME_FIRST','EXTRA_TIME_SECOND','PENALTY_SHOOTOUT'):
                key = (e.get('match_index'),e.get('sequence'))
                if key in self.suppressed or (self.inflight and self.inflight["topic"] == "event" and self.inflight["subject"] == f"{key[0]}:{key[1]}"): continue
                self.events[key] = (self.events.get(key,(now,))[0],priority,deepcopy(e))
                if priority > 20: self.last_event = now
        self.suppressed.update(k for k,v in self.events.items() if v[2].get('event_type') not in MANDATORY and now-v[0] > self.ttl(v[1]))
        self.events = {k:v for k,v in self.events.items() if k not in self.suppressed}
        if self.inflight and any(v[1] > self.inflight["priority"] and v[1] >= 70 for v in self.events.values()):
            self.cancel()
        return True

    @staticmethod
    def ttl(priority):
        return {20: 1, 70: 10, 80: 3, 85: 20, 90: 2, 95: 10, 100: 10}.get(priority, 5)

    @staticmethod
    def priority(kind, attrs):
        if kind in ('GOAL','SHOOTOUT_GOAL','SHOOTOUT_MISS'): return 100
        if kind == 'PENALTY_KICK' or (kind=='FOUL' and (attrs.get('sent_off') or attrs.get('penalty_awarded'))): return 95
        if kind=='SHOT_GOAL': return 0  # canonical GOAL handles celebration
        if kind.startswith('SHOT_'): return 90
        if kind in ('FOUL','OFFSIDE'): return 80
        if kind=='SUBSTITUTION' and attrs.get('lineup_validated'): return 85
        if kind in ('CORNER_KICK','FREE_KICK'): return 85
        if kind=='PASS_COMPLETED' and attrs.get('receiver_player_name') and attrs.get('receiver_player_id'): return 20
        return 0

    def cancel(self):
        if self.inflight:
            if self.inflight["topic"] == "event":
                e = self.inflight["payload"]
                self.suppressed.add((e.get("match_index"), e.get("sequence")))
            if self.inflight["topic"] in ("story","poetry"):
                self.story_retry[self.inflight["subject"]] = self.clock()+12
            self.memory.finish(self.match_id,self.inflight['token'],False)
            self.inflight=None

    def is_current(self, match_id, token):
        """Delivery adapter must check before starting or continuing playback."""
        return bool(self.inflight and self.match_id == match_id and self.inflight['token'] == token)

    def playback_state(self, match_id, token):
        """Audio adapter: keep buffer on PAUSE, discard on CANCEL."""
        if not self.is_current(match_id, token): return 'CANCEL'
        return 'PAUSE' if self.suspended else 'PLAY'

    def finish(self, match_id, token, delivered, text=''):
        if delivered and self.suspended: return False
        if not self.inflight or self.inflight['token']!=token or match_id!=self.match_id: return False
        ok=self.memory.finish(match_id,token,delivered,text)
        if ok and delivered and self.inflight['priority']==20: self.last_pass=self.clock()
        if ok and delivered and self.inflight['priority']<70 and self.inflight["topic"] != "event": self.last_optional=self.clock()
        if ok and delivered and self.inflight["topic"] == "story": self.last_story = self.clock()
        if not delivered and self.inflight["topic"] in ("story","poetry"):
            self.story_retry[self.inflight["subject"]] = self.clock()+12
        self.inflight=None
        return ok

    def next(self, context):
        if not self.sync(context) or self.inflight: return None
        if self.memory.match_id != self.match_id: return None
        life=context.get('lifecycle') or {}; phase=self.phase; stats=life.get('stats') or {}
        meta=context.get('metadata') or {}; now=self.clock()
        def offer(topic,subject,priority,payload):
            if topic in self.attempted_intro or (topic,subject) in self.attempted_topics: return None
            token=self.memory.reserve(self.match_id,topic,subject)
            if token is None: return None
            self.inflight=dict(match_id=self.match_id,token=token,topic=topic,subject=subject,priority=priority,payload=deepcopy(payload))
            if topic in ("greeting", "lineup", "kickoff"): self.attempted_intro.add(topic)
            if topic not in ('event','added_time','story','poetry','phase_transition','extra_analysis','fulltime'): self.attempted_topics.add((topic,subject))
            result = deepcopy(self.inflight)
            result["match_context"] = {"phase": phase, "current_score_and_clock": deepcopy(stats),
                "teams": {side: (meta.get(side) or {}).get("name") for side in ("home", "away")}}
            return result
        if phase in TRANSITIONS and stats:
            # At 120 minutes a break alone does not prove a shootout will follow.
            if phase != 'PENALTY_BREAK':
                task=offer('phase_transition',TRANSITIONS[phase],110,dict(stage=TRANSITIONS[phase],score=stats,teams=meta))
                if task: return task
            else:
                task=offer('phase_transition','extra_end',110,dict(stage='extra_end',score=stats,teams=meta))
                if task: return task
        if phase == "FIRST_HALF" and self.kickoff_pending:
            self.kickoff_pending = False
            task=offer("kickoff",None,110,stats)
            if task: return task
        periods={'FIRST_HALF':(1,45),'SECOND_HALF':(2,90),'EXTRA_TIME_FIRST':(3,105),'EXTRA_TIME_SECOND':(4,120)}
        if phase in periods:
            period, limit=periods[phase]
            added=stats.get('added_minutes')
            if stats.get('period')==period and stats.get('minute',0)>=limit and type(added) is int and added>0:
                task=offer('added_time',str(period),96,{'period':period,'added_minutes':added})
                if task: return task
        for key,(created,priority,event) in sorted(self.events.items(),key=lambda x:(-x[1][1],x[1][0])):
            if priority == 20: continue
            del self.events[key]
            task=offer('event',f'{key[0]}:{key[1]}',priority,event)
            if task:
                if event.get('event_type') not in MANDATORY: task['start_deadline'] = created + self.ttl(priority)
                return task
        if phase in ('FULL_TIME','POST_MATCH'):
            return offer('fulltime',None,110,dict(score=stats,statistics=context.get('statistics') if context.get('final_statistics_complete') else None)) if stats and context.get('session_status') in ('READY','PAUSED','ENDED') else None
        if phase=='PENALTY_SHOOTOUT' and now-self.last_extra_analysis>=12:
            task=offer('shootout_atmosphere',str(int(now*1000)),40,dict(score=stats,teams=meta))
            if task:
                self.last_extra_analysis=now
                return task
        if phase=='HALF_TIME': return offer('halftime',None,110,stats) if stats else None
        if phase=='SECOND_HALF':
            task=offer('secondhalf',None,110,stats)
            if task: return task
        if phase=='PRE_MATCH' and context.get('intro_ready') and context.get('session_status')=='READY':
            lineup=context.get('lineup') or {}; starters=lineup.get('starting_players') or {}
            if all((meta.get(s) or {}).get('name') for s in ('home','away')):
                task=offer('greeting',None,60,meta)
                if task: return task
                if len(starters)==2 and all(len(v)==11 and all(p and p.get('name') for p in v) for v in starters.values()):
                    task=offer('lineup',None,60,dict(teams=meta,players=starters))
                    if task: return task
        optional_due = now-self.last_optional>=5
        if phase in ('EXTRA_TIME_FIRST','EXTRA_TIME_SECOND') and now-self.last_extra_analysis>=20:
            task=offer('extra_analysis',f'{phase}:{int(now*1000)}',50,dict(statistics=context.get('statistics'),score=stats,players=context.get('players'),teams=meta))
            if task:
                self.last_extra_analysis=now
                return task
        if optional_due and phase=='SECOND_HALF':
            totals=context.get('statistics') or {}; total=totals.get('total') or {}
            if stats.get('minute',0)>=self.target and (total.get('passes',0)>=10 or total.get('shots',0)>=4):
                task=offer('analysis',None,50,dict(statistics=totals,score=stats,players=context.get('players'),possession=None))
                if task: return task
            for p in ((context.get('players') or {}).get('players') or []):
                mark=milestone(p)
                if mark:
                    task=offer('player_performance',f"{p['team']}:{p['player_id']}:{mark}",45,p)
                    if task: return task
        if phase in ('FIRST_HALF','SECOND_HALF') and now-self.last_story>=15:
            from .story_topics import topics
            candidates=list(topics(context))
            random.shuffle(candidates)
            recent = [x for x in self.memory.snapshot()['recent'] if x['topic']=='story']
            last_subject = recent[-1]['subject'].rsplit(':',1)[0] if recent else None
            # Choose a category first, rather than letting 66 player angles drown out coaches/stadium.
            kinds = random.choices(['player','coach','stadium'], weights=[60,25,15], k=1)[0]
            candidates.sort(key=lambda x: (self.memory.story_rank(x[1]), x[1].rsplit(':',1)[0]==last_subject, x[2]['kind']!=kinds))
            for topic, subject, payload in candidates:
                if now < self.story_retry.get(subject, float('-inf')): continue
                if self.memory.story_rank(subject) >= 1: continue
                payload = dict(payload, previous_stories=[x['text'] for x in recent if x.get('text')][-8:])
                task=offer(topic,subject,79,payload)
                if task: return task
        if now-self.last_pass>=2:
            for key,(created,priority,event) in sorted(self.events.items(),key=lambda x:-x[1][0]):
                if priority != 20: continue
                del self.events[key]
                task=offer('event',f'{key[0]}:{key[1]}',priority,event)
                if task:
                    task["start_deadline"] = created + self.ttl(priority)
                    self.last_pass=now
                    self.suppressed.update(k for k,v in self.events.items() if v[1]==20)
                    self.events={k:v for k,v in self.events.items() if k not in self.suppressed}
                    return task
        return None
